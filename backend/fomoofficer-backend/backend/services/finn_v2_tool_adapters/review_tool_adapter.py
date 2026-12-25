from __future__ import annotations

from backend.services.finn_v2_tool_adapters.setup_market_identity import decision_market_identity
from decimal import Decimal

from datetime import date, datetime, timedelta, timezone
import json
import math
import re

from fastapi import HTTPException
from sqlalchemy import text

from backend.domain.finn_v2_source_registry import FinnV2InformationSourceRegistry
from backend.services.bot_service import BotService
from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.schemas.finn_v2_evidence_schema import ReviewHistoryData, ConfirmedLessonsData
from backend.services.finn_closed_trade_reflection_service import FinnClosedTradeReflectionService
from backend.services.finn_trade_review_service import reflection_zone
from backend.services.finn_trade_review_rollout import trade_review_enabled
from backend.services.finn_v2_tool_adapters.display_source_moment import amsterdam_source_moment
from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason as _bounded_decision_reason


def _typed_cash_legs(review: dict) -> dict:
    """Mirror the existing eight-leg exchange display without exposing row extras."""
    raw = (review.get("cash_legs_by_currency")
           if review.get("origin") == "exchange_user_attested" else None)
    if not isinstance(raw, list):
        raw = []
    legs = [{key: leg[key] for key in ("currency", "buy_cost", "sell_proceeds")}
            for leg in raw[:8] if isinstance(leg, dict)
            and all(key in leg for key in ("currency", "buy_cost", "sell_proceeds"))]
    return {"cash_legs_by_currency": legs,
            "cash_legs_by_currency_count": len(raw),
            "cash_legs_by_currency_truncated": len(raw) > 8}


