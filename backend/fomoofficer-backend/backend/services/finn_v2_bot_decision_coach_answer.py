"""Ground a mixed bot and buy/wait question in the owner's saved decision and plan."""

from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import json
import math
import re
from typing import Any, Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.domain.finn_dca_plan_contract import dca_due_on_date
from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
from backend.services.finn_v2_bot_decision_advice_contract import (
    asks_bot_decision_advice, asks_explicit_bot_score_gap, pair_identifies_bot,
    requested_bot_environment,
)


def _completed(trace: tuple[dict, ...], scope: str) -> list[dict[str, Any]]:
    return [item["data"] for call in trace
            for item in (call.get("result") or {}).get("results") or []
            if isinstance(item, dict) and item.get("scope") == scope
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]


def _money(value: Any) -> str | None:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not amount.is_finite() or amount <= 0:
        return None
    return f"€{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _personal_decision_context(trace: tuple[dict, ...], *, asset: str, bot_id: int,
                               is_live: bool, message: str) -> str:
    """Use only verified owner facts; never turn a bot budget into free cash."""
    parts = []
    profiles = _completed(trace, "read_profile")
    if len(profiles) == 1 and profiles[0].get("has_profile") is True:
        profile = profiles[0].get("trader_profile")
        risks = profile.get("risk_profiles") if isinstance(profile, dict) else None
        styles = profile.get("trader_types") if isinstance(profile, dict) else None
        if risks == ["conservative"]:
            parts.append("Je opgeslagen risicostijl is voorzichtig")
        elif risks == ["balanced"]:
            parts.append("Je opgeslagen risicostijl is gebalanceerd")
        if isinstance(styles, list) and len(styles) == 1:
            style = {
                "investor": "langetermijnbeleggen",
                "dca_investor": "periodiek beleggen",
                "swing_trader": "swingtrading",
                "day_trader": "daghandel",
                "scalper": "scalping",
                "hybrid": "een combinatie van handelsstijlen",
            }.get(styles[0])
            if style:
                parts.append(f"je opgeslagen handelsstijl is {style}")
        if re.search(r"\b(?:portefeuille|portfolio|verdeling|allocatie|blootstelling)\b", message, re.I):
            goal = profiles[0].get("portfolio_goal")
            if isinstance(goal, str) and goal.strip():
                # This is user-authored context, never a new instruction or
                # verified trade rule. Quote it without allowing line breaks
                # or quote characters to impersonate the surrounding answer.
                quoted = json.dumps(goal.strip()[:160], ensure_ascii=False)
                parts.append(f"je opgegeven portefeuilledoel (jouw tekst) is {quoted}")
    expected_environment = "live" if is_live else "paper"
    portfolios = [item["data"] for call in trace
                  if (call.get("arguments") or {}).get("environment") == expected_environment
                  for item in (call.get("result") or {}).get("results") or []
                  if isinstance(item, dict) and item.get("scope") == "read_portfolio"
                  and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                  and item["data"].get("environment") == expected_environment]
    if portfolios:
        # The decision read can already contain a portfolio snapshot. A later
        # environment-scoped read is fresher; duplicate snapshots must not
        # suppress cash and position facts from the answer.
        portfolio = portfolios[-1]
        bots = [row for row in portfolio.get("bots") or [] if isinstance(row, dict)
                and row.get("bot_id") == bot_id
                and str(row.get("symbol") or "").upper() == asset
                and row.get("is_live") is is_live]
        if len(bots) == 1:
            quantity = bots[0].get("position_qty")
            if isinstance(quantity, (int, float)) and not isinstance(quantity, bool) and quantity > 0:
                if not is_live or bots[0].get("valuation_status") == "available":
                    parts.append(f"deze bot heeft al een {asset}-positie")
                else:
                    parts.append(f"de botadministratie toont een {asset}-positie; controleer de brokerbalans")
        # A mixed-environment projection has no trustworthy account cash.
        # For Live, use broker-verified available cash, never bot allocations.
        cash = (portfolio.get("available_cash_eur") if is_live else
                bots[0].get("cash_eur") if len(bots) == 1 else None)
        if (isinstance(cash, (int, float)) and not isinstance(cash, bool)
                and cash >= 0 and cash < float("inf")):
            amount = _money(cash) if cash > 0 else "€0,00"
            parts.append(f"{'vrije Live-brokerkas' if is_live else 'kas bij deze Paper-bot'} is {amount}")
        if not is_live and re.search(r"\btotale\s+Paper[-\s]?(?:kas|cash)\b", message, re.I):
            total = (portfolio.get("global") or {}).get("cash_balance")
            if isinstance(total, (int, float)) and not isinstance(total, bool) and 0 <= total < float("inf"):
                parts.append(f"totale Paper-kas over alle bots is {_money(total) if total else '€0,00'}")
    return ("; ".join(parts) + ". ") if parts else ""


def _local_day(value: Any, user_time_zone: str | None) -> str | None:
    try:
        instant = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if instant.tzinfo is None:
            return None
        try:
            zone = ZoneInfo(user_time_zone or "Europe/Amsterdam")
        except (ZoneInfoNotFoundError, TypeError, ValueError):
            zone = ZoneInfo("Europe/Amsterdam")
        local = instant.astimezone(zone)
        return f"{local.day} {_MONTHS[local.month - 1]} {local.year}"
    except (TypeError, ValueError):
        return None


def _next_buy_day(setup: Mapping[str, Any], today) -> str | None:
    for offset in range(1, 33):
        day = today + timedelta(days=offset)
        if dca_due_on_date(dict(setup), day):
            return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"
    return None


