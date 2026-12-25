"""Check user-facing source moments against the facts read for this turn."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any, Callable
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.services.asset_catalog_service import mentioned_catalog_symbols


_AMSTERDAM = ZoneInfo("Europe/Amsterdam")
_MONTHS = {name: number for number, name in enumerate((
    "januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus",
    "september", "oktober", "november", "december",
), 1)}
_MONTHS.update({name: number for number, name in enumerate((
    "jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec",
), 1)})
_MONTHS.update({name: number for number, name in enumerate((
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
), 1)})
_MONTHS.update({name: number for number, name in enumerate((
    "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec",
), 1)})
_MONTH_PATTERN = "|".join(re.escape(name) for name in sorted(_MONTHS, key=len, reverse=True))
_DATED_MOMENT = re.compile(
    r"(?P<day>\d{1,2})\s+(?P<month>" + _MONTH_PATTERN + r")\s+(?P<year>20\d{2})"
    r"\s*,?\s*(?:om\s+)?(?P<hour>\d{1,2}):(?P<minute>\d{2})"
    r"(?::(?P<second>\d{2}))?\s*(?P<zone>UTC|CET|CEST)\b"
    r"|(?P<iso_year>20\d{2})-(?P<iso_month>\d{2})-(?P<iso_day>\d{2})"
    r"[ T](?P<iso_hour>\d{1,2}):(?P<iso_minute>\d{2})"
    r"(?::(?P<iso_second>\d{2}))?\s*(?P<iso_zone>UTC|CET|CEST)\b",
    re.I,
)
_ZONED_CLOCK = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:UTC|CET|CEST)\b", re.I)
# This shape is only a fail-closed trigger when a completed Paper fill exists.
# It deliberately does not infer a timezone from prose, ISO offsets or GMT.
_CLOCK_SHAPE = re.compile(r"(?<!\d)(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?(?!\d)")
OLDEST_SCORE_SOURCE_MARKER = (
    r"(?:oudste\s+(?:(?:onderliggende|gebruikte)\s+)?"
    r"(?:indicatorbron|indicatorwaarneming|indicatormeting|bronmeting|bron|meting|waarneming)|"
    r"oldest\s+(?:indicator\s+)?source)"
)
_DATE_ONLY = re.compile(
    r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\s+20\d{2}\b|"
    r"\b20\d{2}-\d{2}-\d{2}\b", re.I,
)
_REPORT_CLOCK = re.compile(
    r"\b(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?\s*"
    r"(?:(?:in\s+)?Europe/Amsterdam\s*,?\s*)?(?P<zone>UTC|CET|CEST)\b",
    re.I,
)
_DISTINCT_BOT_PAIR_SUMMARY = re.compile(
    r"\b(?:besluiten|botbesluiten|bots)\b[^.!?\n]{0,100}"
    r"\b(?:verschillende|andere)\s+(?:handels)?paren\b", re.I,
)


def _compared_bot_pair_issue(
    evidence: tuple[dict[str, Any], ...], question: str | None,
) -> tuple[str, tuple[int, ...], str | None] | None:
    """Check a plural pair claim against the selected owner-read decisions."""
    requested = {int(value) for value in re.findall(
        r"\bbot\s*#?\s*(\d+)\b", question or "", re.I,
    )}
    if len(requested) < 2:
        return None
    asks_historical = bool(re.search(
        r"\b(?:vorige|afgelopen|historisch\w*|op\s+\d{1,2}\s+\w+\s+20\d{2})\b",
        question or "", re.I,
    ))
    asks_latest = bool(re.search(r"\b(?:laatst\w*|latest|recent\w*)\b",
                                 question or "", re.I))
    if asks_historical and asks_latest:
        return "mixed_window", tuple(sorted(requested)), None
    by_kind: dict[str, dict[int, list[dict[str, Any]]]] = {
        "latest_bot_decisions": {}, "referenced_bot_decisions": {},
    }
    for item in evidence:
        if (item.get("scope") != "read_review_history"
                or item.get("status") != "completed"
                or not isinstance(item.get("data"), dict)):
            continue
        for key in by_kind:
            for row in item["data"].get(key) or []:
                if (isinstance(row, dict) and type(row.get("bot_id")) is int
                        and row["bot_id"] in requested):
                    by_kind[key].setdefault(row["bot_id"], []).append(row)
    uncertain: set[int] = set()
    confirmed_pairs: set[str] = set()
    for bot_id in requested:
        preferred = ("referenced_bot_decisions" if asks_historical else "latest_bot_decisions")
        alternate = ("latest_bot_decisions" if asks_historical else "referenced_bot_decisions")
        rows = by_kind[preferred].get(bot_id) or by_kind[alternate].get(bot_id)
        if not rows:
            return "missing", tuple(sorted(requested)), None
        bindings = {(row.get("bot_pair_bound") is True,
                     str(row.get("pair") or "").upper()) for row in rows}
        if len(bindings) != 1 or not all(bound and pair for bound, pair in bindings):
            uncertain.add(bot_id)
        else:
            confirmed_pairs.add(next(iter(bindings))[1])
    if uncertain:
        return "unbound", tuple(sorted(uncertain)), None
    if len(confirmed_pairs) == 1:
        return "same_pair", (), next(iter(confirmed_pairs))
    if len(confirmed_pairs) != len(requested):
        return "not_all_distinct", (), None
    return None


def repair_unbound_bot_pair_summary(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str | None,
) -> str:
    """Replace a broad pair comparison contradicted by its owner-read rows."""
    issue = _compared_bot_pair_issue(evidence, question)
    if issue is None or not _DISTINCT_BOT_PAIR_SUMMARY.search(answer):
        return answer
    kind, bot_ids, pair = issue
    if kind == "unbound":
        correction = ("Voor bot " + ", ".join(str(bot_id) for bot_id in bot_ids)
                      + " kan ik geen eenduidig handelspaar bevestigen; "
                      "vergelijk de besluiten daarom per bot.")
    elif kind == "same_pair":
        correction = (f"De gelezen botbesluiten horen bij {pair}; "
                      "vergelijk hun voorwaarden en beslismomenten per bot.")
    else:
        correction = ("Ik kan niet bevestigen dat deze besluiten verschillende "
                      "handelsparen betreffen; vergelijk ze per bot.")
    parts = re.split(r"(?<=[.!?])(\s+)", answer)
    for index in range(0, len(parts), 2):
        if _DISTINCT_BOT_PAIR_SUMMARY.search(parts[index]):
            parts[index] = correction
    return "".join(parts)


def _utc(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return parsed.replace(tzinfo=parsed.tzinfo or timezone.utc).astimezone(timezone.utc)


def _claimed_moment(text: str) -> tuple[datetime, bool] | None:
    match = _DATED_MOMENT.search(text)
    if match is None:
        return None
    fields = match.groupdict()
    iso = fields["iso_year"] is not None
    try:
        year = int(fields["iso_year"] if iso else fields["year"])
        month = int(fields["iso_month"]) if iso else _MONTHS[fields["month"].lower()]
        day = int(fields["iso_day"] if iso else fields["day"])
        hour = int(fields["iso_hour"] if iso else fields["hour"])
        minute = int(fields["iso_minute"] if iso else fields["minute"])
        seconds = fields["iso_second"] if iso else fields["second"]
        second = int(seconds or 0)
        zone = (fields["iso_zone"] if iso else fields["zone"]).upper()
        if zone == "UTC":
            return datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc), seconds is not None
        for fold in (0, 1):
            local = datetime(year, month, day, hour, minute, second,
                             tzinfo=_AMSTERDAM, fold=fold)
            if (local.tzname() == zone and
                    local.astimezone(timezone.utc).astimezone(_AMSTERDAM).replace(tzinfo=None)
                    == local.replace(tzinfo=None)):
                return local.astimezone(timezone.utc), seconds is not None
    except (KeyError, TypeError, ValueError):
        pass
    return None


def _same_moment(claim: tuple[datetime, bool], observed: datetime, *,
                 observation: Callable[[dict[str, Any]], None] | None = None) -> bool:
    stated, has_seconds = claim
    expected = observed.replace(microsecond=0)
    rhs = expected if has_seconds else expected.replace(second=0)
    matched = stated == rhs
    if observation is not None:
        try:
            observation({"claim_utc": stated.isoformat(), "equality_rhs_utc": rhs.isoformat(),
                         "precision": "second" if has_seconds else "minute", "matched": matched})
        except Exception:
            from backend.services.finn_live_diagnostic_sdk import mark_decision_capture_incomplete
            mark_decision_capture_incomplete()
    return matched


def _observed_clock_source(*, scope: str, field: str, raw: Any,
                           compared: datetime | None, provenance: str,
                           evidence_ordinal: int | None = None,
                           zone_verified: bool | None = None) -> dict[str, Any]:
    """Describe an existing comparator operand without attesting its source zone."""
    return {
        "scope": scope, "field": field,
        "raw_value": raw.isoformat() if isinstance(raw, datetime) else raw,
        "compared_value": compared.isoformat() if compared is not None else None,
        "compared_zone": "UTC_comparator_convention" if compared is not None else None,
        "source_zone_verified": zone_verified,
        "source_zone": None, "source_precision": "unknown",
        "provenance": provenance, "evidence_ordinal": evidence_ordinal,
    }


def _one_requested_paper_exit_decision(
    evidence: tuple[dict[str, Any], ...], *, question: str | None, answer: str,
    user_time_zone: str | None,
) -> tuple[tuple[int | None, str, datetime] | None, bool]:
    """Bind an old bot clock to one owner-read closed dossier, never another trade."""
    review_pattern = re.compile(
        r"\b(?:dossier|trade(?:[- ]?(?:reflectie|review))?|review)\s*#\s*(\d+)\b", re.I,
    )
    historical_request = bool(re.search(
        r"\b(?:historisch\w*|afgesloten|gesloten\s+trade|"
        r"trade[- ]?reflectie|weekreflectie|dossier\s*#\s*\d+)\b",
        f"{question or ''}\n{answer}", re.I,
    ))
    if not historical_request:
        return None, False
    requested_ids = {int(match.group(1)) for match in review_pattern.finditer(question or "")}
    stated_ids = {int(match.group(1)) for match in review_pattern.finditer(answer)}
    if len(requested_ids) > 1 or len(stated_ids) > 1 or (
        requested_ids and stated_ids and requested_ids != stated_ids
    ):
        return None, True
    # The model's own dossier label may verify a selection, never make one.
    selected_ids = requested_ids
    requested_symbols = mentioned_catalog_symbols(question or "")
    stated_symbols = mentioned_catalog_symbols(answer)
    if (len(requested_symbols) > 1 or len(stated_symbols) > 1
            or requested_symbols and stated_symbols and requested_symbols != stated_symbols):
        return None, True
    # An asset in generated prose can check a uniquely selected dossier, but
    # cannot narrow two owner-read trades when the user named no asset.
    selected_symbols = requested_symbols
    without_week = re.sub(
        r"\b\d{1,2}\s*[–—-]\s*\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b",
        "", question or "", flags=re.I,
    )
    without_week = re.sub(
        r"\b20\d{2}-\d{2}-\d{2}\s*(?:tot|t/m|[–—-])\s*20\d{2}-\d{2}-\d{2}\b",
        "", without_week, flags=re.I,
    )
    named_dates = {
        (int(match.group(1)), _MONTHS[match.group(2).lower()],
         int(match.group(3)) if match.group(3) else None)
        for match in re.finditer(
            r"\b(\d{1,2})\s+(" + _MONTH_PATTERN + r")(?:\s+(20\d{2}))?\b",
            without_week, re.I,
        )
    }
    if len(named_dates) > 1:
        return None, True
    iso_dates = set(re.findall(r"\b20\d{2}-\d{2}-\d{2}\b", without_week))
    if len(iso_dates) > 1:
        return None, True
    # Day/month versus month/day is not inferable from a numeric slash date.
    # Do not silently treat it as an absent selector after checking ISO dates.
    without_iso = re.sub(r"\b20\d{2}-\d{2}-\d{2}\b", "", without_week)
    if re.search(r"\b\d{1,2}[./-]\d{1,2}(?:[./-]\d{2,4})?\b", without_iso):
        return None, True
    if iso_dates:
        try:
            iso_day = datetime.fromisoformat(next(iter(iso_dates))).date()
        except ValueError:
            return None, True
        iso_selector = (iso_day.day, iso_day.month, iso_day.year)
        if named_dates and next(iter(named_dates)) not in {
            iso_selector, (iso_day.day, iso_day.month, None),
        }:
            return None, True
        named_dates = {iso_selector}
    requested_date = next(iter(named_dates), None)
    try:
        date_zone = ZoneInfo(user_time_zone) if user_time_zone else None
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        date_zone = None
    if requested_date is not None and date_zone is None:
        return None, True
    selected: dict[int, tuple[int | None, str, datetime | None, datetime, bool]] = {}
    for item in evidence:
        if (item.get("scope") != "read_review_history" or item.get("status") != "completed"
                or not isinstance(item.get("data"), dict)):
            continue
        for row in item["data"].get("closed_trades") or []:
            if not isinstance(row, dict) or str(row.get("environment") or "").lower() != "paper":
                continue
            review_id = row.get("review_id")
            exit_facts = row.get("paper_exit_evidence")
            decision_at = _utc(row.get("paper_exit_decision_at"))
            exit_at = _utc(row.get("exit_at"))
            symbol = str(row.get("symbol") or "").upper()
            if type(review_id) is not int or exit_at is None or not symbol:
                continue
            has_exit_evidence = (isinstance(exit_facts, dict)
                                 and exit_facts.get("trigger") in {"first_target", "stop_loss"})
            candidate = (row.get("bot_id"), symbol, decision_at, exit_at, has_exit_evidence)
            if review_id in selected and selected[review_id] != candidate:
                return None, True
            selected[review_id] = candidate
    candidates = [(review_id, value) for review_id, value in selected.items()
                  if (not selected_ids or review_id in selected_ids)
                  and (not selected_symbols or value[1] in selected_symbols)]
    if requested_date is not None:
        day, month, year = requested_date
        candidates = [(review_id, value) for review_id, value in candidates
                      if (local := value[3].astimezone(date_zone))
                      and (local.day, local.month) == (day, month)
                      and (year is None or local.year == year)]
    if len(candidates) != 1:
        return None, bool(selected_ids or requested_date or selected_symbols)
    if stated_ids and stated_ids != {candidates[0][0]}:
        return None, True
    if stated_symbols and candidates[0][1][1] not in stated_symbols:
        return None, True
    bot_id, symbol, decision_at, _, has_exit_evidence = candidates[0][1]
    if not has_exit_evidence or decision_at is None:
        return None, True
    return (bot_id, symbol, decision_at), False


def _paper_fill_clock_clause(clause: str, evidence: tuple[dict[str, Any], ...], *,
                             observation_answer: str | None = None,
                             observation_stage: str = "verifier_current") -> bool | None:
    """Verify canonical typed Paper event/record labels against one own fill.

    This is not a decision, portfolio read or exchange execution clock.
    Repeated observations must agree before the distinct clock is accepted.
    """
    event = re.fullmatch(r"In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot (\d+) "
        r"voor €(?P<amount>[\d.,]+) op 20\d{2}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} (?:UTC|CET|CEST), (?:zonder vastgelegde besliskoppeling|"
        r"met een eigen vastgelegde beslisreferentie; de gevraagde historische koppeling moet apart worden gecontroleerd) "
        r"en (?:zonder vastgelegd orderpaar|met een afzonderlijk opgeslagen orderpaar)\.?", clause)
    record = re.fullmatch(r"Het uitvoeringsrecord van bot (\d+) is geregistreerd op 20\d{2}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} (?:UTC|CET|CEST)", clause.rstrip('.'))
    match = event or record
    if match is None:
        if (re.match(r"(?:In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking|Het uitvoeringsrecord van bot)\b", clause)
                and (_DATED_MOMENT.search(clause) or _ZONED_CLOCK.search(clause))):
            return False
        return None
    bot_id = int(match.group(1))
    fills = {}
    for item in evidence:
        if item.get("scope") != "read_review_history" or item.get("status") != "completed" or not isinstance(item.get("data"), dict):
            continue
        for fill in item["data"].get("paper_fills") or []:
            if not isinstance(fill, dict) or type(fill.get("bot_id")) is not int or fill["bot_id"] != bot_id:
                continue
            identity = fill.get("execution_id")
            if type(identity) is not int or identity <= 0 or identity in fills and fills[identity] != fill:
                return False
            fills[identity] = fill
    if len(fills) != 1:
        return False
    fill = next(iter(fills.values()))
    if event and fill.get("execution_time_basis") != "paper_order_ledger_last_execute":
        return False
    if event:
        if (("zonder vastgelegde besliskoppeling" in clause) != (fill.get("decision_id") is None)
                or ("zonder vastgelegd orderpaar" in clause) != (not fill.get("pair"))):
            return False
        try:
            stated_amount = Decimal(event.group("amount").replace(".", "").replace(",", "."))
            amount = Decimal(str(fill.get("filled_amount_eur")))
            if not amount.is_finite() or amount <= 0 or stated_amount != amount.quantize(Decimal("0.01")):
                return False
        except (InvalidOperation, ValueError, TypeError):
            return False
    observed = _utc(fill.get("executed_at" if event else "execution_recorded_at"))
    claim = _claimed_moment(clause)
    from backend.services.finn_live_diagnostic_sdk import (
        decision_capture_active, observe_source_moment,
    )
    comparisons = []
    comparison_observer = comparisons.append if decision_capture_active() else None
    compared = False
    supported = False
    if observed is not None and claim is not None:
        if len(list(_DATED_MOMENT.finditer(clause))) == 1:
            if len(list(_ZONED_CLOCK.finditer(clause))) == 1:
                compared = True
                supported = _same_moment(claim, observed, observation=comparison_observer)
    observe_source_moment(stage=observation_stage, rule="paper_fill_event_or_record_clock",
        outcome="pass" if supported else "reject",
        answer=observation_answer if observation_answer is not None else clause,
        temporal_comparison_performed=compared,
        details_factory=lambda: {
            "comparisons": tuple(comparisons),
            "claim": {"value": clause[:200], "locator": None,
                      "precision": "second" if claim and claim[1] else "unknown",
                      "zone": "declared_in_claim"},
            "sources": (_observed_clock_source(scope="read_review_history",
                field="paper_fills.executed_at" if event else "paper_fills.execution_recorded_at",
                raw=(fill.get("execution_source_time_raw") if event
                     else fill.get("execution_recorded_at")), compared=observed,
                provenance=str(fill.get("execution_time_zone_basis") or "unattested_paper_fill"),
                zone_verified=fill.get("execution_time_zone_verified")
                    if type(fill.get("execution_time_zone_verified")) is bool else None),),
        })
    return supported


def _bot_decision_clocks_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str | None = None,
    typed_recovery: bool = False, user_time_zone: str | None = None,
    observation_stage: str = "verifier_current",
) -> bool:
    """Check bot clocks in prose against saved report or current decision rows."""
    def observe_bot(rule: str, clause: str, *, compared: bool | None,
                    candidates=None) -> None:
        from backend.services.finn_live_diagnostic_sdk import observe_source_moment
        def details():
            values = tuple(candidates()) if candidates is not None else ()
            return {
                "claim": {"value": clause[:200], "locator": None,
                          "precision": "unknown", "zone": "declared_in_claim"},
                "sources": tuple(_observed_clock_source(scope="aggregated_decision_candidates",
                    field="selected_decision_clock", raw=None, compared=at,
                    provenance="mixed_owner_read_candidate_set") for at in values[:8]),
                "source_candidate_count": len(values),
            }
        observe_source_moment(stage=observation_stage, rule=rule, outcome="reject",
            answer=answer, temporal_comparison_performed=compared,
            details_factory=details)
    decisions: list[tuple[int | None, str, datetime]] = []
    current_decisions: list[tuple[int | None, str, datetime]] = []
    historical_decision, historical_unsafe = _one_requested_paper_exit_decision(
        evidence, question=question, answer=answer, user_time_zone=user_time_zone,
    )
    historical_decision_claim = bool(re.search(
        r"\b(?:afgesloten|gesloten\s+trade|dossier\s*#|trade[- ]?reflectie|"
        r"weekreflectie|(?:uitstap|exit)[- ]?besliss\w*|historisch\w*\s+(?:bot)?besluit\w*)\b",
        f"{question or ''}\n{answer}", re.I,
    ))
    if historical_unsafe and historical_decision_claim and re.search(
        r"\b(?:(?:bot)?besluit\w*|(?:bot)?besliss\w*|"
        r"(?:uitstap|exit)[- ]?besliss\w*|(?:bot)?beoordel\w*)\b",
        answer, re.I,
    ) and (_DATED_MOMENT.search(answer) or _ZONED_CLOCK.search(answer)):
        observe_bot("historical_decision_source_unsafe", answer, compared=False)
        return False
    historical_question = bool(question and re.search(
        r"\b(?:afgesloten|gesloten\s+trade|trade[- ]?reflectie|weekreflectie|"
        r"historisch\w*|dossier\s*#)\b", question, re.I,
    ))
    for item in evidence:
        if item.get("status") != "completed" or not isinstance(item.get("data"), dict):
            continue
        data = item["data"]
        if item.get("scope") == "read_review_history":
            rows = data.get("latest_bot_decisions") or []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                instant = _utc(row.get("decision_at"))
                if instant:
                    decision = (row.get("bot_id"), str(row.get("symbol") or "").upper(), instant)
                    decisions.append(decision)
                    current_decisions.append(decision)
        elif item.get("scope") == "read_bot_status":
            latest = data.get("latest_decision")
            instant = _utc(latest.get("decision_at")) if isinstance(latest, dict) else None
            if instant:
                decision = (data.get("bot_id"), str(item.get("asset") or "").upper(), instant)
                decisions.append(decision)
                current_decisions.append(decision)
        elif item.get("scope") == "read_latest_report":
            snapshot = data.get("score_source_snapshot") or {}
            report = (snapshot.get("report_v2") or {}) if isinstance(snapshot, dict) else {}
            automation = (report.get("automation") or {}) if isinstance(report, dict) else {}
            for bot in automation.get("bots") or []:
                if not isinstance(bot, dict):
                    continue
                decision = bot.get("latest_decision") or {}
                instant = _utc(decision.get("at")) if isinstance(decision, dict) else None
                if instant:
                    decisions.append((bot.get("bot_id"), str(bot.get("symbol") or "").upper(), instant))
    marker = re.compile(
        r"\b(?:bot\w*|beoordeling\w*|besluit\w*|beslissing\w*|"
        r"(?:uitstap|exit)[- ]?besliss\w*|hold)\b", re.I,
    )
    invalid = re.compile(r"\b(?:fout|onjuist|incorrect|wrong|not\s+correct|falsch)\b", re.I)
    current_requested = bool(question and re.search(r"\b(?:bot\w*|besliss\w*)\b", question, re.I)
                             and re.search(r"\b(?:actuele|huidige|laatste|nieuwste|vandaag|nu|latest|current|"
                                           r"(?:bot)?check\w*)\b", question, re.I))
    # A Paper fill is a separate clock domain. Free prose cannot establish
    # which clock a zoned time describes. The existing source-only renderer
    # emits a canonical fill clause and the verifier checks its own fill ID,
    # amount and event/record moment below.
    has_paper_fills = any(item.get('scope') == 'read_review_history'
        and item.get('status') == 'completed' and isinstance(item.get('data'), dict)
        and item['data'].get('paper_fills') for item in evidence)
    split_clauses = (
        r"(?<=[.!?])[\"”’]*\s+|\n+|;(?!\s*de gevraagde historische koppeling moet apart worden gecontroleerd\b)\s*|,\s*(?:maar|terwijl|but|however)\s+|"
        r"\s+en\s+(?=(?:de\s+)?(?:Paper[- ]portefeuille|bot\s*status\w*)\b)"
    )
    if has_paper_fills:
        for clause in re.split(split_clauses, answer, flags=re.I):
            if not _CLOCK_SHAPE.search(clause):
                continue
            typed_fill = _paper_fill_clock_clause(clause.strip(), evidence,
                observation_answer=answer, observation_stage=observation_stage)
            if typed_fill is False or typed_fill is None and not typed_recovery:
                observe_bot("paper_fill_clause_rejected", clause,
                    compared=None if typed_fill is False else False)
                return False
    for clause in re.split(
        split_clauses,
        answer, flags=re.I,
    ):
        if (re.search(r"\b(?:botkas|kas\s+van\s+de\s+bot)\b", clause, re.I)
                and re.search(r"\b(?:uitgelezen|opgehaald|retrieved)\b", clause, re.I)
                and not re.search(r"\b(?:besluit\w*|besliss\w*|beoordeling\w*|hold)\b", clause, re.I)):
            # A bot cash read has a different clock from its earlier decision.
            # Verify that clock against the portfolio source, not a decision.
            stated = _claimed_moment(clause)
            observed = [_utc(item["data"].get("read_at")) for item in evidence
                        if item.get("scope") == "read_portfolio" and item.get("status") == "completed"
                        and isinstance(item.get("data"), dict)]
            if stated is None or not any(at is not None and _same_moment(stated, at) for at in observed):
                return False
            continue
        paper_clock = _paper_fill_clock_clause(clause, evidence,
            observation_answer=answer, observation_stage=observation_stage)
        if paper_clock is not None:
            if not paper_clock:
                observe_bot("paper_fill_clause_rejected", clause, compared=None)
                return False
            continue
        # A booking/record clock is not the earlier bot decision clock. Free
        # prose must not borrow a local wall time and relabel it UTC; the
        # existing typed fill renderer can state the owner-bound event and
        # record times separately when that source proof is available.
        if (_ZONED_CLOCK.search(clause) and re.search(
                r"\b(?:Paper[- ](?:ledger|aankoop|verkoop|uitvoering\w*|order\w*)|uitvoeringsrecord|uitvoering(?:stijd)?)\b",
                clause, re.I) and any(item.get('scope') == 'read_review_history'
                    and item.get('status') == 'completed' and isinstance(item.get('data'), dict)
                    and item['data'].get('paper_fills') for item in evidence)):
            observe_bot("free_paper_execution_clock_unbound", clause, compared=False)
            return False
        subject = marker.search(clause)
        if subject is None:
            continue
        # An historical "exit decision and ..." sentence names at least two
        # events. A single clock cannot establish both, regardless of the
        # second event's wording. Two clocks are accepted only by the narrow
        # typed quote/decision check below; unfamiliar labels fail closed.
        decision_first = re.search(
            r"\b(?:uitstap|exit)[- ]?besliss\w*\s+en\b", clause, re.I,
        )
        decision_second = re.search(
            r"\ben\s+(?:de\s+)?(?:uitstap|exit)[- ]?besliss\w*\b", clause, re.I,
        )
        if historical_question and (decision_first or decision_second):
            paired_dated = list(_DATED_MOMENT.finditer(clause))
            paired_bare = [clock for clock in _ZONED_CLOCK.finditer(clause)
                           if not any(date.start() <= clock.start() and clock.end() <= date.end()
                                      for date in paired_dated)]
            if ((paired_dated or paired_bare)
                    and (decision_second or len(paired_dated) != 2 or paired_bare
                    or not re.search(
                        r"\ben\s+(?:de\s+)?"
                        r"(?:(?:EUR|USD|USDT)[- ]?koers\s+van|uitvoeringskoers)\b",
                        clause, re.I))):
                return False
        ids = {int(match.group(1)) for match in re.finditer(r"\bbot\s*#?\s*(\d+)\b", clause, re.I)}
        # Locate the clock nearest the status read verb. A sentence may also
        # contain a saved Hold decision in either order; only the read clock
        # is removed before the decision clock is checked below.
        if re.search(r"\bbot\s*status\w*\b", clause, re.I):
            read_verbs = list(re.finditer(r"\b(?:gelezen|uitgelezen|opgehaald)\b", clause, re.I))
            dated_moments = list(_DATED_MOMENT.finditer(clause))
            bare_clocks = [clock for clock in _ZONED_CLOCK.finditer(clause)
                           if not any(dated.start() <= clock.start() and clock.end() <= dated.end()
                                      for dated in dated_moments)]
            moments = sorted(dated_moments + bare_clocks, key=lambda match: match.start())
            if read_verbs and moments:
                read_verb = read_verbs[-1]
                conjunctions = list(re.finditer(
                    r"\ben\s+(?=(?:toont|meldt|vermeldt)\s+(?:de\s+)?"
                    r"(?:(?:laatste|nieuwste)\s+)?Hold\b|is\s+(?:opnieuw\s+)?"
                    r"(?:gelezen|uitgelezen|opgehaald)\b)", clause, re.I,
                ))
                segment_start = max((word.end() for word in conjunctions
                                     if word.end() <= read_verb.start()), default=0)
                segment_end = min((word.start() for word in conjunctions
                                   if word.start() >= read_verb.end()), default=len(clause))
                read_moments = [match for match in moments
                                if segment_start <= match.start() and match.end() <= segment_end]
                if not read_moments:
                    read_verb = None
            if read_verbs and moments and read_verb is not None:
                status_rows = [item["data"] for item in evidence
                               if item.get("scope") == "read_bot_status"
                               and item.get("status") == "completed"
                               and isinstance(item.get("data"), dict)
                               and (not ids or item["data"].get("bot_id") in ids)]
                if not ids and len({row.get("bot_id") for row in status_rows}) > 1:
                    return False
                status_reads = [at for row in status_rows if (at := _utc(row.get("read_at"))) is not None]
                for moment in read_moments:
                    claim = _claimed_moment(moment.group(0))
                    if claim is not None:
                        if not any(_same_moment(claim, at) for at in status_reads):
                            return False
                    else:
                        clock = re.match(r"(?P<hour>\d{1,2}):(?P<minute>\d{2})"
                                         r"(?::(?P<second>\d{2}))?\s*(?P<zone>UTC|CET|CEST)",
                                         moment.group(0), re.I)
                        if clock is None or not any(
                            local.hour == int(clock["hour"]) and local.minute == int(clock["minute"])
                            and (clock["second"] is None or local.second == int(clock["second"]))
                            and local.tzname() == clock["zone"].upper()
                            for at in status_reads
                            for local in (at if clock["zone"].upper() == "UTC" else at.astimezone(_AMSTERDAM),)
                        ):
                            return False
                for moment in reversed(read_moments):
                    clause = clause[:moment.start()] + " " * (moment.end() - moment.start()) + clause[moment.end():]
        latest_claim = bool(re.search(r"\b(?:laatste|nieuwste|actuele|huidige|latest|current)\b", clause, re.I))
        report_claim = bool(re.search(r"\b(?:dagrapport|ochtendrapport|rapportmomentopname|rapport)\b", clause, re.I))
        historical_clause = bool(re.search(
            r"\b(?:historisch\w*|afgesloten|dossier\s*#\s*\d+|"
            r"trade\s*#\s*\d+|Paper[- ]?exit|Paper[- ]?uitstap|"
            r"(?:uitstap|exit)[- ]?besliss\w*)\b", clause, re.I,
        ))
        if historical_clause and latest_claim:
            return False
        historical_scope = historical_clause or (
            historical_question and not latest_claim and not current_requested and not report_claim
        )
        scoped_decisions = ([historical_decision] if historical_decision else []) \
            if historical_scope else decisions
        relevant = [(bot_id, symbol, at) for bot_id, symbol, at in scoped_decisions
                    if not ids or bot_id in ids]
        named = [(bot_id, symbol, at) for bot_id, symbol, at in relevant
                 if symbol and re.search(rf"\b{re.escape(symbol)}\b", clause, re.I)]
        relevant = named or relevant
        if not relevant:
            if re.search(r"\b(?:(?:bot)?besluit\w*|(?:bot)?besliss\w*|"
                         r"(?:uitstap|exit)[- ]?besliss\w*|"
                         r"(?:bot)?beoordel\w*|hold)\b", clause, re.I) and (
                _DATED_MOMENT.search(clause) or _ZONED_CLOCK.search(clause)
            ):
                observe_bot("bot_decision_no_candidate", clause, compared=False)
                return False
            continue
        # A report can correctly show its own earlier bot snapshot. An
        # unqualified claim about the latest/current decision must instead
        # match the owner-scoped decision read for that bot.
        decision_claim = bool(re.search(
            r"\b(?:besluit\w*|besliss\w*|(?:uitstap|exit)[- ]?besliss\w*|"
            r"beoordel\w*|hold)\b", clause, re.I,
        ))
        has_clock_claim = bool(_DATED_MOMENT.search(clause) or _ZONED_CLOCK.search(clause))
        # Only the deterministic, typed-read recovery may distinguish its
        # clockless status/plan sentences from a current decision claim.
        # Free model text keeps the stricter original boundary.
        needs_current = ((latest_claim or current_requested) and not report_claim
                         and (not typed_recovery or decision_claim or has_clock_claim))
        if needs_current:
            current = [(bot_id, symbol, at) for bot_id, symbol, at in current_decisions
                       if not ids or bot_id in ids]
            named_current = [(bot_id, symbol, at) for bot_id, symbol, at in current
                             if symbol and re.search(rf"\b{re.escape(symbol)}\b", clause, re.I)]
            relevant = named_current or current
            if not relevant:
                observe_bot("current_bot_decision_no_candidate", clause, compared=False)
                return False
        following = clause[subject.end():]
        # A combined "exitbeslissing en USD-koers" clock names two different
        # events. Do not let the price-word skip below silently bless it as a
        # decision clock; the typed answer builder can state the quote source
        # and decision separately when both are verified.
        combined_price = re.search(
            r"\ben\s+(?:de\s+)?(?:(?:EUR|USD|USDT)[- ]?koers\s+van|uitvoeringskoers)\b",
            following, re.I,
        )
        dated_claims = list(_DATED_MOMENT.finditer(following))
        bare_claims = [clock for clock in _ZONED_CLOCK.finditer(following)
                       if not any(date.start() <= clock.start() and clock.end() <= date.end()
                                  for date in dated_claims)]
        if combined_price and historical_question:
            # Two separately stated times are valid only when this owner's
            # selected dossier proves one decision and one price observation.
            # A single shared clock (or an untyped/bare clock) cannot prove
            # which event the model meant.
            if (historical_decision is None or len(dated_claims) != 2 or bare_claims):
                return False
            execution = "uitvoeringskoers" in combined_price.group(0).lower()
            quote_key = "execution_source_price_at" if execution else "source_price_at"
            price_key = "execution_source_price" if execution else "source_price"
            quote_rows = {}
            for item in evidence:
                if (item.get("scope") != "read_review_history" or item.get("status") != "completed"
                        or not isinstance(item.get("data"), dict)):
                    continue
                for row in item["data"].get("closed_trades") or []:
                    if (not isinstance(row, dict) or type(row.get("review_id")) is not int
                            or row.get("bot_id") != historical_decision[0]
                            or str(row.get("symbol") or "").upper() != historical_decision[1]
                            or _utc(row.get("paper_exit_decision_at")) != historical_decision[2]
                            or not isinstance(row.get("paper_exit_evidence"), dict)):
                        continue
                    facts = row["paper_exit_evidence"]
                    currency_key = ("execution_source_price_currency" if execution
                                    else "source_price_currency")
                    candidate = (_utc(facts.get(quote_key)),
                                 str(facts.get(currency_key) or "").upper(),
                                 str(facts.get(price_key) or ""))
                    if (row["review_id"] in quote_rows
                            and quote_rows[row["review_id"]] != candidate):
                        return False
                    quote_rows[row["review_id"]] = candidate
            if len(quote_rows) != 1:
                return False
            quote_at, currency, raw_price = next(iter(quote_rows.values()))
            if quote_at is None or currency not in {"EUR", "USD", "USDT"}:
                return False
            if not execution:
                price_claim = re.search(
                    r"\b(EUR|USD|USDT)[- ]?koers\s+van\s+(\d+(?:[.,]\d+)?)\b",
                    following, re.I,
                )
                try:
                    if (price_claim is None or price_claim.group(1).upper() != currency
                            or Decimal(price_claim.group(2).replace(",", ".")) != Decimal(raw_price)):
                        return False
                except (InvalidOperation, ValueError):
                    return False
            claims = [_claimed_moment(moment.group(0)) for moment in dated_claims]
            if (any(claim is None for claim in claims)
                    or not _same_moment(claims[0], quote_at)
                    or not _same_moment(claims[1], historical_decision[2])):
                return False
        dated = dated_claims
        if dated:
            for match in dated:
                if re.search(r"\b(?:indicator\w*|koers\w*|prijs\w*|portfolio|portefeuille|"
                             r"rapport\w*|score\w*)\b", following[:match.start()], re.I):
                    continue
                claim = _claimed_moment(match.group(0))
                if (claim and re.search(r"\b(?:geen|no|nicht|none)\b", clause[:match.start() + subject.end()], re.I)
                        and not re.search(r"\b(?:geen|no|nicht)\s+(?:nieuwe?|actuele?|latest|current)\b",
                                          clause[:match.start() + subject.end()], re.I)
                        and any(_same_moment(claim, at) for _, _, at in relevant)):
                    return False
                if claim and any(_same_moment(claim, at) for _, _, at in relevant):
                    continue
                if invalid.search(following[match.end():match.end() + 55]):
                    continue
                observe_bot("bot_decision_dated_clock_mismatch", match.group(0),
                    compared=claim is not None and bool(relevant),
                    candidates=lambda: (at for _, _, at in relevant))
                return False
        else:
            for match in _ZONED_CLOCK.finditer(following):
                if re.search(r"\b(?:indicator\w*|koers\w*|prijs\w*|portfolio|portefeuille|"
                             r"rapport\w*|score\w*)\b", following[:match.start()], re.I):
                    continue
                clock = re.match(r"(?P<hour>\d{1,2}):(?P<minute>\d{2})"
                                 r"(?::(?P<second>\d{2}))?\s*(?P<zone>UTC|CET|CEST)",
                                 match.group(0), re.I)
                if clock is None:
                    continue
                if (re.search(r"\b(?:geen|no|nicht|none)\b", clause[:match.start() + subject.end()], re.I)
                        and not re.search(r"\b(?:geen|no|nicht)\s+(?:nieuwe?|actuele?|latest|current)\b",
                                          clause[:match.start() + subject.end()], re.I)
                        and any(
                            local.hour == int(clock["hour"]) and local.minute == int(clock["minute"])
                            and (clock["second"] is None or local.second == int(clock["second"]))
                            and local.tzname() == clock["zone"].upper()
                            for _, _, at in relevant
                            for local in (at if clock["zone"].upper() == "UTC" else at.astimezone(_AMSTERDAM),)
                        )):
                    return False
                if any(
                    local.hour == int(clock["hour"]) and local.minute == int(clock["minute"])
                    and (clock["second"] is None or local.second == int(clock["second"]))
                    and local.tzname() == clock["zone"].upper()
                    for _, _, at in relevant
                    for local in (at if clock["zone"].upper() == "UTC" else at.astimezone(_AMSTERDAM),)
                ):
                    continue
                if invalid.search(following[match.end():match.end() + 55]):
                    continue
                observe_bot("bot_decision_bare_clock_mismatch", match.group(0),
                    compared=bool(relevant), candidates=lambda: (at for _, _, at in relevant))
                return False
    return True


def source_moment_repair_facts(evidence: tuple[dict[str, Any], ...]) -> list[dict[str, str]]:
    """Give a read-only answer retry the exact, source-scoped clock facts.

    The verifier still decides whether a claim is valid. This projection only
    includes observed instants, never prices, portfolio balances or identities.
    """
    moments: dict[tuple[str, str], datetime] = {}
    for item in evidence:
        if item.get("status") != "completed" or not isinstance(item.get("data"), dict):
            continue
        data = item["data"]
        scope = str(item.get("scope") or "")
        if scope in {"read_asset_scores", "read_setup_market_matches"}:
            label = str(data.get("pair") or data.get("symbol") or "score")
            context = score_temporality(data, item.get("checked_at"))
            value = context.get("oldest_indicator_source_observed_at")
            kind = "oldest_score_indicator_source_not_read_time"
        elif scope == "read_market_snapshot":
            symbol = str(data.get("symbol") or "").upper()
            quote = str(data.get("quote_currency") or "").upper()
            if not symbol or not quote or data.get("price") is None:
                continue
            label = f"{symbol}/{quote}"
            value = data.get("source_observed_at_utc") or data.get("source_observed_at") or data.get("as_of")
            kind = "quote_source"
        elif scope == "read_portfolio":
            label, value, kind = "portfolio", data.get("read_at"), "read_time"
        elif scope == "read_bot_status":
            label, value, kind = str(data.get("bot_id") or "bot"), data.get("read_at"), "bot_status_read_time"
        elif scope == "read_latest_report":
            label, value, kind = "report", data.get("generated_at"), "generation_time"
            snapshot = data.get("score_source_snapshot")
            report = snapshot.get("report_v2") if isinstance(snapshot, dict) else None
            automation = report.get("automation") if isinstance(report, dict) else None
            for bot in automation.get("bots", []) if isinstance(automation, dict) else []:
                if not isinstance(bot, dict):
                    continue
                decision = bot.get("latest_decision")
                observed = _utc(decision.get("at")) if isinstance(decision, dict) else None
                if observed:
                    bot_label = str(bot.get("bot_id") or bot.get("bot_name") or bot.get("symbol") or "bot")
                    moments[("report_bot_decision", bot_label)] = observed
            for asset in snapshot.get("assets", []) if isinstance(snapshot, dict) else []:
                if not isinstance(asset, dict):
                    continue
                market = asset.get("market_snapshot")
                report_observed = _utc(market.get("as_of")) if isinstance(market, dict) else None
                pair = str(asset.get("pair") or asset.get("display_symbol") or "").upper()
                if report_observed and pair:
                    key = ("report_quote_source", pair)
                    moments[key] = max(report_observed, moments.get(key, report_observed))
        elif scope == "read_review_history":
            for row in data.get("latest_bot_decisions") or []:
                if not isinstance(row, dict):
                    continue
                observed = _utc(row.get("decision_at"))
                if observed:
                    bot_label = str(row.get("bot_id") or row.get("bot_name") or row.get("symbol") or "bot")
                    moments[("current_bot_decision", bot_label)] = observed
            continue
        else:
            continue
        observed = _utc(value)
        if observed is None:
            continue
        key = (kind, label)
        moments[key] = max(observed, moments.get(key, observed))
    facts = []
    for (kind, label), observed in list(moments.items())[:16]:
        facts.append({
            "kind": kind, "source": label,
            "utc": observed.isoformat(timespec="seconds"),
            "amsterdam": observed.astimezone(_AMSTERDAM).isoformat(timespec="seconds"),
        })
    return facts


def complete_requested_bot_status_read_time(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str,
    user_time_zone: str | None,
) -> str:
    """Include the separately requested status read clock, using its own typed read."""
    if not (re.search(r"\bbotstatus\b", question, re.I)
            and re.search(r"\bbronmomenten?\b", question, re.I)):
        return answer
    status_clauses = [part[match.start():]
                      for part in re.split(r"(?<=[.!?])\s+|\n+|;\s*", answer)
                      for match in [re.search(r"\bbotstatus\b", part, re.I)] if match]
    status_clock = re.compile(
        r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:UTC|CET|CEST|[A-Za-z_]+/[A-Za-z_]+)\b", re.I,
    )
    status_clauses = [re.split(r"\b(?:bot)?besluit\b|\bbeslissing\b|\bHold\b", part,
                               maxsplit=1, flags=re.I)[0]
                      for part in status_clauses]
    # A shared "botstatus en Paper-portefeuille" clock does not show the two
    # independently read source moments. State the bot read separately.
    standalone_clock = any(
        status_clock.search(part)
        and not re.search(r"\b(?:portefeuille|portfolio|botkas|paper[- ]kas)\b", part, re.I)
        for part in status_clauses
    )
    if not status_clauses or standalone_clock:
        return answer
    reads = [
        (item["data"].get("bot_id"), str(item.get("asset") or "").upper(),
         observed, {key: value for key, value in item["data"].items() if key != "read_at"})
        for item in evidence
        if item.get("scope") == "read_bot_status" and item.get("status") == "completed"
        and isinstance(item.get("data"), dict)
        if (observed := _utc(item["data"].get("read_at"))) is not None
    ]
    # A single response can reread the same bot while gathering decision and
    # portfolio facts. Only a different bot/asset makes the source ambiguous.
    if (not reads or len({(bot_id, asset) for bot_id, asset, _, _ in reads}) != 1
            or any(row[3] != reads[0][3] for row in reads[1:])):
        return answer
    bot_id, asset, read_at, _ = max(reads, key=lambda row: row[2])
    named_ids = {int(match.group(1)) for value in (question, answer)
                 for match in re.finditer(r"\bbot\s*#?\s*(\d+)\b", value, re.I)}
    if len(named_ids) > 1 or (named_ids and bot_id != next(iter(named_ids))):
        return answer
    named_assets = mentioned_catalog_symbols(f"{question}\n{answer}")
    if len(named_assets) > 1 or (named_assets and asset != next(iter(named_assets))):
        return answer
    try:
        zone = ZoneInfo(user_time_zone or "UTC")
    except (KeyError, ValueError):
        zone = timezone.utc
    local = read_at.astimezone(zone)
    # Keep the user's IANA zone explicit when its abbreviation is ambiguous.
    zone_label = local.tzname() if isinstance(zone, ZoneInfo) and zone.key == "Europe/Amsterdam" else (
        zone.key if isinstance(zone, ZoneInfo) else "UTC"
    )
    month_names = ("januari", "februari", "maart", "april", "mei", "juni", "juli",
                   "augustus", "september", "oktober", "november", "december")
    moment = f"{local.day} {month_names[local.month - 1]} {local.year} om {local:%H:%M:%S} {zone_label}"
    return f"{answer.rstrip()}\n- Botstatus opnieuw gelezen: {moment}."


def _score_instant(value: Any) -> datetime | None:
    """New snapshot attestations require an explicit zone, unlike old DB clocks."""
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(timezone.utc) if parsed.tzinfo is not None else None


def score_temporality(data: dict[str, Any], checked_at: Any) -> dict[str, Any]:
    """Describe a score snapshot without replacing its source clock with a read.

    Component eligibility is decided by the existing source-specific scorer.
    An old monthly source can still be eligible; this is not a new age policy.
    """
    checked = _score_instant(checked_at)
    observed = _score_instant(data.get("oldest_indicator_source_observed_at"))
    if observed is None:
        # Setup matches carry source moments per component. Never substitute
        # the report date, quote clock or an unscored indicator observation.
        values = [values for indicators in (data.get("indicator_evidence") or {}).values()
                  if isinstance(indicators, dict) for values in indicators.values()
                  if isinstance(values, dict) and values.get("score") is not None]
        instants = [_score_instant(values.get("source_observed_at")) for values in values]
        if values and all(at is not None for at in instants):
            observed = min(instants)
    statuses = data.get("component_source_status") or {}
    complete = all(statuses.get(key) == "fresh" for key in (
        "market_score", "macro_score", "technical_score"))
    policy = ("available" if complete and data.get("source_status") == "available"
              else "unavailable" if data.get("source_status") not in {None, "available"}
              or any(value != "fresh" for value in statuses.values()) else "unknown")
    scored_values = [value for indicators in (data.get("indicator_evidence") or {}).values()
                     if isinstance(indicators, dict) for value in indicators.values()
                     if isinstance(value, dict) and value.get("score") is not None]
    scored_clocks = [_score_instant(value.get("source_observed_at")) for value in scored_values]
    valid_clock = (checked is not None and observed is not None and observed <= checked
                   and all(at is not None and at <= checked for at in scored_clocks)
                   and (not scored_clocks or observed == min(scored_clocks)))
    return {
        "kind": "last_available_snapshot",
        "report_date": str(data.get("as_of")) if data.get("as_of") else None,
        "checked_at": checked.isoformat(timespec="seconds") if checked else None,
        "oldest_indicator_source_observed_at": observed.isoformat(timespec="seconds") if observed else None,
        "policy_status": policy,
        "source_clock_valid": valid_clock,
        "read_time_is_not_source_time": True,
    }


_SCORE_NOUN = r"(?:benchmark(?:score)?(?:componenten|onderdelen)?|score(?:meting|componenten|onderdelen|bron(?:nen)?|s)?|Bewertung|Scorekomponenten)"
_SCORE_SOURCE_ALIAS = r"(?:bronwaarnemingen|indicatorbron(?:nen)?|indicatorwaarnemingen|indicatorgegevens|(?:onderliggende\s+)?indicatoren|onderliggende\s+metingen|metingen\s+eronder|(?:onderliggende\s+)?(?:benchmark)?score(?:bron(?:nen)?|meting(?:en)?|waarneming(?:en)?))"
_SCORE_TIME_SUBJECT = rf"(?:{_SCORE_NOUN}|{_SCORE_SOURCE_ALIAS}|(?:component|deel)(?:scores?|bronnen))"
_SCORE_CURRENT = re.compile(
    rf"\b(?:actue(?:el|le)|huidige|verse?|recent(?:e)?|current|fresh|live|aktuell\w*|frisch\w*)\s+"
    rf"(?:(?:geverifieerde|verified|verified current)\s+)?(?:[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)[- ]+)?{_SCORE_TIME_SUBJECT}\b|"
    rf"\b{_SCORE_TIME_SUBJECT}\b[^.!?\n;]{{0,100}}\b(?:actueel|vers|fresh|current|aktuell|frisch)\b",
    re.I,
)


def score_evidence_for_followup(current: tuple[dict[str, Any], ...], previous: dict | None) -> tuple[dict[str, Any], ...]:
    """Retain source clocks for an already owner-bound prior turn, not new facts."""
    from backend.services.finn_v2_verified_turn_context import project_verified_turn
    def identity(item):
        data = item.get("data") or {}
        return data.get("symbol"), data.get("quote_currency"), data.get("market_id")
    scores = tuple(item for item in current if item.get("scope") in {
        "read_asset_scores", "read_setup_market_matches"} and item.get("status") == "completed")
    refreshed = {identity(item) for item in scores}
    # Callers receive previous from the owner/conversation-scoped runtime
    # repository, never a request body or a provider cursor. Do not recover
    # failed/cancelled turns as prior verified source evidence.
    prior = (project_verified_turn(previous) if (previous or {}).get("terminal_status")
             in {"completed", "clarification_required"} else None)
    return scores + tuple(item for item in (prior or {}).get("evidence", [])
                          if item.get("scope") in {"read_asset_scores", "read_setup_market_matches"}
                          and identity(item) not in refreshed
                          and isinstance(item.get("data"), dict)
                          and type(item["data"].get("benchmark_score")) in {int, float}
                          and 0 <= item["data"]["benchmark_score"] <= 100)


def score_positive_pair_mentions(value: str) -> set[tuple[str, str]]:
    """For score provenance, a later direct exclusion supersedes an old mention."""
    from backend.services.asset_catalog_service import positive_trading_pair_mentions
    text = str(value or "")
    # The general mention parser also accepts ratios such as 50/100.
    # Score scales are not instruments and cannot make a labelled source ambiguous.
    pairs = {(base, quote) for base, quote in positive_trading_pair_mentions(text)
             if re.fullmatch(r"[A-Z0-9]*[A-Z][A-Z0-9]*", base)}
    for match in re.finditer(r"\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b", text, re.I):
        pair = match[1].upper(), match[2].upper()
        if re.search(r"\b(?:niet|not|geen|kein\w*|zonder|without|ohne)\s*$", text[:match.start()], re.I):
            pairs.discard(pair)
        else:
            pairs.add(pair)
    return pairs


def score_claim_contexts(text: str, value: float, pair: tuple[str, str], *, ambiguous: bool = False, assertion_only: bool = False) -> list[str] | None:
    """One numeric/pair parser for score verification and source completion."""
    from backend.services.finn_v2_coach_evidence_plan import SCORE_INSPECTION_VERBS
    positive_trading_pair_mentions = score_positive_pair_mentions
    plain = text.replace("*", "").replace("`", "")
    named_pairs = positive_trading_pair_mentions(plain)
    raw_pairs = {(a.upper(), b.upper()) for a, b in re.findall(
        r"\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b", plain, re.I)}
    if raw_pairs and not named_pairs:
        return []
    sentences = re.split(r"(?<=[.!?])\s+|\n+", plain)
    sentences = [(sentences[index-1] + " " + sentence)
                 if index and re.search(rf"\b{_SCORE_NOUN}\b", sentences[index-1], re.I)
                 and sentences[index-1].rstrip().endswith(":") else sentence
                 for index, sentence in enumerate(sentences)]
    contexts = []
    for index, sentence in enumerate(sentences):
        if not re.search(rf"\b{_SCORE_NOUN}\b", sentence, re.I):
            continue
        for number in re.finditer(r"(?<![\d.,])\d+(?:[.,]\d+)?(?!\d|[.,]\d)", sentence):
            try:
                if Decimal(number.group(0).replace(",", ".")) != Decimal(str(value)):
                    continue
            except InvalidOperation:
                continue
            # Source clocks and dates are never benchmark values, including
            # while attributing source claims across two quoted markets.
            if any(span.start() <= number.start() and number.end() <= span.end()
                   for pattern in (_DATED_MOMENT, _REPORT_CLOCK, _DATE_ONLY,
                                   re.compile(r"\b\d{1,2}[-/]\d{1,2}[-/]20\d{2}\b"))
                   for span in pattern.finditer(sentence)):
                continue
            if assertion_only:
                before, after = sentence[:number.start()], sentence[number.end():]
                if re.search(r"\b(?:(?:bij|als)\s+(?:een\s+)?hypothetische\s+"
                             r"(?:benchmark(?:score)?|score)\s+(?:van\s+)?|"
                             r"(?:elke|iedere)\s+hypothetische\s+(?:benchmark(?:score)?|score)\s+vanaf\s+)$", before, re.I):
                    # This occurrence is explicitly a scenario point, not a
                    # measured score. Later current assertions remain checked
                    # independently; the plan-condition guard proves its fit.
                    continue
                if (re.search(rf"\b(?:{SCORE_INSPECTION_VERBS})\b[^;.!?]{{0,140}}\b(?:of|whether|ob)\b", before, re.I)
                        and re.search(r"\b(?:benchmark(?:score)?|score)\s+"
                                      r"(?:(?:nog|steeds|nu|dan|opnieuw)\s+)*"
                                      r"(?:minstens|hoogstens|maximaal|ten\s+minste|ten\s+hoogste)\s*$", before, re.I)):
                    # A numeric limit in an explicit inspection request is not
                    # a measured score; later finite assertions are not waived.
                    continue
                if re.search(r"\b(?:niet|geen|not|no|nicht|kein)(?:\s+(?:meer|langer|longer))?\s*$", before, re.I):
                    continue
                score_words = list(re.finditer(rf"\b{_SCORE_NOUN}\b", before, re.I))
                if not score_words:
                    if not re.match(r"\s+(?:is|was|als|as)\s+(?:(?:de|the|je|your|a|an)\s+)?(?:(?:actuele|current)\s+)?(?:benchmark(?:score)?|score)\b", after, re.I):
                        continue
                else:
                    word = score_words[-1]
                    tail = before[word.end():]
                    current_tail = re.search(r"\b(?:nu|now|vandaag|today)\s*(?:(?:is|staat|=)\s*)?$", tail, re.I)
                    if (not word.group(0).lower().startswith("benchmark") and re.search(
                            r"\b(?:macro|markt|market|technisch\w*|technical|rsi|macd|component|indicator|deel)[ -]*$",
                            before[:word.start()], re.I)):
                        continue
                    if re.search(r"\b(?:kas|cash|prijs|koers|price|cost|kosten|kostprijs|budget|bedrag|amount|"
                                 r"weging|weight|macro|markt|market|technisch\w*|technical|deelscores|componenten)\b|€", tail, re.I):
                        continue
                    if (re.search(r"\d|/\s*$", tail) and not current_tail):
                        continue
                    if (re.search(r"\b(?:eerder|voorheen|historisch\w*|previously|earlier|historical)\b", before, re.I)
                            and not current_tail):
                        continue
                    if (re.search(r"\bwas\b", tail, re.I) and re.search(r"\b(?:nu|now)\b", after, re.I)):
                        continue
                # Only a stated plan condition can make a numeric range a
                # saved bound; a claimed measured interval still needs proof.
                condition_prefix = re.split(r";|,\s+|\b(?:maar|but|en|and|terwijl|while)\b", before, flags=re.I)[-1]
                saved_bound = bool(re.search(
                    r"\b(?:vraagt|vereist|verlangt|requires?|minimum|maxim(?:um|aal)|"
                    r"ondergrens|bovengrens|koopgrens|drempel|threshold|voorwaarde\w*|"
                    rf"scoreband|bandbreedte|toets)\b|\b(?:{SCORE_INSPECTION_VERBS})\b[^;.!?]*\b(?:of|whether|ob)\b|\b(?:setup|plan)\b[^;.!?]*\b(?:staat|geldt)\b",
                    condition_prefix, re.I))
                # A saved "between X and Y" band is not an observed score.
                if saved_bound and (re.search(r"\b(?:tussen|between)\s*$", before, re.I)
                        and re.match(r"\s+(?:en|and)\s+\d", after, re.I)
                        or re.search(r"\b(?:tussen|between)\s+\d+(?:[.,]\d+)?\s+(?:en|and)\s*$", before, re.I)):
                    continue
                # Saved bounds are conditions, not observations of a score.
                if saved_bound and (re.search(r"\d\s*(?:[–—-]|tot|to)\s*$", before, re.I)
                        or re.match(r"\s*(?:[–—-]|tot|to)\s*\d", after, re.I)):
                    continue
                condition = re.split(r";|,\s+|\b(?:maar|but|en|and|terwijl|while)\b", before, flags=re.I)[-1]
                if re.search(r"\b(?:vraagt|vereist|verlangt|requires?|minimum|maxim(?:um|aal)|"
                             r"ondergrens|bovengrens|koopgrens|drempel|threshold)\b"
                             r"(?:(?!\b(?:is|was|bedraagt|gelezen|measured|available)\b)[^;.!?]){0,80}$", condition, re.I):
                    continue
            clause = sentence[:number.start()].rsplit(";", 1)[-1]
            raw_preceding = list(re.finditer(r"\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b", clause, re.I))
            if raw_preceding and re.search(r"\b(?:niet|geen|not|no|nicht)\s*$",
                                           clause[:raw_preceding[-1].start()], re.I):
                continue
            positive_before = positive_trading_pair_mentions(clause)
            preceding = [match for match in re.finditer(r"\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b",
                                         clause, re.I)
                         if (match[1].upper(), match[2].upper()) in positive_before
                         and not re.search(r"\b(?:niet|geen|not|no|nicht)\s*$", clause[:match.start()], re.I)]
            selected = ((preceding[-1][1].upper(), preceding[-1][2].upper())
                        if preceding else next(iter(named_pairs)) if len(named_pairs) == 1 else None)
            if selected is not None and selected != pair:
                continue
            if selected is None and (ambiguous or len(named_pairs) > 1):
                return None
            following = sentences[index+1] if index+1 < len(sentences) else ""
            next_pairs = positive_trading_pair_mentions(following)
            contexts.append(plain if len(named_pairs) <= 1 else sentence + (
                " " + following if following and (not next_pairs or next_pairs == {pair}) else ""))
    return contexts


def requested_score_pair_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str | None = None,
) -> bool:
    """An unlabelled score answers the requested pair, never the page pair."""
    pairs = score_positive_pair_mentions(question or "")
    if len(pairs) != 1:
        return True
    pair = next(iter(pairs))
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    selected = exact_pair_read_evidence(evidence, pair[0], question or "") or ()
    def score_row(row):
        data = row.get("data") or {}
        return (row.get("status") == "completed" and row.get("scope") in {
            "read_asset_scores", "read_setup_market_matches"} and isinstance(data, dict)
            and type(data.get("benchmark_score")) in {int, float}
            and 0 <= data["benchmark_score"] <= 100)
    values = {row["data"]["benchmark_score"] for row in selected if score_row(row)}
    # History words about a plan do not exempt a current score assertion.
    # Genuine historical score clauses are excluded by score_claim_contexts.
    plain = answer.replace("*", "").replace("`", "")
    claimed_values = {float(match[0].replace(",", ".")) for match in re.finditer(
        r"(?<![\d.,])\d+(?:[.,]\d+)?(?!\d|[.,]\d)", plain)}
    for value in claimed_values:
        contexts = score_claim_contexts(plain, value, pair, assertion_only=True)
        if (contexts is None or contexts) and value not in values:
            return False
    other_asserted = False
    for row in evidence:
        if not score_row(row):
            continue
        value = row["data"]["benchmark_score"]
        if row not in selected and value not in values:
            contexts = score_claim_contexts(answer, value, pair, assertion_only=True)
            if contexts is None or contexts:
                return False
        data = row["data"]
        source_pair = str(data.get("symbol") or "").upper(), str(data.get("quote_currency") or "").upper()
        if source_pair != pair and score_claim_contexts(answer, value, source_pair,
                                                       ambiguous=True, assertion_only=True):
            other_asserted = True
    if other_asserted:
        target_asserted = any(score_claim_contexts(answer, value, pair,
            ambiguous=True, assertion_only=True) for value in values)
        missing_target = any(
            pair in score_positive_pair_mentions(clause)
            and re.search(r"\b(?:benchmark(?:score)?|score|scorebron)\b", clause, re.I)
            and re.search(r"\b(?:onbekend|ontbreekt|unavailable|unknown|"
                          r"geen\s+(?:verifieerbare\s+)?(?:score|benchmark|scorebron)|"
                          r"niet\s+(?:geverifieerd|beschikbaar|uitgelezen))\b", clause, re.I)
            for clause in re.split(r"(?<=[.!?])\s+|\n+|;|\b(?:maar|but)\b", answer, flags=re.I))
        if not target_asserted and not missing_target:
            return False
    return True


def score_snapshot_claims_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, diagnostics: list[str] | None = None,
    observation_stage: str = "source_check",
) -> bool:
    """A daily eligible snapshot is not a newly observed live score.

    This is a hard provenance check, shared by model answers and typed recovery.
    It never uses the model's own prose to select another pair's source.
    """
    def reject(reason, *, compared=None, details_factory=None):
        if diagnostics is not None:
            diagnostics.append(reason)
        from backend.services.finn_live_diagnostic_sdk import observe_source_moment
        observe_source_moment(stage=observation_stage, rule=reason, outcome="reject",
            answer=answer, temporal_comparison_performed=compared,
            details_factory=details_factory)
        return False

    rows = [item for item in evidence
            if item.get("scope") in {"read_asset_scores", "read_setup_market_matches"}
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    distinct = {}
    for item in rows:
        data = item["data"]
        context = item.get("score_temporality") or {}
        key = (data.get("symbol"), data.get("quote_currency"), data.get("market_id"),
               data.get("benchmark_score"), context.get("oldest_indicator_source_observed_at"),
               context.get("policy_status"), context.get("source_clock_valid"))
        distinct.setdefault(key, item)
    rows = list(distinct.values())
    if not rows:
        return True
    plain = answer.replace("*", "").replace("`", "")
    score_subject = False
    for sentence in re.split(r"(?<=[.!?])\s+|\n+|;\s*", plain):
        # A following "that source" still qualifies the score snapshot. A
        # separately named quote/report/portfolio source resets that pointer.
        # This is validation text only: never rewrite the delivered answer.
        if re.search(rf"\b{_SCORE_TIME_SUBJECT}\b", sentence, re.I):
            score_subject = True
        elif re.search(r"\b(?:koers\w*|quote|prijs\w*|portefeuille\w*|portfolio|rapport\w*|report|kas|cash|botbesluit|order\w*)\b", sentence, re.I):
            score_subject = False
        if score_subject:
            sentence = re.sub(r"\b(?:die|deze|dit|dat|de|this|that|the|diese\w*)\s+"
                              r"(?:bron(?:nen)?|meting|waarneming|snapshot|source|measurement|observation)\b",
                              "scorebron", sentence, flags=re.I)
        if score_subject:
            # "The three parts" after a score is still its source snapshot,
            # not evidence that each component was newly measured. A named
            # quote/report/account subject above resets this pointer.
            sentence = re.sub(r"\b(?:de|die|deze|alle|the|these|all)\s+"
                              r"(?:(?:drie|3|three)\s+)?(?:onderdelen|componenten|components|parts|"
                              r"bron(?:nen)?|meting(?:en)?|waarneming(?:en)?|sources?|measurements?|observations?)\b",
                              "scorebron", sentence, flags=re.I)
            # A bare quantified continuation has the same source subject.
            # Require a following predicate; an explicitly named different
            # subject must not be rewritten into a score claim.
            sentence = re.sub(r"\b(?:alle\s+(?:drie|3)|all\s+(?:three|3))\b"
                              r"(?=\s+(?:zijn|waren|worden|are|were)\b)",
                              "scorebronnen", sentence, flags=re.I)
        for claim in _SCORE_CURRENT.finditer(sentence):
            prefix = sentence[max(0, claim.start()-100):claim.start()]
            # Preparatory checks, missing-current explanations and hypothetical
            # questions do not assert that a current observation was read.
            if re.search(r"\b(?:geen|niet|no|not|keine?|nicht)\b[^.!?;]{0,80}$", prefix, re.I):
                continue
            if re.search(r"\b(?:controleer|herbereken|wacht op|check|recalculate|prüfe|berechne)\b[^.!?;]{0,80}$", prefix, re.I):
                continue
            # A requested future check is not an assertion that a current
            # observation already exists. Bind the infinitive directly to
            # the preceding adjective+score subject; never exempt a finite
            # assertion such as "the current score is 50" elsewhere.
            infinitive = re.match(
                r"\s+(?:(?:opnieuw|erneut)\s+)?(?:te\s+(?:controleren|herberekenen|vergelijken)|"
                r"to\s+(?:(?:be\s+)?(?:checked|rechecked|recalculated|verified)|check|recheck|recalculate)|"
                r"zu\s+(?:prüfen|überprüfen|berechnen))\b", sentence[claim.end():], re.I)
            preparatory_prefix = re.fullmatch(
                r"\s*(?:de\s+(?:praktische\s+)?volgende\s+stap\s+is\s+(?:(?:dus|eerst|om)\s+)*de|"
                r"het\s+gaat\s+erom\s+de|the\s+next\s+step\s+is\s+(?:for\s+)?the|"
                r"die\s+nächste\s+aufgabe\s+ist,?\s+den)\s*", prefix, re.I)
            if (re.match(r"^(?:actue(?:el|le)|huidige|verse?|recent(?:e)?|current|fresh|live|aktuell\w*|frisch\w*)\b",
                         claim.group(0), re.I) and infinitive and preparatory_prefix
                    and not re.search(r"\b(?:is|zijn|was|waren|heeft|hebben|blijkt|bedraagt|toont|meldt|leest|"
                                      r"are|has|have|were|reads|shows|ist|sind|war|kreeg|kregen|leverde\w*|bevestigde\w*|"
                                      r"zojuist|daarnet|inmiddels|just|soeben|received|yielded|confirmed|ergab|bestätigte)\b",
                                      sentence[claim.end()+infinitive.end():], re.I)):
                continue
            suffix = sentence[claim.start():]
            if re.search(r"\b(?:niet\s+(?:als\s+)?(?:bewezen|bekend|geverifieerd|beschikbaar|actueel|vers)|"
                         r"not\s+(?:as\s+)?(?:proven|known|verified|available|current|fresh)|nicht\s+(?:belegt|bekannt|verfügbar))\b", suffix, re.I):
                continue
            if (re.match(r"^\s*(?:is|zijn|wat|welke|hoe|voldoet|wil je|kun je|does|would|which|how|ist|sind|wie|welche)\b",
                         sentence, re.I) and sentence.rstrip().endswith("?")) or re.search(r"\b(?:als|if|wenn)\b", prefix, re.I):
                continue
            return reject("score_snapshot_promoted_to_current")
    for item in rows:
        data = item["data"]
        pair = (str(data.get("symbol") or "").upper(), str(data.get("quote_currency") or "").upper())
        context = item.get("score_temporality")
        if not isinstance(context, dict):
            continue  # Older stored evidence has no new source attestation.
        value = data.get("benchmark_score")
        if type(value) not in {int, float}:
            continue
        claim_contexts = score_claim_contexts(plain, value, pair, ambiguous=len(rows) > 1)
        if claim_contexts is None:
            return reject("score_source_pair_ambiguous")
        if not claim_contexts:
            continue
        if context.get("policy_status") != "available":
            return reject("score_source_policy_unavailable")
        expected = _utc(context.get("oldest_indicator_source_observed_at"))
        if context.get("source_clock_valid") is not True or expected is None:
            return reject("score_source_clock_unknown",
                details_factory=lambda: {"sources": (_observed_clock_source(
                    scope=item.get("scope") or "unknown",
                    field="score_temporality.oldest_indicator_source_observed_at",
                    raw=context.get("oldest_indicator_source_observed_at"), compared=expected,
                    provenance="score_temporality", evidence_ordinal=next(
                        (i for i, row in enumerate(evidence) if row is item), None)),)},
                compared=False)
        for text in claim_contexts:
            # A correct oldest-source tail cannot validate a differently zoned
            # component observation elsewhere in the same score explanation.
            component_clocks = {
                name: {_utc(value.get("source_observed_at")) for value in component.values()
                       if isinstance(value, dict) and value.get("score") is not None}
                for name, component in (data.get("indicator_evidence") or {}).items()
                if isinstance(component, dict)
            }
            for clocks in component_clocks.values():
                clocks.discard(None)
            # A correct oldest-source footer cannot validate a separately
            # asserted basis timestamp in the score sentence. "Based on
            # measurements" describes contributing observations, not the
            # report/read clock or all components at one shared instant.
            basis_clocks = {expected}
            basis_clocks.update(at for clocks in component_clocks.values() for at in clocks)
            for basis in re.finditer(
                r"\b(?:gebaseerd\s+op|op\s+basis\s+van|based\s+on)\s+"
                r"(?:de\s+)?(?:metingen|waarnemingen|measurements|observations)\b", text, re.I,
            ):
                clause = re.split(r"(?<=[.!?])\s+|\n+|;", text[basis.end():], maxsplit=1)[0]
                dated = list(_DATED_MOMENT.finditer(clause))
                if any(not (claimed := _claimed_moment(m.group(0)))
                       or not any(_same_moment(claimed, at) for at in basis_clocks) for m in dated):
                    return reject("score_measurement_basis_clock_mismatch")
                for clock in _REPORT_CLOCK.finditer(clause):
                    if any(m.start() <= clock.start() and clock.end() <= m.end() for m in dated):
                        continue
                    zone = clock["zone"].upper()
                    if not any((local := at if zone == "UTC" else at.astimezone(_AMSTERDAM)).tzname() == zone
                               and local.hour == int(clock["hour"]) and local.minute == int(clock["minute"])
                               and (clock["second"] is None or local.second == int(clock["second"]))
                               for at in basis_clocks):
                        return reject("score_measurement_basis_clock_mismatch")
            source_alias = _SCORE_SOURCE_ALIAS
            source_subject = rf"(?:(?:de|the)\s+)?(?:{source_alias}|scores?|benchmark|macro|markt|market|technisch\w*|technical)\b"
            # Validate component/source statements independently from an
            # oldest-source statement, even when joined in one sentence.
            # A correct oldest-source suffix must not mask another clock.
            clauses = re.split(
                rf"(?<=[.!?])\s+|\n+|;|(?=\b{OLDEST_SCORE_SOURCE_MARKER}\b)|"
                rf"\s+(?:en|and)\s+(?={source_subject})|,\s*(?={source_subject})",
                text, flags=re.I,
            )
            for clause in clauses:
                if not (re.search(rf"\b(?:scores?|benchmark|macro|markt|market|technisch\w*|technical|{source_alias})\b", clause, re.I)
                        and re.search(rf"\b(?:gemeten|waargenomen|measured|observed|(?:indicator)?bron(?:nen)?|"
                                      rf"{source_alias})\b", clause, re.I)
                        and not re.search(OLDEST_SCORE_SOURCE_MARKER, clause, re.I)):
                    continue
                # A compact time range does not independently bind both
                # endpoints to component observations. Use the typed summary
                # instead of blessing the range through its last clock only.
                if re.search(r"\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:[–—-]|tot|to|en|and)\s*"
                             r"\d{1,2}:\d{2}(?::\d{2})?\b", clause, re.I):
                    return reject("score_component_source_range_unverified")
                named = [name for name, pattern in (
                    ("macro", r"\bmacro\b"), ("market", r"\b(?:markt|market)\b"),
                    ("technical", r"\b(?:technisch\w*|technical)\b"),
                ) if re.search(pattern, clause, re.I)]
                # Multi-component prose is accepted only when each mentioned
                # component independently supports every clock in that clause.
                # Ambiguous assignments fall back to the typed source summary.
                aliases = [match.group(0).lower() for match in re.finditer(source_alias, clause, re.I)]
                singular_source = (not named and aliases == ["indicatorbron"]
                    and not re.search(r"\b(?:alle|all|dezelfde|same)\b", clause, re.I))
                # One unnamed indicator source may denote a contributing
                # observation, not every component at a shared instant. Its
                # declared zone must still match an actual attested instant.
                observed = (basis_clocks if singular_source else
                            set.intersection(*(component_clocks.get(name, set()) for name in named))
                            if named else set.intersection(*component_clocks.values()) if component_clocks else set())
                dated = list(_DATED_MOMENT.finditer(clause))
                if dated and (not observed or any(not any((claim := _claimed_moment(m.group(0))) is not None and _same_moment(claim, at)
                                                          for at in observed) for m in dated)):
                    return reject("score_component_source_clock_mismatch")
                for clock in _REPORT_CLOCK.finditer(clause):
                    if any(m.start() <= clock.start() and clock.end() <= m.end() for m in dated):
                        continue
                    zone = clock["zone"].upper()
                    if not observed or not any(
                        (local := at if zone == "UTC" else at.astimezone(_AMSTERDAM)).tzname() == zone
                        and local.hour == int(clock["hour"]) and local.minute == int(clock["minute"])
                        and (clock["second"] is None or local.second == int(clock["second"]))
                        for at in observed
                    ):
                        return reject("score_component_source_clock_mismatch")
            # A local timestamp must denote the actual oldest source instant,
            # not checked_at or a more recent market price. Date alone is not enough.
            moments = [_claimed_moment(match.group(0)) for match in _DATED_MOMENT.finditer(text)]
            moments += [(_utc(match.group(0)), True) for match in re.finditer(
                r"\b20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})", text)
                if _utc(match.group(0)) is not None]
            for marker in re.finditer(r"\b(?:" + OLDEST_SCORE_SOURCE_MARKER + r"|bronmetingen)\b", text, re.I):
                claimed = re.split(r"(?<=[.!?])\s+|\n+|;", text[marker.end():], maxsplit=1)[0][:200]
                if marker.group(0).lower() == "bronmetingen" and not re.search(r"\bof\s+later\b", claimed, re.I):
                    continue
                source_moments = [_claimed_moment(match.group(0)) for match in _DATED_MOMENT.finditer(claimed)]
                source_moments += [(_utc(match.group(0)), True) for match in re.finditer(
                    r"\b20\d{2}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-]\d{2}:\d{2})", claimed)]
                from backend.services.finn_live_diagnostic_sdk import decision_capture_active
                comparisons = []
                comparison_observer = comparisons.append if decision_capture_active() else None
                if not source_moments or any(not moment or not _same_moment(
                        moment, expected, observation=comparison_observer)
                        for moment in source_moments):
                    return reject("score_oldest_source_clock_mismatch",
                        details_factory=lambda: {
                            "comparisons": tuple(comparisons),
                            "claim": {"value": claimed, "locator": None,
                                      "precision": "unknown", "zone": "declared_in_claim",
                                      "parsed_values": [moment[0].isoformat() if moment and moment[0]
                                                        else None for moment in source_moments[:8]]},
                            "sources": (_observed_clock_source(
                                scope=item.get("scope") or "unknown",
                                field="score_temporality.oldest_indicator_source_observed_at",
                                raw=context.get("oldest_indicator_source_observed_at"), compared=expected,
                                provenance="score_temporality", evidence_ordinal=next(
                                    (i for i, row in enumerate(evidence) if row is item), None)),),
                        },
                        compared=bool(comparisons))
            if not any(moment and _same_moment(moment, expected) for moment in moments):
                return reject("score_oldest_source_moment_omitted")
    return True


def _source_repair_protected_spans(answer, evidence):
    """Quoted/source-attributed data is immutable during prose clock repair."""
    spans = [(match.start(),match.end()) for match in re.finditer(
        r'"(?:\\.|[^"\\])*"|“[^”]*”|‘[^’]*’|(?<!\w)\'(?:\\.|[^\'\\])*\'(?!\w)|`[^`]*`',
        answer, re.S)]
    custom_keys = {"portfolio_goal","trader_context","name","description","decision_reason","safety_reason"}
    literals = set()
    def collect(value):
        if isinstance(value,dict):
            for key,child in value.items():
                if key in custom_keys and isinstance(child,str) and child:
                    literals.add(child)
                collect(child)
        elif isinstance(value,(list,tuple)):
            for child in value:
                collect(child)
    collect(evidence)
    for value in literals:
        for literal in {value,json.dumps(value,ensure_ascii=False)[1:-1],json.dumps(value)[1:-1]}:
            spans.extend((match.start(),match.end()) for match in re.finditer(re.escape(literal),answer))
    return spans


def repair_score_source_clause(
    answer: str, evidence: tuple[dict[str, Any], ...], *, user_time_zone: str | None = None,
    question: str | None = None, selected_setup_id: int | None = None,
) -> str:
    """After rejection, replace one proven score-source field, never advice.

    A read/report/quote clock is not this field. Ambiguous source selections
    stay rejected. The caller must rerun the complete fact/time checks.
    """
    temporal_question = question or ""
    selected_score_scope = None
    # A server-verified saved-object selection can contain a date in its
    # label. It is not a request for a historical score. Exact full-label
    # equality and the selected current owner ID are both required.
    if type(selected_setup_id) is int and selected_setup_id > 0:
        names = {(row["data"].get("setup_id"), " ".join(row["data"]["name"].split()).casefold())
                 for row in evidence if row.get("scope") == "read_active_setup"
                 and row.get("status") == "completed" and isinstance(row.get("data"), dict)
                 and type(row["data"].get("setup_id")) is int
                 and isinstance(row["data"].get("name"), str)}
        normalized = " ".join(temporal_question.split()).casefold()
        label_words = _DATE_ONLY.sub(" ", normalized)
        label_words = re.sub(r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b", " ", label_words, flags=re.I)
        label_words = re.sub(r"\b(?:gisteren|vorige|afgelopen|historisch\w*|yesterday|previous|historical|last week|gestern)\b", " ", label_words, flags=re.I)
        named_answer = " ".join(answer.replace("*", "").replace("`", "").split()).casefold()
        if (names == {(selected_setup_id, normalized)} and normalized in named_answer
                and re.search(r"[a-z]", label_words, re.I)):
            from backend.services.finn_v2_coach_source_fallback import (
                exact_pair_read_evidence, _selected_setup_sources_match,
            )
            subject_rows = [row for row in evidence if row.get("scope") == "read_active_setup"
                            and row.get("status") == "completed"]
            subject = next((row["data"] for row in subject_rows
                            if isinstance(row.get("data"), dict)), {})
            asset = str(subject.get("symbol") or "").upper()
            pair = str(subject.get("pair") or "").upper()
            scoped = exact_pair_read_evidence(evidence, asset, pair) if pair.startswith(f"{asset}/") else None
            if (scoped is not None
                    and all(any(row is candidate for candidate in scoped) for row in subject_rows)
                    and _selected_setup_sources_match(evidence, asset, question or "", ("setup",), selected_setup_id)):
                temporal_question = ""
                selected_score_scope = scoped
    if (_DATE_ONLY.search(temporal_question)
            or re.search(r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b", temporal_question, re.I)
            or re.search(r"\b(?:gisteren|vorige|afgelopen|historisch\w*|yesterday|previous|historical|last week|gestern)\b",
                         temporal_question, re.I)
            or re.search(r"\b(?:historisch\w*|historical|vorige|previous)\b[^.!?\n]{0,80}\b(?:score\w*|benchmark\w*)\b",
                         answer, re.I)):
        return answer
    from backend.services.finn_v2_coach_source_fallback import _source_moment
    positive_trading_pair_mentions = score_positive_pair_mentions
    requested_assets = mentioned_catalog_symbols(question or "")
    requested_pairs = positive_trading_pair_mentions(question or "")
    candidates = {}
    for item in evidence:
        if selected_score_scope is not None and not any(item is row for row in selected_score_scope):
            continue
        data = item.get("data") or {}
        context = item.get("score_temporality") or {}
        value = data.get("benchmark_score")
        pair = str(data.get("pair") or "").upper()
        if requested_assets and str(data.get("symbol") or "").upper() not in requested_assets:
            continue
        if requested_pairs and tuple(pair.split("/")) not in requested_pairs:
            continue
        if (item.get("status") != "completed" or item.get("scope") not in {
                "read_asset_scores", "read_setup_market_matches"}
                or context.get("policy_status") != "available"
                or context.get("source_clock_valid") is not True
                or type(value) not in {int, float} or "/" not in pair
                or not score_claim_contexts(answer, value, tuple(pair.split("/")), ambiguous=True)):
            continue
        key = (pair, data.get("market_id"), value, context.get("oldest_indicator_source_observed_at"))
        candidates[key] = context
    if len(candidates) != 1:
        return answer
    if (re.search(r"\b(?:koers(?:bron|meting)?|quote|prijs)\b", answer, re.I)
            and not any(item.get("scope") == "read_market_snapshot" and item.get("status") == "completed"
                        for item in evidence)):
        return answer
    (pair, _market, value, raw), _context = next(iter(candidates.items()))
    expected = _score_instant(raw)
    moment = _source_moment(raw, user_time_zone)
    if expected is None or moment is None:
        return answer
    plain = answer.replace("*", "").replace("`", "")
    offsets = [i for i, char in enumerate(answer) if char not in "*`"]
    contexts = score_claim_contexts(answer, value, tuple(pair.split("/")), ambiguous=True) or []
    spans = []
    markers = r"\b(?:(?:de\s+)?" + OLDEST_SCORE_SOURCE_MARKER + r"|(?:op\s+basis\s+van\s+)?bronmetingen\s+van)\b"
    for marker in re.finditer(markers, plain, re.I):
        full_sentence = re.split(r"(?<=[.!?])\s+|\n+|;", plain[marker.start():], maxsplit=1)[0]
        sentence = full_sentence[:200]
        if not any(marker.start() >= plain.find(context) and marker.start() < plain.find(context)+len(context)
                   for context in contexts if plain.find(context) >= 0):
            continue
        if re.search(r"\b(?:koers|quote|prijs|uitgelezen|opgehaald|read|report|rapport)\b", sentence, re.I):
            continue
        dates = list(_DATED_MOMENT.finditer(sentence))
        if not dates:
            # Normalize a pure oldest-source clock from the attested source,
            # never from the report/read date. A bare score read has no saved
            # setup to recover through, so minute-only source prose must not
            # hide an otherwise available, owner-resolved score.
            field = re.fullmatch(
                rf"(?:de\s+)?{OLDEST_SCORE_SOURCE_MARKER}(?:\s+voor\s+{re.escape(pair)})?"
                rf"\s*(?::\s*|(?:(?:was|is)\s+)?(?:om\s+)?)"
                rf"(?P<clock>{_REPORT_CLOCK.pattern})\.?", sentence, re.I,
            )
            boundary = max(plain.rfind(mark, 0, marker.start()) for mark in '.!?;\n') + 1
            if field is None or len(full_sentence) > 200 or plain[boundary:marker.start()].strip():
                continue
            from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
            scoped = exact_pair_read_evidence(evidence, pair.split('/')[0], pair)
            active = [row for row in evidence if row.get('scope') == 'read_active_asset'
                      and row.get('status') == 'completed' and isinstance(row.get('data'), dict)]
            if scoped is None or not active or any(
                not any(row is candidate for candidate in scoped) for row in active
            ):
                continue
            if any(type(row['data'].get('market_id')) is not type(_market)
                   or row['data'].get('market_id') != _market for row in active):
                continue
            end = marker.start() + len(sentence)
            first, last = offsets[marker.start()], offsets[end-1]+1
            original = answer[first:last]
            if ((first and answer[first-1] in '*`') or (last < len(answer) and answer[last] in '*`')
                    or original.count('**') % 2 or original.count('`') % 2):
                continue
            spans.append((first, last, f'De oudste indicatorbron voor {pair}: {moment}.'))
            continue
        if len(dates) != 1:
            continue
        date = dates[0]
        stated = _claimed_moment(date.group(0))
        if stated is None or _same_moment(stated, expected):
            continue
        suffix = sentence[date.end():]
        later = re.match(r"\s+of\s+later\b", suffix, re.I)
        if "bronmetingen" in marker.group(0).lower() and later is None:
            continue
        end = marker.start() + date.end() + (later.end() if later else 0)
        first, last = offsets[marker.start()], offsets[end-1]+1
        # Do not cut through Markdown emphasis; ambiguous formatting is left
        # for ordinary model repair rather than producing malformed prose.
        original = answer[first:last]
        if "*" in original or "`" in original:
            continue
        replacement = f"oudste indicatorbron voor {pair}: {moment}"
        if marker.group(0).startswith("De "):
            replacement = "De " + replacement
        elif marker.group(0).startswith("op "):
            replacement = "; " + replacement
        spans.append((first, last, replacement))
    # A standalone singular source field can carry a wrong zone even beside
    # a correct oldest-source footer. Replace only this complete factual field
    # with the selected score's attested oldest observation; retain all advice.
    for clause in re.finditer(r"[^.!?\n;]+[.!?]?", plain):
        if requested_pairs != {tuple(pair.split("/"))}:
            continue  # This new field repair never derives the subject from model prose.
        field = clause.group(0).strip()
        dates = list(_DATED_MOMENT.finditer(field))
        if len(dates) != 1:
            continue
        date = dates[0]
        if (not re.fullmatch(rf"(?:De\s+)?indicatorbron(?:\s+voor\s+{re.escape(pair)})?\s+"
                             r"(?:dateert\s+van|is\s+van)\s*", field[:date.start()], re.I)
                or field[date.end():].strip() not in {"", "."}):
            continue
        stated = _claimed_moment(date.group(0))
        if stated is None or _same_moment(stated, expected):
            continue
        start = clause.start() + len(clause.group(0)) - len(clause.group(0).lstrip())
        end = clause.start() + len(clause.group(0).rstrip())
        if not any(start >= plain.find(context) and end <= plain.find(context)+len(context)
                   for context in contexts if plain.find(context) >= 0):
            continue
        first, last = offsets[start], offsets[end-1]+1
        original = answer[first:last]
        if ((first and answer[first-1] in "*`") or (last < len(answer) and answer[last] in "*`")
                or original.count("**") % 2 or original.count("`") % 2):
            continue
        spans.append((first, last, f"De oudste indicatorbron voor {pair}: {moment}."))

    # A model may summarize component clocks as one compact source range.
    # The verifier intentionally does not bless its unbound endpoints. Replace
    # only a complete source-only field with the attested oldest observation;
    # do not discard component claims, advice or another clock in that field.
    for clause in re.finditer(r"[^.!?\n;]+[.!?]?", plain):
        field = clause.group(0).strip()
        header = re.fullmatch(
            r"(?:De\s+)?(?:indicatorgegevens|indicatorbronnen|bronwaarnemingen|indicatorwaarnemingen)"
            r"(?:\s+hiervoor)?\s+zijn\s+van\s+(.+)", field, re.I,
        )
        if not header:
            continue
        body = header[1]
        date = _DATE_ONLY.match(body)
        if date is None or not re.fullmatch(
            r",?\s*(?:tussen\s+)?\d{1,2}:\d{2}(?::\d{2})?\s*(?:en|tot|[–—-])\s*"
            r"\d{1,2}:\d{2}(?::\d{2})?\s*(?:UTC|CET|CEST)\.?", body[date.end():], re.I,
        ):
            continue
        start = clause.start() + len(clause.group(0)) - len(clause.group(0).lstrip())
        end = clause.start() + len(clause.group(0).rstrip())
        if not any(start >= plain.find(context) and end <= plain.find(context)+len(context)
                   for context in contexts if plain.find(context) >= 0):
            continue
        first, last = offsets[start], offsets[end-1]+1
        original = answer[first:last]
        if ((first and answer[first-1] in "*`") or (last < len(answer) and answer[last] in "*`")
                or original.count("**") % 2 or original.count("`") % 2):
            continue
        spans.append((first, last, f"De oudste indicatorbron voor {pair}: {moment}."))
    if len(spans) != 1:
        return answer
    first, last, replacement = spans[0]
    if any(first < end and start < last for start,end in _source_repair_protected_spans(answer,evidence)):
        return answer
    corrected = re.sub(r"\s*[–—]\s*;", ";", answer[:first] + replacement + answer[last:])
    return corrected if current_source_moments_supported(
        corrected, evidence, question=question, user_time_zone=user_time_zone,
    ) else answer


def current_source_moments_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str | None = None,
    diagnostics: list[str] | None = None,
    typed_recovery: bool = False,
    user_time_zone: str | None = None,
    observation_stage: str | None = None,
) -> bool:
    """Check stated quote, portfolio and report times against their own reads."""
    stage = observation_stage or ("typed_recovery" if typed_recovery else "source_check")
    def reject(rule: str, *, compared=None, details_factory=None) -> bool:
        if diagnostics is not None:
            diagnostics.append(rule)
        from backend.services.finn_live_diagnostic_sdk import observe_source_moment
        observe_source_moment(stage=stage, rule=rule, outcome="reject",
            answer=answer, temporal_comparison_performed=compared,
            details_factory=details_factory)
        return False

    if not requested_score_pair_supported(answer, evidence, question=question):
        return reject("score_requested_pair_mismatch")
    if not score_snapshot_claims_supported(answer, evidence, diagnostics=diagnostics,
                                           observation_stage=stage):
        return False

    if (_compared_bot_pair_issue(evidence, question) is not None
            and _DISTINCT_BOT_PAIR_SUMMARY.search(answer)):
        return reject("unbound_bot_pair_comparison")

    if not _bot_decision_clocks_supported(
        answer, evidence, question=question, typed_recovery=typed_recovery,
        user_time_zone=user_time_zone, observation_stage=stage,
    ):
        return reject("bot_decision_clock_mismatch")

    # Score calculation and a fresh verification are different events. A
    # dated verification claim uses checked_at, never a local clock relabelled
    # as UTC or an indicator's older observation time.
    for clause in re.split(
        r"(?<=[.!?])[\"”’]*\s+|\n+|;\s*|(?:,\s*|\s+en\s+)"
        r"(?=(?:de\s+)?(?:oudste|indicator\w*|koers\w*|prijs\w*|portefeuille\w*)\b)",
        answer, flags=re.I,
    ):
        plain = clause.replace("*", "").replace("`", "")
        if not (re.search(r"\b(?:benchmark)?score\b", plain, re.I)
                and re.search(r"\b(?:gecontroleerd|gelezen|uitgelezen|opgehaald|nagekeken|checked|retrieved)\b", plain, re.I)
                and _ZONED_CLOCK.search(plain)):
            continue
        from backend.services.asset_catalog_service import positive_trading_pair_mentions
        requested = positive_trading_pair_mentions(plain) or positive_trading_pair_mentions(question or "")
        observations: dict[tuple[str, str, Any], datetime] = {}
        for item in evidence:
            if (item.get("scope") != "read_asset_scores" or item.get("status") != "completed"
                    or not isinstance(item.get("data"), dict)):
                continue
            data = item["data"]
            symbol, quote = str(data.get("symbol") or "").upper(), str(data.get("quote_currency") or "").upper()
            if requested and (symbol, quote) not in requested:
                continue
            observed = _utc(item.get("checked_at"))
            if observed is not None:
                key = (symbol, quote, data.get("market_id"))
                observations[key] = max(observed, observations.get(key, observed))
        from backend.services.finn_live_diagnostic_sdk import (
            decision_capture_active, mark_decision_capture_incomplete,
        )
        score_comparisons = []
        score_capture = decision_capture_active()
        def record_score_comparison(value):
            if not score_capture:
                return
            if len(score_comparisons) >= 8:
                mark_decision_capture_incomplete()
                return
            score_comparisons.append(value)
        def score_details():
            return {"claim": {"value": plain[:200], "locator": None,
                              "precision": "declared_in_claim", "zone": "declared_in_claim"},
                    "sources": tuple(_observed_clock_source(
                        scope="read_asset_scores", field="checked_at", raw=None,
                        compared=at, provenance="score_checked_at_aggregate")
                        for at in list(observations.values())[:8]),
                    "source_candidate_count": len(observations),
                    "comparisons": tuple(score_comparisons)}
        if len(observations) != 1:
            return reject("score_verification_clock_mismatch", compared=False,
                          details_factory=score_details)
        observed = next(iter(observations.values()))
        clocks = list(_REPORT_CLOCK.finditer(plain))
        def score_clock_mismatch(clock, local):
            mismatch = (local.hour != int(clock["hour"]) or local.minute != int(clock["minute"])
                or clock["second"] is not None and local.second != int(clock["second"])
                or local.tzname() != clock["zone"].upper())
            if score_capture:
                try:
                    record_score_comparison({"kind": "local_clock", "claim": clock.group(0),
                        "observed_local_input": local.isoformat(),
                        "precision": "second" if clock["second"] is not None else "minute",
                        "matched": not mismatch})
                except Exception:
                    mark_decision_capture_incomplete()
            return mismatch
        if not clocks or any(
            score_clock_mismatch(clock, local)
            for clock in clocks
            for local in (observed if clock["zone"].upper() == "UTC" else observed.astimezone(_AMSTERDAM),)
        ):
            return reject("score_verification_clock_mismatch", compared=bool(score_comparisons),
                          details_factory=score_details)
        dates = list(_DATE_ONLY.finditer(plain))
        if any(
            claim is None or not _same_moment(claim, observed,
                observation=record_score_comparison if score_capture else None)
            for date in dates for clock in clocks
            for claim in (_claimed_moment(f"{date.group(0)} {clock.group(0)}"),)
        ):
            return reject("score_verification_clock_mismatch", compared=bool(score_comparisons),
                          details_factory=score_details)

    # A date without a clock can still be wrong when a UTC decision falls on
    # the next Amsterdam calendar day. Check only an explicitly dated bot
    # decision with an unambiguous owner-read day; other source dates are not
    # bot decision claims.
    decision_day = re.compile(
        r"\b(?:bot(?:besluit|beslissing|check|beoordeling)|laatste\s+besluit)"
        r"\s+(?:was\s+)?(?:van|op)\s+(\d{1,2})\s+(" + _MONTH_PATTERN + r")"
        r"(?:\s+(20\d{2}))?\b", re.I,
    )
    for claim in decision_day.finditer(answer):
        latest_claim = bool(re.search(
            r"\blaatste\s+(?:bot)?(?:besluit|beslissing)\b",
            answer[max(0, claim.start()-20):claim.end()], re.I,
        ))
        rows = [row for item in evidence
                if item.get("scope") == "read_review_history" and item.get("status") == "completed"
                and isinstance(item.get("data"), dict)
                for row in ((item["data"].get("referenced_bot_decisions") or [])
                            if not latest_claim and item["data"].get("referenced_bot_decisions")
                            else (item["data"].get("latest_bot_decisions") or []))
                if isinstance(row, dict)]
        days = {instant.astimezone(_AMSTERDAM).date() for row in rows
                if (instant := _utc(row.get("decision_at"))) is not None}
        if len(days) == 1:
            actual = next(iter(days))
            if (actual.day != int(claim.group(1))
                    or actual.month != _MONTHS[claim.group(2).lower()]
                    or (claim.group(3) and actual.year != int(claim.group(3)))):
                return reject("bot_decision_local_date_mismatch")

    # A shared status/portfolio sentence asserts one clock for two independent
    # reads. Both sources must really have that clock before it may be shown.
    for shared in re.finditer(
        r"\bbotstatus\s+en\s+(?:de\s+)?(?:Paper[- ])?portefeuille\b[^.!?\n]*", answer, re.I,
    ):
        dated_matches = list(_DATED_MOMENT.finditer(shared.group(0)))
        bare_matches = [clock for clock in _ZONED_CLOCK.finditer(shared.group(0))
                        if not any(dated.start() <= clock.start() and clock.end() <= dated.end()
                                   for dated in dated_matches)]
        if len(dated_matches) + len(bare_matches) > 1:
            return reject("shared_status_portfolio_multiple_clocks")
        stated = _claimed_moment(shared.group(0))
        bare_clock = bare_matches[0] if stated is None and bare_matches else None
        if stated is None and bare_clock is None:
            continue
        def matches_shared_clock(at: datetime) -> bool:
            if stated is not None:
                return _same_moment(stated, at)
            clock = re.fullmatch(
                r"(?P<hour>\d{1,2}):(?P<minute>\d{2})(?::(?P<second>\d{2}))?\s*"
                r"(?P<zone>UTC|CET|CEST)", bare_clock.group(0), re.I,
            )
            if clock is None:
                return False
            zone = clock["zone"].upper()
            local = at if zone == "UTC" else at.astimezone(_AMSTERDAM)
            return (local.tzname() == zone and local.hour == int(clock["hour"])
                    and local.minute == int(clock["minute"])
                    and (clock["second"] is None or local.second == int(clock["second"])))
        status_rows = [item for item in evidence
                       if item.get("scope") == "read_bot_status"
                       and item.get("status") == "completed"
                       and isinstance(item.get("data"), dict)]
        status_reads = [_utc(item["data"].get("read_at")) for item in status_rows]
        portfolio_reads_for_claim = [_utc(item["data"].get("read_at")) for item in evidence
                                     if item.get("scope") == "read_portfolio"
                                     and item.get("status") == "completed"
                                     and isinstance(item.get("data"), dict)]
        status_reads = [at for at in status_reads if at is not None]
        portfolio_reads_for_claim = [at for at in portfolio_reads_for_claim if at is not None]
        if (not status_reads or not portfolio_reads_for_claim
                or len({(item["data"].get("bot_id"), str(item.get("asset") or "").upper())
                        for item in status_rows}) != 1
                or any({key: value for key, value in item["data"].items() if key != "read_at"}
                       != {key: value for key, value in status_rows[0]["data"].items()
                           if key != "read_at"} for item in status_rows[1:])
                or not matches_shared_clock(max(status_reads))
                or not matches_shared_clock(max(portfolio_reads_for_claim))):
            return reject("shared_status_portfolio_clock_mismatch")

    market_rows: dict[tuple[str, str], datetime] = {}
    portfolio_reads: list[datetime] = []
    portfolio_valuations: list[datetime] = []
    report_generations: list[datetime] = []
    report_quote_sources: list[tuple[str, datetime]] = []
    for item in evidence:
        if item.get("status") != "completed" or not isinstance(item.get("data"), dict):
            continue
        data = item["data"]
        if item.get("scope") == "read_market_snapshot":
            observed = _utc(data.get("source_observed_at_utc") or data.get("source_observed_at")
                            or data.get("as_of"))
            symbol = str(data.get("symbol") or "").upper()
            quote = str(data.get("quote_currency") or "").upper()
            if observed and symbol and quote and data.get("price") is not None:
                key = (symbol, quote)
                market_rows[key] = max(observed, market_rows.get(key, observed))
        elif item.get("scope") == "read_portfolio":
            observed = _utc(data.get("read_at"))
            if observed:
                portfolio_reads.append(observed)
            valuation = _utc(data.get("valuation_as_of"))
            if valuation and data.get("valuation_available") is True:
                portfolio_valuations.append(valuation)
        elif item.get("scope") == "read_latest_report":
            generated = _utc(data.get("generated_at"))
            if generated:
                report_generations.append(generated)
            snapshot = data.get("score_source_snapshot")
            for asset in snapshot.get("assets", []) if isinstance(snapshot, dict) else []:
                if not isinstance(asset, dict):
                    continue
                market = asset.get("market_snapshot")
                observed = _utc(market.get("as_of")) if isinstance(market, dict) else None
                pair = str(asset.get("pair") or asset.get("display_symbol") or "").upper()
                if observed and pair:
                    report_quote_sources.append((pair, observed))

    # A user asking for all report/quote moments in CET/CEST should receive
    # the saved report quote source converted too, not only its UTC clock.
    if question and re.search(r"\b(?:CET|CEST)\b", question, re.I) and re.search(
        r"\b(?:dagrapport|ochtendrapport|rapport|report)\b", question, re.I,
    ) and re.search(r"\b(?:koersbron|bronmoment|source\s+time)\b", question, re.I):
        requested_pairs = {match.group(0).upper() for match in re.finditer(
            r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", question, re.I,
        )}
        relevant = [observed for pair, observed in report_quote_sources
                    if not requested_pairs or pair in requested_pairs]
        if len(relevant) == 1 and not any(
            claim is not None and _same_moment(claim, relevant[0])
            and match.group("zone" if match.group("zone") else "iso_zone").upper() in {"CET", "CEST"}
            for match in _DATED_MOMENT.finditer(answer)
            for claim in (_claimed_moment(match.group(0)),)
        ):
            return reject("requested_report_quote_local_time_missing")

    # A report's UTC and Amsterdam times must describe the same instant. The
    # model may put the local clock in parentheses without a repeated date,
    # which the dated quote checks below cannot validate.
    if len(report_generations) == 1:
        generated = report_generations[0]
        local = generated.astimezone(_AMSTERDAM)
        for marker in re.finditer(
            r"\b(?:gegenereerd|opgesteld|rapportmoment(?:opname)?|generated)\b",
            answer, re.I,
        ):
            fragment = re.split(r"[.!?\n;]", answer[marker.end():marker.end() + 130], maxsplit=1)[0]
            first = _REPORT_CLOCK.search(fragment[:75])
            if first is None or re.search(
                r"\b(?:koersbron|prijsbron|bronmeting|koersbronmoment)\b",
                fragment[:first.start()], re.I,
            ):
                continue
            # Only an immediately parenthesized conversion belongs to this
            # report time. A later clock after "en de koersbron" is another fact.
            parenthesized = re.match(r"\s*\(\s*(.*?)\s*\)", fragment[first.end():])
            paired = _REPORT_CLOCK.match(parenthesized[1].strip()) if parenthesized else None
            for clock in (first, paired):
                if clock is None:
                    continue
                zone = clock["zone"].upper()
                expected = generated if zone == "UTC" else local
                claimed = (int(clock["hour"]), int(clock["minute"]), int(clock["second"] or 0))
                actual = (expected.hour, expected.minute,
                          expected.second if clock["second"] is not None else 0)
                def report_details():
                    return {"claim": {"value": clock.group(0), "locator": None,
                                      "precision": "second" if clock["second"] is not None else "minute",
                                      "zone": clock["zone"].upper()},
                            "sources": (_observed_clock_source(
                                scope="read_latest_report", field="generated_at", raw=None,
                                compared=generated, provenance="report_generation_aggregate"),),
                            "comparisons": ({"kind": "local_clock",
                                "claim": clock.group(0),
                                "observed_local_input": expected.isoformat(),
                                "precision": "second" if clock["second"] is not None else "minute",
                                "matched": False},)}
                if claimed != actual:
                    return reject("report_generation_clock_mismatch", compared=True,
                                  details_factory=report_details)
                if zone != "UTC" and zone != local.tzname():
                    return reject("report_generation_zone_mismatch", compared=True,
                                  details_factory=report_details)

    # A table can claim a current source time without giving a price. The
    # sentence-level price verifier cannot see such a claim.
    source_header = re.compile(
        r"\|\s*(?:(?:koers|markt)?bronmoment|quote\s+source\s+time|source\s+time)\s*\|",
        re.I,
    )
    for table_block in re.split(r"\n\s*\n", answer):
        header = source_header.search(table_block)
        if header is None:
            continue
        rows_text = table_block[header.end():]
        next_header = re.search(
            r"\|\s*(?:Instrument|Asset|Symbool|Symbol)\s*\|\s*"
            r"(?:Type|Benchmark|Markt|Market|Categorie|Category)\b",
            rows_text, re.I,
        )
        if next_header:
            rows_text = rows_text[:next_header.start()]
        for row in re.finditer(
            r"\|\s*(?P<symbol>[A-Z][A-Z0-9]*(?:/(?:EUR|USD|USDT))?)\s*\|"
            r"(?:\s*[^|\n]*\|){1,2}\s*(?P<moment>[^|\n]+)\|",
            rows_text, re.I,
        ):
            label = row.group("symbol").upper()
            if label in {"INSTRUMENT", "ASSET", "SYMBOOL", "SYMBOL"}:
                continue
            symbol, _, quoted = label.partition("/")
            claim = _claimed_moment(row.group("moment"))
            candidates = [moment for (asset, unit), moment in market_rows.items()
                          if asset == symbol and (not quoted or unit == quoted)]
            from backend.services.finn_live_diagnostic_sdk import decision_capture_active
            comparisons = []
            if claim is None or not candidates or not _same_moment(
                    claim, max(candidates),
                    observation=comparisons.append if decision_capture_active() else None):
                return reject("quote_source_table_row_mismatch", compared=bool(comparisons),
                    details_factory=lambda: {
                        "claim": {"value": row.group("moment")[:200], "locator": None,
                                  "precision": "second" if claim and claim[1] else "unknown",
                                  "zone": "declared_in_claim"},
                        "sources": tuple(_observed_clock_source(
                            scope="read_market_snapshot", field="source_observed_at",
                            raw=None, compared=at, provenance="pair_scoped_market_rows")
                            for at in candidates[:8]),
                        "source_candidate_count": len(candidates),
                        "comparisons": tuple(comparisons),
                    })

    for sentence in re.split(r"(?<=[.!?])\s+|\n+", answer):
        market_claim = re.search(
            r"\b(?:nieuwste|laatste|actuele|huidige|latest|current)\b"
            r"[^.!?\n]{0,100}\b(?:(?:koers|markt|quote)?bronmoment|"
            r"(?:quote\s+)?source\s+time)\b",
            sentence, re.I,
        )
        if market_claim:
            prefix = sentence[:market_claim.start()]
            if re.search(
                r"\b(?:oud(?:e|er)?|vorige|historisch(?:e)?|older|previous)\b"
                r"[^.!?]{0,35}\b(?:dagrapport|ochtendrapport|rapport|report)\b",
                prefix, re.I,
            ) and not re.search(r"\b(?:maar|terwijl|whereas|but)\b|;", prefix, re.I):
                continue
            suffix = sentence[market_claim.end():market_claim.end() + 100]
            if _ZONED_CLOCK.search(suffix):
                dated = _DATED_MOMENT.search(suffix)
                if dated and re.search(
                    r"\b(?:oud(?:e|er)?|vorige|historisch(?:e)?|older|previous)\b"
                    r"[^.!?]{0,35}\b(?:dagrapport|ochtendrapport|rapport|report)\b",
                    suffix[:dated.start()], re.I,
                ):
                    continue
                claim = _claimed_moment(suffix)
                pair_pattern = (
                    r"\b(?P<symbol>[A-Z][A-Z0-9]*)/(?P<quote>EUR|USD|USDT)\b"
                )
                # A sentence may compare a setup and a separate bot before
                # naming the quote whose source time follows. Scope the pair
                # to the actual source-time claim when that claim names one.
                claim_pairs = {
                    (match.group("symbol").upper(), match.group("quote").upper())
                    for match in re.finditer(pair_pattern, market_claim.group(0), re.I)
                }
                pairs = claim_pairs or {
                    (match.group("symbol").upper(), match.group("quote").upper())
                    for match in re.finditer(pair_pattern, sentence, re.I)
                }
                symbols = {symbol for symbol, _ in pairs} if claim_pairs else {
                    symbol for symbol, _ in market_rows if re.search(
                        rf"\b{re.escape(symbol)}\b", sentence, re.I,
                    )
                }
                candidates = [moment for key, moment in market_rows.items()
                              if key in pairs] if pairs else [
                                  moment for (symbol, _), moment in market_rows.items()
                                  if not symbols or symbol in symbols
                              ]
                from backend.services.finn_live_diagnostic_sdk import decision_capture_active
                comparisons = []
                comparison_observer = comparisons.append if decision_capture_active() else None
                if claim is None or len(candidates) != 1 or len(symbols) > 1 or not _same_moment(
                    claim, candidates[0], observation=comparison_observer,
                ):
                    return reject("current_quote_source_prose_mismatch",
                        details_factory=lambda: {
                            "comparisons": tuple(comparisons),
                            "claim": {"value": suffix[:100], "locator": None,
                                      "precision": ("second" if claim[1] else "minute")
                                          if claim else "unknown",
                                      "zone": "declared_in_claim",
                                      "parsed_value": claim[0].isoformat() if claim else None},
                            "sources": tuple(_observed_clock_source(
                                scope="read_market_snapshot", field="aggregated_source_observed_at",
                                raw=None, compared=at, provenance="pair_scoped_market_rows")
                                for at in candidates[:8]),
                            "source_candidate_count": len(candidates),
                        },
                        compared=bool(comparisons))

    # A concise answer to a latest-price question may consist only of a price,
    # provider and timestamp. It has no "bronmoment" label or asset name to
    # trigger the prose check above, but the question and tool read identify
    # the current quote unambiguously.
    if question and re.search(
        r"\b(?:nieuwste|laatste|actuele|huidige|latest|current)\b"
        r"(?:(?!\b(?:score|indicator\w*|benchmark|setup|bot|plan)\b)[^.!?\n]){0,80}"
        r"\b(?:koers|prijs|price|quote)\b",
        question, re.I,
    ):
        requested_pairs = {(match.group("symbol").upper(), match.group("quote").upper())
                           for match in re.finditer(
                               r"\b(?P<symbol>[A-Z][A-Z0-9]*)/(?P<quote>EUR|USD|USDT)\b",
                               question, re.I,
                           )}
        requested_symbols = {symbol for symbol, _ in market_rows if re.search(
            rf"\b{re.escape(symbol)}\b", question, re.I,
        )}
        candidates = [moment for key, moment in market_rows.items()
                      if key in requested_pairs] if requested_pairs else [
                          moment for (symbol, _), moment in market_rows.items()
                          if not requested_symbols or symbol in requested_symbols
                      ]
        if len(candidates) == 1:
            sentences = re.split(
                r"(?<=[.!?])\s+|\n+|;\s*|\b(?:maar|but|terwijl|whereas)\b\s*|"
                r"\ben\s+(?=(?:de\s+)?(?:nieuwste|laatste|actuele|huidige)\b)",
                answer, flags=re.I,
            )
            quote_cue = re.compile(r"\b(?:koers|prijs|price|quote|USD|EUR|USDT)\b|[$€]", re.I)
            unrelated_moment = re.compile(
                r"\b(?:oud(?:e|er)?|vorige|historisch(?:e)?|older|previous|"
                r"dagrapport|rapport|report|portefeuille\w*|portfolio\w*|"
                r"Paper[- ]?(?:waardering|kas(?:stand)?|saldo|balans)|plan|setup|"
                r"strategie|bot|order|indicator\w*|technisch\w*|rsi|macd|"
                r"ma\d+|candle\w*)\b|\banalyse\s+is\s+(?:aangemaakt|bijgewerkt)\b",
                re.I,
            )
            for index, sentence in enumerate(sentences):
                if not _ZONED_CLOCK.search(sentence):
                    continue
                dated = _DATED_MOMENT.search(sentence)
                before_date = sentence[:dated.start()] if dated else sentence
                unrelated = list(unrelated_moment.finditer(before_date))
                if unrelated:
                    current_quotes = list(re.finditer(
                        r"\b(?:nieuwste|actuele|huidige|latest|current)\b"
                        r"[^.!?\n]{0,100}\b(?:koers|prijs|price|quote)\b",
                        before_date, re.I,
                    ))
                    if not current_quotes or current_quotes[-1].start() < unrelated[-1].end():
                        continue
                    sentence = sentence[current_quotes[-1].start():]
                if re.match(r"\s*(?:beurs\s+nu|market\s+(?:is\s+)?(?:open|closed))\b", sentence, re.I):
                    continue
                dated_claim = _DATED_MOMENT.search(sentence)
                current_quote_text = sentence[:dated_claim.end()] if dated_claim else sentence
                nearby = sentences[max(0, index - 2):index] + [current_quote_text]
                if not any(quote_cue.search(part) and not unrelated_moment.search(part)
                           for part in nearby):
                    continue
                claim = _claimed_moment(sentence)
                from backend.services.finn_live_diagnostic_sdk import decision_capture_active
                comparisons = []
                if claim is None or not _same_moment(claim, candidates[0],
                        observation=comparisons.append if decision_capture_active() else None):
                    return reject("latest_price_context_clock_mismatch",
                        compared=bool(comparisons), details_factory=lambda: {
                            "claim": {"value": sentence[:200], "locator": None,
                                      "precision": "second" if claim and claim[1] else "unknown",
                                      "zone": "declared_in_claim"},
                            "sources": (_observed_clock_source(
                                scope="read_market_snapshot", field="source_observed_at",
                                raw=None, compared=candidates[0],
                                provenance="pair_scoped_market_rows"),),
                            "comparisons": tuple(comparisons),
                        })

    # "Fresh portfolio read" refers to read_at, not the oldest valuation
    # quote. Check its declared zone as well as its wall clock.
    for sentence in re.split(
        r"(?<=[.!?])\s+|\n+|;\s*|"
        r"(?:,\s*|\s+en\s+)(?=(?:de\s+)?(?:bot\s*status\w*|botcheck|botbesliss\w*|botbeoordeling\w*|"
        r"benchmarkscore|scorerapport|koersbron)\b)",
        answer, flags=re.I,
    ):
        mentioned = re.search(
            r"\b(?:Paper[- ]?)?portefeuille(?:uitlezing|lezing|meting|waardering)?\b|"
            r"\bPaper[- ]?snapshot\b|"
            r"\bPaper[- ]?(?:waardering|kas(?:stand)?|saldo|balans)\b",
            sentence, re.I,
        )
        if not mentioned:
            continue
        nearby_prefix = sentence[max(0, mentioned.start() - 25):mentioned.start()]
        if re.search(r"\b(?:oud(?:e|er)?|vorige|historisch(?:e)?|older|previous)\s*$",
                     nearby_prefix, re.I):
            continue
        if not re.search(
            r"\b(?:vers(?:e)?|actueel|actuele|huidige|nieuwste|opgehaald|uitgelezen|"
            r"uitlezing|meting|waardering|portefeuille(?:uitlezing|lezing|meting|waardering)?|snapshot|read|retrieved|current|latest)\b",
            sentence, re.I,
        ):
            continue
        following = sentence[mentioned.end():]
        # A valuation uses its quote clock; an explicit retrieval still uses
        # read_at. Never permit a price timestamp to certify a fresh read.
        valuation_claim = bool(re.search(r"\b(?:waardering|portefeuillewaardering)\b", sentence, re.I))
        retrieval_claim = bool(re.search(
            r"\b(?:gelezen|uitgelezen|opgehaald|uitlezing|lezing|retrieved|read)\b",
            sentence, re.I,
        ))
        portfolio_moments = (portfolio_valuations if valuation_claim and not retrieval_claim
                             else portfolio_reads)
        claim = _claimed_moment(following)
        zoned_clocks = list(_ZONED_CLOCK.finditer(following))
        clocks = list(_REPORT_CLOCK.finditer(following))
        prefix = sentence[:mentioned.start()]
        prefix_dates = list(_DATE_ONLY.finditer(prefix))
        prefix_years_supported = len(re.findall(r"\b20\d{2}\b", prefix)) == len(prefix_dates)
        from backend.services.finn_live_diagnostic_sdk import (
            decision_capture_active, mark_decision_capture_incomplete,
        )
        comparisons = []
        comparison_observer = comparisons.append if decision_capture_active() else None
        def record_portfolio_comparison(value):
            if comparison_observer is None:
                return
            if len(comparisons) >= 8:
                mark_decision_capture_incomplete()
                return
            comparison_observer(value)
        # A portfolio read may be stated as a zoned time without repeating
        # today's date. Match that clock to a read from this turn, while a
        # stated date must still match the full source instant.
        def clock_matches_read(clock: re.Match[str]) -> bool:
            for observed in portfolio_moments:
                local = observed if clock["zone"].upper() == "UTC" else observed.astimezone(_AMSTERDAM)
                matched = (local.hour == int(clock["hour"])
                        and local.minute == int(clock["minute"])
                        and (clock["second"] is None or local.second == int(clock["second"]))
                        and local.tzname() == clock["zone"].upper())
                if comparison_observer is not None:
                    try:
                        record_portfolio_comparison({
                            "kind": "local_clock", "claim": clock.group(0),
                            "observed_local_input": local.isoformat(),
                            "precision": "second" if clock["second"] is not None else "minute",
                            "matched": matched,
                        })
                    except Exception:
                        mark_decision_capture_incomplete()
                if matched:
                    return True
            return False

        clocks_supported = len(clocks) == len(zoned_clocks) and all(
            clock_matches_read(clock) for clock in clocks
        )
        prefix_dates_supported = all(
            any(
                parsed is not None and _same_moment(parsed, observed,
                    observation=record_portfolio_comparison if comparison_observer is not None else None)
                for observed in portfolio_moments
                for parsed in (_claimed_moment(f"{date_match.group(0)} {clock.group(0)}"),)
            )
            for date_match in prefix_dates for clock in clocks
        )
        if zoned_clocks and (
            not portfolio_moments or not clocks_supported
            or not prefix_years_supported or not prefix_dates_supported
            or (claim is not None and not any(
                _same_moment(claim, observed,
                    observation=record_portfolio_comparison if comparison_observer is not None else None)
                for observed in portfolio_moments
            ))
            or (claim is None and re.search(r"\b20\d{2}\b", following) is not None)
        ):
            return reject("portfolio_read_clock_mismatch",
                compared=bool(comparisons),
                details_factory=lambda: {
                    "comparisons": tuple(comparisons),
                    "claim": {"value": following[:200], "locator": None,
                              "parsed_value": claim[0].isoformat() if claim else None,
                              "precision": "second" if claim and claim[1] else "unknown",
                              "zone": "declared_in_claim"},
                    "sources": tuple(_observed_clock_source(
                        scope="read_portfolio", field=("valuation_as_of" if valuation_claim
                            and not retrieval_claim else "read_at"), raw=None,
                        compared=at, provenance="portfolio_clock_aggregate")
                        for at in portfolio_moments[:8]),
                    "source_candidate_count": len(portfolio_moments),
                    "evaluated_predicates": (
                        {"name": "portfolio_clock_candidates_present",
                         "result": bool(portfolio_moments)},
                        {"name": "zoned_clocks_supported", "result": clocks_supported},
                        {"name": "prefix_years_supported", "result": prefix_years_supported},
                        {"name": "prefix_dates_supported", "result": prefix_dates_supported},
                        {"name": "full_claim_comparison",
                         "result": "not_evaluated" if not (
                             portfolio_moments and clocks_supported and prefix_years_supported
                             and prefix_dates_supported and claim is not None) else False},
                    ),
                })
    return True


def visible_score_baseline_asserted(
    answer: str, *, pair: str, value: int | float,
    evidence: tuple[dict[str, Any], ...] = (),
) -> bool:
    """Accept only a visible positive score sentence as a comparison baseline."""
    if not isinstance(answer, str) or type(value) not in {int, float}:
        return False
    expected = format(Decimal(str(value)).normalize(), 'f')
    number = re.escape(expected).replace(r'\.', r'[.,]')
    bound_pair = re.escape(pair)
    positive = (
        rf'(?:de\s+)?(?:score|benchmarkscore)\s+(?:voor\s+{bound_pair}\s+)?'
        rf'(?:was|is|bedraagt|staat\s+op)\s+{number}(?:\s*/\s*100)?',
        rf'(?:laatst\s+gelezen\s+score|benchmarkscore)\s+voor\s+{bound_pair}\s*:\s*'
        rf'{number}(?:\s*/\s*100)?',
    )
    # Consume the entire visible answer. A positive sentence may have its
    # attested oldest-source clock alongside it, but a quoted, conditional or
    # later corrected score must never become a comparison baseline.
    # A quoted saved setup label is data, never a quoted score assertion.
    # Replace only exact names from the previous completed owner read, then
    # reject every remaining quotation mark.
    plain = answer
    names = {str(item['data'].get('name')) for item in evidence
             if item.get('scope') == 'read_active_setup' and item.get('status') == 'completed'
             and isinstance(item.get('data'), dict) and isinstance(item['data'].get('name'), str)
             and item['data']['name']}
    for name in sorted(names, key=len, reverse=True):
        for left, right in (("‘", "’"), ("“", "”"), ('"', '"'), ("'", "'"), ('`', '`')):
            plain = plain.replace(f'{left}{name}{right}', 'opgeslagen setupnaam')
    if any(char in plain for char in '\"“”‘’`'):
        return False
    mentioned_pairs = {f'{base.upper()}/{quote.upper()}' for base, quote in
                       re.findall(r'\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b', plain, re.I)}
    if mentioned_pairs and mentioned_pairs != {pair.upper()}:
        return False
    clauses = [part.strip().rstrip('.!?').strip() for part in
               re.split(r'(?<=[.!?])\s+|;\s*', plain.strip()) if part.strip()]
    score_clauses = [clause for clause in clauses
                     if any(re.fullmatch(pattern, clause, re.I) for pattern in positive)]
    if len(score_clauses) != 1:
        return False
    other = [clause for clause in clauses if clause != score_clauses[0]]
    setups = [item['data'] for item in evidence
              if item.get('scope') == 'read_active_setup' and item.get('status') == 'completed'
              and isinstance(item.get('data'), dict) and item['data'].get('pair') == pair]
    setup = setups[0] if setups and all(row == setups[0] for row in setups) else None
    checked_text = plain
    for clause in other:
        source_part = re.fullmatch(
            r'(?:(?:de|het)\s+)?oudste\s+(?:onderliggende\s+)?(?:indicatorbron|bronmeting)'
            r'(?:\s*:\s*|\s+)(?:(?:is|was|dateert)\s+)?(?:(?:van|uit|op)\s+)?(.+)',
            clause, re.I)
        source_clause = bool(source_part and (
            _DATED_MOMENT.fullmatch(source_part[1]) or _DATE_ONLY.fullmatch(source_part[1])))
        if source_part and _DATE_ONLY.fullmatch(source_part[1]):
            date_text = source_part[1]
            try:
                if re.fullmatch(r'20\d{2}-\d{2}-\d{2}', date_text):
                    stated_day = datetime.fromisoformat(date_text).date()
                else:
                    day, month, year = re.fullmatch(
                        r'(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})', date_text, re.I).groups()
                    stated_day = datetime(int(year), _MONTHS[month.lower()], int(day)).date()
            except (AttributeError, KeyError, ValueError):
                return False
            observed = {_utc(item['data'].get('oldest_indicator_source_observed_at'))
                        for item in evidence if item.get('scope') == 'read_asset_scores'
                        and item.get('status') == 'completed' and isinstance(item.get('data'), dict)
                        and item['data'].get('pair') == pair}
            if (len(observed) != 1 or None in observed
                    or not all(at.date() == stated_day == at.astimezone(_AMSTERDAM).date()
                               for at in observed)):
                return False
            attested = next(iter(observed))
            checked_text = checked_text.replace(clause,
                f"De oudste indicatorbron is van {attested.strftime('%Y-%m-%d %H:%M:%S UTC')}", 1)
        band = re.fullmatch(
            r'(?:je|het|mijn)\s+opgeslagen\s+(?:plan|setup)'
            r'(?:\s+opgeslagen\s+setupnaam)?\s+heeft\s+een\s+band\s+van\s+'
            r'(\d+(?:[.,]\d+)?)\s*[–-]\s*(\d+(?:[.,]\d+)?)', clause, re.I)
        band_proved = bool(band and setup and all(type(setup.get(key)) in {int, float}
            for key in ('min_benchmark_score', 'max_benchmark_score'))
            and Decimal(band[1].replace(',', '.')) == Decimal(str(setup['min_benchmark_score']))
            and Decimal(band[2].replace(',', '.')) == Decimal(str(setup['max_benchmark_score'])))
        if not (source_clause or band_proved):
            return False
    return not other or bool(evidence) and current_source_moments_supported(
        checked_text, evidence, question=f'Wat is de score voor {pair}?',
    )


def verified_score_read_comparison(
    *, question: str, current: tuple[dict[str, Any], ...], previous: dict | None,
    uses_previous_response: bool, owner_user_id: int | None, conversation_id: str | None,
    turn_contract: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Compare two distinct owner-verified reads without making old data current."""
    from backend.services.asset_catalog_service import (
        DEFAULT_ASSET_CATALOG, positive_catalog_symbol_mentions,
        positive_trading_pair_mentions, excluded_trading_pair_mentions,
    )
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    from backend.services.finn_v2_verified_turn_context import project_verified_turn
    previous = previous or {}
    if (type(owner_user_id) is not int or owner_user_id <= 0 or not conversation_id
            or type(previous.get('owner_user_id')) is not int
            or previous.get('owner_user_id') != owner_user_id
            or previous.get('conversation_id') != conversation_id
            or previous.get('read_focus_is_immediate') is not True
            or previous.get('terminal_status') != 'completed'
            or not uses_previous_response
            or not re.search(r'\b(?:verander\w*|gewijzigd|anders|changed|different)\b', question, re.I)
            or _DATE_ONLY.search(question)
            or re.search(r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b|\b\d{1,2}[-/]\d{1,2}(?:[-/]\d{2,4})?\b",question,re.I)
            or re.search(r'\b(?:gisteren|afgelopen|historisch\w*|yesterday|historical|gestern|morgen|straks|volgende|toekomst\w*|tomorrow|next|future|heropen\w*)\b|\bweer\s+open\b|\b(?:vorige|previous)\b(?!\s+antwoord\b|\s+answer\b)',question,re.I)):
        return None
    facts=FinnV2RequestPreprocessorService().preprocess(message=question)
    if (facts.action_polarity not in {'read','evaluate'} or facts.financial_execution_intent
            or set(facts.explicit_entities) & {'bot','portfolio','profile','report','watchlist'}
            or re.search(r"\b(?:besluit\w*|beslissing\w*|voorstel\w*|order\w*|decision\w*)\b",question,re.I)):
        return None
    from backend.services.finn_v2_turn_contract import _requested_fields, requests_comparison
    score_subject=bool(re.search(r"\b(?:score\w*|benchmark\w*)\b",question,re.I))
    situation_subject=bool(re.search(r"\b(?:situatie|situation|lage)\b",question,re.I)
                           and re.search(r"\b(?:plan|setup|strategie|strategy)\b",question,re.I))
    if (not (score_subject or situation_subject)
            or set(_requested_fields(question)) - {'asset'}
            or requests_comparison(question)
            or (turn_contract or {}).get('answer_type') in {'compare','weigh','list'}):
        return None
    prior=project_verified_turn(previous)
    if not prior:
        return None
    def snapshot(rows):
        projections=[]
        checked_instants=[]
        for item in rows:
            if item.get('scope')!='read_asset_scores':
                continue
            data=item.get('data')
            clock=item.get('score_temporality') or {}
            if (item.get('status')!='completed' or not isinstance(data,dict) or not isinstance(clock,dict)
                    or data.get('source_status')!='available'
                    or clock.get('kind')!='last_available_snapshot'
                    or clock.get('policy_status')!='available'
                    or clock.get('source_clock_valid') is not True):
                return None
            asset,quote,market,pair=(data.get(key) for key in ('symbol','quote_currency','market_id','pair'))
            if not isinstance(asset,str) or not isinstance(quote,str) or not isinstance(pair,str):
                return None
            if item.get('asset') not in {None,asset}:
                return None
            catalog=DEFAULT_ASSET_CATALOG.get(asset) or {}
            bound = ((catalog.get('asset_class')=='crypto' and quote in {'EUR','USDT'}
                      and type(market) is int and market>0)
                     or (catalog.get('asset_class') in {'stock','etf'} and market is None
                         and quote==catalog.get('quote_currency')))
            if not catalog or pair!=f'{asset}/{quote}' or not bound:
                return None
            value=data.get('benchmark_score')
            try:
                numeric=Decimal(str(value))
            except InvalidOperation:
                return None
            if type(value) not in {int,float} or not numeric.is_finite() or not 0<=numeric<=100:
                return None
            statuses=data.get('component_source_status') or {}
            reported=data.get('reported_scores') or {}
            if not isinstance(statuses,dict) or not isinstance(reported,dict):
                return None
            for key in ('market_score','macro_score','technical_score'):
                component=reported.get(key)
                if statuses.get(key)!='fresh' or type(component) not in {int,float}:
                    return None
                component_number=Decimal(str(component))
                if not component_number.is_finite() or not 0<=component_number<=100:
                    return None
            checked=_score_instant(clock.get('checked_at'))
            if checked is None:
                return None
            checked_instants.append(checked)
            oldest=_score_instant(data.get('oldest_indicator_source_observed_at'))
            if oldest is None or oldest>checked or oldest!=_score_instant(clock.get('oldest_indicator_source_observed_at')):
                return None
            projection={key:data.get(key) for key in ('symbol','quote_currency','market_id','pair',
                'benchmark_score','benchmark_weights','reported_scores','component_source_status',
                'component_source_observed_at','indicator_evidence','as_of','oldest_indicator_source_observed_at')}
            if projections and projection!=projections[0]:
                return None
            projections.append(projection)
        if not projections:
            return None
        return {**projections[0], '_checked_min':min(checked_instants), '_checked_max':max(checked_instants)}
    before=snapshot(prior['evidence']); after=snapshot(current)
    if before is None or after is None or after['_checked_min'] <= before['_checked_max']:
        return None
    # A previous tool read is not a score in the user's previous answer.
    # A question phrased against that answer needs a visible, source-matching
    # numeric baseline rather than a value that was only present in its trace.
    if re.search(r'\b(?:vorige antwoord|previous answer)\b', question, re.I):
        if not visible_score_baseline_asserted(
                previous.get('answer'), pair=before['pair'], value=before['benchmark_score'],
                evidence=tuple(prior['evidence'])):
            return None
    if any(before[key]!=after[key] for key in ('symbol','quote_currency','market_id','pair')):
        return None
    named=positive_catalog_symbol_mentions(question)
    pairs=positive_trading_pair_mentions(question)
    identity=(after['symbol'],after['quote_currency'])
    if ((named and named!={after['symbol']}) or (pairs and pairs!={identity})
            or identity in excluded_trading_pair_mentions(question)):
        return None
    def setup_ids(rows, score):
        ids=set()
        for item in rows:
            if item.get('scope')!='read_active_setup' or item.get('status')!='completed':
                continue
            data=item.get('data')
            value=data.get('setup_id') if isinstance(data,dict) else None
            if (type(value) is not int or value<=0 or item.get('asset') not in {None,score['symbol']}
                    or any(data.get(key)!=score[key] for key in ('symbol','quote_currency','market_id'))
                    or (score['market_id'] is not None and type(data.get('market_id')) is not int)
                    or (data.get('pair') or f"{data.get('symbol')}/{data.get('quote_currency')}")!=score['pair']):
                return set()
            ids.add(value)
        return ids
    old_setups=setup_ids(prior['evidence'],before); new_setups=setup_ids(current,after)
    def plan_version(rows, ids, score):
        if len(ids)!=1:
            return None
        selected=next(iter(ids))
        setups=[{key:value for key,value in item['data'].items() if key not in {'setups','setup_count'}}
                for item in rows if item.get('scope')=='read_active_setup'
                and item.get('status')=='completed' and isinstance(item.get('data'),dict)
                and item['data'].get('setup_id')==selected]
        strategies=[]
        for item in rows:
            if item.get('scope')!='read_linked_strategy' or item.get('status')!='completed':
                continue
            data=item.get('data')
            if (not isinstance(data,dict) or type(data.get('setup_id')) is not int
                    or data['setup_id']!=selected or item.get('asset') not in {None,score['symbol']}
                    or any(data.get(key)!=score[key] for key in ('symbol','quote_currency','market_id'))
                    or (score['market_id'] is not None and type(data.get('market_id')) is not int)
                    or (data.get('pair') or f"{data.get('symbol')}/{data.get('quote_currency')}")!=score['pair']):
                return None
            strategies.append({key:value for key,value in data.items() if key!='market_price_comparison'})
        if (not setups or not strategies or any(row!=setups[0] for row in setups)
                or any(row!=strategies[0] for row in strategies)
                or type(strategies[0].get('strategy_id')) is not int
                or strategies[0]['strategy_id']<=0):
            return None
        return setups[0],strategies[0]
    old_plan=plan_version(prior['evidence'],old_setups,before); new_plan=plan_version(current,new_setups,after)
    same_plan = len(old_setups)==1 and old_setups==new_setups and old_plan is not None and old_plan==new_plan
    # Source agreement never authorizes selecting another requested object.
    # Explicit names/IDs also need the existing current turn's resolved target.
    contract=turn_contract or {}
    targets=contract.get('targets') or []
    if targets and (any(not isinstance(row,dict) or type(row.get('setup_id')) is not int for row in targets)
                    or {row['setup_id'] for row in targets} != new_setups):
        return None
    plan_subject=bool(re.search(r"\b(?:plan|setup|strategie|strategy)\b",question,re.I))
    if plan_subject:
        if re.search(r"\b(?:ander\w*|tweede|alternatie\w*|other|another|zweite\w*)\s+(?:plan|setup|strategie|strategy)\b",question,re.I):
            return None
        numeric=list(re.finditer(r"\b(setup|plan|strategie|strategy)\s*#?\s*(\d+)\b",question,re.I))
        quoted=list(re.finditer(r"\b(setup|plan|strategie|strategy)\s+(?:genaamd\s+|named\s+)?[\"“‘']([^\"”’']+)[\"”’']",question,re.I))
        setup_name=(new_plan[0].get('name') if new_plan else '') or ''
        strategy_name=(new_plan[1].get('name') if new_plan else '') or ''
        strategy_id=new_plan[1].get('strategy_id') if new_plan else None
        known_names=[name for name in (setup_name,strategy_name) if isinstance(name,str) and name.strip()]
        named_matches=[match for name in known_names for match in re.finditer(
            rf"(?<!\w){re.escape(name)}(?!\w)",question,re.I)]
        explicit=bool(numeric or quoted or named_matches)
        if explicit:
            if not targets or new_plan is None:
                return None
            for match in numeric:
                expected=strategy_id if match[1].casefold() in {'strategie','strategy'} else next(iter(new_setups))
                if int(match[2])!=expected:
                    return None
            for match in quoted:
                expected=strategy_name if match[1].casefold() in {'strategie','strategy'} else setup_name
                if ' '.join(match[2].casefold().split())!=' '.join(expected.casefold().split()):
                    return None
            focus=contract.get('focused_strategy_id')
            if focus is not None and (type(focus) is not int or focus!=strategy_id):
                return None
    # Affirmatively consume the complete single-subject request. Finding one
    # matching source is not proof that an extra/excluded selection was read.
    # More complex questions retain their ordinary resolver/coach route.
    if any(marker in question.casefold() for marker in ('__target__','__instrument__')):
        return None
    normalized=question
    spans=[]
    if plan_subject:
        for match in sorted(numeric+quoted+named_matches,key=lambda match:(match.start(),-(match.end()-match.start()))):
            if any(left<=match.start() and match.end()<=right for left,right in spans):
                continue
            spans.append((match.start(),match.end()))
        for left,right in sorted(spans,reverse=True):
            normalized=normalized[:left]+' __target__ '+normalized[right:]
        if not spans:
            prefix=rf"(?:{re.escape(after['symbol'])}(?:/{re.escape(after['quote_currency'])})?[- ]?)?"
            normalized=re.sub(
                r"\b(?:mijn|dit|dat|die|deze|ditzelfde|hetzelfde|dezelfde|my|this|that|same)\s+"+prefix+
                r"(?:plan|setup|strategie|strategy)\b",' __target__ ',normalized,flags=re.I)
    catalog=DEFAULT_ASSET_CATALOG[after['symbol']]
    aliases=[after['pair'],after['symbol'],catalog.get('display_name') or '',*(catalog.get('aliases') or [])]
    for alias in sorted((value for value in aliases if value),key=len,reverse=True):
        normalized=re.sub(rf"(?<!\w){re.escape(alias)}(?!\w)",'__instrument__',normalized,flags=re.I)
    # Read-only instructions are constraints, not another requested subject.
    normalized=re.sub(
        r"(?:[.!?;]\s*)?(?:lees alleen|read only)(?:\s*[;,]\s*(?:wijzig niets|verander niets))?[.!?]*\s*$",
        '',normalized,flags=re.I)
    normalized=' '.join(normalized.casefold().split()).strip(' .!?;')
    normalized=re.sub(r'\s+([,:;?!])',r'\1',normalized)
    target=r"(?:(?:mijn|ditzelfde|hetzelfde|dezelfde|my|de|het|the)\s+)?(?:(?:plan|setup|strategie|strategy)\s+)?__target__"
    subject=r"(?:(?:de|die|deze|mijn|the|that|my)\s+)?(?:__instrument__[- ]?)?(?:score|benchmark(?:score)?|situatie|situation)"
    predicate=r"(?:nu |now |al |nog |inmiddels )?(?:veranderd|gewijzigd|anders|changed|different)"
    intro=r"(?:en nu[,;]? |and now[,;]? )?"
    since_answer=r"(?: sinds (?:je|mijn|het) vorige antwoord| since (?:your|my|the) previous answer)?"
    direct=rf"{intro}(?:hoe |how )?(?:is|zijn|has) {subject} {predicate}(?: (?:voor|bij|in|van|for) {target})?{since_answer}"
    preposed=rf"{intro}(?:voor|bij|for) {target}[,:]? (?:is|zijn|has) {subject} {predicate}"
    intervening=rf"{intro}(?:is|zijn|has) {subject} (?:voor|bij|in|van|for) {target} {predicate}{since_answer}"
    if not re.fullmatch(rf"(?:{direct}|{preposed}|{intervening})",normalized,re.I):
        return None
    if plan_subject and normalized.count('__target__')!=1:
        return None
    return {'pair':after['pair'],'symbol':after['symbol'],'market_id':after['market_id'],
            'before':before,'after':after,'setup_id':next(iter(new_setups)) if same_plan else None,
            'previous_run_id':prior['run_id']}


def render_verified_score_read_comparison(comparison: dict[str, Any], *, user_time_zone: str | None = None) -> str:
    """Only this typed projection may attest a prior/current numeric comparison."""
    from backend.services.finn_v2_coach_source_fallback import _source_moment
    def number(value):
        return format(Decimal(str(value)).normalize(),'f').replace('.',',')
    before,after=comparison['before'],comparison['after']
    old,new=before['benchmark_score'],after['benchmark_score']
    pair=comparison['pair']
    if old!=new:
        text=f'De gelezen benchmarkscore voor {pair} veranderde van {number(old)} in de vorige uitlezing naar {number(new)} in deze uitlezing.'
    else:
        text=f'De gelezen benchmarkscore voor {pair} bleef {number(new)} in deze twee uitlezingen; dat bewijst niet dat de hele marktsituatie gelijk bleef.'
    if before['oldest_indicator_source_observed_at']==after['oldest_indicator_source_observed_at']:
        text+=' De oudste indicatorbron heeft in beide uitlezingen hetzelfde bronmoment; dat betekent niet dat alle onderdelen ongewijzigd zijn.'
    else:
        old_at=_source_moment(before['oldest_indicator_source_observed_at'],user_time_zone)
        new_at=_source_moment(after['oldest_indicator_source_observed_at'],user_time_zone)
        text+=f' De oudste indicatorbron was {old_at} bij de vorige uitlezing en is {new_at} bij deze uitlezing.'
    text+=' Deze scorevergelijking bewijst op zichzelf geen nieuwe botbeoordeling of uitgevoerde order.'
    return text