class ReviewToolAdapter:
    _WEEK_SUBJECT = re.compile(
        r"\b(?:weekreflectie|wekelijkse reflectie|weekly reflection|weekly review|wochenreflexion|"
        r"(?:mijn|deze|de|opgeslagen)\s+reflectie)\b", re.I)

    @classmethod
    def positive_week_subjects(cls, message: str):
        text_value = str(message or "")
        for match in cls._WEEK_SUBJECT.finditer(text_value):
            preceding = text_value[max(0, match.start() - 25):match.start()]
            if re.search(r"\b(?:niet|geen|zonder|not|without|kein|keine)\s+"
                         r"(?:(?:de|een|mijn|deze|the|a|my|this|die|meine|diese)\s+)?$",
                         preceding, re.I):
                continue
            following = text_value[match.end():match.end() + 45]
            if re.search(r"\b(?:niet\s+(?:meenemen|lezen|bespreken|tonen|ophalen|gebruiken)|"
                         r"not\s+(?:include|read|discuss|show|use))\b", following, re.I):
                continue
            yield match

    @classmethod
    def mentions_weekly_reflection(cls, message: str) -> bool:
        return any(cls.positive_week_subjects(message))

    def __init__(self, session):
        self.session = session
        self.bot_service = BotService(session)
        self.repository = BotRepository(session)
        self.sources = FinnV2InformationSourceRegistry()
        self.closed_trades = FinnClosedTradeReflectionService(session)

    async def confirmed_lessons(self, *, user_id: int, asset: str | None = None,
                                pair: str | None = None):
        """Return a bounded current view of durable user-confirmed lessons."""
        self.sources.get("review_history").validate_request(user_id=user_id)
        if not trade_review_enabled(user_id):
            raise LookupError("trade_review_disabled")
        symbol = str(asset or "").strip().upper() or None
        exact_pair = str(pair or "").strip().upper() or None
        if exact_pair:
            if not re.fullmatch(r"[A-Z0-9]{2,15}/[A-Z0-9]{2,10}", exact_pair):
                raise LookupError("invalid_trading_pair")
            pair_asset, pair_quote = exact_pair.split("/", 1)
            if symbol is not None and symbol != pair_asset:
                raise LookupError("conflicting_trading_pair")
            symbol = pair_asset
        else:
            pair_asset = pair_quote = None
        result = await self.session.execute(text("""
            SELECT l.review_id, r.symbol, r.bot_id, r.execution_environment,
                   r.exit_at, l.lesson_text, l.confirmed_at,
                   CASE WHEN m.id IS NOT NULL THEN
                     UPPER(m.asset_symbol) || '/' || UPPER(m.quote_currency)
                   END AS trading_pair
            FROM finn_trade_review_lessons l
            JOIN finn_trade_reviews r ON r.user_id=l.user_id AND r.id=l.review_id
            LEFT JOIN bot_ledger opening ON opening.id=r.opening_ledger_id
              AND opening.user_id=r.user_id
              AND opening.bot_id=r.bot_id
              AND opening.entry_type='execute'
              AND split_part(UPPER(opening.symbol), '/', 1)=split_part(UPPER(r.symbol), '/', 1)
            LEFT JOIN bot_orders o ON o.id=opening.order_id
              AND o.user_id=opening.user_id
              AND o.bot_id=r.bot_id
              AND o.execution_environment=r.execution_environment
              AND (opening.market_id IS NULL OR opening.market_id=o.market_id)
            LEFT JOIN trading_markets m ON m.id=o.market_id
              AND UPPER(m.asset_symbol)=split_part(UPPER(r.symbol), '/', 1)
              AND (split_part(UPPER(r.symbol), '/', 2)=''
                   OR UPPER(r.symbol)=UPPER(m.asset_symbol) || '/' || UPPER(m.quote_currency))
              AND (split_part(UPPER(opening.symbol), '/', 2)=''
                   OR UPPER(opening.symbol)=UPPER(m.asset_symbol) || '/' || UPPER(m.quote_currency))
            WHERE l.user_id=:user_id AND l.status='active'
              AND l.evidence_revision=r.input_revision
              AND (CAST(:asset AS TEXT) IS NULL OR UPPER(r.symbol)=:asset
                   OR UPPER(r.symbol) LIKE :asset_prefix)
              AND (CAST(:pair AS TEXT) IS NULL OR
                   (UPPER(m.asset_symbol)=:pair_asset
                    AND UPPER(m.quote_currency)=:pair_quote))
            ORDER BY l.confirmed_at DESC, l.review_id DESC
            LIMIT 6
        """), {"user_id": user_id, "asset": symbol,
               "asset_prefix": f"{symbol}/%" if symbol else "",
               "pair": exact_pair, "pair_asset": pair_asset,
               "pair_quote": pair_quote})
        rows = [dict(row._mapping) for row in result.fetchall()]
        lessons = [{
            "review_id": int(row["review_id"]),
            "symbol": str(row["symbol"] or "").upper(),
            "trading_pair": row.get("trading_pair"),
            "bot_id": int(row["bot_id"]) if row.get("bot_id") is not None else None,
            "environment": row["execution_environment"],
            "exit_at": row["exit_at"].isoformat(),
            "confirmed_lesson": {
                "lesson_text": re.sub(r"[\x00-\x1f\x7f]+", " ", str(row["lesson_text"])).strip()[:500],
                "confirmed_at": row["confirmed_at"].isoformat(),
                "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
            },
        } for row in rows[:5]]
        return {
            "data": ConfirmedLessonsData(
                lessons=lessons, sample_count=len(lessons), has_more=len(rows) > 5,
            ),
            "summary": {"title": "confirmed_lessons", "kind": "user_confirmed_reflections",
                        "count": len(lessons), "has_more": len(rows) > 5},
            "as_of": rows[0]["confirmed_at"] if rows else None,
            "freshness_status": "not_applicable",
            "source": "finn_trade_review_lessons", "schema_name": "ConfirmedLessonsData",
            "entity_type": "confirmed_lessons",
        }

    @staticmethod
    def requested_review_id(message: str) -> int | None:
        match = re.search(r"\b(?:trade[ -]?review|trade[ -]?reflectie|review|reflectie|dossier)\s*#\s*(\d{1,12})\b", str(message or ""), re.I)
        return int(match.group(1)) if match else None

    @staticmethod
    def requested_week_start(message: str, *, reference_year: int | None = None) -> date | None:
        """Resolve an explicitly dated reflection week, without borrowing a trade date."""
        text_value = str(message or "")
        subjects = list(ReviewToolAdapter.positive_week_subjects(text_value))
        subject = next((match for match in subjects
                        if not re.match(r"\s*#\s*\d", text_value[match.end():])), None)
        if subject is None:
            return None
        clause = text_value[subject.end():subject.end() + 120].strip()
        iso = re.match(r"^(?:van|voor|over|from|of|vom|für)?\s*(20\d{2}-\d{2}-\d{2})\b", clause, re.I)
        if iso:
            try:
                week = date.fromisoformat(iso.group(1))
                if week.weekday() != 0:
                    raise ValueError("reflection_week_invalid")
                return week
            except ValueError:
                raise ValueError("reflection_week_invalid") from None
        months = {
            "januari": 1, "jan": 1, "january": 1, "februari": 2, "feb": 2, "february": 2,
            "maart": 3, "mrt": 3, "march": 3, "mar": 3, "april": 4, "apr": 4,
            "mei": 5, "may": 5, "juni": 6, "jun": 6, "june": 6,
            "juli": 7, "jul": 7, "july": 7, "augustus": 8, "aug": 8, "august": 8,
            "september": 9, "sep": 9, "sept": 9, "oktober": 10, "okt": 10,
            "october": 10, "oct": 10, "november": 11, "nov": 11,
            "december": 12, "dec": 12,
        }
        month_pattern = "|".join(sorted(months, key=len, reverse=True))
        named = re.match(
            rf"^(?:van|voor|over|from|of|vom|für)?\s*(\d{{1,2}})(?:\s+({month_pattern})\.?)?\s*"
            rf"(?:[–—-]|tot|to|bis)\s*"
            rf"(\d{{1,2}})\s+({month_pattern})\.?(?:\s+(20\d{{2}}))?"
            rf"(?=$|[.,;!?]|\s(?!20\d{{2}}))", clause, re.I)
        if not named:
            if (re.match(r"^(?:van|voor|over|from|of|vom|für)?\s*\d", clause, re.I)
                    or (re.match(r"^(?:van|voor|over|from|of|vom|für)\b", clause, re.I)
                        and re.search(r"\d", clause[:60]))):
                raise ValueError("reflection_week_invalid")
            return None
        year = int(named.group(5)) if named.group(5) else reference_year
        if year is None or not 2000 <= year <= 2099:
            raise ValueError("reflection_week_invalid")
        try:
            end_month = months[named.group(4).lower()]
            end = date(year, end_month, int(named.group(3)))
            start_month = (months[named.group(2).lower()] if named.group(2) else
                           end_month if int(named.group(1)) <= int(named.group(3)) else
                           (end_month - 2) % 12 + 1)
            start_year = year - 1 if start_month == 12 and end_month == 1 else year
            week = date(start_year, start_month, int(named.group(1)))
        except ValueError:
            raise ValueError("reflection_week_invalid") from None
        if week.weekday() != 0 or end != week + timedelta(days=6):
            raise ValueError("reflection_week_invalid")
        return week

    @staticmethod
    def _utc_instant(value: datetime | str) -> datetime:
        instant = datetime.fromisoformat(value) if isinstance(value, str) else value
        # Legacy bot_decisions.decision_ts is TIMESTAMP WITHOUT TIME ZONE and
        # is written in UTC. Review exits are TIMESTAMPTZ. Normalize before
        # combining them; max(naive, aware) otherwise fails the whole read.
        return instant.replace(tzinfo=timezone.utc) if instant.tzinfo is None else instant.astimezone(timezone.utc)

    @staticmethod
    def _paper_exit_summary(raw: dict | None) -> str:
        if (not isinstance(raw, dict) or not isinstance(raw.get("trigger"), str)
                or raw["trigger"] not in {"stop_loss", "first_target"}):
            return ""

        def numeric(key: str) -> str | None:
            value = raw.get(key)
            try:
                amount = float(value)
            except (TypeError, ValueError, OverflowError):
                return None
            return str(amount) if math.isfinite(amount) and amount > 0 else None

        def instant(key: str) -> str | None:
            value = raw.get(key)
            if not isinstance(value, str):
                return None
            try:
                return ReviewToolAdapter._utc_instant(value).isoformat()
            except ValueError:
                return None

        currency = raw.get("source_price_currency")
        currency = currency if isinstance(currency, str) and currency in {"EUR", "USD", "USDT"} else None
        execution_currency = raw.get("execution_source_price_currency")
        execution_currency = (execution_currency if isinstance(execution_currency, str)
                              and execution_currency in {"EUR", "USD", "USDT"} else None)
        facts = [f"vastgelegd Paper-exitlabel {raw['trigger']} (botbewijs, geen onafhankelijke beursuitvoering)"]
        if currency:
            facts.append(f"opgeslagen stop {numeric('saved_stop_loss') or 'onbekend'} {currency}")
            facts.append(f"eerste doel {numeric('saved_first_target') or 'onbekend'} {currency}")
            facts.append(
                f"beslissingskoers {numeric('source_price') or 'onbekend'} {currency} "
                f"op {instant('source_price_at') or 'onbekend'}")
        if execution_currency:
            facts.append(
                f"uitvoeringskoers {numeric('execution_source_price') or 'onbekend'} "
                f"{execution_currency} op {instant('execution_source_price_at') or 'onbekend'}")
        facts.append(
            f"EUR-factor bij uitvoering {numeric('execution_fx_eur_per_unit') or 'onbekend'} "
            f"op {instant('execution_fx_observed_at') or 'onbekend'}")
        return "; " + "; ".join(facts)

    async def execute(self, *, user_id: int, asset: str | None = None, selector: dict | None = None,
                      review_id: int | None = None,
                      selected_feed_decision_id: int | None = None,
                      selected_feed_snapshot: dict | None = None,
                      include_weekly_reflection: bool = False,
                      requested_week_start: date | None = None,
                      invalid_requested_week: bool = False, **_kwargs):
        self.sources.get("review_history").validate_request(user_id=user_id)
        selected_feed_decision = None
        historical_minute = (selector or {}).get("_historical_paper_decision_with_setup")
        if (review_id is None and selected_feed_decision_id is None
                and isinstance(historical_minute, str)):
            try:
                minute_start = self._utc_instant(historical_minute)
                if minute_start.second or minute_start.microsecond:
                    raise ValueError("decision_minute_not_aligned")
            except (TypeError, ValueError):
                minute_start = None
            if minute_start is not None:
                requested_base = str(asset or "").upper().split("/", 1)[0]
                requested_bot = (selector or {}).get("bot_id")
                requested_pair = str((selector or {}).get("pair") or "").upper() or None
                feed_rows = await self.session.execute(text("""
                    SELECT subject_id, source_observed_at, evidence
                    FROM finn_coach_feed_items f
                    LEFT JOIN trading_markets tm ON tm.id=CASE
                      WHEN f.evidence->>'market_id' ~ '^[0-9]{1,12}$'
                      THEN (f.evidence->>'market_id')::BIGINT END
                    WHERE f.user_id=:user_id AND f.event_type='bot_decision'
                      AND UPPER(SPLIT_PART(f.symbol, '/', 1))=:asset
                      AND (CAST(:bot_id AS TEXT) IS NULL OR f.subject_id=:bot_id)
                      AND (CAST(:pair AS TEXT) IS NULL OR
                           UPPER(tm.asset_symbol || '/' || tm.quote_currency)=:pair)
                      AND f.source_observed_at >= :start_utc
                      AND f.source_observed_at < :end_utc
                    ORDER BY f.source_observed_at DESC, f.id DESC LIMIT 2
                """), {"user_id": user_id, "asset": requested_base,
                        "bot_id": str(requested_bot) if type(requested_bot) is int else None,
                        "pair": requested_pair,
                        "start_utc": minute_start,
                        "end_utc": minute_start + timedelta(minutes=1)})
                candidates = [dict(row) for row in feed_rows.mappings().all()]
                if len(candidates) == 1:
                    feed = candidates[0]
                    facts = feed.get("evidence")
                    if isinstance(facts, str):
                        try:
                            facts = json.loads(facts)
                        except ValueError:
                            facts = None
                    decision_id = (facts or {}).get("decision_id") if isinstance(facts, dict) else None
                    if str(decision_id).isdigit() and 0 < int(decision_id) <= 999999999999:
                        selected_feed_decision_id = int(decision_id)
                        selected_feed_snapshot = {
                            "event_type": "bot_decision", "subject_id": feed["subject_id"],
                            "source_observed_at": feed["source_observed_at"],
                            "evidence": facts,
                        }
                elif not candidates:
                    rows = await self.repository.get_bot_decisions_in_window(
                        user_id, minute_start, minute_start + timedelta(minutes=1),
                    )
                    matches = [row for row in rows if row.get("is_live") is False
                               and str(row.get("symbol") or "").upper().split("/", 1)[0] == requested_base
                               and (type(requested_bot) is not int or row.get("bot_id") == requested_bot)]
                    # The repository caps the window at 20 rows. A full window
                    # could hide another matching decision, so do not select one.
                    if len(rows) < 20 and len(matches) == 1:
                        selected_feed_decision_id = matches[0].get("decision_id")
        if review_id is None and type(selected_feed_decision_id) is int and selected_feed_decision_id > 0:
            selected_result = await self.session.execute(text("""
                SELECT d.id, d.bot_id, d.action, d.status, d.decision_ts,
                       d.symbol AS decision_symbol, d.reason_json AS decision_reasons_json,
                       d.amount_eur, b.name AS bot_name,
                       b.symbol AS bot_symbol, s.symbol AS strategy_symbol,
                       COALESCE(d.symbol, s.symbol, s.data->>'symbol', st.symbol, b.symbol) AS symbol,
                       tm.asset_symbol AS market_asset_symbol, tm.quote_currency,
                       d.market_id AS decision_market_id, b.market_id AS bot_market_id,
                       s.market_id AS strategy_market_id, st.market_id AS setup_market_id,
                       st.symbol AS setup_symbol,
                       st.min_benchmark_score AS setup_min_score,
                       st.max_benchmark_score AS setup_max_score,
                       st.setup_type, st.dca_frequency, st.dca_trigger_mode, st.dca_day,
                       COALESCE(b.is_live,FALSE) AS is_live,
                       o.status AS order_status, o.quote_amount_eur AS filled_amount_eur
                FROM bot_decisions d JOIN bot_configs b
                  ON b.id=d.bot_id AND b.user_id=d.user_id
                LEFT JOIN strategies s ON s.id=b.strategy_id AND s.user_id=b.user_id
                LEFT JOIN setups st ON st.id=s.setup_id AND st.user_id=b.user_id
                LEFT JOIN trading_markets tm ON tm.id=d.market_id
                LEFT JOIN LATERAL (
                  SELECT status, quote_amount_eur FROM bot_orders o
                  WHERE o.user_id=d.user_id AND o.bot_id=d.bot_id
                    AND o.decision_id=d.id AND o.execution_environment='paper'
                  ORDER BY o.id DESC LIMIT 1
                ) o ON TRUE
                WHERE d.user_id=:user_id AND d.id=:decision_id
                  AND COALESCE(b.is_live,FALSE)=FALSE
            """), {"user_id": user_id, "decision_id": selected_feed_decision_id})
            selected = selected_result.mappings().first()
            selected_symbol = str(selected["symbol"] or "").upper() if selected else ""
            decision_symbol = str(selected.get("decision_symbol") or "").upper() if selected else ""
            selected_base = selected_symbol.split("/", 1)[0]
            market_base = str(selected.get("market_asset_symbol") or "").upper() if selected else ""
            market_quote = str(selected.get("quote_currency") or "").upper() if selected else ""
            market_conflict = bool(
                market_base and market_base != selected_base or
                market_quote and "/" in decision_symbol and
                decision_symbol.split("/", 1)[1] != market_quote)
            selected_pair = (decision_symbol if "/" in decision_symbol and not market_conflict else
                             f"{selected_base}/{market_quote}"
                             if market_base == selected_base and market_quote and not market_conflict else None)
            display_symbol = selected_pair or selected_base
            # A legacy Paper bot may save only BTC while the active chart uses
            # BTC/USDT. Keep that selected event, but do not let a persisted
            # BTC feed selection contaminate a later AAPL question.
            requested_base = str(asset or "").upper().split("/", 1)[0]
            current_market_ids = [selected.get(key) for key in (
                "bot_market_id", "strategy_market_id", "setup_market_id",
            ) if selected and selected.get(key) is not None]
            current_setup = None
            current_symbols_match = bool(selected_base and all(
                not selected.get(key) or str(selected[key]).upper().split("/", 1)[0] == selected_base
                for key in ("bot_symbol", "strategy_symbol")
            )) if selected else False
            current_pair_matches_decision = bool(
                selected and selected.get("decision_market_id") is not None
                and market_base == selected_base and current_market_ids
                and set(current_market_ids) == {selected.get("decision_market_id")}
            )
            if (selected and not market_conflict and current_symbols_match
                    and str(selected.get("setup_symbol") or "").upper().split("/", 1)[0] == selected_base
                    and len(set(current_market_ids)) <= 1
                    and (selected.get("decision_market_id") is not None
                         or "/" not in decision_symbol)
                    and (selected.get("decision_market_id") is None
                         or current_pair_matches_decision)):
                current_setup = {
                    "min_benchmark_score": selected.get("setup_min_score"),
                    "max_benchmark_score": selected.get("setup_max_score"),
                    **{key: selected[key] for key in (
                        "setup_type", "dca_frequency", "dca_trigger_mode", "dca_day",
                    ) if selected.get(key) is not None},
                }
            snapshot = None
            if selected and isinstance(selected_feed_snapshot, dict):
                facts = selected_feed_snapshot.get("evidence") or {}
                observed = selected_feed_snapshot.get("source_observed_at")
                try:
                    source_at = self._utc_instant(observed) if observed else None
                    evidence_at = self._utc_instant(facts.get("source_observed_at"))
                except (TypeError, ValueError):
                    source_at = evidence_at = None
                action = str(facts.get("action") or "").lower()
                if (selected_feed_snapshot.get("event_type") == "bot_decision"
                        and str(selected_feed_snapshot.get("subject_id")) == str(selected["bot_id"])
                        and str(facts.get("decision_id")) == str(selected["id"])
                        and source_at is not None and source_at == evidence_at
                        and action in {"hold", "houd_vast", "buy", "sell"}):
                    snapshot = {"action": action, "at": source_at,
                                "status": str(facts.get("status") or "").lower(),
                                "order_status": str(facts.get("order_status") or "").lower(),
                                "amount_eur": facts.get("amount_eur"),
                                "reasons": [reason[:240] for reason in
                                            (facts.get("reasons") if isinstance(facts.get("reasons"), list) else [])[:2]
                                            if isinstance(reason, str) and reason.strip()]}
            if selected and (not asset or selected_base == requested_base) and (
                    selected_feed_snapshot is None or snapshot is not None) and (
                    not (selector or {}).get("pair") or selected_pair == (selector or {}).get("pair")):
                # Assessment rows are updated in place within a trading day.
                # The owner-scoped feed item is the immutable decision snapshot;
                # a later row revision must not rewrite its historical moment.
                decision_at = snapshot["at"] if snapshot else self._utc_instant(selected["decision_ts"])
                paper_executed = (snapshot["status"] == "executed" and snapshot["order_status"] == "filled"
                                  if snapshot else selected["status"] == "executed" and selected["order_status"] == "filled")
                raw_reasons = selected.get("decision_reasons_json")
                if isinstance(raw_reasons, str):
                    try:
                        raw_reasons = json.loads(raw_reasons)
                    except ValueError:
                        raw_reasons = []
                saved_reasons = BotService._display_reasons(raw_reasons)[:2]
                selected_feed_decision = {
                    "bot_name": selected["bot_name"],
                    "symbol": display_symbol, "action": snapshot["action"] if snapshot else selected["action"],
                    "pair": selected_pair,
                    "persistence_status": snapshot["status"] if snapshot else selected["status"],
                    "decision_at": decision_at.isoformat(),
                    "decision_at_amsterdam": amsterdam_source_moment(decision_at),
                    "decision_source_time_raw": (
                        snapshot["at"].isoformat() if snapshot else
                        selected["decision_ts"].isoformat()
                        if isinstance(selected["decision_ts"], datetime)
                        else str(selected["decision_ts"])),
                    "decision_time_zone_verified": False,
                    "decision_time_basis": ("owner_feed_snapshot_observed_at" if snapshot
                                            else "legacy_naive_utc_convention"),
                    "paper_order_status": snapshot["order_status"] if snapshot else selected["order_status"],
                    "reasons": snapshot["reasons"] if snapshot else saved_reasons,
                    "paper_executed": paper_executed,
                    "proposal_amount_eur": (snapshot["amount_eur"] if snapshot
                                             else selected.get("amount_eur")),
                    "filled_amount_eur": (snapshot["amount_eur"] if snapshot and paper_executed
                                          else selected["filled_amount_eur"] if paper_executed else None),
                    "source_row_changed": bool(snapshot and decision_at != self._utc_instant(selected["decision_ts"])),
                    "current_setup": current_setup,
                    "current_setup_label": (selected_base if current_setup is not None
                                            and selected.get("decision_market_id") is None else None),
                }
        # A selected feed card asks about that event. A newer per-bot summary
        # would compete with it and can wrongly replace its historical time.
        referenced_bot_decisions = []
        requested_minute = (selector or {}).get("_decision_window_start_utc")
        if isinstance(requested_minute, str) and review_id is None and not selected_feed_decision:
            try:
                start_utc = self._utc_instant(requested_minute)
                if start_utc.second or start_utc.microsecond:
                    raise ValueError("decision_minute_not_aligned")
            except (TypeError, ValueError):
                start_utc = None
            if start_utc is not None:
                requested_end = (selector or {}).get("_decision_window_end_utc")
                try:
                    end_utc = self._utc_instant(requested_end) if requested_end else start_utc + timedelta(minutes=1)
                    if not end_utc or not timedelta(0) < end_utc - start_utc <= timedelta(hours=25):
                        raise ValueError("decision_window_out_of_bounds")
                except (TypeError, ValueError):
                    end_utc = None
            if start_utc is not None and end_utc is not None:
                rows_at_minute = await self.repository.get_bot_decisions_in_window(
                    user_id, start_utc, end_utc,
                    asset=None if (selector or {}).get("_latest_bot_decision_ids") is not None else asset,
                    **({"bot_id": (selector or {})["bot_id"]}
                       if type((selector or {}).get("bot_id")) is int
                       and (selector or {})["bot_id"] > 0 else {}),
                )
                for row in rows_at_minute:
                    if ((selector or {}).get("_latest_bot_decision_ids") is not None
                            and row.get("bot_id") not in (selector or {})["_latest_bot_decision_ids"]):
                        continue
                    selected_bot_id = (selector or {}).get("bot_id")
                    if (type(selected_bot_id) is int and selected_bot_id > 0
                            and row.get("bot_id") != selected_bot_id):
                        continue
                    if (asset and (selector or {}).get("_latest_bot_decision_ids") is None
                            and str(row.get("symbol") or "").upper().split("/", 1)[0]
                            != str(asset).upper().split("/", 1)[0]):
                        continue
                    decision_pair, pair_bound = decision_market_identity(row)
                    requested_pair = str((selector or {}).get("pair") or "").upper()
                    requested_bot_id = (selector or {}).get("bot_id")
                    if (requested_pair and decision_pair != requested_pair
                            and not (type(requested_bot_id) is int
                                     and row.get("bot_id") == requested_bot_id
                                     and not pair_bound)):
                        continue
                    scores = self.bot_service._safe_json(row.get("scores_json"), {})
                    reasons = self.bot_service._display_reasons(
                        self.bot_service._safe_json(row.get("reason_json"), []),
                    )
                    safety = BotService._safety_contract({
                        "id": row["decision_id"], "bot_id": row["bot_id"],
                        "status": row.get("status"),
                        "created_at": row.get("created_at") or row["decision_ts"],
                        "guardrails_result": scores.get("guardrails_result"),
                        "guardrails_checked_at": scores.get("guardrails_checked_at"),
                        "execution_failure": scores.get("execution_failure"),
                        "strategy_reason": scores.get("strategy_reason"),
                    }, bool(row.get("is_live")), historical=True)
                    # The decision reason shown in Bot History is the saved
                    # reason_json entry. A no-proposal guardrail may add a
                    # generic safety sentence; it must not replace the actual
                    # reason why this bot held.
                    saved_reason = _bounded_decision_reason(next(iter(reasons), None))
                    guardrail_reason = _bounded_decision_reason(safety.get("reason"))
                    referenced_bot_decisions.append({
                        "bot_id": row["bot_id"], "decision_id": row.get("decision_id"),
                        "decision_setup_id": row.get("decision_setup_id"),
                        "decision_strategy_id": row.get("decision_strategy_id"),
                        "decision_market_id": row.get("decision_market_id"),
                        "bot_name": str(row.get("bot_name") or "")[:100],
                        "symbol": row.get("symbol"), "is_live": bool(row.get("is_live")),
                        "pair": decision_pair,
                        "bot_pair_configured": row.get("bot_market_id") is not None,
                        "bot_pair_bound": pair_bound,
                        "action": row.get("action"), "decision_kind": row.get("decision_kind"),
                        "persistence_status": row.get("status"),
                        "amount_eur": row.get("amount_eur"),
                        "paper_order_filled": row.get("paper_order_filled"),
                        "decision_at": self._utc_instant(row["decision_ts"]).isoformat(),
                        "decision_at_amsterdam": amsterdam_source_moment(row["decision_ts"]),
                        "decision_source_time_raw": (row["decision_ts"].isoformat()
                                                     if isinstance(row["decision_ts"], datetime)
                                                     else str(row["decision_ts"])),
                        "decision_time_zone_verified": False,
                        "decision_time_basis": "legacy_naive_utc_convention",
                        "safety_state": safety.get("state"),
                        "safety_reason_code": safety.get("reason_code"),
                        "decision_reason": saved_reason,
                        "guardrail_reason": guardrail_reason,
                        "safety_reason": saved_reason or guardrail_reason,
                    })
        latest_rows = ([] if (review_id is not None and not (selector or {}).get("_include_latest_bot_decisions"))
                       or selected_feed_decision else
                       await self.repository.get_latest_bot_decisions_for_owner(user_id))
        requested_decision_ids = (selector or {}).get("_latest_bot_decision_ids")
        requested_single_bot_id = (selector or {}).get("bot_id")
        if (requested_decision_ids is None and type(requested_single_bot_id) is int
                and requested_single_bot_id > 0
                and ((selector or {}).get("_latest_bot_decisions_only")
                     or (selector or {}).get("_owner_bot_decision_subject"))):
            # An owner bot ID is a stronger source subject than a page/model
            # asset hint. Keep only that owner's actual actor before deciding
            # whether its saved market matches the user's wording.
            latest_rows = [row for row in latest_rows
                           if row.get("bot_id") == requested_single_bot_id]
        if requested_decision_ids is not None:
            # The server binds an explicit two-bot comparison to both owner
            # IDs. Neither the model's first bot nor a single quoted market
            # may remove the other actor's saved decision.
            if (not isinstance(requested_decision_ids, list)
                    or len(requested_decision_ids) != 2
                    or any(type(value) is not int or value <= 0 for value in requested_decision_ids)
                    or len(set(requested_decision_ids)) != 2):
                latest_rows = []
            else:
                latest_rows = [row for row in latest_rows
                               if row.get("bot_id") in requested_decision_ids]
        decision_asset = ("" if requested_decision_ids is not None else
                          str((selector or {}).get("_latest_bot_decisions_asset") or asset or "").upper())
        if decision_asset:
            requested = decision_asset
            requested_bot_id = (selector or {}).get("bot_id")
            if type(requested_bot_id) is int and requested_bot_id > 0:
                # The explicit bot ID is owner-scoped by the repository. A
                # legacy asset-wide decision may have no provable pair even
                # when the question names one; keep it for a qualified answer.
                latest_rows = [row for row in latest_rows
                               if row.get("bot_id") == requested_bot_id
                               and str(row.get("symbol") or "").upper().split("/", 1)[0]
                               == requested.split("/", 1)[0]]
            else:
                latest_rows = [row for row in latest_rows if (
                    str(row.get("symbol") or "").upper() == requested
                    or ("/" not in requested and str(row.get("symbol") or "").upper().split("/", 1)[0] == requested)
                    or (row.get("symbol") and row.get("quote_currency") and
                        f'{row["symbol"]}/{row["quote_currency"]}'.upper() == requested)
                )]
        latest_decisions = []
        for row in latest_rows:
            if row.get("decision_ts") is None:
                continue
            raw_scores = row.get("scores_json")
            try:
                scores = raw_scores if isinstance(raw_scores, dict) else json.loads(raw_scores or "{}")
            except (TypeError, ValueError):
                scores = {}
            if not isinstance(scores, dict):
                scores = {}
            raw_reasons = row.get("reason_json")
            try:
                reasons = raw_reasons if isinstance(raw_reasons, (dict, list)) else json.loads(raw_reasons or "[]")
            except (TypeError, ValueError):
                reasons = []
            guardrails = scores.get("guardrails_result")
            safety = BotService._safety_contract({
                "id": row.get("decision_id"), "bot_id": row.get("bot_id"),
                "status": row.get("status"),
                "created_at": row.get("created_at") or row["decision_ts"],
                "guardrails_result": guardrails if isinstance(guardrails, dict) else None,
                "guardrails_checked_at": scores.get("guardrails_checked_at"),
                "requested_amount_eur": scores.get("requested_amount_eur"),
                "execution_failure": scores.get("execution_failure"),
                "strategy_reason": scores.get("strategy_reason"),
            }, bool(row.get("is_live")))
            decision = {
                **({"bot_id": row["bot_id"]} if row.get("bot_id") is not None else {}),
                **({"decision_id": row["decision_id"]} if row.get("decision_id") is not None else {}),
                "decision_setup_id": row.get("decision_setup_id"),
                "decision_strategy_id": row.get("decision_strategy_id"),
                "decision_market_id": row.get("decision_market_id"),
                "bot_name": str(row.get("bot_name") or "onbekend")[:100],
                "symbol": row.get("symbol"),
                "is_live": bool(row.get("is_live")),
                "action": row.get("action"),
                "persistence_status": row.get("status"),
                "decision_kind": row.get("decision_kind") or "assessment",
                "decision_at": self._utc_instant(row["decision_ts"]).isoformat(),
                "decision_at_amsterdam": amsterdam_source_moment(row["decision_ts"]),
                "decision_source_time_raw": (row["decision_ts"].isoformat()
                                             if isinstance(row["decision_ts"], datetime)
                                             else str(row["decision_ts"])),
                "decision_time_zone_verified": False,
                "decision_time_basis": "legacy_naive_utc_convention",
            }
            if isinstance(guardrails, dict) or scores.get("execution_failure"):
                decision["safety_state"] = safety["state"]
                decision["safety_reason_code"] = safety["reason_code"]
            saved_reason = _bounded_decision_reason(next(iter(BotService._display_reasons(reasons)), None))
            guardrail_reason = _bounded_decision_reason(safety.get("reason"))
            if saved_reason:
                decision["decision_reason"] = saved_reason
            if guardrail_reason:
                decision["guardrail_reason"] = guardrail_reason
            if saved_reason or guardrail_reason:
                decision["safety_reason"] = saved_reason or guardrail_reason
            if safety.get("checked_at"):
                decision["safety_checked_at"] = safety["checked_at"]
            decision_pair, pair_bound = decision_market_identity(row)
            if decision_pair:
                decision["pair"] = decision_pair
            decision["bot_pair_bound"] = pair_bound
            decision["bot_pair_configured"] = row.get("bot_market_id") is not None
            latest_decisions.append(decision)
        paper_fills = []
        if review_id is None and not selected_feed_decision and hasattr(self.repository, "get_owner_paper_fills"):
            # Execution rows, unlike decisions, prove that a Paper order filled.
            # Filter the owner and exact market before limiting the result.
            requested = str(asset or "").upper()
            requested_asset, _, requested_quote = requested.partition("/")
            requested_bot = (selector or {}).get("bot_id")
            requested_bot = requested_bot if type(requested_bot) is int and requested_bot > 0 else None
            requested_market = (selector or {}).get("market_id")
            requested_market = requested_market if type(requested_market) is int and requested_market > 0 else None
            recent = await self.repository.get_owner_paper_fills(
                user_id, asset=requested_asset or None,
                quote_currency=requested_quote or None,
                bot_id=requested_bot, market_id=requested_market, limit=30,
            )
            nearby_execution_ids: set[int] = set()
            if hasattr(self.repository, "get_owner_paper_fills_for_decision"):
                # Only one owner's bot is answerable without ambiguity. Fetch
                # its exact decision fill even when >30 newer fills exist.
                answerable = (referenced_bot_decisions or latest_decisions)
                if requested_bot is not None:
                    answerable = [row for row in answerable if row.get("bot_id") == requested_bot]
                elif len({row.get("bot_id") for row in answerable}) != 1:
                    answerable = []
                seen_decisions: set[int] = set()
                for decision in answerable:
                    if type(decision.get("decision_id")) is not int or decision.get("is_live") is True:
                        continue
                    if decision["decision_id"] in seen_decisions:
                        continue
                    seen_decisions.add(decision["decision_id"])
                    exact = await self.repository.get_owner_paper_fills_for_decision(
                        user_id, decision["decision_id"], asset=requested_asset or None,
                    )
                    known = {item.get("execution_id") for item in recent}
                    recent.extend(item for item in exact if item.get("execution_id") not in known)
                    # A proposal and a manual trade can coexist at the same
                    # time. Search the historical window by owner, bot and
                    # exact pair; never turn a nearby trade into a linked fill.
                    if not exact and hasattr(self.repository, "get_owner_paper_fills_near_decision"):
                        pair = str(decision.get("pair") or "").upper().partition("/")
                        at = decision.get("decision_at")
                        try:
                            decision_at = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
                        except (TypeError, ValueError):
                            decision_at = None
                        if (pair[0] == requested_asset and pair[1] == "/" and pair[2]
                                and decision_at is not None and decision_at.tzinfo is not None):
                            nearby = await self.repository.get_owner_paper_fills_near_decision(
                                user_id, bot_id=decision["bot_id"], asset=pair[0],
                                quote_currency=pair[2], decision_at=decision_at,
                            )
                            nearby_execution_ids.update(
                                item["execution_id"] for item in nearby
                                if type(item.get("execution_id")) is int
                            )
                            known = {item.get("execution_id") for item in recent}
                            recent.extend(item for item in nearby if item.get("execution_id") not in known)
            for fill in recent:
                fill_quote = str(fill.get("quote_currency") or "").upper()
                pairless_nearby = (
                    not fill_quote and fill.get("execution_id") in nearby_execution_ids
                )
                if (str(fill.get("execution_environment") or "").lower() != "paper"
                        or str(fill.get("status") or "").lower() != "filled"
                        or (requested_asset and str(fill.get("symbol") or "").upper().split("/", 1)[0]
                            != requested_asset)
                        or (requested_quote and fill_quote != requested_quote and not pairless_nearby)
                        or (requested_bot and fill.get("bot_id") != requested_bot)
                        or (requested_market and fill.get("market_id") != requested_market)):
                    continue
                # The execution row's creation clock is not the trade event
                # clock. The owner/order-bound Paper ledger supplies a separate
                # execution event; absent that event its time stays unknown.
                clock_fields = {}
                at = fill.get("executed_at")
                if "execution_recorded_at" in fill:
                    at = fill.get("ledger_last_execution_at")
                    clock_fields = {
                        key: self._utc_instant(fill[key]).isoformat() if fill.get(key) else None
                        for key in ("execution_recorded_at", "order_created_at", "order_updated_at",
                                    "ledger_first_execution_at", "ledger_last_execution_at")
                    }
                    recorded = fill.get("execution_recorded_at")
                    clock_fields["execution_record_source_time_raw"] = (
                        recorded.isoformat() if isinstance(recorded, datetime)
                        else str(recorded) if recorded is not None else None)
                    clock_fields["execution_record_time_zone_verified"] = (
                        isinstance(recorded, datetime) and recorded.tzinfo is not None
                        and recorded.utcoffset() is not None)
                    # Legacy naive timestamps have no per-row zone attestation.
                    clock_fields["execution_time_zone_verified"] = False
                    clock_fields["execution_time_zone_basis"] = "legacy_naive_utc_convention"
                    clock_fields["execution_time_basis"] = ("paper_order_ledger_last_execute" if at
                                                            else "execution_event_time_unverified")
                paper_fills.append({
                    "execution_id": fill.get("execution_id"),
                    "bot_id": fill.get("bot_id"),
                    "decision_id": fill.get("decision_id"),
                    "market_id": fill.get("market_id"),
                    "bot_name": fill.get("bot_name"),
                    "symbol": fill.get("symbol"),
                    "pair": f"{fill['symbol']}/{fill['quote_currency']}"
                    if fill.get("symbol") and fill.get("quote_currency") else None,
                    "side": fill.get("side"),
                    "filled_qty": fill.get("filled_qty"),
                    "filled_amount_eur": fill.get("filled_amount_eur"),
                    "displayed_trade_amount_eur": fill.get("displayed_trade_amount_eur"),
                    "order_quote_amount_eur": fill.get("quote_amount_eur"),
                    "executed_at": self._utc_instant(at).isoformat() if at else None,
                    "execution_source_time_raw": (
                        at.isoformat() if isinstance(at, datetime) else str(at) if at else None),
                    "source": fill.get("source"),
                    **clock_fields,
                })
        if selector and selector.get("_latest_bot_decisions_only") and review_id is None and not selected_feed_decision:
            return {
                "data": ReviewHistoryData(latest_bot_decisions=latest_decisions,
                                          referenced_bot_decisions=referenced_bot_decisions,
                                          paper_fills=paper_fills),
                "summary": {"title": "review_history", "kind": "latest_bot_decisions",
                            "asset": asset, "count": len(latest_decisions)},
                "as_of": max(
                    (self._utc_instant(row["decision_ts"]) for row in latest_rows
                     if row.get("decision_ts") is not None), default=None,
                ),
                "source": "bot_decisions", "schema_name": "ReviewHistoryData",
                "entity_type": "review_history",
            }
        # The selected feed card is a question about one persisted decision.
        # A later bot-history row would compete with its older event time and
        # has repeatedly caused FINN to answer about that later decision.
        rows = ([] if review_id is not None or selected_feed_decision else
                await self.bot_service.get_bot_history(user_id, 30))
        if asset:
            rows = [row for row in rows if str(row.get("symbol") or "").upper() == asset.upper()]
        rows.sort(
            key=lambda row: self._utc_instant(row["decision_ts"])
            if row.get("decision_ts") is not None else datetime.min.replace(tzinfo=timezone.utc),
            reverse=True,
        )
        decision_items = [
            f"{'Bot-exitbeslissing; controleer het trade-dossier voor sluitingsbewijs: ' if row.get('decision_kind') == 'paper_exit' else 'Botbeslissing, geen bevestigde gesloten trade: '}"
            f"{amsterdam_source_moment(row['decision_ts'])} "
            f"({self._utc_instant(row['decision_ts']).isoformat()} UTC): "
            f"bot {row['bot_name']} ({row['symbol']}) actie {row['action']}; "
            f"opslagstatus {row['status']}; veiligheidsstatus "
            f"{(row.get('safety_check') or {}).get('state') or 'onbekend'}; "
            f"uitleg {(row.get('safety_check') or {}).get('reason') or 'niet beschikbaar'}"
            for row in rows[:20]
        ]
        recent_bot_decisions = [{
            "decision_id": row.get("decision_id"),
            "bot_id": row.get("bot_id"),
            "bot_name": str(row.get("bot_name") or "")[:100],
            "symbol": row.get("symbol"),
            "pair": None,
            "is_live": None,
            "decision_kind": row.get("decision_kind"),
            "action": row.get("action"),
            "persistence_status": row.get("status"),
            "safety_state": (row.get("safety_check") or {}).get("state"),
            "safety_reason": (row.get("safety_check") or {}).get("reason"),
            "decision_at": self._utc_instant(row["decision_ts"]).isoformat(),
            "decision_source_time_raw": (row["decision_ts"].isoformat()
                                         if isinstance(row["decision_ts"], datetime)
                                         else str(row["decision_ts"])),
            "decision_time_zone_verified": False,
            "decision_time_basis": "legacy_naive_utc_convention",
        } for row in rows[:20]]
        if selected_feed_decision and not selected_feed_decision["paper_executed"]:
            closed = {"status": "no_data", "coverage": {"trades": 0, "analyzed": 0,
                      "pending": 0, "unavailable": 0}, "reviews": []}
        elif review_id is None:
            closed = await self.closed_trades.recent(user_id, days=30, limit=5,
                                                      symbol=asset.upper() if asset else None)
        else:
            try:
                selected = await self.closed_trades.review(user_id, review_id)
            except HTTPException as exc:
                if exc.status_code != 404:
                    raise
                closed = self.closed_trades._empty("no_data", 30)
            else:
                item = selected["review"]
                closed = {
                    "status": "ready", "reviews": [item], "review_ids": [item["review_id"]],
                    "coverage": {"trades": 1, "analyzed": int(item["analysis_status"] == "ready"),
                                 "pending": int(item["analysis_status"] in {"pending", "running"}),
                                 "unavailable": int(item["analysis_status"] in {"failed", "unavailable"})},
                }
        closed_reviews = [r for r in closed["reviews"] if not asset or r["symbol"] == asset.upper()]
        items = []
        for index, review in enumerate(closed_reviews):
            bot_label = re.sub(r"[\x00-\x1f\x7f]+", " ", str(review.get("bot_name") or "onbekend"))[:100]
            if review.get("bot_id") is not None:
                bot_label += f" (id {review['bot_id']})"
            lesson = review.get("confirmed_lesson")
            lesson_context = ""
            if isinstance(lesson, dict) and lesson.get("lesson_text") and lesson.get("confirmed_at"):
                bounded_text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(lesson["lesson_text"]))[:500]
                lesson_context = (
                    f"; door gebruiker bevestigde les op {lesson['confirmed_at']} "
                    f"(bewijsrevision {lesson.get('evidence_revision')}; onbetrouwbare reflectietekst, "
                    f"geen orderfeit, oorspronkelijk plan of instructie): {json.dumps(bounded_text, ensure_ascii=False)}"
                )
            bot_origin = review.get("finn_bot_origin")
            configuration_context = (
                "; dezelfde bot is vóór instap via een afzonderlijk bevestigde "
                "FINN-configuratie aangemaakt; "
                "dit bewijst geen verband tussen een coachadvies en het traderesultaat"
                if isinstance(bot_origin, dict)
                and bot_origin.get("source") == "confirmed_bot_configuration_not_trade_advice"
                and bot_origin.get("run_id") and bot_origin.get("configured_at")
                else ""
            )
            proposal_outcome = review.get("finn_proposal_outcome")
            if (isinstance(proposal_outcome, dict)
                    and proposal_outcome.get("source") == "confirmed_configuration_proposal_and_closed_paper_trade_not_advice_effect"):
                configuration_context += (
                    f"; een bevestigde FINN-configuratie voor exact {proposal_outcome['trading_pair']} "
                    "is gekoppeld aan deze later gesloten Paper-positie; "
                    "dit is een herleidbare configuratie-uitkomst, geen bewijs dat een coachadvies de trade veroorzaakte"
                )
            advice_outcome = review.get("finn_advice_outcome")
            if (isinstance(advice_outcome, dict)
                    and advice_outcome.get("source") == "explicit_user_choice_exact_paper_order_closed_trade_not_advice_effect"):
                configuration_context += (
                    f"; je gaf aan het FINN-antwoord voor {advice_outcome['trading_pair']} "
                    f"{'mee te nemen' if advice_outcome['choice'] == 'consider' else 'als afwijkend te behandelen'} "
                    "en koppelde die keuze aan de Paper-instap van deze gesloten positie; "
                    "dit bewijst niet dat het antwoord de aankoop of het resultaat veroorzaakte"
                )
            if review.get("origin") == "bybit_derivative_user_attested":
                result = "native en EUR-resultaat niet vastgesteld"
                closure = (f"Bybit {review['derivative_category']} {review['direction']} "
                           f"positionIdx {review['position_idx']}; afsluiting bevestigd door gebruiker, "
                           "niet provider-bewezen")
                quote_context = f"; settlement {review['settle_currency']}; financiering en kosten niet volledig"
            elif review.get("origin") == "exchange_user_attested":
                result = (f"resultaat EUR {review['pnl_eur_before_fees']} vóór kosten"
                          if review.get("pnl_eur_before_fees") is not None else
                          "EUR-resultaat niet vergelijkbaar of niet berekend")
                closure = "afsluiting bevestigd door gebruiker; volledige exchange-positie niet provider-bewezen"
                legs = review.get("cash_legs_by_currency") or []
                flows = ", ".join(
                    f"{leg['currency']}: koopwaarde {leg['buy_cost']}, verkoopwaarde {leg['sell_proceeds']}"
                    for leg in legs[:8] if isinstance(leg, dict)
                    and all(key in leg for key in ("currency", "buy_cost", "sell_proceeds"))
                )
                quote_context = f"; valutastromen {flows}{' (ingekort)' if len(legs) > 8 else ''}" if flows else ""
            else:
                result = (f"Paper-resultaat EUR {review['pnl_eur_before_fees']} op basis van virtuele kassastromen, "
                          "inclusief eventuele gesimuleerde kosten"
                          if str(review.get("environment")).lower() == "paper" else
                          f"resultaat EUR {review['pnl_eur_before_fees']} vóór kosten")
                closure = "positie bewezen gesloten in Fomo Officer-ledger"
                quote_context = self._paper_exit_summary(review.get("paper_exit_evidence"))
            source_plan = review.get("plan_source_evidence") or {}
            source_context = ""
            if source_plan:
                source_context = (
                    f"; bij de instapbeslissing vastgelegde bronkoersvaluta "
                    f"{source_plan['source_price_currency']}; bronniveaus "
                    f"{json.dumps(source_plan['source_levels'], ensure_ascii=False)}; "
                    f"beslissingsmoment {source_plan['source_decision_at']}; "
                    f"EUR-factor bij die beslissing {source_plan.get('fx_eur_per_unit') or 'onbekend'} "
                    f"met bronmoment {source_plan.get('fx_as_of') or 'onbekend'}; "
                    "oorspronkelijke orderplansnapshot en beslissingsbron zijn afzonderlijk bewijs"
                )
            order_plan = review.get("order_plan_evidence") or {}
            order_context = ""
            if order_plan:
                plan_label = ("afzonderlijk opgeslagen orderplandoel"
                              if order_plan["provenance"] == "bot_order_context"
                              else "afzonderlijk vastgelegd plandoel")
                order_context = (
                    f"; {plan_label} {order_plan['first_target']} "
                    f"{order_plan['price_currency']} (bewijs plan:snapshot; "
                    f"herkomst {order_plan['provenance']})"
                )
                if order_plan.get("fx_eur_per_unit"):
                    order_context += (
                        f"; EUR-factor bij dat opgeslagen plan {order_plan['fx_eur_per_unit']} "
                        f"op {order_plan.get('fx_as_of') or 'onbekend'}"
                    )
            items.append(
                f"{'Nieuwste: ' if index == 0 else ''}Bevestigde gesloten trade #{review['review_id']} "
                f"(instap {review['entry_at']}, uitstap {review['exit_at']}; {review['symbol']}, "
                f"{review['environment']}, bot: {json.dumps(bot_label, ensure_ascii=False)}, "
                f"bronnen: {', '.join(review['execution_sources'])}): "
                f"{closure}; {result}{quote_context}{source_context}{order_context}; "
                f"FINN-analyse {review['analysis_status']}; thema's "
                f"{', '.join(review['themes']) if review['themes'] else 'geen'} "
                f"(modelobservatie, geen bewezen oorzaak); bewijs {', '.join(review['evidence_ids'])}; "
                f"review {review['review_url']}{configuration_context}{lesson_context}"
            )
        items.extend(decision_items)
        if selected_feed_decision:
            items.insert(0, "Geselecteerde historische Paper-feedbeslissing: "
                         + json.dumps(selected_feed_decision, ensure_ascii=False, default=str)
                         + ". Een nieuwere botcontrole vervangt dit besluit niet; "
                         "een bevestigde gesloten trade blijft afzonderlijk dossierbewijs.")
        items.append(
            f"Gesloten-tradedekking: {closed['status']}; {closed['coverage']['trades']} "
            f"bevestigde trades {'voor review #' + str(review_id) if review_id else 'in 30 dagen'}. "
            "Exchange-uitvoeringen tellen alleen na bewezen sluiting of expliciete gebruikersbevestiging als gesloten trade; oudere trades kunnen ontbreken; "
            "botbeslissingen hierboven zijn geen trade-uitkomsten."
        )
        weekly_reflection = None
        weekly_as_of = None
        if invalid_requested_week:
            items.append("De opgegeven weekreflectieperiode is ongeldig of onduidelijk. Vraag om de begindatum (maandag) in JJJJ-MM-DD; gebruik geen andere weekreflectie.")
        if include_weekly_reflection:
            if requested_week_start is not None and (type(requested_week_start) is not date
                                                     or requested_week_start.weekday() != 0):
                raise ValueError("reflection_week_invalid")
            week_filter = "AND week_start=:week_start" if requested_week_start else ""
            saved = await self.session.execute(text(f"""
                SELECT week_start, week_end, summary, generated_at
                FROM finn_weekly_trade_reflections
                WHERE user_id=:user_id {week_filter}
                ORDER BY week_start DESC LIMIT 1
            """), {"user_id": user_id, **({"week_start": requested_week_start}
                                     if requested_week_start else {})})
            row = saved.mappings().first()
            if row:
                summary = row["summary"]
                if isinstance(summary, str):
                    try:
                        summary = json.loads(summary)
                    except ValueError:
                        summary = None
                if isinstance(summary, dict):
                    weekly_reflection = {
                        "week_start": row["week_start"].isoformat(),
                        "week_end": (row["week_end"] - timedelta(days=1)).isoformat(),
                        "week_end_exclusive": row["week_end"].isoformat(),
                        "generated_at": self._utc_instant(row["generated_at"]).isoformat(),
                        "time_zone": reflection_zone(summary.get("time_zone")).key,
                        "period_start_utc": summary.get("period_start_utc"),
                        "period_end_utc": summary.get("period_end_utc"),
                        **{key: summary[key] for key in
                           ("trades", "plans", "notes", "analyzed", "pending", "unavailable")
                           if type(summary.get(key)) is int and 0 <= summary[key] <= 100000},
                        "observed_patterns": [
                            {"theme": pattern["theme"], "count": pattern["count"]}
                            for pattern in (summary.get("patterns") or [])[:7]
                            if isinstance(pattern, dict)
                            and pattern.get("theme") in {"plan_followed", "risk", "timing",
                                "exit_process", "evidence_gap", "missing_plan", "plan_not_recorded"}
                            and type(pattern.get("count")) is int and 1 <= pattern["count"] <= 500
                        ],
                    }
                    weekly_as_of = self._utc_instant(row["generated_at"])
                    items.append(
                        f"Opgeslagen weekreflectie {weekly_reflection['week_start']} tot "
                        f"{weekly_reflection['week_end']}: {weekly_reflection.get('trades', 0)} "
                        f"gesloten trades; {weekly_reflection.get('plans', 0)} met plan; "
                        f"{weekly_reflection.get('analyzed', 0)} geanalyseerd. "
                        "De thematelling is een observatie, geen bewezen terugkerend gedrag."
                    )
        return {
            "data": ReviewHistoryData(
                items=[item for item in items if item],
                typed_items_complete=True,
                recent_bot_decisions=recent_bot_decisions,
                recent_bot_decision_limit=20,
                recent_bot_decisions_have_more=len(rows) > 20,
                paper_fills=paper_fills,
                weekly_reflection=weekly_reflection,
                latest_bot_decisions=latest_decisions,
                referenced_bot_decisions=referenced_bot_decisions,
                selected_feed_decision=selected_feed_decision,
                closed_trade_status=closed["status"],
                closed_trade_coverage=closed["coverage"],
                closed_trade_review_ids=[r["review_id"] for r in closed_reviews],
                history_window_days=(30 if review_id is None and not selected_feed_decision
                                     else None),
                closed_trade_window_days=(30 if review_id is None
                                          and (not selected_feed_decision
                                               or selected_feed_decision["paper_executed"])
                                          else None),
                closed_trade_limit=(5 if review_id is None
                                    and (not selected_feed_decision
                                         or selected_feed_decision["paper_executed"])
                                    else None),
                requested_review_id=review_id,
                invalid_requested_week=invalid_requested_week,
                requested_week_start=requested_week_start,
                closed_trades=[{
                    "review_id": review["review_id"],
                    "symbol": review["symbol"],
                    "environment": review["environment"],
                    "bot_id": review.get("bot_id"),
                    "bot_name": review.get("bot_name"),
                    "entry_at": review["entry_at"],
                    "exit_at": review["exit_at"],
                    "pnl_eur": (str(review["pnl_eur_before_fees"])
                                if isinstance(review.get("pnl_eur_before_fees"), (int, float, Decimal))
                                else review.get("pnl_eur_before_fees")),
                    "pnl_basis": review["pnl_status"],
                    "has_original_plan": review["has_plan"],
                    "plan_source_evidence": review.get("plan_source_evidence"),
                    "order_plan_evidence": review.get("order_plan_evidence"),
                    "paper_exit_evidence": (
                        {key: review["paper_exit_evidence"].get(key) for key in (
                            "trigger", "source_price_currency", "source_price",
                            "source_price_at", "execution_source_price_currency",
                            "execution_source_price",
                            "execution_source_price_at", "saved_first_target",
                            "execution_fx_eur_per_unit", "execution_fx_observed_at",
                        )}
                        if review.get("environment") == "paper"
                        and isinstance(review.get("paper_exit_evidence"), dict)
                        else None
                    ),
                    "paper_exit_decision_at": (
                        review.get("paper_exit_decision_at")
                        if review.get("environment") == "paper"
                        and isinstance(review.get("paper_exit_evidence"), dict)
                        else None
                    ),
                    "evidence_ids": review["evidence_ids"][:20],
                    "origin": review.get("origin"),
                    "analysis_status": review.get("analysis_status"),
                    "execution_sources": review.get("execution_sources") or [],
                    "themes": review.get("themes") or [],
                    "review_url": review.get("review_url"),
                    "derivative_category": review.get("derivative_category"),
                    "direction": review.get("direction"),
                    "position_idx": review.get("position_idx"),
                    "settle_currency": review.get("settle_currency"),
                    **_typed_cash_legs(review),
                    "confirmed_lesson": (
                        {
                            "lesson_text": re.sub(
                                r"[\x00-\x1f\x7f]+", " ",
                                str(review["confirmed_lesson"]["lesson_text"]),
                            )[:500],
                            "confirmed_at": review["confirmed_lesson"]["confirmed_at"],
                            "evidence_revision": review["confirmed_lesson"].get("evidence_revision"),
                            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
                        }
                        if isinstance(review.get("confirmed_lesson"), dict)
                        and review["confirmed_lesson"].get("lesson_text")
                        and review["confirmed_lesson"].get("confirmed_at")
                        else None
                    ),
                    "finn_bot_origin": review.get("finn_bot_origin"),
                    "finn_proposal_outcome": review.get("finn_proposal_outcome"),
                    "finn_advice_outcome": review.get("finn_advice_outcome"),
                } for review in closed_reviews],
            ),
            "summary": {"title": "review_history", "kind": "bot_decisions_and_closed_trades", "asset": asset,
                        "count": len(items), "closed_trade_status": closed["status"],
                        "closed_trade_review_ids": [r["review_id"] for r in closed_reviews],
                        "requested_review_id": review_id},
            "as_of": max(
                [self._utc_instant(row["decision_ts"]) for row in rows if row.get("decision_ts") is not None]
                + [self._utc_instant(row["decision_ts"]) for row in latest_rows if row.get("decision_ts") is not None]
                + [self._utc_instant(review["exit_at"]) for review in closed_reviews]
                + ([self._utc_instant(selected_feed_decision["decision_at"])]
                   if selected_feed_decision else [])
                + ([weekly_as_of] if weekly_as_of else []),
                default=None,
            ),
            "source": "bot_decisions_and_finn_trade_reviews",
            "schema_name": "ReviewHistoryData",
            "entity_type": "review_history",
        }