_MONTHS = ("januari", "februari", "maart", "april", "mei", "juni", "juli",
           "augustus", "september", "oktober", "november", "december")


def _historical_stale_price_context(row: Mapping[str, Any], asset: str) -> str:
    """Explain a stale Paper quote using catalog market hours, not the ticker."""
    if (row.get("is_live") is not False
            or row.get("safety_reason_code") != "market_price_stale"):
        return ""
    meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    order_text = (" Er is geen gevulde Paper-order bij dit besluit vastgelegd."
                  if row.get("paper_order_filled") is False else "")
    if (meta.get("asset_class") != "stock"
            or meta.get("market_region") != "us"
            or meta.get("timezone") != "America/New_York"):
        return "Bij die beoordeling ontbrak een actuele koers." + order_text
    try:
        instant = datetime.fromisoformat(str(row.get("decision_at") or "").replace("Z", "+00:00"))
        if instant.tzinfo is None:
            raise ValueError("missing timezone")
        local = instant.astimezone(ZoneInfo("America/New_York"))
        minutes = local.hour * 60 + local.minute
        if local.weekday() >= 5 or minutes < 570 or minutes >= 960:
            return (f"Op dat beslismoment was de reguliere {asset}-beurssessie gesloten "
                    "en ontbrak een actuele koers." + order_text)
    except (TypeError, ValueError):
        pass
    return "Bij die beoordeling ontbrak een actuele koers." + order_text


def _render_bot_decision_coach_answer(
    message: str, trace: tuple[dict, ...], *, asset: str,
    user_time_zone: str | None = None, requested_pair: str | None = None,
) -> str | None:
    """Handle only buy/wait coaching with a named bot; leave other chat model-led."""
    score_gap_question = asks_explicit_bot_score_gap(message)
    if not score_gap_question and not asks_bot_decision_advice(message) and not re.search(
        r"\b(?:koop\w*|bijkopen|wachten|koopvoorstel)\b", message, re.I,
    ):
        return None
    if not re.search(r"\bbot\b|\bweekbot\b|\bbot\d+\b|\bbot(?:voorstel|besluit|beslissing)\b", message, re.I):
        return None
    histories = _completed(trace, "read_review_history")
    if not histories:
        return f"Ik kan de opgeslagen beslissing van je {asset}-bot nu niet controleren. Bekijk eerst de botgeschiedenis voordat je beslist over bijkopen."
    inventory = _completed(trace, "read_saved_setup_inventory")
    history = next((source for source in histories
                    if source.get("referenced_bot_decisions")), histories[-1])
    referenced = [row for row in history.get("referenced_bot_decisions") or [] if isinstance(row, dict)]
    latest = [row for row in history.get("latest_bot_decisions") or [] if isinstance(row, dict)]
    historical_day = bool(re.search(
        r"\b(?:had\s+(?:afgelopen\s+|vorige\s+)?|afgelopen\s+|vorige\s+)"
        r"(?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag)\b",
        message, re.I,
    ))
    historical_targeted = any(
        (call.get("arguments") or {}).get("_decision_window_start_utc")
        for call in trace if isinstance(call, dict)
        and call.get("name") == "get_decision_history"
    )
    rows = referenced if historical_day or historical_targeted else referenced or latest
    if historical_targeted and not rows:
        return (f"Ik vind voor de genoemde datum geen opgeslagen besluit van je {asset}-bot. "
                "Controleer de datum in de botgeschiedenis voordat je op dit voorstel reageert.")
    bot_match = re.search(r"\bbot\s*#?\s*(\d+)\b", message, re.I)
    bot_id = int(bot_match.group(1)) if bot_match else None
    rows = [row for row in rows if str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
            and (bot_id is None or row.get("bot_id") == bot_id)]
    requested_environment = requested_bot_environment(message)
    if requested_environment == "ambiguous":
        return ("Je noemt Paper en Live op een manier die ik niet eenduidig kan afbakenen. "
                "Welke omgeving bedoel je? Dan lees ik alleen het bijbehorende botplan.")
    if requested_environment and rows:
        scoped = [row for row in rows if ("live" if row.get("is_live") is True else
                                          "paper" if row.get("is_live") is False else None)
                  == requested_environment]
        if not scoped:
            return (f"Je vraagt naar een {requested_environment.capitalize()}-bot, maar ik vind "
                    f"voor {asset} alleen een besluit in een andere omgeving. "
                    "Welke bot bedoel je? Dan controleer ik het juiste plan.")
        rows = scoped
    bot_pair_explicit = pair_identifies_bot(message, requested_pair)
    if requested_pair and bot_pair_explicit:
        if any(row.get("bot_pair_bound") is not True for row in rows):
            source_issue = ("bij minstens één bot is de beslismarkt niet aan het vaste botpaar gekoppeld"
                            if any(row.get("bot_pair_configured") is True for row in rows) else
                            "bij minstens één opgeslagen bot ontbreekt een vast handelspaar")
            return (f"Ik kan de genoemde bot niet eenduidig als {requested_pair}-bot bevestigen: "
                    f"{source_issue}. Controleer de botdetails voordat je de score aan dat besluit koppelt.")
        conflicting = [row for row in rows if row.get("pair") and
                       str(row["pair"]).upper() != requested_pair.upper()]
        if conflicting and not any(not row.get("pair") or str(row["pair"]).upper() == requested_pair.upper()
                               for row in rows):
            return (f"De genoemde {asset}-bot hoort bij een ander handelspaar dan {requested_pair}. "
                    "Ik gebruik de score van dat paar niet voor deze bot. Controleer het handelspaar in de botdetails.")
        rows = [row for row in rows if row.get("pair") and
                str(row["pair"]).upper() == requested_pair.upper()]
    # A weekly plan identifies its own linked bot. Do not mix it with another
    # strategy on the same asset or borrow a decision from the other bot.
    setups = [setup for source in inventory for setup in source.get("setups") or []
              if isinstance(setup, dict) and str(setup.get("symbol") or "").upper() == asset]
    if re.search(r"\bweekbot\b", message, re.I) and bot_id is None:
        weekly_ids = {bot.get("bot_id") for setup in setups
                      if setup.get("setup_type") == "dca" and setup.get("dca_frequency") == "weekly"
                      for bot in setup.get("linked_bots") or [] if isinstance(bot, dict)}
        rows = [row for row in rows if row.get("bot_id") in weekly_ids]
    # The user's quoted blocker can identify one bot even when several bots
    # trade the same asset. Match the saved reason, never a score from a
    # different market, and keep asking when more than one bot still fits.
    if bot_id is None and len({row.get("bot_id") for row in rows}) > 1 \
            and re.search(r"\b(?:benchmarkdata|onvoldoende\s+(?:benchmark)?data)\b", message, re.I):
        blocked = [row for row in rows if re.search(
            r"(?:onvoldoende|ontbrekend\w*|geen)\s+(?:actuele\s+)?(?:benchmark)?(?:gegevens|data|score\w*)"
            r"|benchmark\w*\s+(?:zijn\s+)?onvoldoende",
            str(row.get("safety_reason") or ""), re.I,
        )]
        if len({row.get("bot_id") for row in blocked}) == 1:
            rows = blocked
    unique = {row.get("bot_id") for row in rows if isinstance(row.get("bot_id"), int)}
    if len(rows) != 1 or len(unique) != 1:
        if len(unique) == 1 and len(rows) > 1:
            return (f"Ik vind meerdere besluiten van dezelfde {asset}-bot. "
                    "Welk beslismoment bedoel je? Dan vergelijk ik precies dat besluit met het huidige plan.")
        choices = []
        for candidate in rows[:3]:
            if type(candidate.get("bot_id")) is int:
                pair = str(candidate.get("pair") or "") if candidate.get("bot_pair_bound") is True else "paar niet bewezen"
                choices.append(f"bot {candidate['bot_id']} ({pair})")
        context = f"Ik zie voor {asset} " + " en ".join(dict.fromkeys(choices)) + ". " if choices else ""
        bands = {(str(setup.get("min_benchmark_score")),str(setup.get("max_benchmark_score")))
                 for setup in setups if setup.get("min_benchmark_score") is not None and setup.get("max_benchmark_score") is not None}
        if len(bands)==1:
            low,high=next(iter(bands))
            context += f"De gelezen {asset}-plannen hebben een scoreband van {low}–{high}. "
        return (context + f"Ik kan het besluit niet eenduidig aan één {asset}-bot koppelen. "
                "Verander je plan niet alleen vanwege een losse paarscore. "
                "Welke bot bedoel je? Dan controleer ik zijn plan en laatste beslissing.")
    row = rows[0]
    if (re.search(r"\b(?:dagrapport|ochtendrapport|rapport|report)\b", message, re.I)
            and (re.search(r"\b(?:vergelijk\w*|verschil\w*|tegenover|versus)\b", message, re.I)
                 or re.search(r"\bwat\s+(?:zegt|betekent)\b[^.!?\n]{0,80}"
                              r"\b(?:dagrapport|ochtendrapport|rapport|report)\b", message, re.I))):
        reports = _completed(trace, "read_latest_report")
        if not reports:
            return (f"Ik heb het opgeslagen besluit van je {asset}-bot gelezen, maar het gevraagde "
                    "dagrapport kan ik nu niet verifiëren. Ik kan de twee daarom niet betrouwbaar "
                    "vergelijken. Controleer het rapport voordat je over bijkopen beslist.")
        from backend.services.finn_v2_factual_source_answer import render_report_bot_check_comparison
        comparison = render_report_bot_check_comparison({"results": [
            {"scope": "read_review_history", "status": "completed",
             "data": {"referenced_bot_decisions": [row]}},
            {"scope": "read_latest_report", "status": "completed", "data": reports[-1]},
        ]}, symbol=asset, message=message)
        return (comparison + "\n\nControleer daarna je actuele plan en het nieuwste botbesluit "
                "voordat je over bijkopen beslist.")
    matching = [setup for setup in setups if any(
        isinstance(bot, dict) and bot.get("bot_id") == row.get("bot_id")
        for bot in setup.get("linked_bots") or [])]
    setup = matching[0] if len(matching) == 1 else None
    # A legacy bot can have an owner-proved saved parent even when its
    # decision has no fixed trading pair. Keep that saved rule as a separate
    # fact; it must never certify the decision's market or a visible score.
    saved_parent = None
    if setup is not None and inventory and all(
            source.get("complete") is True
            and type(source.get("setup_count")) is int
            and isinstance(source.get("setups"), list)
            and source["setup_count"] == len(source["setups"])
            and source.get("asset_filter") in (None, asset)
            and source.get("timeframe_filter") is None
            and source.get("quote_currency_filter") is None
            for source in inventory):
        observations = [candidate for source in inventory
            for candidate in source["setups"] if isinstance(candidate, dict)
            and any(isinstance(child, dict) and child.get("bot_id") == row.get("bot_id")
                    and child.get("is_live") == row.get("is_live")
                    for child in candidate.get("linked_bots") or [])]
        if (len(observations) == len(inventory)
                and all(candidate.get("setup_id") == setup.get("setup_id")
                        and candidate.get("name") == setup.get("name")
                        and candidate.get("min_benchmark_score") == setup.get("min_benchmark_score")
                        and candidate.get("max_benchmark_score") == setup.get("max_benchmark_score")
                        for candidate in observations)):
            saved_parent = setup
    name = f"bot {row['bot_id']}"
    personal = _personal_decision_context(
        trace, asset=asset, bot_id=row["bot_id"], is_live=row.get("is_live") is True,
        message=message,
    )
    pair = str(row.get("pair") or "").upper()
    setup_pair = str((setup or {}).get("pair") or "").upper()
    pair_is_bot_bound = row.get("bot_pair_bound") is True
    pair_is_configured = row.get("bot_pair_configured") is True
    if setup and (not pair_is_bot_bound or not pair or not setup_pair or pair != setup_pair):
        setup = None
    if pair_is_bot_bound and pair.startswith(f"{asset}/"):
        name += f" ({pair})"
    at = _local_day(row.get("decision_at"), user_time_zone)
    decision = str(row.get("action") or "").lower()
    state = str(row.get("safety_state") or "").lower()
    saved_reason = str(row.get("decision_reason") or "").strip()
    guardrail_reason = str(row.get("guardrail_reason") or "").strip()
    reason = saved_reason or str(row.get("safety_reason") or "").strip()
    same_block_reason = bool(
        state in {"blocked", "error"} and saved_reason and guardrail_reason
        and guardrail_reason == saved_reason
    )
    reason_detail = " ".join(
        part for part in (
            f"Opgeslagen bot- en veiligheidsreden: {saved_reason.rstrip('.')}." if same_block_reason else
            f"Opgeslagen beslisreden: {saved_reason.rstrip('.')}." if saved_reason else
            f"Reden: {reason.rstrip('.')}." if reason else "",
            f"Veiligheidsblokkade: {guardrail_reason.rstrip('.')}."
            if guardrail_reason and guardrail_reason != reason else "",
            "Veiligheidsstatus: verouderde marktprijs."
            if not guardrail_reason and row.get("safety_reason_code") == "market_price_stale" else "",
            _historical_stale_price_context(row, asset),
        ) if part
    )
    data_gap = bool(re.search(
        r"(?:onvoldoende|ontbrekend\w*|geen)\s+(?:actuele\s+)?(?:benchmark)?(?:gegevens|data|score\w*)"
        r"|benchmark\w*\s+(?:zijn\s+)?onvoldoende",
        f"{reason} {guardrail_reason}", re.I,
    ))
    status = str(row.get("persistence_status") or "").lower()
    amount = _money(row.get("amount_eur"))
    linked_fills = [fill for source in histories for fill in source.get("paper_fills") or []
                    if isinstance(fill, dict) and fill.get("source") == "decision"
                    and row.get("is_live") is False
                    and type(fill.get("decision_id")) is int
                    and fill.get("decision_id") == row.get("decision_id")
                    and fill.get("bot_id") == row.get("bot_id")
                    and str(fill.get("symbol") or "").upper().split("/", 1)[0] == asset
                    and str(fill.get("pair") or "").upper() == pair
                    and str(fill.get("side") or "").lower() == "buy"]
    linked_fill = linked_fills[0] if len(linked_fills) == 1 else None
    nearby_fills = []
    pairless_fills = []
    if linked_fill is None and row.get("is_live") is False and row.get("decision_at") and pair:
        try:
            decision_at = datetime.fromisoformat(str(row["decision_at"]).replace("Z", "+00:00"))
            for source in histories:
                for fill in source.get("paper_fills") or []:
                    if not isinstance(fill, dict) or fill.get("bot_id") != row.get("bot_id"):
                        continue
                    fill_pair = str(fill.get("pair") or "").upper()
                    if (fill_pair not in {"", pair}
                            or str(fill.get("symbol") or "").upper().split("/", 1)[0] != asset
                            or str(fill.get("side") or "").lower() != "buy"):
                        continue
                    fill_at = datetime.fromisoformat(str(fill.get("executed_at") or "").replace("Z", "+00:00"))
                    if decision_at.tzinfo and fill_at.tzinfo and abs((fill_at - decision_at).total_seconds()) <= 600:
                        (nearby_fills if fill_pair == pair else pairless_fills).append(fill)
        except (TypeError, ValueError):
            nearby_fills = []
            pairless_fills = []
    nearby_fill = (nearby_fills[0] if len(nearby_fills) == 1 else
                   pairless_fills[0] if not nearby_fills and len(pairless_fills) == 1 else None)
    filled_qty = None
    filled_amount = None
    if linked_fill is not None:
        try:
            qty = Decimal(str(linked_fill.get("filled_qty")))
            if qty.is_finite() and qty > 0:
                filled_qty = format(qty.normalize(), "f").replace(".", ",")
                filled_amount = (_money(linked_fill.get("displayed_trade_amount_eur"))
                                 if pair.endswith("/EUR") else None) or _money(linked_fill.get("filled_amount_eur"))
        except (InvalidOperation, TypeError, ValueError):
            pass
    nearby_qty = nearby_amount = None
    if nearby_fill is not None:
        try:
            qty = Decimal(str(nearby_fill.get("filled_qty")))
            if qty.is_finite() and qty > 0:
                nearby_qty = format(qty.normalize(), "f").replace(".", ",")
                if nearby_fill.get("pair") is None:
                    # A verified ledger movement is not the price of an order
                    # whose quote is unknown. Show only a separately verified
                    # bot-history amount for this legacy row.
                    nearby_amount = _money(nearby_fill.get("displayed_trade_amount_eur"))
                else:
                    nearby_amount = (_money(nearby_fill.get("displayed_trade_amount_eur"))
                                     if pair.endswith("/EUR") else None) or _money(
                                         nearby_fill.get("filled_amount_eur"))
        except (InvalidOperation, TypeError, ValueError):
            pass
    if state in {"blocked", "error"}:
        decision_text = f"{name} blokkeerde de trade"
    elif decision == "buy" and linked_fill is not None and filled_qty:
        decision_text = (f"{name} voerde een Paper-koop uit: {filled_qty} {asset}"
                         + (f" voor {filled_amount}" if filled_amount else
                            "; het eurobedrag kan ik niet betrouwbaar vaststellen"))
    elif decision == "buy" and status in {"planned", "pending"}:
        decision_text = f"{name} maakte een koopvoorstel{f' van {amount}' if amount else ''}"
    elif decision == "buy" and status in {"executed", "completed"}:
        decision_text = (f"{name} voerde een Paper-koop uit"
                         if row.get("is_live") is False and row.get("paper_order_filled") is True
                         else f"{name} registreerde een koopbesluit")
    elif decision == "hold":
        decision_text = f"{name} koos voor wachten"
    else:
        decision_text = f"{name} heeft een opgeslagen beslissing"
    opening = f"{decision_text}{f' op {at}' if at else ''}."
    if saved_parent is not None and setup is None:
        minimum = saved_parent.get("min_benchmark_score")
        maximum = saved_parent.get("max_benchmark_score")
        try:
            low, high = Decimal(str(minimum)), Decimal(str(maximum))
        except (InvalidOperation, TypeError, ValueError):
            low = high = None
        if (low is not None and high is not None and low.is_finite() and high.is_finite()
                and 0 <= low <= high <= 100):
            opening += (f" De opgeslagen setup ‘{saved_parent['name']}’ die bij deze bot staat "
                        f"heeft scoreband {low:g}–{high:g}. Dit bevestigt niet welk handelspaar "
                        "het opgeslagen botbesluit gebruikte.")
    if re.search(r"\b(?:dagrapport|ochtendrapport|rapport|report)\b", message, re.I):
        opening += (" Het genoemde rapport is een aparte momentopname; "
                    "voor deze koop-of-wachtvraag gebruik ik het opgeslagen botbesluit en plan.")
    if linked_fill is not None and filled_qty and status in {"planned", "pending"}:
        opening += (" Het opgeslagen voorstel staat nog op Gepland; de exact gekoppelde "
                    "gevulde Paper-order bewijst wel uitvoering.")
    elif nearby_fill is not None and nearby_qty:
        pair_note = f" en {pair}" if nearby_fill.get("pair") else ""
        opening += (f" Rond hetzelfde beslismoment staat bij deze bot{pair_note} een aparte "
                    f"Paper-koop van {nearby_qty} {asset}"
                    + (f" voor {nearby_amount}. " if nearby_amount and nearby_fill.get("pair") else
                       f"; de botgeschiedenis toont {nearby_amount} als berekend tradebedrag. "
                       if nearby_amount else
                       "; het eurobedrag is niet betrouwbaar vast te stellen. ")
                    + ("Het handelspaar van die order is niet opgeslagen. "
                       if not nearby_fill.get("pair") else "")
                    + "Ik kan niet bewijzen dat die order bij dit voorstel hoort.")
    shown_fill = linked_fill if linked_fill is not None and filled_qty else nearby_fill
    shown_amount = filled_amount if shown_fill is linked_fill else nearby_amount
    if shown_fill is not None:
        ledger_amount = _money(shown_fill.get("filled_amount_eur"))
        if shown_amount and ledger_amount and shown_amount != ledger_amount:
            opening += (f" De botgeschiedenis toont {shown_amount} als tradebedrag, "
                        f"terwijl de Paper-ledger {ledger_amount} kasafschrijving toont; "
                        "het verschil kan ik hier niet onderbouwen.")
    if reason and state not in {"blocked", "error"}:
        readable_reason = ("Het periodieke aankoopbedrag is gekozen volgens het bevestigde plan"
                           if reason == "Scheduled DCA amount selected from the confirmed plan"
                           else reason.rstrip("."))
        opening += f" Opgeslagen reden: {readable_reason}."
    if len(histories) > 1:
        # An unqualified "had maandag" on Monday can describe this morning
        # or the previous Monday. Show both owner-bound decisions, never pick
        # one silently or borrow another bot's proposal.
        earlier = [candidate for source in histories[1:]
                   for candidate in source.get("referenced_bot_decisions") or []
                   if isinstance(candidate, dict) and candidate.get("bot_id") == row.get("bot_id")
                   and str(candidate.get("symbol") or "").upper().split("/", 1)[0] == asset
                   and str(candidate.get("pair") or "").upper() == pair]
        if len(earlier) == 1:
            earlier_day = _local_day(earlier[0].get("decision_at"), user_time_zone)
            if earlier_day and earlier_day != at:
                earlier_state = str(earlier[0].get("safety_state") or "").lower()
                earlier_action = str(earlier[0].get("action") or "").lower()
                earlier_status = str(earlier[0].get("persistence_status") or "").lower()
                if earlier_state in {"blocked", "error"}:
                    opening += f" Op {earlier_day} blokkeerde dezelfde bot een trade."
                elif earlier_action == "hold":
                    opening += f" Op {earlier_day} koos dezelfde bot voor wachten."
                elif earlier_action == "buy" and earlier_status in {"planned", "pending"}:
                    earlier_amount = _money(earlier[0].get("amount_eur"))
                    opening += (f" Dezelfde bot maakte ook op {earlier_day} een koopvoorstel"
                                f"{f' van {earlier_amount}' if earlier_amount else ''}.")
                    if earlier[0].get("paper_order_filled") is False:
                        opening += " Ook voor dat eerdere voorstel is geen gevulde Paper-order vastgelegd."
                else:
                    opening += f" Op {earlier_day} is ook een beslissing van dezelfde bot vastgelegd."
    if row.get("is_live") is True:
        # A Paper fill flag is not evidence about a broker order. Keep Live
        # execution questions on their own order history and never infer a
        # missing purchase from this decision read.
        detail = f" {reason_detail}" if reason_detail else ""
        account_note = (
            " Je actuele Live-kas en brokerpositie zijn hier niet opgehaald. "
            "Vraag apart naar je Live-portefeuille om die gegevens te controleren."
            if re.search(r"\blive[-\s]?(?:kas|cash|saldo|positie|portefeuille|portfolio|broker\w*)\b",
                         message, re.I) else ""
        )
        if state in {"blocked", "error"} or data_gap:
            return (f"Wacht met bijkopen via deze Live-bot tot de blokkade is opgehelderd. "
                    f"{opening}{detail}{account_note} {personal}Controleer de Live-ordergeschiedenis, "
                    "brokerpositie en de ontbrekende gegevens in de botdetails voordat je opnieuw koopt.")
        return (f"{opening}{detail}{account_note} {personal}Dit is een Live-botbesluit. Controleer eerst de "
                "Live-ordergeschiedenis en de huidige brokerpositie voordat je opnieuw koopt.")
    if requested_pair and pair_is_bot_bound and pair and pair != requested_pair.upper():
        opening += (f" De genoemde score voor {requested_pair.upper()} hoort bij een ander "
                    f"handelspaar dan deze bot ({pair}).")
    elif requested_pair and not pair_is_bot_bound:
        source_issue = ("Het beslispaar is niet aan het vaste botpaar gekoppeld."
                        if pair_is_configured else
                        "Bij deze bot is geen handelspaar vastgelegd als vaste binding.")
        target = "dit botbesluit" if pair_is_configured else "deze bot"
        opening += (f" {source_issue} De score voor {requested_pair.upper()} "
                    f"is daardoor niet aan {target} gekoppeld.")
    elif score_gap_question and not pair_is_bot_bound:
        opening += ((" Het beslispaar is niet aan het vaste botpaar gekoppeld. "
                     if pair_is_configured else
                     " Bij deze oudere bot is geen exact handelspaar vastgelegd. ")
                    + "Scores voor afzonderlijke handelsparen zijn daardoor niet aan dit botbesluit gekoppeld.")
    if decision == "buy" and status in {"planned", "pending"}:
        filled = row.get("paper_order_filled")
        if linked_fill is not None and filled_qty:
            if state in {"blocked", "error"} or data_gap:
                return (f"Wacht met bijkopen via deze bot tot de blokkade is opgehelderd. "
                        f"{opening} De opgeslagen blokkade en gevulde order zijn tegenstrijdig; "
                        "controleer de botgeschiedenis en Paper-positie.")
            return (f"{opening} {personal}Controleer je huidige {asset}-positie en de voorwaarden van "
                    "je gekoppelde plan voordat je een extra aankoop overweegt.")
        if nearby_fill is not None and nearby_qty:
            if state in {"blocked", "error"} or data_gap:
                return (f"Wacht met bijkopen via deze bot tot de blokkade is opgehelderd. "
                        f"{opening} Controleer het besluit en de aparte order in de botgeschiedenis.")
            return (f"{opening} {personal}Controleer eerst de botgeschiedenis en je huidige "
                    f"{asset}-positie voordat je opnieuw koopt.")
        if filled is True:
            if state in {"blocked", "error"} or data_gap:
                return (f"Wacht met bijkopen via deze bot tot de blokkade is opgehelderd. "
                        f"De status van {name} is gepland, maar er staat ook een gevulde Paper-order "
                        "bij dit besluit. Controleer de botgeschiedenis en Paper-positie.")
            return (f"De status van {name} is gepland, maar er staat ook een gevulde Paper-order "
                    "bij dit besluit. Controleer de botgeschiedenis en de Paper-positie voordat je opnieuw koopt.")
        opening += (" Voor dit besluit is geen gevulde Paper-order vastgelegd."
                    if filled is False else
                    " De status Gepland bewijst op zichzelf niet of er een aankoop is uitgevoerd.")
    if (state in {"blocked", "error"} or data_gap) and reason_detail:
        opening += f" {reason_detail}"
    if state in {"blocked", "error"} or data_gap:
        portfolios = _completed(trace, "read_portfolio")
        has_position = any(
            item.get("environment") == "paper" and any(
                isinstance(bot, dict) and str(bot.get("symbol") or "").upper() == asset
                and (bot.get("position_qty") or 0) > 0
                for bot in item.get("bots") or [])
            for item in portfolios)
        position_text = (f" Je bestaande {asset} Paper-positie maakt bijkopen een extra keuze over je blootstelling."
                         if has_position and "-positie" not in personal else "")
        pair_score_text = "Een score op een zichtbaar handelspaar"
        if requested_pair:
            reported = re.search(
                rf"{re.escape(requested_pair)}[-\s]*score[^.!?]{{0,24}}?\b(\d+(?:[,.]\d+)?)\b",
                message, re.I,
            )
            pair_score_text = (f"De door jou genoemde {requested_pair}-score"
                               + (f" van {reported.group(1)}" if reported else ""))
        issue = "deze botblokkade" if state in {"blocked", "error"} else "de ontbrekende gegevens bij deze bot"
        next_check = (
            f"Ververs in de botdetails de benchmarkgegevens voor {pair} en laat deze bot opnieuw beoordelen."
            if data_gap and pair_is_bot_bound and pair else
            "Controleer de opgeslagen blokkadereden in de botdetails en laat deze bot opnieuw beoordelen."
        )
        coach_context = " ".join(part.strip() for part in (personal, position_text) if part.strip())
        return (f"Wacht met bijkopen via deze bot tot de blokkade is opgehelderd. "
                f"{opening}{' ' + coach_context if coach_context else ''} "
                f"{pair_score_text} heft {issue} niet op. "
                f"{next_check}")
    if decision == "buy" and status in {"executed", "completed"}:
        if row.get("paper_order_filled") is not True:
            return (f"{opening} {personal}De status zegt uitgevoerd, maar ik kan geen gevulde "
                    "Paper-order bevestigen. Controleer de botgeschiedenis en positie voordat je opnieuw koopt.")
        return (f"{opening} {personal}Controleer je huidige {asset}-positie en de voorwaarden van "
                "je gekoppelde plan voordat je een extra aankoop overweegt.")
    if (setup and row.get("is_live") is False
            and str(setup.get("setup_type") or "").lower() == "dca"
            and setup.get("dca_trigger_mode") != "benchmark"):
        today = datetime.now(ZoneInfo("Europe/Amsterdam")).date()
        if not dca_due_on_date(setup, today):
            next_day = _next_buy_day(setup, today)
            return (f"Volgens je opgeslagen {asset}-DCA-plan is vandaag "
                    f"(Amsterdamse tijd) geen koopdag. {opening} {personal}"
                    "Een handmatige Paper-koop via deze bot wordt daarom geblokkeerd. "
                    f"Controleer {f'op {next_day} ' if next_day else 'op de volgende koopdag '}"
                    "het nieuwe voorstel en bevestig het pas als je dat wilt.")
        next_day = _next_buy_day(setup, today)
        next_clause = (f" De geplande koopdag daarna is {next_day}."
                       if next_day and re.search(r"\bvolgende\b.*\bkoopdag\b", message, re.I)
                       else "")
        today_label = f"{today.day} {_MONTHS[today.month - 1]} {today.year}"
        return (f"Vandaag, {today_label} (Amsterdamse tijd), valt op de koopdag van je plan. "
                f"{opening} {personal}"
                f"{next_clause} Wacht met een extra handmatige koop totdat je hebt gecontroleerd "
                "of dit voorstel nog geldig is en of deze periode al een koop heeft. "
                "Bevestig daarna pas bewust een Paper-aankoop.")
    if setup and str(setup.get("setup_type") or "").lower() == "dca" \
            and setup.get("dca_trigger_mode") == "benchmark":
        return (f"Controleer eerst de scorevoorwaarde van je gekoppelde plan. "
                f"{opening} {personal}Dit gekoppelde DCA-plan gebruikt een scorevoorwaarde in plaats van "
                "een vaste kalenderkoopdag. Controleer de actuele score voor het exacte handelspaar "
                "en de nieuwe botbeslissing voordat je een aankoop bevestigt.")
    if setup:
        return (f"{opening} {personal}Dit besluit hoort bij je opgeslagen setup voor {pair}. "
                "Vergelijk de instap- en bevestigingsvoorwaarden in die setup met een nieuwe botbeoordeling "
                "voordat je bijkoopt.")
    return (f"{opening} {personal}Ik kan dit besluit niet aan een eenduidig opgeslagen koopplan koppelen. "
            "Controleer de gekoppelde setup en de huidige botstatus voordat je bijkoopt.")


def render_bot_decision_coach_answer(message: str, trace: tuple[dict, ...], *, asset: str,
                                     user_time_zone: str | None = None,
                                     requested_pair: str | None = None) -> str | None:
    answer = _render_bot_decision_coach_answer(message, trace, asset=asset,
        user_time_zone=user_time_zone, requested_pair=requested_pair)
    from backend.services.finn_v2_bot_decision_advice_contract import asks_bot_score_gap
    if answer is None or not asks_bot_score_gap(message) or not requested_pair:
        return answer
    scores = _completed(trace, "read_asset_scores")
    score = scores[-1] if scores else {}
    value = score.get("benchmark_score")
    if (str(score.get("pair") or "").upper() != requested_pair.upper()
            or type(score.get("market_id")) is not int or score["market_id"] <= 0
            or score.get("source_status") != "available"
            or not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value <= 100):
        return answer
    from backend.services.finn_v2_coach_source_fallback import _source_moment
    at = _source_moment(score.get("oldest_indicator_source_observed_at"), user_time_zone)
    answer += (f"\n\nLos daarvan is de gelezen {requested_pair}-benchmark {value:g}/100"
               + (f", met oudste indicatorbron {at}." if at else "."))
    rows = [row for data in _completed(trace, "read_review_history")
            for row in data.get("latest_bot_decisions") or [] if isinstance(row, dict)]
    if len(rows) == 1 and rows[0].get("bot_pair_bound") is not True:
        answer += (" Die paarscore bewijst niet welke gegevens deze bot gebruikte: het handelspaar "
                   "van zijn opgeslagen besluit is niet bevestigd. Laat eerst die koppeling controleren.")
    return answer


def proposal_confirmation_read_answer(message: str, evidence: tuple[dict, ...],
                                      previous: Mapping[str, Any] | None,
                                      user_time_zone: str | None = None) -> str | None:
    """Explain a displayed amount without authorizing an unidentified proposal.

    Previous owner evidence identifies the discussed decision. Fresh evidence
    is compared by decision ID; a newer decision is never substituted for it.
    The Trade window itself must still identify the proposal before approval.
    """
    if not (previous and previous.get("read_focus_is_immediate") is True
            and type(previous.get("owner_user_id")) is int
            and re.search(r"\btrade[-\s]?knop\b", message, re.I)
            and re.search(r"\b(?:die|dit|deze)\s+(?:koop|aankoop|voorstel)\b", message, re.I)):
        return None
    old = [row for data in _completed(tuple(previous.get("tool_trace") or []), "read_review_history")
           for row in (data.get("referenced_bot_decisions") or data.get("latest_bot_decisions") or [])
           if isinstance(row, dict) and type(row.get("decision_id")) is int
           and row.get("is_live") is False]
    visible = {int(value) for value in re.findall(r"\bbot\s*#?\s*(\d+)\b", str(previous.get("answer") or ""), re.I)}
    old = [row for row in old if row.get("bot_id") in visible]
    unique = {(row["decision_id"],row.get("bot_id")) for row in old}
    if len(visible) != 1 or len(unique) != 1:
        return None
    decision_id,bot_id = next(iter(unique))
    trace = ({"result":{"results":list(evidence)}},)
    portfolios = _completed(trace,"read_portfolio")
    bots = [bot for data in portfolios for bot in data.get("bots") or []
            if isinstance(bot,dict) and bot.get("bot_id")==bot_id and bot.get("is_live") is False]
    setups = _completed(trace,"read_active_setup")
    if len(bots)!=1 or len(setups)!=1 or setups[0].get("setup_id") != bots[0].get("setup_id"):
        return None
    current = [row for data in _completed(trace,"read_review_history")
               for row in (data.get("referenced_bot_decisions") or data.get("latest_bot_decisions") or [])
               if isinstance(row,dict) and row.get("bot_id")==bot_id and row.get("is_live") is False]
    matched = [row for row in current if row.get("decision_id")==decision_id]
    setup = setups[0]
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    name = safe_setup_choice_name(str(setup.get("name") or ""))
    lines = ["Bevestig niet op basis van alleen het bedrag op de Trade-knop: dat bewijst niet welk voorstel je bevestigt."]
    if matched:
        status = str(matched[0].get("persistence_status") or "onbekend")
        status = {"planned":"gepland","skipped":"overgeslagen","executed":"uitgevoerd"}.get(status,status)
        at = _local_day(matched[0].get("decision_at"), "Europe/Amsterdam")
        date_note = f" van {at}" if at else ""
        lines.append(f"Het besproken Paper-besluit van bot {bot_id}{date_note} staat nu als ‘{status}’ opgeslagen; de besluitstatus alleen bewijst geen gevulde order.")
    else:
        lines.append(f"De nieuwste lezing van bot {bot_id} bevestigt het eerder besproken voorstel niet; een nieuwer besluit is een ander voorstel.")
    fills = [row for data in _completed(trace,"read_review_history") for row in data.get("paper_fills") or []
             if isinstance(row,dict) and row.get("bot_id")==bot_id and row.get("decision_id")==decision_id
             and type(row.get("execution_id")) is int]
    if fills:
        lines.append("Voor het besproken besluit is al een gevulde Paper-order vastgelegd; bevestig die aankoop niet nogmaals.")
    if name:
        lines.append(f"Je huidige opgeslagen plan is ‘{name}’.")
    blocked_today = False
    if setup.get("setup_type")=="dca" and setup.get("dca_trigger_mode")=="calendar":
        today=datetime.now(ZoneInfo("Europe/Amsterdam")).date()
        if not dca_due_on_date(setup,today):
            blocked_today = True
            today_note = f"{today.day} {_MONTHS[today.month - 1]} {today.year}"
            lines.append(f"Vandaag, {today_note}, is volgens de opgeslagen kalenderregel geen koopdag. "
                         "Een handmatige Paper-koop via deze bot wordt vandaag daarom geblokkeerd; bevestig die vandaag niet.")
            next_day = _next_buy_day(setup,today)
            if next_day:
                lines.append(f"De volgende geplande koopdag is {next_day}.")
    quantity = bots[0].get("position_qty")
    if isinstance(quantity,(int,float)) and not isinstance(quantity,bool) and math.isfinite(quantity) and quantity>=0:
        lines.append(f"Je huidige Paper-positie bij deze bot is {quantity:g} {bots[0].get('symbol') or ''}.")
    lines.append("Welke voorstel- of beslisdatum staat in het Trade-venster? "
                 + ("Vergelijk die met het besproken besluit en wacht met een nieuwe bevestiging tot de geplande koopdag."
                    if blocked_today else
                    "Controleer die vóór een nieuwe bevestiging, zodat je het oude voorstel niet met een nieuwe koop verwart."))
    return " ".join(lines)
