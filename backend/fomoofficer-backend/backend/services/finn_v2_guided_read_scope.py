"""Server-owned labels and safe follow-up questions for a narrowed coach read."""

from __future__ import annotations

import re
import math
from decimal import Decimal
from collections.abc import Mapping
from typing import Any

from backend.services.finn_v2_coach_source_fallback import _number, _source_moment
from backend.services.finn_v2_verified_setup_reference import (
    plan_source_request_kind as _plan_source_request_kind, position_reference_assets as _read_asset_mentions,
)


SCOPE_LABELS = {
    "nl": {
        "read_profile": "je profiel", "read_active_setup": "je opgeslagen setup",
        "read_linked_strategy": "je strategie", "read_linked_bot": "je botplan",
        "read_review_history": "het botbesluit", "read_bot_status": "de botstatus",
        "read_portfolio": "je portefeuille", "read_asset_scores": "de score",
        "read_market_snapshot": "de koers", "read_latest_report": "het rapport",
    },
    "en": {
        "read_profile": "your profile", "read_active_setup": "your saved setup",
        "read_linked_strategy": "your strategy", "read_linked_bot": "your bot plan",
        "read_review_history": "the bot decision", "read_bot_status": "the bot status",
        "read_portfolio": "your portfolio", "read_asset_scores": "the score",
        "read_market_snapshot": "the quote", "read_latest_report": "the report",
    },
    "de": {
        "read_profile": "dein Profil", "read_active_setup": "dein gespeichertes Setup",
        "read_linked_strategy": "deine Strategie", "read_linked_bot": "dein Bot-Plan",
        "read_review_history": "die Bot-Entscheidung", "read_bot_status": "der Bot-Status",
        "read_portfolio": "dein Portfolio", "read_asset_scores": "der Score",
        "read_market_snapshot": "der Kurs", "read_latest_report": "der Bericht",
    },
}


def render_selected_setup_source_recovery(
    evidence: tuple[dict[str, Any], ...], contract: dict[str, Any] | None,
    *, locale: str = "nl", user_time_zone: str | None = None,
) -> str | None:
    """Keep an exact owner-read plan useful when supplemental clocks fail.

    This does not reuse rejected prose, certify market eligibility, infer a
    score requirement, or pick a plan from an asset name alone.
    """
    targets = (contract or {}).get("targets") or []
    if len(targets) != 1 or not isinstance(targets[0], dict):
        return None
    target = targets[0]
    identity = target.get("setup_id")
    if type(identity) is not int or identity <= 0:
        return None
    reads = [item["data"] for item in evidence
             if item.get("scope") == "read_active_setup" and item.get("status") == "completed"
             and isinstance(item.get("data"), dict)]
    if not reads or any(row != reads[0] for row in reads):
        return None
    row = reads[0]
    asset = str(row.get("symbol") or "").upper()
    pair = str(row.get("pair") or "").upper()
    if (row.get("setup_id") != identity or not target.get("name")
            or row.get("name") != target["name"]
            or asset != str((target.get("evidence") or {}).get("symbol") or "").upper()
            or not re.fullmatch(r"[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)", pair)
            or pair.split("/")[0] != asset):
        return None
    from backend.services.finn_v2_coach_source_fallback import _selected_setup_sources_match
    if not _selected_setup_sources_match(evidence, asset, str((contract or {}).get("question") or ""), ("setup",), identity):
        return None
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    name = safe_setup_choice_name(row["name"])
    lo, hi = (_number(row.get(key)) for key in ("min_benchmark_score", "max_benchmark_score"))
    language = locale.split("-")[0].lower()
    index = {"nl": 0, "en": 1, "de": 2}.get(language, 0)
    lines = [(
        f"Je gekozen setup ‘{name}’ hoort bij {pair}.",
        f"Your selected setup ‘{name}’ belongs to {pair}.",
        f"Dein ausgewähltes Setup ‘{name}’ gehört zu {pair}.",
    )[index]]
    if lo is None and hi is None and all(row.get(key) is None for key in
            ("min_benchmark_score", "max_benchmark_score")):
        lines.append(("Er is geen benchmarkscorefilter opgeslagen voor deze setup.",
                      "No benchmark score filter is saved for this setup.",
                      "Für dieses Setup ist kein Benchmark-Scorefilter gespeichert.")[index])
    elif lo is not None and hi is not None:
        if not 0 <= Decimal(lo.replace(",", ".")) <= Decimal(hi.replace(",", ".")) <= 100:
            return None
        lines.append((f"De opgeslagen benchmarkscoreband is {lo}–{hi}.",
                      f"The saved benchmark score range is {lo}–{hi}.",
                      f"Der gespeicherte Benchmark-Scorebereich ist {lo}–{hi}.")[index])
    else:
        lines.append(("De opgeslagen benchmarkscorevoorwaarde is niet volledig.",
                      "The saved benchmark score condition is incomplete.",
                      "Die gespeicherte Benchmark-Scorebedingung ist unvollständig.")[index])
    # A rejected model clock does not make the completed source read unknown.
    # Reuse the same selected-market renderer, then verify the entire typed
    # answer. Never carry any part of the rejected model prose into recovery.
    source_question = str((contract or {}).get("question") or "")
    from backend.services.finn_v2_source_moment_claims import _DATE_ONLY, _MONTH_PATTERN
    label_words = _DATE_ONLY.sub(" ", row["name"])
    label_words = re.sub(r"\b\d{1,2}\s*(?:" + _MONTH_PATTERN + r")\b", " ", label_words, flags=re.I)
    label_words = re.sub(r"\b(?:gisteren|vorige|afgelopen|historisch\w*|yesterday|previous|historical|last week|gestern)\b", " ", label_words, flags=re.I)
    temporal_question = ("" if re.search(r"[a-z]", label_words, re.I)
                         and " ".join(source_question.split()).casefold()
                         == " ".join(row["name"].split()).casefold() else source_question)
    historical_question = bool(
        (" ".join(source_question.split()).casefold() == " ".join(row["name"].split()).casefold()
         and not re.search(r"[a-z]", label_words, re.I))
        or _DATE_ONLY.search(temporal_question)
        or re.search(r"\b\d{1,2}\s*(?:" + _MONTH_PATTERN + r")\b", temporal_question, re.I)
        or re.search(r"\b(?:gisteren|vorige|afgelopen|historisch\w*|toen|destijds|"
                     r"yesterday|previous|historical|last week|then|gestern|damals)\b", temporal_question, re.I)
    )
    if index == 0 and source_question and not historical_question:
        from backend.services.finn_v2_coach_source_fallback import (
            render_coach_source_fallback, coach_source_coverage_gap, exact_pair_read_evidence, _rows,
        )
        from backend.services.finn_v2_coach_evidence_plan import verified_coach_benchmark
        from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
        from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
        from backend.services.finn_v2_turn_contract import turn_contract_gap
        topics = ("setup", "score")
        scoped = exact_pair_read_evidence(evidence, asset, pair)
        score_reads = [item for item in scoped or () if item.get("scope") == "read_asset_scores"
                       and item.get("status") == "completed"]
        attested = bool(score_reads) and all(
            isinstance(item.get("score_temporality"), dict)
            and item["score_temporality"].get("policy_status") == "available"
            and item["score_temporality"].get("source_clock_valid") is True
            and item["score_temporality"].get("oldest_indicator_source_observed_at")
            for item in score_reads
        )
        recovered = render_coach_source_fallback(
            asset=asset, topics=topics, evidence=scoped or (), question=pair,
            user_time_zone=user_time_zone, selected_setup_id=identity,
        )
        if attested and recovered and verified_coach_benchmark(pair, ({"result":{"results":list(evidence)}},)) is not None:
            details = list(lines)
            details.append("Dit is de laatst beschikbare momentopname, geen continue live meting.")
            next_control = None
            if row.get("setup_type") == "dca":
                frequency = {"daily":"dagelijks", "weekly":"wekelijks", "monthly":"maandelijks"}.get(row.get("dca_frequency"))
                if frequency:
                    details.append(f"De opgeslagen DCA-frequentie is {frequency}.")
                    if lo is None and hi is None:
                        next_control = "Volgende controle: toets de opgeslagen DCA-instellingen en het bedrag bij deze setup."
            strategies = _rows(scoped or (), "read_linked_strategy", asset)
            strategy = strategies[0] if len(strategies) == 1 else {}
            if type(strategy.get("setup_id")) is int and strategy["setup_id"] == identity:
                amount = _number(strategy.get("base_amount"))
                currency = strategy.get("currency")
                if (strategy.get("execution_mode") == "fixed" and amount is not None
                        and Decimal(amount.replace(",", ".")) > 0 and currency in {"EUR","USD","USDT"}):
                    details.append(f"Het opgeslagen vaste strategiebedrag is {amount} {currency}.")
                bots = _rows(scoped or (), "read_linked_bot", asset)
                if len(bots) == 1:
                    bot = bots[0]
                    if (type(bot.get("bot_id")) is int and bot["bot_id"] > 0
                            and type(bot.get("setup_id")) is int and bot["setup_id"] == identity
                            and type(strategy.get("strategy_id")) is int and strategy["strategy_id"] > 0
                            and type(bot.get("strategy_id")) is int and bot["strategy_id"] == strategy["strategy_id"]
                            and bot.get("symbol") == asset and bot.get("pair") == pair
                            and bot.get("quote_currency") == pair.split("/")[1]
                            and type(bot.get("market_id")) is type(row.get("market_id"))
                            and bot.get("market_id") == row.get("market_id")
                            and bot.get("is_live") is False):
                        state = {"paused":"gepauzeerd", "active":"actief"}.get(bot.get("operational_status"))
                        mode = " in handmatige modus" if bot.get("mode") == "manual" else ""
                        if state and bot.get("is_active") is (bot.get("operational_status") == "active"):
                            details.append(f"De gekoppelde Paper-bot staat {state}{mode}; dit bewijst geen uitgevoerde order.")
                if strategy.get("price_currency_status") == "unconfirmed":
                    details.append("De valuta van de opgeslagen prijsniveaus is niet bevestigd. Bevestig die voordat je deze niveaus met een koers vergelijkt.")
                    next_control = "Volgende controle: bevestig eerst de valuta van de opgeslagen prijsniveaus voordat je die met een koers vergelijkt."
            if next_control:
                recovered = recovered.rsplit("\n", 1)[0] + "\n" + next_control
            candidate = " ".join(details) + "\n" + recovered
            if (not coach_source_coverage_gap(asset=asset, topics=topics, evidence=scoped or (),
                    answer=candidate, question=pair, user_time_zone=user_time_zone, selected_setup_id=identity)
                    and current_source_moments_supported(candidate, evidence,
                        question=str((contract or {}).get("question") or ""), typed_recovery=True,
                        user_time_zone=user_time_zone)
                    and FinnResponsesAnswerVerifier._saved_entity_type_supported(candidate, evidence, user_message=pair)
                    and FinnResponsesAnswerVerifier._profile_presence_claim_supported(candidate, evidence)
                    and FinnResponsesAnswerVerifier._price_relation_claim_supported(candidate, evidence)
                    and turn_contract_gap(contract or {}, candidate, typed_recovery=True) is None):
                return candidate
    lines.append((
        "De actuele marktvergelijking kan ik nog niet met betrouwbare bronmomenten onderbouwen. "
        "Wil je eerst de opgeslagen instapregels bespreken of een eventuele botkoppeling controleren?",
        "I cannot yet support the current market comparison with reliable source times. "
        "Would you like to discuss the saved entry rules or check a possible bot link first?",
        "Den aktuellen Marktvergleich kann ich noch nicht mit verlässlichen Quellzeiten belegen. "
        "Möchtest du zuerst die gespeicherten Einstiegsregeln besprechen oder eine mögliche Bot-Verknüpfung prüfen?",
    )[index])
    return " ".join(lines)


def verified_paper_asset_positions(bots: list[Any]) -> list[dict[str, Any]]:
    """Aggregate only complete, owner-read Paper bot valuations by base asset."""
    assets: dict[str, dict[str, Any]] = {}
    incomplete: set[str] = set()
    seen: set[tuple[str, int]] = set()
    for row in bots:
        if not isinstance(row, Mapping) or row.get("is_live") is not False:
            continue
        symbol = str(row.get("symbol") or "").upper().split("/", 1)[0]
        if not re.fullmatch(r"[A-Z][A-Z0-9]{0,14}", symbol):
            continue
        qty, value = row.get("position_qty"), row.get("position_value_eur")
        if (row.get("valuation_status") == "unfunded"
                and qty in (None, 0, 0.0) and value in (None, 0, 0.0)):
            continue
        bot_id = row.get("bot_id")
        key = (symbol, bot_id)
        if (type(bot_id) is not int or bot_id <= 0 or key in seen
                or row.get("valuation_status") != "available" or row.get("valuation_available") is not True
                or type(qty) not in {int, float} or type(value) not in {int, float}
                or not math.isfinite(qty) or not math.isfinite(value)
                or qty < 0 or value < 0):
            incomplete.add(symbol)
            continue
        seen.add(key)
        asset = assets.setdefault(symbol, {"asset": symbol, "position_qty": 0.0,
                                           "position_value_eur": 0.0, "bot_count": 0})
        asset["position_qty"] += qty
        asset["position_value_eur"] += value
        asset["bot_count"] += 1
    return [value for symbol, value in sorted(assets.items()) if symbol not in incomplete]


def render_profile_plan_source_recovery(evidence, contract, *, locale="nl"):
    """Explain a style follow-up from fresh profile/inventory, without price levels."""
    if not str(locale).lower().startswith("nl") or not re.search(
        r"\b(?:handelsstijl|profiel|risicoprofiel|trading\s*stijl)\b",
        str((contract or {}).get("question") or ""), re.I,
    ):
        return None
    targets = (contract or {}).get("targets") or []
    if len(targets) != 1 or not isinstance(targets[0], dict):
        return None
    target = targets[0]
    completed = [item for item in evidence if item.get("status") == "completed"
                 and isinstance(item.get("data"), dict)]
    profiles = [item["data"] for item in completed if item.get("scope") == "read_profile"]
    inventories = [item["data"] for item in completed if item.get("scope") == "read_saved_setup_inventory"]
    if (not profiles or any(row != profiles[0] for row in profiles)
            or profiles[0].get("has_profile") is not True or not inventories
            or any(row != inventories[0] or row.get("complete") is not True for row in inventories)):
        return None
    candidates = [row for row in inventories[0].get("setups") or []
                  if isinstance(row, dict) and type(row.get("setup_id")) is int
                  and row["setup_id"] == target.get("setup_id")]
    if len(candidates) != 1:
        return None
    row = candidates[0]
    asset = str((target.get("evidence") or {}).get("symbol") or "").upper()
    if any(data.get("asset_filter") not in {None, asset}
           or data.get("quote_currency_filter") not in {None, row.get("quote_currency")}
           or (data.get("setup_count") is not None and data["setup_count"] != len(data.get("setups") or []))
           for data in inventories):
        return None
    question = str(contract.get("question") or "")
    from backend.services.asset_catalog_service import mentioned_catalog_symbols, positive_trading_pair_mentions
    mentioned = mentioned_catalog_symbols(question)
    raw_pairs = re.findall(r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", question, re.I)
    if (mentioned and mentioned != {asset}
            or raw_pairs and positive_trading_pair_mentions(question) != {tuple(str(row.get("pair") or "").upper().split("/"))}
            or any(re.search(r"\b(?:niet|geen|not|no|nicht|kein\w*)\s*$", question[:match.start()], re.I)
                   for match in re.finditer(r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", question, re.I))):
        return None
    # Validate the selected inventory row without inventing a tool read.
    from backend.services.finn_v2_coach_source_fallback import _selected_setup_sources_match
    if (type(target.get("setup_id")) is not int or row.get("name") != target.get("name")
            or not _selected_setup_sources_match(
                evidence, asset, str(contract.get("question") or ""),
                ("setup",), target["setup_id"], inventory_setup=row)):
        return None
    from backend.services.finn_v2_profile_readback import _NL_VALUES
    profile = profiles[0].get("trader_profile") or {}
    if not isinstance(profile, dict):
        return None
    if any(not isinstance(profile.get(field, []), list)
           for field in ("trader_types", "risk_profiles", "investment_goals")):
        return None
    labels = [str(_NL_VALUES[value]) for field in ("trader_types", "risk_profiles", "investment_goals")
              for value in profile.get(field) or [] if isinstance(value, str) and value in _NL_VALUES]
    if not labels:
        return None
    lo, hi = (_number(row.get(key)) for key in ("min_benchmark_score", "max_benchmark_score"))
    from decimal import Decimal
    if lo is None or hi is None or not 0 <= Decimal(lo.replace(",", ".")) <= Decimal(hi.replace(",", ".")) <= 100:
        return None
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    name = safe_setup_choice_name(row["name"])
    return (f"Je opgeslagen profiel noemt {', '.join(labels)}. Je setup ‘{name}’ "
            f"legt een benchmarkscoreband van {lo}–{hi} vast. Die vooraf gekozen voorwaarde "
            "geeft je een vaste controle voordat je een volgende aankoop overweegt. "
            "Voor deze uitleg gebruik ik geen actuele score of prijsniveau. "
            "Volgende check: lees de benchmark voor deze setup opnieuw en vergelijk die met "
            "de opgeslagen band. Wil je dat ik die vergelijking eerst controleer?")


def render_setup_inventory_source_question(evidence, contract, *, locale="nl", user_time_zone=None):
    """Retain an actual multi-plan choice instead of an abstract source choice."""
    if str(locale).split("-")[0] != "nl":
        return None
    question = str((contract or {}).get("question") or "")
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    facts = FinnV2RequestPreprocessorService().preprocess(message=question)
    if (facts.action_polarity not in {"read", "evaluate"} or facts.financial_execution_intent
            or not re.search(r"\b(?:plan\w*|setup\w*|strateg\w*)\b", question, re.I)
            or re.search(r"\bbot\w*\b|\w+-bot\b|\b(?:setup|plan)\s*#?\s*\d+\b", question, re.I)
            or (contract or {}).get("focused_setup_id") is not None
            or (contract or {}).get("focused_strategy_id") is not None
            or (contract or {}).get("saved_subject_reference")):
        return None
    if re.search(r"\b[A-Z][A-Z0-9]*/[A-Z]+\b", question, re.I):
        return None
    assets = _read_asset_mentions(question)
    if len(assets) != 1:
        return None
    asset = next(iter(assets))
    inventories = [item["data"] for item in evidence
                   if item.get("scope") == "read_saved_setup_inventory" and item.get("status") == "completed"
                   and isinstance(item.get("data"), dict)]
    if not inventories or any(row != inventories[0] or row.get("complete") is not True
            or row.get("asset_filter") not in {None, asset} or row.get("timeframe_filter") is not None
            or row.get("quote_currency_filter") is not None or not isinstance(row.get("setups"), list)
            or row.get("setup_count") not in (None, len(row["setups"])) for row in inventories):
        return None
    from backend.services.finn_v2_coach_source_fallback import _selected_setup_sources_match
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name, explicitly_named_setup
    relevant = [row for row in inventories[0]["setups"] if isinstance(row, dict)
                and str(row.get("symbol") or "").upper() == asset]
    # Resolved model IDs are not a user's selection. The complete owner
    # inventory, not zero/one arbitrary model target, defines these choices.
    targets = [{"setup_id": row.get("setup_id"), "name": row.get("name")} for row in relevant]
    if len(targets) < 2:
        return None
    matches = []
    for target in targets:
        rows = [row for row in inventories[0]["setups"] if isinstance(row, dict)
                and type(row.get("setup_id")) is int and row["setup_id"] == target.get("setup_id")]
        if (len(rows) != 1 or rows[0].get("name") != target.get("name")
                or not _selected_setup_sources_match(
                    tuple(item for item in evidence if item.get("scope") == "read_saved_setup_inventory"),
                    asset, question, ("setup",), rows[0]["setup_id"], inventory_setup=rows[0])):
            return None
        matches.append(rows[0])
    if (len({row["setup_id"] for row in matches}) != len(matches)
            or {row["setup_id"] for row in matches} != {row.get("setup_id") for row in relevant}
            or explicitly_named_setup(question, relevant)):
        return None
    names = ", ".join(f"‘{safe_setup_choice_name(row['name'])}’ ({row['pair']})" for row in matches[:5])
    rest = f" en {len(matches)-5} andere" if len(matches) > 5 else ""
    parent_prefix = ""
    portfolios = [item["data"] for item in evidence if item.get("scope") == "read_portfolio"
                  and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                  and item.get("asset") in (None, asset) and item["data"].get("environment") in (None, "paper")]
    held_snapshots = []
    held_rows = []
    for data in portfolios:
        bots = [bot for bot in data.get("bots") or [] if isinstance(bot, dict)
                and bot.get("is_live") is False and str(bot.get("symbol") or "").upper().split("/")[0] == asset]
        if any(type(bot.get("bot_id")) is not int or type(bot.get("setup_id")) is not int
               or type(bot.get("position_qty")) not in {int, float}
               or not math.isfinite(bot["position_qty"]) or bot["position_qty"] < 0 for bot in bots):
            held_snapshots = []
            break
        held = [bot for bot in bots if bot["position_qty"] > 0]
        held_snapshots.append({(bot.get("bot_id"), bot.get("setup_id"), bot["position_qty"]) for bot in held})
        held_rows.extend(held)
    if held_snapshots and all(value == held_snapshots[0] for value in held_snapshots) and len(held_snapshots[0]) == 1:
        bot_id, parent_id, _qty = next(iter(held_snapshots[0]))
        parents = [row for row in matches if row["setup_id"] == parent_id]
        if type(bot_id) is int and len(parents) == 1 and all(
            (not bot.get("pair") or bot["pair"] == parents[0]["pair"])
            and ("/" not in str(bot.get("symbol") or "") or bot["symbol"] == parents[0]["pair"])
            and (bot.get("quote_currency") is None or bot["quote_currency"] == parents[0]["quote_currency"])
            and (not bot.get("trading_pair") or bot["trading_pair"] == parents[0]["pair"])
            and (bot.get("market_id") is None or bot["market_id"] == parents[0].get("market_id"))
            for bot in held_rows
        ):
            parent = parents[0]
            parent_prefix = (f"Je huidige Paper-positie is via bot {bot_id} gekoppeld aan setup "
                             f"‘{safe_setup_choice_name(parent['name'])}’ ({parent['pair']}). "
                             "Dit bewijst het aankoop-paar van een eerdere order niet. ")
            from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback, coach_source_coverage_gap
            scoped_question = f"Wat betekenen mijn {parent['pair']}-planvoorwaarden voor mijn Paper-positie? Lees alleen."
            topics = ("profile", "setup", "score")
            checked = render_coach_source_fallback(asset=asset, topics=topics, evidence=evidence,
                question=scoped_question, selected_setup_id=parent_id, user_time_zone=user_time_zone)
            if checked and not coach_source_coverage_gap(asset=asset, topics=topics, evidence=evidence,
                    answer=checked, question=scoped_question, selected_setup_id=parent_id, user_time_zone=user_time_zone):
                return parent_prefix + checked
            lo, hi = (_number(parent.get(key)) for key in ("min_benchmark_score", "max_benchmark_score"))
            if lo is not None and hi is not None:
                parent_prefix += (f"Dat plan heeft een opgeslagen scoreband {lo}–{hi}. ")
    return (parent_prefix + f"Je hebt meerdere opgeslagen {asset}-setups: {names}{rest}. "
            "Welke setup wil je met je positie vergelijken? Dan controleer ik eerst de instap- en risicoregels van dat plan.")


def coherent_marked_actor_read_projection(message, evidence, marked_rows, bot_id):
    """Project one server-marked owner actor across repeated completed reads.

    The projection is for typed rendering only. The caller must retain the
    original evidence for source, conflict, amount and turn-contract checks.
    Every later observation of the actor's current typed nodes must agree;
    a narrow unverified focus may omit bots, but a full account may not.
    """
    from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
    if current_owner_source_conflicts(evidence, question=message):
        return None
    direct_scopes = {"read_active_setup", "read_linked_strategy", "read_linked_bot",
                     "read_bot_status", "read_asset_scores"}
    def key(row):
        data, scope = row["data"], row["scope"]
        field = {"read_active_setup": "setup_id", "read_linked_strategy": "strategy_id",
                 "read_linked_bot": "bot_id", "read_bot_status": "bot_id"}.get(scope)
        return (scope, data.get(field)) if field else (scope, data.get("pair"), data.get("market_id"))
    def material(row):
        data = dict(row["data"])
        if row["scope"] == "read_bot_status":
            data.pop("read_at", None)
        return data
    originals = {}
    for row in marked_rows:
        if (row.get("scope") not in direct_scopes or row.get("status") != "completed"
                or not isinstance(row.get("data"), dict)):
            continue
        identity = key(row)
        if identity in originals and material(row) != originals[identity]:
            return None
        originals[identity] = material(row)
    if not originals or ("read_linked_bot", bot_id) not in originals:
        return None
    for row in evidence:
        if row.get("scope") not in direct_scopes or not isinstance(row.get("data"), dict):
            continue
        identity = key(row)
        if identity in originals and (row.get("status") != "completed" or material(row) != originals[identity]):
            return None
    views = [row["data"] for row in evidence if row.get("scope") == "read_portfolio"
        and row.get("status") == "completed" and not row.get("asset")
        and isinstance(row.get("data"), dict)]
    complete = [view for view in views if view.get("focus_status") != "unverified_workspace_bot"]
    if not complete or any(not isinstance(view.get("bots"), list) for view in views):
        return None
    baseline = complete[0]
    actor = [bot for bot in baseline["bots"] if isinstance(bot, dict) and bot.get("bot_id") == bot_id]
    if len(actor) != 1:
        return None
    # Focus metadata and extra siblings describe view scope. Compare every
    # supplied same-actor field and account amount/valuation clock instead;
    # a truly complete account cannot omit the actor. A narrow, unverified
    # empty projection is unknown, while a supplied conflicting actor is not.
    account_fields = ("global", "valuation_as_of", "valuation_available", "valuation_status",
                      "covered_scopes", "broker_holdings")
    for view in views:
        if any(view.get(field) != baseline.get(field) for field in account_fields):
            return None
        if _account_snapshot_facts(view).get("environment") != _account_snapshot_facts(baseline).get("environment"):
            return None
        copies = [bot for bot in view["bots"] if isinstance(bot, dict) and bot.get("bot_id") == bot_id]
        if (len(copies) > 1 or copies and copies[0] != actor[0]
                or not copies and view.get("focus_status") != "unverified_workspace_bot"):
            return None
    return tuple(marked_rows)


def unique_held_paper_read_subject(message: str, evidence: tuple[dict[str, Any], ...]):
    """Return one current owner position, never a page or model bot default.

    The whole Paper account and complete owner inventory must independently
    prove the same current actor and parent. A zero-position sibling is fine;
    another held, malformed or conflicting actor makes the subject unknown.
    """
    from backend.services.asset_catalog_service import (
        excluded_catalog_symbol_mentions, excluded_trading_pair_mentions,
        positive_catalog_symbol_mentions, positive_trading_pair_mentions,
        resolve_catalog_symbol,
    )
    from backend.services.finn_v2_coach_source_fallback import (
        _account_paper_snapshot_amounts, _account_snapshot_facts, _paper_inventory_parent,
    )
    if re.search(r"\bLive\b", message, re.I) or current_owner_source_conflicts(evidence, question=message):
        return None
    portfolios = [row['data'] for row in evidence if row.get('scope') == 'read_portfolio'
        and row.get('status') == 'completed' and not row.get('asset')
        and isinstance(row.get('data'), dict)]
    if (not portfolios or any(_account_snapshot_facts(row) != _account_snapshot_facts(portfolios[0])
            for row in portfolios) or _account_paper_snapshot_amounts(portfolios[0]) is None
            or any(row.get('focused_bot_id') is not None or row.get('focus_status') not in (None, 'unfiltered')
                   for row in portfolios)):
        return None
    bots = portfolios[0].get('bots')
    if not isinstance(bots, list) or not bots:
        return None
    quantities = []
    for bot in bots:
        if not isinstance(bot, dict) or bot.get('is_live') is not False:
            return None
        qty = bot.get('position_qty')
        if type(qty) not in {int, float} or not math.isfinite(qty) or qty < 0:
            return None
        quantities.append(qty)
    held = [bot for bot, qty in zip(bots, quantities) if qty > 0]
    if len(held) != 1:
        return None
    bot = held[0]
    assets = positive_catalog_symbol_mentions(message)
    pairs = positive_trading_pair_mentions(message)
    if bot.get('symbol') in excluded_catalog_symbol_mentions(message):
        return None
    if len(assets) > 1 or len(pairs) > 1:
        return None
    if assets and bot.get('symbol') not in assets:
        return None
    parent = _paper_inventory_parent(evidence, bots,
        selected_setup_id=bot.get('setup_id'), selected_bot_id=bot.get('bot_id'),
        allow_scoped_inventory=True)
    excluded_pairs = {(resolve_catalog_symbol(base) or base, quote)
        for base, quote in excluded_trading_pair_mentions(message)}
    if (parent is None or tuple(parent['pair'].split('/')) in excluded_pairs
            or pairs and tuple(parent['pair'].split('/')) not in pairs):
        return None
    return parent, bot, portfolios[0]


def known_read_facts(
    message: str, evidence: tuple[dict[str, Any], ...], locale: str,
    user_time_zone: str | None = None, *, position_subject: bool | None = None,
) -> list[str]:
    """State only small, unambiguous facts from this turn's completed owner reads."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language != "nl":
        return []
    from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
    if position_subject is None:
        position_subject = current_position_plan_request(message)
    pairs = {pair.upper() for pair in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", message, re.I,
    )}
    if len(pairs) > 1:
        return []
    pair = next(iter(pairs)) if pairs else None
    if pair:
        from backend.services.asset_catalog_service import positive_trading_pair_mentions
        if (positive_trading_pair_mentions(message) != {tuple(pair.split("/"))}
                or any(re.search(r"\b(?:niet|geen|not|no|nicht|kein\w*)\s*$",
                                 message[:match.start()], re.I)
                       for match in re.finditer(re.escape(pair), message, re.I))):
            return []
    from backend.services.finn_v2_bot_subject_claims import positive_bot_ids
    bots = positive_bot_ids(message)
    bot_id = next(iter(bots)) if len(bots) == 1 else None
    rows = [item for item in evidence if item.get("status") == "completed"
            and isinstance(item.get("data"), Mapping)]
    facts: list[str] = []
    if (re.search(r"\b(?:cash|kas)\b", message, re.I)
            and not re.search(r"\bLive\b", message, re.I)):
        from backend.services.finn_v2_coach_source_fallback import (
            _account_paper_snapshot_amounts, _account_snapshot_facts, _money,
        )
        owner_portfolios = [item["data"] for item in rows
            if item.get("scope") == "read_portfolio" and not item.get("asset")]
        actor_modes = [bot.get("is_live") for item in rows
            for bot in ((item["data"].get("bots") or []) if item.get("scope") == "read_portfolio"
                        else [item["data"]] if item.get("scope") in {"read_linked_bot", "read_bot_status"}
                        else (item["data"].get("latest_bot_decisions") or [])
                        if item.get("scope") == "read_review_history" else [])
            if isinstance(bot, dict) and bot_id is not None and bot.get("bot_id") == bot_id]
        paper_actor = (bot_id is None or bool(actor_modes)
                       and all(mode is False for mode in actor_modes))
        if (paper_actor and owner_portfolios and all(_account_snapshot_facts(view) ==
                                    _account_snapshot_facts(owner_portfolios[0])
                                    for view in owner_portfolios)):
            amounts = _account_paper_snapshot_amounts(owner_portfolios[0])
            if amounts is not None:
                at = _source_moment(owner_portfolios[0].get("read_at"), user_time_zone)
                facts.append(f"Je volledige Paper-portefeuille heeft €{_money(amounts[1])} kas"
                    + (f", uitgelezen op {at}." if at else "."))
    if pair:
        inventory_reads = [item["data"] for item in rows
                           if item.get("scope") == "read_saved_setup_inventory"]
        inventory_conflicts = _inventory_projection_conflicts(tuple(
            item for item in rows if item.get("scope") == "read_saved_setup_inventory"))
        covering = [data for data in inventory_reads
                    if data.get("complete") is True
                    and data.get("asset_filter") in {None, pair.split("/")[0]}
                    and data.get("quote_currency_filter") in {None, pair.split("/")[1]}
                    and data.get("timeframe_filter") is None]
        filtered = [data for data in inventory_reads
                    if data.get("complete") is True
                    and data.get("asset_filter") in {None, pair.split("/")[0]}
                    and data.get("quote_currency_filter") in {None, pair.split("/")[1]}
                    and isinstance(data.get("timeframe_filter"), str) and data["timeframe_filter"]]
        # Legacy positive projections may omit collection metadata. Their
        # listed IDs/names can still be stated; they cannot supply the strong
        # parent certificate used for selection or plan-condition advice.
        positive_view = (bool(inventory_reads) and inventory_conflicts <= {"shape"}
            and all(data == inventory_reads[0] and data.get("complete") is True
                and data.get("asset_filter") in {None, pair.split("/")[0]}
                and data.get("quote_currency_filter") in {None, pair.split("/")[1]}
                and data.get("timeframe_filter") is None
                and isinstance(data.get("setups"), list)
                and (data.get("setup_count") is None or type(data["setup_count"]) is int
                     and data["setup_count"] == len(data["setups"]))
                and all(isinstance(entry, dict) and type(entry.get("setup_id")) is int
                        and entry["setup_id"] > 0 for entry in data["setups"])
                and len({entry["setup_id"] for entry in data["setups"]}) == len(data["setups"])
                for data in inventory_reads))
        if positive_view:
            inventory_conflicts = set()
        inventory_consistent = bool(covering) and not inventory_conflicts
        inventory_filtered = bool(filtered) and not covering and not inventory_conflicts
        # A complete covering collection and its declared subset are different
        # views of one owner graph, not competing full-dict snapshots.
        view = covering[0] if inventory_consistent else {}
        inventories = [entry for entry in view.get("setups", [])
                       if isinstance(entry, Mapping) and str(entry.get("pair") or "").upper() == pair
                       and type(entry.get("setup_id")) is int]
        inventory_ids = {entry.get("setup_id") for entry in inventories}
        # A complete inventory can prove the position's parent even when a
        # default active-setup read picked a different saved plan. Keep the
        # exact linked fact; never substitute that default for the bot plan.
        decisions = [decision for item in rows if item.get("scope") == "read_review_history"
                     for decision in item["data"].get("latest_bot_decisions") or []
                     if isinstance(decision, Mapping) and decision.get("is_live") is False
                     and str(decision.get("symbol") or "").upper() == pair.split("/")[0]
                     and decision.get("bot_pair_bound") is True
                     and str(decision.get("pair") or "").upper() == pair
                     and (bot_id is None or decision.get("bot_id") == bot_id)]
        unique_decisions = {}
        decision_conflict = False
        identity_fields = ("decision_id", "bot_id", "symbol", "pair", "bot_pair_bound", "is_live",
                           "action", "decision_reason", "decision_at", "market_id",
                           "decision_setup_id", "decision_strategy_id", "decision_market_id")
        for decision in decisions:
            identity = decision.get("decision_id")
            if type(identity) is not int or identity <= 0:
                decision_conflict = True
                continue
            prior = unique_decisions.get(identity)
            if prior and any(type(prior.get(key)) is not type(decision.get(key)) or prior.get(key) != decision.get(key)
                             for key in identity_fields):
                decision_conflict = True
            unique_decisions[identity] = decision
        decisions = list(unique_decisions.values()) if not decision_conflict else []
        linked_fact = None
        if position_subject is True and inventory_consistent:
            from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts, _paper_inventory_parent
            portfolios = [item["data"] for item in rows if item.get("scope") == "read_portfolio"]
            if (portfolios and all(_account_snapshot_facts(data).get("environment") == "paper" for data in portfolios)
                    and all(_account_snapshot_facts(data) == _account_snapshot_facts(portfolios[0]) for data in portfolios)):
                current_bots = portfolios[0].get("bots") or []
                held = [bot for bot in current_bots if isinstance(bot, dict)
                        and bot.get("symbol") == pair.split("/")[0] and bot.get("is_live") is False
                        and type(bot.get("position_qty")) in {int, float}
                        and math.isfinite(bot["position_qty"]) and bot["position_qty"] > 0]
                if len(held) == 1:
                    compatible = tuple(item for item in rows if item.get("scope") != "read_saved_setup_inventory"
                        or item["data"].get("asset_filter") in {None, pair.split("/")[0]}
                        and item["data"].get("quote_currency_filter") in {None, pair.split("/")[1]}
                        and item["data"].get("timeframe_filter") is None)
                    parent = _paper_inventory_parent(compatible, current_bots,
                        selected_setup_id=held[0].get("setup_id"), selected_bot_id=held[0].get("bot_id"), allow_scoped_inventory=True)
                    if parent and parent.get("pair") == pair:
                        from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
                        linked_fact = (f"Volgens de huidige opgeslagen koppeling hoort deze Paper-positie bij "
                            f"setup ‘{safe_setup_choice_name(parent['name'])}’ en bot {held[0]['bot_id']}. "
                            "Deze huidige ouderkoppeling bewijst geen oorspronkelijke aankoop of historische orderkoppeling.")
        if (len(unique_decisions) == 1 and
                (bot_id is not None or position_subject is True or not re.search(r"\bbot\b", message, re.I))):
            decision = next(iter(unique_decisions.values()))
            linked = [bot for item in rows if item.get("scope") == "read_portfolio"
                      for bot in item["data"].get("bots") or []
                      if isinstance(bot, Mapping) and bot.get("is_live") is False
                      and bot.get("bot_id") == decision.get("bot_id")]
            parents = {bot.get("setup_id") for bot in linked if type(bot.get("setup_id")) is int}
            named = {str(entry.get("name") or "") for entry in inventories
                     if entry.get("setup_id") in parents}
            parent_rows = [entry for entry in inventories if entry.get("setup_id") in parents]
            if (len(parents) == len(named) == 1 and next(iter(named)) and len(decisions) == 1
                    and len(parent_rows) == 1
                    and parent_rows[0].get("symbol") in {None, pair.split("/")[0]}
                    and parent_rows[0].get("quote_currency") in {None, pair.split("/")[1]}
                    and (decision.get("market_id") is None or
                         decision["market_id"] == parent_rows[0].get("market_id"))
                    and linked and all(type(bot.get("setup_id")) is int
                        and str(bot.get("symbol") or "").upper().split("/")[0] == pair.split("/")[0]
                        and ("/" not in str(bot.get("symbol") or "") or str(bot["symbol"]).upper() == pair)
                        and (not bot.get("pair") or str(bot["pair"]).upper() == pair)
                        and (not bot.get("trading_pair") or str(bot["trading_pair"]).upper() == pair)
                        and (not bot.get("quote_currency") or str(bot["quote_currency"]).upper() == pair.split("/")[1])
                        and (bot.get("market_id") is None or bot["market_id"] == parent_rows[0].get("market_id"))
                        and type(bot.get("position_qty")) in {int, float}
                        and math.isfinite(bot["position_qty"]) and bot["position_qty"] > 0
                        for bot in linked)):
                from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
                from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
                reason = bounded_decision_reason(decision.get("decision_reason"))
                action = str(decision.get("action") or "")
                if reason and action in {"hold", "buy", "sell"}:
                    event_setup = (type(decision.get("decision_setup_id")) is int
                        and decision["decision_setup_id"] > 0
                        and all(bot.get("setup_id") == decision["decision_setup_id"] for bot in linked)
                        and parent_rows[0].get("setup_id") == decision["decision_setup_id"])
                    event_strategy = (type(decision.get("decision_strategy_id")) is int
                        and decision["decision_strategy_id"] > 0
                        and all(bot.get("strategy_id") == decision["decision_strategy_id"] for bot in linked))
                    lineage = ("Het opgeslagen besluit hoort bij dezelfde setup als de huidige botkoppeling"
                               + (" en bij dezelfde strategie" if event_strategy else "")
                               + "; dit bewijst niet welke planvoorwaarden toen golden. "
                               if event_setup else
                               "De historische setupkoppeling van dit besluit is niet bevestigd. ")
                    execution_limit = ("Dit bewijst geen uitgevoerde order of koppeling aan deze Paper-boeking."
                        if event_setup else "Dit bewijst geen uitgevoerde order of historische koppeling aan de huidige setup.")
                    linked_fact = (f"Volgens de opgeslagen koppeling hoort deze Paper-positie bij "
                                   f"setup ‘{safe_setup_choice_name(next(iter(named)))}’ en bot {decision['bot_id']}. "
                                   f"Een afzonderlijk opgeslagen besluit van deze bot is {action}, "
                                   f"met beslisreden: ‘{reason}’. {lineage}"
                                   f"{execution_limit}")
        setups = {str(data.get("name") or "").strip() for item in rows
                  if item.get("scope") == "read_active_setup"
                  for data in [item["data"]]
                  if str(data.get("pair") or "").upper() == pair
                  and isinstance(data.get("name"), str)
                  and 0 < len(data["name"].strip()) <= 100
                  and not re.search(r"[\x00-\x1f\x7f]", data["name"])}
        if inventory_filtered:
            pass  # Explain this limit after the independently known facts.
        elif inventory_conflicts:
            facts.append(f"De gelezen setupinventaris voor {pair} is niet eenduidig; ik kies geen plan uit tegenstrijdige bronnen.")
        elif len(inventory_ids) > 1 and not any(
            str(entry.get("name") or "").strip().casefold() in message.casefold()
            for entry in inventories if str(entry.get("name") or "").strip()
        ):
            facts.append(f"Voor {pair} zijn {len(inventory_ids)} opgeslagen setups beschikbaar."
                         + ("" if linked_fact else " Ik koppel je positie niet zonder controle aan één daarvan."))
        elif len(setups) == 1:
            facts.append(f"Opgeslagen {pair}-setup: ‘{next(iter(setups))}’.")
        elif len(setups) > 1:
            facts.append(f"Voor {pair} zijn {len(setups)} verschillende opgeslagen setups gelezen; ik kies er niet één zonder koppeling.")
        if linked_fact:
            facts.append(linked_fact)
        elif inventory_filtered and len(decisions) == 1:
            # A filtered inventory cannot negate the portfolio's current
            # recorded parent. State that record and the separate decision;
            # never infer the decision's historical plan from membership now.
            decision = decisions[0]
            portfolio_reads = [item["data"] for item in rows if item.get("scope") == "read_portfolio"
                               and item["data"].get("environment") in {None, "paper"}]
            # Keep empty and contrary same-bot observations until validation.
            # Filtering Live/bool rows first would hide a conflicting snapshot.
            snapshots = [[bot for bot in data.get("bots") or [] if isinstance(bot, Mapping)
                          and bot.get("bot_id") == decision.get("bot_id")]
                         for data in portfolio_reads]
            linked = [bot for snapshot in snapshots for bot in snapshot]
            if (type(decision.get("bot_id")) is int and decision["bot_id"] > 0 and linked
                    and all(len(snapshot) == 1 and type(snapshot[0].get("bot_id")) is int
                            and snapshot[0].get("is_live") is False for snapshot in snapshots)
                    and all(bot == linked[0] for bot in linked)):
                bot = linked[0]
                name = bot.get("setup_name")
                quantity = bot.get("position_qty")
                matching = (str(bot.get("symbol") or "").upper() == pair.split("/")[0]
                    and type(bot.get("setup_id")) is int and bot["setup_id"] > 0
                    and type(bot.get("strategy_id")) is int and bot["strategy_id"] > 0
                    and isinstance(name, str) and 0 < len(name.strip()) <= 100
                    and not re.search(r"[\x00-\x1f\x7f]", name)
                    and type(quantity) in {int,float} and math.isfinite(quantity) and quantity > 0
                    and all(not bot.get(key) or str(bot[key]).upper() == pair for key in ("pair","trading_pair"))
                    and (not bot.get("quote_currency") or str(bot["quote_currency"]).upper() == pair.split("/")[1])
                    and (bot.get("market_id") is None or type(bot["market_id"]) is int
                         and decision.get("market_id") == bot["market_id"]))
                if matching:
                    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
                    facts.append(f"In je huidige Paper-portefeuille staat deze {pair.split('/')[0]}-positie "
                                 f"bij setup ‘{safe_setup_choice_name(name)}’ en bot {bot['bot_id']}.")
                    from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
                    reason = bounded_decision_reason(decision.get("decision_reason"))
                    moment = _source_moment(decision.get("decision_at"), user_time_zone)
                    action = decision.get("action")
                    if reason and moment and action in {"hold","buy","sell"}:
                        same_setup = (type(decision.get("decision_setup_id")) is int
                            and decision["decision_setup_id"] == bot["setup_id"])
                        same_strategy = (type(decision.get("decision_strategy_id")) is int
                            and decision["decision_strategy_id"] == bot["strategy_id"])
                        lineage = ("Het opgeslagen besluit hoort bij dezelfde setup"
                                   + (" en strategie" if same_strategy else "")
                                   + " als de huidige botkoppeling; de toenmalige planvoorwaarden zijn niet bewezen. "
                                   if same_setup else
                                   "De historische setupkoppeling van dit besluit is niet bevestigd. ")
                        execution_limit = ("Dit bewijst geen uitgevoerde order of koppeling aan deze Paper-boeking."
                            if same_setup else "Dit bewijst geen uitgevoerde order of historische koppeling aan de huidige setup.")
                        facts.append(f"Een afzonderlijk opgeslagen Paper-besluit van bot {bot['bot_id']} "
                                     f"voor {pair} is {action} van {moment}, met beslisreden: ‘{reason}’. "
                                     f"{lineage}{execution_limit}")
        if inventory_filtered:
            facts.append(f"De gelezen plannen voor {pair} zijn beperkt tot één tijdsframe; dit dekt niet alle plannen voor je positie.")
        scores = {(float(data["benchmark_score"]), str(
            data.get("oldest_indicator_source_observed_at") or ""
        )) for item in rows if item.get("scope") == "read_asset_scores"
                  for data in [item["data"]]
                  if str(data.get("pair") or "").upper() == pair
                  and data.get("source_status") == "available"
                  and type(data.get("benchmark_score")) in {int, float}
                  and 0 <= data["benchmark_score"] <= 100}
        if len(scores) == 1:
            score, raw_moment = next(iter(scores))
            moment = _source_moment(raw_moment, user_time_zone)
            facts.append(f"Laatst gelezen score voor {pair}: {score:g}/100"
                         + (f"; oudste indicatorbron {moment}." if moment else "; bronmoment onbekend."))
        elif len(scores) > 1:
            facts.append(f"De gelezen scores voor {pair} spreken elkaar tegen; ik kies geen score zonder nieuwe controle.")
        elif re.search(r"\b(?:score\w*|benchmark\w*)\b", message, re.I):
            facts.append(f"Een geverifieerde score voor {pair} ontbreekt in deze lezing.")
    if bot_id is not None:
        decisions = {(
            str(decision.get("action") or "").lower(),
            str(decision.get("decision_at") or ""),
            str(decision.get("pair") or "").upper() if decision.get("bot_pair_bound") is True else "",
            decision.get("is_live"),
            str(decision.get("decision_reason") or ""),
            str(decision.get("persistence_status") or ""),
        ) for item in rows if item.get("scope") == "read_review_history"
             for decision in item["data"].get("latest_bot_decisions") or []
             if isinstance(decision, Mapping) and decision.get("bot_id") == bot_id
             and isinstance(decision.get("action"), str)}
        if len(decisions) == 1:
            action, raw_moment, decision_pair, is_live, raw_reason, persistence_status = next(iter(decisions))
            moment = _source_moment(raw_moment, user_time_zone)
            environment = "Live" if is_live is True else "Paper" if is_live is False else ""
            historical_order = bool(re.search(r"\b(?:order|uitvoering|uitgevoer\w*|koopvoorstel)\b", message, re.I))
            relation = (f"voor {decision_pair}" if decision_pair and not historical_order
                        else "zonder bewijs van een historisch orderpaar" if historical_order
                        else "zonder bevestigd handelspaar")
            facts.append(f"{environment + ' ' if environment else ''}bot {bot_id}: "
                         f"laatste opgeslagen besluit ‘{action}’ {relation}"
                         + (f" van {moment}." if moment else "; beslismoment onbekend."))
            from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
            reason = bounded_decision_reason(raw_reason)
            if reason:
                facts.append(f"De afzonderlijk opgeslagen beslisreden van bot {bot_id} is: ‘{reason}’.")
            state_label = {"planned": "gepland", "skipped": "overgeslagen", "executed": "uitgevoerd"}.get(persistence_status)
            if state_label:
                facts.append(f"Het besluit van bot {bot_id} staat als ‘{state_label}’ opgeslagen; "
                             "deze besluitstatus bewijst geen gevulde order.")
        bot_sources = [item["data"] for item in rows if item.get("scope") == "read_linked_bot"
                       and type(item["data"].get("bot_id")) is int and item["data"]["bot_id"] == bot_id]
        if (bot_id > 0 and bot_sources and all(bot == bot_sources[0] for bot in bot_sources)
                and bot_sources[0].get("is_live") is False
                and all(type(bot_sources[0].get(key)) is int and bot_sources[0][key] > 0
                        for key in ("setup_id", "strategy_id"))
                and not _inventory_projection_conflicts(tuple(item for item in rows
                    if item.get("scope") == "read_saved_setup_inventory"))):
            source_bot = bot_sources[0]
            parent_rows = [entry for item in rows if item.get("scope") == "read_saved_setup_inventory"
                           and item["data"].get("complete") is True
                           for entry in item["data"].get("setups") or []
                           if isinstance(entry, dict) and entry.get("setup_id") == source_bot["setup_id"]]
            related_ids = {entry.get("setup_id") for item in rows if item.get("scope") == "read_saved_setup_inventory"
                           for entry in item["data"].get("setups") or [] if isinstance(entry, dict)
                           and any(isinstance(child, dict) and child.get("bot_id") == bot_id
                                   for child in entry.get("linked_bots") or [])}
            if parent_rows and all(parent == parent_rows[0] for parent in parent_rows) and related_ids == {source_bot["setup_id"]}:
                parent = parent_rows[0]
                children = [child for child in parent.get("linked_bots") or [] if isinstance(child, dict)
                            and type(child.get("bot_id")) is int and child["bot_id"] == bot_id
]
                strategies = [child for child in parent.get("linked_strategies") or [] if isinstance(child, dict)
                              and type(child.get("strategy_id")) is int and child["strategy_id"] == source_bot["strategy_id"]]
                direct_parents = [item["data"] for item in rows if item.get("scope") == "read_active_setup"
                                  and item["data"].get("setup_id") == source_bot["setup_id"]]
                direct_strategies = [item["data"] for item in rows if item.get("scope") == "read_linked_strategy"
                                     and item["data"].get("strategy_id") == source_bot["strategy_id"]]
                members = [source_bot, parent, *children, *strategies, *direct_parents, *direct_strategies]
                coherent_names = (all(member.get("name") in (None, "", parent.get("name")) for member in direct_parents)
                    and len(strategies) == 1 and all(member.get("name") in (None, "", strategies[0].get("name")) for member in direct_strategies)
                    and source_bot.get("setup_name") in (None, "", parent.get("name"))
                    and source_bot.get("strategy_name") in (None, "", strategies[0].get("name")))
                identities = {"setup_id": source_bot["setup_id"], "strategy_id": source_bot["strategy_id"], "bot_id": bot_id}
                coherent_identity = all(type(member[key]) is int and member[key] == expected
                    for member in members for key, expected in identities.items() if key in member)
                from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
                symbol = source_bot.get("symbol")
                same_asset = (isinstance(symbol, str) and symbol in DEFAULT_ASSET_CATALOG
                    and parent.get("symbol") == symbol and (pair is None or pair.split("/")[0] == symbol)
                    and all(member.get("symbol") in (None, symbol) for member in members))
                declared = {key: [member[key] for member in members if member.get(key) not in (None, "")]
                            for key in ("pair", "quote_currency", "market_id")}
                coherent_instrument = all(not values or all(type(value) is type(values[0]) and value == values[0]
                    for value in values) for values in declared.values())
                coherent_instrument = coherent_instrument and all(type(value) is int and value > 0
                    for value in declared["market_id"]) and all(isinstance(value, str)
                    for key in ("pair", "quote_currency") for value in declared[key])
                if same_asset and coherent_instrument:
                    meta = DEFAULT_ASSET_CATALOG[symbol]
                    allowed_quotes = {"EUR", "USDT"} if meta.get("asset_class") == "crypto" else {meta.get("quote_currency")}
                    coherent_instrument = all(value in allowed_quotes for value in declared["quote_currency"])
                    for value in declared["pair"]:
                        parts = value.split("/")
                        coherent_instrument = coherent_instrument and len(parts) == 2 and parts[0] == symbol and parts[1] in allowed_quotes
                        if coherent_instrument and declared["quote_currency"]:
                            coherent_instrument = parts[1] == declared["quote_currency"][0]
                if (coherent_names and coherent_identity and same_asset and coherent_instrument
                        and all(type(child.get("strategy_id")) is int and child["strategy_id"] == source_bot["strategy_id"]
                                and child.get("is_live") is False for child in children)
                        and len(children) == len(strategies) == 1
                        and parent.get("name") and strategies[0].get("name")):
                    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
                    facts.append(f"De huidige opgeslagen koppeling van Paper-bot {bot_id} is setup "
                                 f"‘{safe_setup_choice_name(parent['name'])}’ en strategie "
                                 f"‘{safe_setup_choice_name(strategies[0]['name'])}’. "
                                 "Deze ouderkoppeling bewijst geen historisch orderpaar of benchmarkkoppeling.")
                    from backend.services.finn_v2_coach_evidence_plan import _saved_score_bound
                    lower, upper = (_saved_score_bound(parent.get(key)) for key in ("min_benchmark_score", "max_benchmark_score"))
                    coherent_bounds = all(
                        tuple(_saved_score_bound(member.get(key)) for key in ("min_benchmark_score", "max_benchmark_score")) == (lower, upper)
                        for member in direct_parents)
                    if lower is not None and upper is not None and lower <= upper and coherent_bounds:
                        facts.append(f"De opgeslagen benchmarkvoorwaarde van dit ouderplan is {lower:g}–{upper:g}. "
                                     "Dit vergelijkt de afzonderlijk gelezen score niet met een onbevestigde botbenchmark.")
        fill_groups = {}
        fill_conflict = False
        for item in rows:
            if item.get("scope") != "read_review_history":
                continue
            for fill in item["data"].get("paper_fills") or []:
                if not isinstance(fill, dict) or fill.get("bot_id") != bot_id:
                    continue
                identity = fill.get("execution_id")
                if type(identity) is not int or identity <= 0:
                    fill_conflict = True
                    continue
                if identity in fill_groups and fill_groups[identity] != fill:
                    fill_conflict = True
                fill_groups[identity] = fill
        if len(fill_groups) == 1 and not fill_conflict:
            fill = next(iter(fill_groups.values()))
            amount, quantity = _number(fill.get("filled_amount_eur")), _number(fill.get("filled_qty"))
            at = _source_moment(fill.get("executed_at"), user_time_zone)
            if (fill.get("side") in {"buy", "sell"} and at and amount is not None and quantity is not None
                    and Decimal(amount.replace(",", ".")) > 0 and Decimal(quantity.replace(",", ".")) > 0):
                from backend.services.finn_v2_coach_source_fallback import _money
                link = ("zonder vastgelegde besliskoppeling" if fill.get("decision_id") is None
                        else "met een eigen vastgelegde beslisreferentie; de gevraagde historische koppeling moet apart worden gecontroleerd")
                market = ("zonder vastgelegd orderpaar" if not fill.get("pair") else "met een afzonderlijk opgeslagen orderpaar")
                label = "Paper-uitvoeringsboeking" if fill.get("execution_time_basis") == "paper_order_ledger_last_execute" else "Paper-uitvoering"
                facts.append(f"In deze lezing staat een afzonderlijke {label} van bot {bot_id} "
                             f"voor €{_money(Decimal(amount.replace(',', '.')))} op {at}, {link} en {market}.")
                if fill.get("execution_time_zone_verified") is False:
                    facts.append("De boekingsklok wordt volgens de bestaande UTC-conventie gelezen; de oorspronkelijke tijdzone is niet afzonderlijk bewezen. Dit is geen bewezen beursuitvoeringstijd.")
                recorded = _source_moment(fill.get("execution_recorded_at"), user_time_zone)
                if recorded:
                    facts.append(f"Het uitvoeringsrecord van bot {bot_id} is geregistreerd op {recorded}; "
                                 "dat registratiemoment is niet het handelsmoment.")
        asset = pair.split("/", 1)[0] if pair else None
        positions = [bot for item in rows if item.get("scope") == "read_portfolio"
                     for bot in item["data"].get("bots") or []
                     if isinstance(bot, Mapping) and bot.get("bot_id") == bot_id
                     and bot.get("is_live") is False
                     and (asset is None or str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset)]
        if len(positions) == 1:
            quantity = _number(positions[0].get("position_qty"))
            symbol = str(positions[0].get("symbol") or "").upper().split("/", 1)[0]
            if quantity is not None and re.fullmatch(r"[A-Z][A-Z0-9]{0,14}", symbol):
                facts.append(f"Paper-positie van bot {bot_id}: {quantity} {symbol}; "
                             "deze positielezing bewijst geen handelspaar voor het botbesluit.")
        snapshots = [item["data"] for item in rows if item.get("scope") == "read_portfolio"
                     and item["data"].get("environment") in {None, "paper"}]
        selected = [[bot for bot in data.get("bots") or []
                     if isinstance(bot, Mapping) and bot.get("bot_id") == bot_id] for data in snapshots]
        if (type(bot_id) is int and bot_id > 0 and selected
                and all(len(group) == 1 for group in selected)
                and all(group[0] == selected[0][0] for group in selected)):
            bot = selected[0][0]
            qty, value, cost = (bot.get(key) for key in ("position_qty", "position_value_eur", "invested_eur"))
            symbol = str(bot.get("symbol") or "").upper().split("/")[0]
            if (bot.get("is_live") is False and symbol
                    and (asset is None or symbol == asset)
                    and type(qty) in {int, float} and math.isfinite(qty) and qty > 0):
                from backend.services.finn_v2_coach_source_fallback import _money
                valued = (all(data.get("valuation_available") is True for data in snapshots)
                          and bot.get("valuation_available") is True and bot.get("valuation_status") == "available"
                          and type(value) in {int, float} and math.isfinite(value) and value >= 0)
                cost_known = type(cost) in {int, float} and math.isfinite(cost) and cost >= 0
                value_text = f"gelezen positiewaarde €{_money(value)}; " if valued else "positiewaarde niet geverifieerd; "
                cost_text = (f"geregistreerde kostprijs €{_money(cost)}"
                             if cost_known else "geregistreerde kostprijs niet geverifieerd")
                valuation_moments = {data.get("valuation_as_of") for data in snapshots} if valued else set()
                valuation_moment = (_source_moment(next(iter(valuation_moments)), user_time_zone)
                                    if len(valuation_moments) == 1 else None)
                facts.append(f"Voor Paper-bot {bot_id}: {value_text}{cost_text}. "
                             "Dit bewijst geen herkomst of historische orderkoppeling."
                             + (f" Paper-waardering op {valuation_moment}." if valuation_moment else ""))
                if not valued:
                    facts.append("Voor de actuele positiewaarde is een verifieerbare Paper-waardering nodig.")
                elif not valuation_moment:
                    facts.append("Het waarderingsmoment is in deze uitlezing onbekend.")
    from backend.services.asset_catalog_service import excluded_catalog_symbol_mentions
    named_assets = _read_asset_mentions(message) - excluded_catalog_symbol_mentions(message)
    position_asset = pair.split("/", 1)[0] if pair else next(iter(named_assets)) if len(named_assets) == 1 else None
    if position_asset and re.search(r"positie|position|portefeuille|portfolio", message, re.I):
        asset = position_asset
        asset_positions = []
        position_sources = []
        for item in rows:
            if item.get("scope") != "read_portfolio":
                continue
            data = item["data"]
            if data.get("environment") not in (None, "paper"):
                continue
            summaries = data.get("paper_asset_positions")
            if not isinstance(summaries, list):
                summaries = verified_paper_asset_positions(data.get("bots") or [])
            matching_positions = [position for position in summaries
                                  if isinstance(position, Mapping) and position.get("asset") == asset]
            asset_positions.extend(matching_positions)
            if matching_positions:
                position_sources.append(data)
        distinct_positions = {(position.get("position_qty"),
                               position.get("position_value_eur"), position.get("bot_count"))
                              for position in asset_positions}
        if len(distinct_positions) == 1:
            quantity = _number(asset_positions[0].get("position_qty"))
            raw_value = asset_positions[0].get("position_value_eur")
            value = (f"{raw_value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                     if type(raw_value) in {int, float} and math.isfinite(raw_value) else None)
            if quantity is not None and value is not None:
                facts.append(f"Alle Paper-bots samen hebben {quantity} {asset} "
                             f"in positie, met een gelezen waarde van €{value}.")
                from backend.services.finn_v2_source_moment_claims import _utc
                clock_pairs = {(_utc(data.get("read_at")), _utc(data.get("valuation_as_of")))
                               for data in position_sources}
                if len(clock_pairs) == 1:
                    read_at, valued_at = next(iter(clock_pairs))
                    for moment, label in ((read_at, "Paper-portefeuille uitgelezen op"),
                                          (valued_at, "Paper-waardering op")):
                        if moment is not None:
                            facts.append(f"{label} {_source_moment(moment, user_time_zone)}.")
        elif bot_id is not None and re.search(r"\bPaper\b", message, re.I):
            facts.append(f"De positie van bot {bot_id} zegt niet hoeveel {asset} "
                         "je in je totale Paper-botportefeuille hebt; die moet ik apart controleren.")
    return facts[:10]


def complete_score_source_moments(
    text: str, evidence: tuple[dict[str, Any], ...], user_time_zone: str | None = None,
    *, question: str | None = None,
) -> str:
    """Complete only source provenance already attested by this owner's read.

    This cannot turn an unavailable score into a current observation. The
    ordinary fact/claim verifier still checks the resulting answer and advice.
    """
    from backend.services.finn_v2_source_moment_claims import score_claim_contexts, score_positive_pair_mentions
    from backend.services.asset_catalog_service import mentioned_catalog_symbols
    positive_trading_pair_mentions = score_positive_pair_mentions
    if not re.search(r"\b(?:benchmark(?:score)?|score(?:meting|componenten|s)?)\b", text, re.I):
        return text
    # Never append a second clock to wash an existing (possibly wrong) claim.
    from backend.services.finn_v2_source_moment_claims import OLDEST_SCORE_SOURCE_MARKER
    if re.search(r"\b" + OLDEST_SCORE_SOURCE_MARKER + r"\b", text, re.I):
        return text
    from backend.services.finn_v2_source_moment_claims import _DATED_MOMENT
    for marker in re.finditer(r"\bbronmetingen\b", text, re.I):
        clause = re.split(r"(?<=[.!?])\s+|\n+|;", text[marker.start():], maxsplit=1)[0][:200]
        if _DATED_MOMENT.search(clause):
            return text
    requested_assets = mentioned_catalog_symbols(question or "")
    requested_pairs = positive_trading_pair_mentions(question or "")
    rows = {}
    for item in evidence:
        data = item.get("data") or {}
        context = item.get("score_temporality") or {}
        if (item.get("scope") not in {"read_asset_scores", "read_setup_market_matches"}
                or item.get("status") != "completed" or not isinstance(data, dict)
                or context.get("source_clock_valid") is not True
                or context.get("policy_status") != "available"):
            continue
        value = data.get("benchmark_score")
        if type(value) not in {int, float} or not math.isfinite(value):
            continue
        pair = str(data.get("pair") or "").upper()
        identity = tuple(pair.split("/"))
        if requested_assets and str(data.get("symbol") or "").upper() not in requested_assets:
            continue
        if requested_pairs and identity not in requested_pairs:
            continue
        if not re.fullmatch(r"[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)", pair):
            continue
        if not score_claim_contexts(text, value, tuple(pair.split("/")),
                                    ambiguous=len(positive_trading_pair_mentions(text)) > 1):
            continue
        rows.setdefault((pair, data.get("market_id")), []).append(item)
    # Map the parser's plain-text spans back to the original Markdown so a
    # source clock stays beside its own score clause, not another pair later.
    plain = text.replace("*", "").replace("`", "")
    offsets = [index for index, char in enumerate(text) if char not in "*`"]
    replacements = {}
    for (pair, _market), candidates in rows.items():
        sources = {(row["data"].get("benchmark_score"), row["score_temporality"].get(
            "oldest_indicator_source_observed_at")) for row in candidates}
        if len(sources) != 1:
            continue
        value, raw = next(iter(sources))
        moment = _source_moment(raw, user_time_zone)
        if not moment:
            continue
        contexts = score_claim_contexts(text, value, tuple(pair.split("/")),
                                        ambiguous=len(positive_trading_pair_mentions(text)) > 1)
        for context in contexts or []:
            start = plain.find(context)
            if start < 0 or not context:
                continue
            first, last = offsets[start], offsets[start + len(context)-1] + 1
            original = text[first:last]
            replacement, notes = replacements.get((first, last), (original, []))
            if len(positive_trading_pair_mentions(context)) <= 1:
                replacement = re.sub(r"\b(?:actuele|huidige|verse?)\s+((?:geverifieerde\s+)?"
                                     r"(?:benchmarkscore|scoremeting|scorecomponenten|score))\b",
                                     r"laatst beschikbare \1", replacement, flags=re.I)
            note = f" De oudste indicatorbron voor de laatst beschikbare {pair}-score is van {moment}."
            if moment not in context and note not in notes:
                notes.append(note)
            replacements[(first, last)] = replacement, notes
    revised = text
    for (first, last), (replacement, notes) in sorted(replacements.items(), reverse=True):
        revised = revised[:first] + replacement + "".join(notes) + revised[last:]
    return revised


def qualify_current_score_wording(
    text: str, evidence: tuple[dict[str, Any], ...],
    user_time_zone: str | None = None,
) -> str:
    """Keep a verified score from sounding newer than its oldest input."""
    text = complete_score_source_moments(text, evidence, user_time_zone)
    current = re.search(
        r"\b(?:actuele|huidige)\s+(?:geverifieerde\s+)?benchmarkscore\b",
        text, re.I,
    )
    if not current:
        return text
    score_rows = [item for item in evidence
                  if item.get("scope") == "read_asset_scores"
                  and item.get("status") == "completed"
                  and isinstance(item.get("data"), Mapping)
                  and item["data"].get("source_status") == "available"]
    if len(score_rows) != 1:
        return text
    score_data = score_rows[0]["data"]
    pair = str(score_data.get("pair") or "").upper()
    mentioned_pairs = {value.upper() for value in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", text, re.I,
    )}
    if not pair or mentioned_pairs != {pair}:
        return text
    score = score_data.get("benchmark_score")
    if type(score) not in {int, float} or not 0 <= score <= 100:
        return text
    score_repr = f"{score:g}"
    nearby = text[current.end():current.end() + 100]
    if not any(re.search(rf"(?<!\d){re.escape(value)}(?!\d)", nearby)
               for value in {score_repr, score_repr.replace(".", ",")}):
        return text
    source = score_rows[0]["data"].get("oldest_indicator_source_observed_at")
    moment = _source_moment(source, user_time_zone)
    revised = text[:current.start()] + "laatst beschikbare benchmarkscore" + text[current.end():]
    if moment and moment not in revised:
        revised += f" De oudste indicatorbron voor die score is van {moment}."
    return revised


def render_guided_score_read(
    message: str, tool_trace: tuple[dict[str, Any], ...], locale: str,
    user_time_zone: str | None = None,
) -> str | None:
    """Answer an exact selected score read from its verified source moment."""
    pairs = {pair.upper() for pair in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", message, re.I,
    )}
    if len(pairs) != 1:
        return None
    pair = next(iter(pairs))
    score_rows = [item for call in tool_trace
                  for item in (call.get("result") or {}).get("results") or []
                  if isinstance(item, Mapping)
                  and item.get("scope") == "read_asset_scores"
                  and item.get("status") == "completed"
                  and isinstance(item.get("data"), Mapping)
                  and item["data"].get("source_status") == "available"
                  and str(item["data"].get("pair") or "").upper() == pair]
    values = {(
        float(item["data"]["benchmark_score"]),
        str(item["data"].get("oldest_indicator_source_observed_at") or ""),
    ) for item in score_rows
        if type(item["data"].get("benchmark_score")) in {int, float}
        and math.isfinite(item["data"]["benchmark_score"])
        and 0 <= item["data"]["benchmark_score"] <= 100}
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language not in SCOPE_LABELS:
        return None
    if len(values) != 1:
        if language == "nl":
            return (f"De scorelezingen voor {pair} spreken elkaar tegen. Wil je dat ik in plaats daarvan je plan controleer?"
                    if values else f"Ik heb nu geen verifieerbare score voor {pair}. Wil je dat ik in plaats daarvan je plan controleer?")
        if language == "de":
            return (f"Die gelesenen Scores für {pair} widersprechen sich. Soll ich stattdessen deinen Plan prüfen?"
                    if values else f"Für {pair} liegt gerade kein verifizierbarer Score vor. Soll ich stattdessen deinen Plan prüfen?")
        return (f"The score reads for {pair} conflict. Would you like me to check your plan instead?"
                if values else f"I do not have a verifiable score for {pair} right now. Would you like me to check your plan instead?")
    score, raw_moment = next(iter(values))
    score_text = f"{score:g}"
    if language in {"nl", "de"}:
        score_text = score_text.replace(".", ",")
    moment = _source_moment(raw_moment, user_time_zone)
    if language == "nl":
        return (f"Voor {pair} is de laatst beschikbare benchmarkscore {score_text}/100. "
                + (f"De oudste indicatorbron voor die score is van {moment}." if moment
                   else "Het bronmoment van de indicatoren is niet bekend."))
    if language == "de":
        return (f"Für {pair} beträgt der zuletzt verfügbare Benchmark-Score {score_text}/100. "
                + (f"Die älteste Indikatorquelle für diesen Score stammt vom {moment}." if moment
                   else "Der Zeitpunkt der Indikatorquellen ist nicht bekannt."))
    return (f"The latest available benchmark score for {pair} is {score_text}/100. "
            + (f"Its oldest indicator source is from {moment}." if moment
               else "The indicator source time is unknown."))


def selected_read_scope(
    original: str, reply: str, choices: list[str], locale: str,
) -> tuple[str, str] | None:
    """Resolve only an offered label or ordinal to its safe narrow question."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    labels = SCOPE_LABELS.get(language, {})
    offered = [value for value in choices if isinstance(value, str) and value in labels.values()]
    selected = [scope for scope, label in labels.items()
                if label in offered and label.casefold() == reply.strip().casefold()]
    ordinal = reply.strip().casefold().rstrip(".!")
    if not selected and ordinal in {"eerste", "first", "erste", "1"} and offered:
        selected = [scope for scope, label in labels.items() if label == offered[0]]
    if not selected and ordinal in {"tweede", "second", "zweite", "2"} and len(offered) > 1:
        selected = [scope for scope, label in labels.items() if label == offered[1]]
    narrowed = (narrowed_read_question(original, selected[0], locale)
                if len(selected) == 1 and original else None)
    return (selected[0], narrowed) if narrowed is not None else None


def narrowed_read_question(original: str, scope: str, locale: str) -> str | None:
    """Use only validated pair/bot tokens, never user prose, as the new read request."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language not in SCOPE_LABELS or scope not in SCOPE_LABELS[language]:
        return None
    # A timeless "latest" read must never replace a dated or historical
    # question. Those requests require their original time window.
    historical = re.search(
        r"\b(?:gisteren|eergisteren|vorige|afgelopen|eerder|historisch\w*|"
        r"yesterday|previous|last\s+(?:week|month|quarter|year)|historical\w*|"
        r"gestern|letzte\w*\s+(?:Woche|Monat|Quartal|Jahr)|"
        r"maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag|"
        r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
        r"montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)\b",
        original, re.I,
    )
    dated = re.search(
        r"\b(?:\d{1,2}[-/]\d{1,2}(?:[-/]20\d{2})?|"
        r"20\d{2}[-/]\d{1,2}[-/]\d{1,2}|"
        r"\d{1,2}\s+(?:januari|februari|maart|april|mei|juni|juli|augustus|"
        r"september|oktober|november|december|january|february|march|may|june|"
        r"july|august|october|januar|februar|märz)(?:\s+20\d{2})?)\b",
        original, re.I,
    )
    if historical or dated:
        return None
    pairs = {value.upper() for value in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", original, re.I,
    )}
    bot_ids = set(re.findall(r"\bbot\s*#?\s*(\d+)\b", original, re.I))
    if len(pairs) > 1 or len(bot_ids) > 1:
        return None
    pair = next(iter(pairs)) if pairs else None
    if pair and (
        re.search(
            rf"\b(?:geen|niet|zonder|vermijd\w*|behalve|uitgezonderd|"
            rf"not|no|without|avoid\w*|except|exclude\w*|"
            rf"kein\w*|nicht|ohne|außer|ausser|vermeid\w*)\b"
            rf"[^.!?;\n]{{0,40}}\b{re.escape(pair)}\b",
            original, re.I,
        )
        or re.search(
            rf"\b{re.escape(pair)}\b\s+(?:(?:bedoel|wil)\s+ik\s+)?"
            rf"(?:niet|not|nicht)\b",
            original, re.I,
        )
    ):
        return None
    bot = next(iter(bot_ids)) if bot_ids else None
    paper = bool(re.search(r"\bPaper\b", original, re.I))
    live = bool(re.search(r"\bLive\b", original, re.I))
    if paper and live:
        return None
    environment = "Live" if live else "Paper" if paper else ""
    if scope == "read_profile":
        return {"nl": "Wat staat in mijn opgeslagen traderprofiel? Lees alleen.",
                "en": "What is in my saved trader profile? Read only.",
                "de": "Was steht in meinem gespeicherten Traderprofil? Nur lesen."}[language]
    if scope == "read_portfolio":
        mode = f"{environment}-" if environment else ""
        return {"nl": f"Wat staat in mijn {mode}portefeuille{f' voor {pair}' if pair else ''}? Lees alleen.",
                "en": f"What is in my {environment + ' ' if environment else ''}portfolio{f' for {pair}' if pair else ''}? Read only.",
                "de": f"Was steht in meinem {mode}Portfolio{f' für {pair}' if pair else ''}? Nur lesen."}[language]
    if scope in {"read_linked_bot", "read_bot_status"} and bot is None:
        return None
    if scope == "read_review_history" and bot is None and pair is None:
        return None
    if scope == "read_active_setup" and pair is None:
        if re.search(r"\b[A-Z][A-Z0-9]*/[A-Z][A-Z0-9]*\b", original, re.I):
            return None
        assets = _read_asset_mentions(original)
        if len(assets) == 1:
            asset = next(iter(assets))
            return {"nl": f"Welke opgeslagen setups heb ik voor {asset}? Lees alleen.",
                    "en": f"Which saved setups do I have for {asset}? Read only.",
                    "de": f"Welche gespeicherten Setups habe ich für {asset}? Nur lesen."}[language]
    if scope in {"read_active_setup", "read_linked_strategy", "read_asset_scores",
                 "read_market_snapshot", "read_latest_report"} and pair is None:
        return None
    subject = {
        "read_active_setup": {"nl": "mijn opgeslagen setup", "en": "my saved setup", "de": "mein gespeichertes Setup"},
        "read_linked_strategy": {"nl": "mijn gekoppelde strategie", "en": "my linked strategy", "de": "meine verknüpfte Strategie"},
        "read_linked_bot": {"nl": f"het plan van bot #{bot}", "en": f"the plan of bot #{bot}", "de": f"den Plan von Bot #{bot}"},
        "read_review_history": {"nl": f"het laatste besluit van bot #{bot}" if bot else "het laatste botbesluit",
                                "en": f"the latest decision of bot #{bot}" if bot else "the latest bot decision",
                                "de": f"die letzte Entscheidung von Bot #{bot}" if bot else "die letzte Bot-Entscheidung"},
        "read_bot_status": {"nl": f"de status van bot #{bot}", "en": f"the status of bot #{bot}",
                            "de": f"den Status von Bot #{bot}"},
        "read_asset_scores": {"nl": "de laatst beschikbare score", "en": "the latest available score",
                              "de": "den zuletzt verfügbaren Score"},
        "read_market_snapshot": {"nl": "de laatst beschikbare koers", "en": "the latest available quote",
                                 "de": "den zuletzt verfügbaren Kurs"},
        "read_latest_report": {"nl": "het laatste rapport", "en": "the latest report",
                               "de": "den letzten Bericht"},
    }[scope][language]
    if environment and scope in {"read_review_history", "read_bot_status", "read_linked_bot"}:
        subject = f"{environment} {subject}"
    suffix = f" voor {pair}" if pair else ""
    return {"nl": f"Wat zegt {subject}{suffix}? Lees alleen.",
            "en": f"What does {subject}{f' for {pair}' if pair else ''} say? Read only.",
            "de": f"Was sagt {subject}{f' für {pair}' if pair else ''}? Nur lesen."}[language]


def render_strategy_configuration_source_readback(*, question, evidence, contract, locale='nl'):
    """Rebuild a factual configuration read; current state is not a change log."""
    if not str(locale).lower().startswith('nl') or not isinstance(contract, Mapping):
        return None
    if (not re.search(r'\bstrateg(?:ie|y)\b', question, re.I)
            or not re.search(r'\b(?:opgeslagen|huidige|basisinleg|basisbedrag|veranderd|gewijzigd)\b', question, re.I)
            or re.search(r'\b(?:koop\w*|verkoop\w*|bijkoop\w*|wachten|geschikt\w*|past|veilig\w*|advies|buy|sell)\b', question, re.I)):
        return None
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    request = FinnV2RequestPreprocessorService().preprocess(message=question)
    if request.action_polarity not in {'read','evaluate'} or request.financial_execution_intent:
        return None
    asks_amount = bool(re.search(r'\b(?:basisinleg|basisbedrag|inlegbedrag)\b', question, re.I))
    asks_change = bool(re.search(r'\b(?:zojuist|net)\b', question, re.I)
                       and re.search(r'\b(?:veranderd|gewijzigd)\b', question, re.I))
    if not asks_amount and not asks_change:
        return None
    targets = contract.get('targets') or []
    if (len(targets) != 1 or not isinstance(targets[0], Mapping)
            or type(targets[0].get('setup_id')) is not int or targets[0]['setup_id'] <= 0):
        return None
    target = targets[0]
    completed = [item for item in evidence if item.get('status') == 'completed' and isinstance(item.get('data'), Mapping)]
    setups = [item['data'] for item in completed if item.get('scope') == 'read_active_setup']
    strategies = [item['data'] for item in completed if item.get('scope') == 'read_linked_strategy']
    if (not setups or not strategies or any(row != setups[0] for row in setups)
            or any(row != strategies[0] for row in strategies)):
        return None
    setup, strategy = setups[0], strategies[0]
    if (any(type(row.get('setup_id')) is not int or row['setup_id'] != target['setup_id']
            or row.get('market_id') is not None and (type(row['market_id']) is not int or row['market_id'] <= 0)
            for row in setups)
            or any(type(row.get('setup_id')) is not int or row['setup_id'] != target['setup_id']
                   or type(row.get('strategy_id')) is not int or row['strategy_id'] <= 0
                   or row.get('market_id') is not None and (type(row['market_id']) is not int or row['market_id'] <= 0)
                   for row in strategies)):
        return None
    if (type(setup.get('setup_id')) is not int or setup['setup_id'] != target['setup_id']
            or type(strategy.get('setup_id')) is not int or strategy['setup_id'] != setup['setup_id']
            or type(strategy.get('strategy_id')) is not int or strategy['strategy_id'] <= 0
            or setup.get('name') != target.get('name')
            or not isinstance(setup.get('name'), str) or not isinstance(strategy.get('name'), str)
            or not 0 < len(setup['name']) <= 100 or not 0 < len(strategy['name']) <= 100
            or not setup.get('symbol')
            or any(strategy.get(key) != setup.get(key) for key in ('symbol','pair','quote_currency','market_id'))
            or type(setup.get('market_id')) is bool or type(strategy.get('market_id')) is bool):
        return None
    target_facts = target.get('evidence') or {}
    if not isinstance(target_facts, Mapping) or type(target_facts.get('market_id')) is bool or any(
            key in target_facts and target_facts[key] != setup.get(key)
            for key in ('symbol','pair','quote_currency','market_id')):
        return None
    requested_ids = {int(value) for value in re.findall(
        r'\b(?:strategie|strategy)(?:[\s_-]+(?:id|nummer|nr\.?))?\s*[:#]?\s*(\d+)\b', question, re.I)}
    focused_ids = [value for value in (contract.get('focused_strategy_id'), target.get('strategy_id'),
                                      target_facts.get('strategy_id')) if value is not None]
    if ((requested_ids and requested_ids != {strategy['strategy_id']})
            or any(type(value) is not int or value != strategy['strategy_id'] for value in focused_ids)
            or contract.get('focused_setup_id') is not None and (
                type(contract['focused_setup_id']) is not int or contract['focused_setup_id'] != setup['setup_id'])):
        return None
    # Unlike the primary resolver, this post-verification fallback does not
    # interpret arbitrary named/composite prose. The complete factual request
    # must identify the current configuration; no unparsed reference is absent.
    def normalized_name(value):
        return ' '.join(value.casefold().split()) if isinstance(value, str) else None
    source_name = normalized_name(strategy['name'])
    named_constraints = [value for value in (contract.get('focused_strategy_name'),
        target.get('strategy_name'), target_facts.get('strategy_name')) if value is not None]
    if not source_name or any(normalized_name(value) != source_name for value in named_constraints):
        return None
    literal = re.escape(source_name)
    named = rf"(?:‘{literal}’|“{literal}”|\"{literal}\"|'{literal}'|`{literal}`|{literal})"
    identity = rf"(?:id\s*[:#]?\s*|nummer\s*|nr\.?\s*|#\s*)?{strategy['strategy_id']}"
    reference = (rf"(?:(?:mijn|de|deze|die)\s+)?(?:"
        rf"(?:(?:huidige|opgeslagen|gekoppelde|gekozen)\s+)*strategie|"
        rf"strategie\s+{identity}|strategie\s+(?:(?:genaamd|met de naam)\s+)?{named}|{named})")
    plain_question = ' '.join(question.casefold().split())
    amount_read = (rf"(?:wat is|hoeveel is|toon|lees|controleer)\s+(?:(?:de|mijn)\s+)?"
        rf"(?:(?:huidige|opgeslagen)\s+)?(?:basisinleg|basisbedrag|inlegbedrag)\s+(?:van|voor)\s+"
        rf"{reference}[.!?]*(?:\s+lees alleen[.!?]*)?")
    current_after_change_read = (rf"wat heb je (?:zojuist|net) (?:veranderd|gewijzigd)"
        rf"(?: en wat bleef gelijk)?\?\s*(?:controleer|lees|toon)\s+{reference}[.!?]*")
    if not re.fullmatch(amount_read if asks_amount else current_after_change_read, plain_question):
        return None
    from backend.services.asset_catalog_service import (
        mentioned_catalog_symbols, positive_trading_pair_mentions, excluded_trading_pair_mentions,
    )
    selected_pair = tuple(str(setup.get('pair') or '').upper().split('/'))
    excluded_pairs = excluded_trading_pair_mentions(question)
    if excluded_pairs and (len(selected_pair) != 2 or selected_pair in excluded_pairs):
        return None
    assets = mentioned_catalog_symbols(question)
    pairs = positive_trading_pair_mentions(question)
    if ((assets and assets != {str(setup['symbol']).upper()})
            or pairs and pairs != {tuple(str(setup.get('pair') or '').upper().split('/'))}):
        return None
    # A legacy unbound instrument is sufficient for its saved configuration,
    # never for an inferred quote/venue or a current market-price comparison.
    amount = _number(strategy.get('base_amount'))
    currency = strategy.get('currency')
    if amount is None or Decimal(amount.replace(',', '.')) < 0 or currency not in {'EUR','USD','USDT'}:
        return None
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    text = (f"De opnieuw uitgelezen strategie ‘{safe_setup_choice_name(strategy['name'])}’ "
            f"bij setup ‘{safe_setup_choice_name(setup['name'])}’ heeft een opgeslagen basisinleg van {amount} {currency}.")
    if asks_change:
        text = ('Uit deze actuele uitlezing kan ik niet vaststellen of en welke strategie zojuist is gewijzigd. ' + text)
    levels = []
    for key,label in (('entry','instap'),('stop_loss','stop')):
        value = _number(strategy.get(key))
        if value is not None: levels.append(f'{label} {value}')
    targets_values = strategy.get('targets')
    if isinstance(targets_values, list) and 0 < len(targets_values) <= 10:
        numbers = [_number(value) for value in targets_values]
        if all(value is not None for value in numbers): levels.append('doelen ' + ', '.join(numbers))
    if levels and asks_change:
        text += ' De opgeslagen prijsniveaus zijn: ' + '; '.join(levels) + '.'
        if strategy.get('price_currency_status') == 'unconfirmed':
            text += ' De valuta van deze prijsniveaus is niet bevestigd; de inlegvaluta staat daarvan los.'
        elif strategy.get('price_currency_status') == 'confirmed' and strategy.get('price_currency') in {'EUR','USD','USDT'}:
            text += f" De opgeslagen prijsvaluta is {strategy['price_currency']}."
    if re.search(r'\b(?:veranderd|gewijzigd|gelijk)\b', question, re.I):
        text += (' Dit zijn de huidige opgeslagen waarden. Voor een vergelijking met de eerdere situatie '
                 'is ook de eerdere configuratie nodig.')
    return text


def render_verified_portfolio_value_cost_read(*, question, evidence, previous,
        uses_previous_response, owner_user_id, conversation_id, contract, locale='nl', user_time_zone=None):
    """Read current value/cost for the same verified Paper parent, never a fill."""
    from backend.services.finn_v2_coach_source_fallback import (
        portfolio_value_cost_read_question, _paper_inventory_parent,
        _account_snapshot_facts, render_coach_source_fallback,
    )
    from backend.services.finn_v2_verified_setup_reference import verified_selected_setup, verified_selected_setup_asset
    previous = previous or {}
    if (not isinstance(previous,Mapping) or not str(locale).lower().startswith('nl') or not portfolio_value_cost_read_question(question)
            or uses_previous_response is not True or type(owner_user_id) is not int or owner_user_id <= 0
            or previous.get('owner_user_id') != owner_user_id or type(previous.get('owner_user_id')) is not int
            or not isinstance(conversation_id,str) or not conversation_id
            or previous.get('conversation_id') != conversation_id
            or previous.get('terminal_status') != 'completed' or previous.get('read_focus_is_immediate') is not True):
        return None
    parent = verified_selected_setup(previous)
    if not parent or type(parent[0]) is not int or parent[0] <= 0:
        return None
    targets = (contract or {}).get('targets') or []
    if (len(targets) != 1 or not isinstance(targets[0],Mapping) or type(targets[0].get('setup_id')) is not int
            or targets[0]['setup_id'] != parent[0] or targets[0].get('name') != parent[1]):
        return None
    reads = [row for row in evidence if row.get('scope') == 'read_portfolio']
    if (not reads or any(row.get('status') != 'completed' or row.get('asset') is not None
            or not isinstance(row.get('data'),dict) for row in reads)):
        return None
    data = reads[-1]['data']
    if any(_account_snapshot_facts(row['data']) != _account_snapshot_facts(data) for row in reads):
        return None
    if (data.get('environment') != 'paper' or data.get('valuation_available') is not True
            or 'paper_bot_portfolio_valuation' not in (data.get('covered_scopes') or [])
            or data.get('broker_holdings') or data.get('historical_snapshot')
            or (data.get('global') or {}).get('currency') != 'EUR'):
        return None
    asset = verified_selected_setup_asset(previous,parent[0])
    if not asset or not isinstance(data.get('bots'),list) or any(
            not isinstance(bot,dict) or bot.get('is_live') is not False for bot in data['bots']):
        return None
    prior_bots = set()
    prior_evidence = tuple(item for call in previous.get('tool_trace') or ()
        if isinstance(call,Mapping) and isinstance(call.get('result'),Mapping)
        for item in call['result'].get('results') or () if isinstance(item,dict))
    prior_reads = [item for item in prior_evidence if item.get('scope') == 'read_portfolio']
    if (not prior_reads or any(item.get('status') != 'completed' or item.get('asset') is not None or not isinstance(item.get('data'),dict)
            or _account_snapshot_facts(item['data']).get('environment') != 'paper' for item in prior_reads)):
        return None
    prior_snapshot = _account_snapshot_facts(prior_reads[0]['data'])
    if any(_account_snapshot_facts(item['data']) != prior_snapshot for item in prior_reads[1:]):
        return None
    for item in prior_reads:
        old = item['data']
        for candidate in old.get('bots') or ():
            if (not isinstance(candidate,Mapping) or candidate.get('is_live') is not False
                    or candidate.get('setup_id') != parent[0] or candidate.get('symbol') != asset
                    or any(type(candidate.get(key)) is not int or candidate[key] <= 0 for key in ('bot_id','setup_id','strategy_id'))
                    or (qty := _number(candidate.get('position_qty'))) is None or Decimal(qty.replace(',','.')) <= 0):
                continue
            prior_setup = _paper_inventory_parent(prior_evidence,old.get('bots'),
                selected_setup_id=parent[0],selected_bot_id=candidate['bot_id'],allow_scoped_inventory=True)
            if prior_setup is None:
                return None
            prior_bots.add((candidate['bot_id'],candidate['setup_id'],candidate['strategy_id'],
                prior_setup['pair'],prior_setup['quote_currency'],prior_setup['market_id']))
    if len(prior_bots) != 1:
        return None  # Prior plan identity alone does not identify a held bot position.
    prior_bot,_,prior_strategy,prior_pair,prior_quote,prior_market = next(iter(prior_bots))
    setup = _paper_inventory_parent(evidence,data['bots'],selected_setup_id=parent[0],selected_bot_id=prior_bot)
    if (not setup or (setup['setup_id'],setup['name']) != parent or setup['symbol'] != asset
            or (setup['pair'],setup['quote_currency'],setup['market_id']) != (prior_pair,prior_quote,prior_market)
            or type(setup['market_id']) is not type(prior_market)):
        return None
    bot = next(row for row in data['bots'] if row.get('bot_id') == prior_bot and row.get('setup_id') == parent[0])
    if bot['strategy_id'] != prior_strategy:
        return None
    if bot.get('valuation_available') is not True or bot.get('valuation_status') != 'available':
        return None
    numbers = [_number(bot.get(key)) for key in ('position_qty','position_value_eur','invested_eur','paper_cash_eur')]
    totals = [_number((data.get('global') or {}).get(key)) for key in ('total_equity','cash_balance','current_position_value','invested_value')]
    if any(value is None for value in (*numbers,*totals)):
        return None
    qty,value,cost,cash = [Decimal(number.replace(',','.')) for number in numbers]
    total,global_cash,global_value,global_cost = [Decimal(number.replace(',','.')) for number in totals]
    if (qty <= 0 or min(value,cost,cash,total,global_cash,global_value,global_cost) < 0
            or abs(total-global_cash-global_value) > Decimal('.01')
            or any(first-second > Decimal('.01') for first,second in (
                (cash,global_cash),(value,global_value),(cost,global_cost)))):
        return None
    return render_coach_source_fallback(asset=setup['symbol'],topics=('portfolio',),
        evidence=evidence,question=question,user_time_zone=user_time_zone,portfolio_bot_id=prior_bot)


def _inventory_filter_matches(key, value, actual):
    # The inventory producer filters stored timeframe strings with .upper().
    # Compare that view without changing either original source value.
    if key=='timeframe_filter' and isinstance(value,str) and isinstance(actual,str):
        return value.upper()==actual.upper()
    return type(value) is type(actual) and value==actual


def _current_question_source_rows(question, evidence):
    """Narrow conflict observations, without granting completeness or a join."""
    from backend.services.asset_catalog_service import positive_catalog_symbol_mentions, positive_trading_pair_mentions
    assets = positive_catalog_symbol_mentions(question)
    pairs = positive_trading_pair_mentions(question)
    bot_ids = {int(value) for value in re.findall(r'\bbot\s*(?:id\s*|#\s*)?(\d+)\b',question,re.I)}
    bot_parents=set()
    for item in evidence:
        data=item.get('data')
        if item.get('status')!='completed' or not isinstance(data,dict):continue
        candidates=(data.get('bots') or []) if item.get('scope')=='read_portfolio' and isinstance(data.get('bots'),list) else [data] if item.get('scope') in {'read_linked_bot','read_bot_status'} else []
        bot_parents.update(row['setup_id'] for row in candidates if isinstance(row,dict)
            and type(row.get('bot_id')) is int and row['bot_id'] in bot_ids
            and type(row.get('setup_id')) is int and row['setup_id']>0)
    parents=[parent for item in evidence if item.get('scope')=='read_saved_setup_inventory'
        and item.get('status')=='completed' and isinstance(item.get('data'),dict)
        and isinstance(item['data'].get('setups'),list) for parent in item['data']['setups'] if isinstance(parent,dict)]
    def child_ids(parent,field,key):
        children=parent.get(field)
        return {child[key] for child in children if isinstance(child,dict) and type(child.get(key)) is int and child[key]>0} if isinstance(children,list) else set()
    def primary(parent):
        if bot_ids:
            return bool(child_ids(parent,'linked_bots','bot_id') & bot_ids) or parent.get('setup_id') in bot_parents
        return (not assets or parent.get('symbol') in assets) and (not pairs or not parent.get('pair')
            or tuple(str(parent['pair']).split('/')) in pairs)
    selected={id(parent) for parent in parents if primary(parent)}
    relevant_bots=set(bot_ids);relevant_strategies=set()
    changed=True
    while changed:
        changed=False
        for parent in parents:
            bots=child_ids(parent,'linked_bots','bot_id');strategies=child_ids(parent,'linked_strategies','strategy_id')
            if id(parent) in selected or bots & relevant_bots or strategies & relevant_strategies:
                before=(len(selected),len(relevant_bots),len(relevant_strategies))
                selected.add(id(parent));relevant_bots.update(bots);relevant_strategies.update(strategies)
                changed |= before!=(len(selected),len(relevant_bots),len(relevant_strategies))
    def relevant(parent):return id(parent) in selected
    scoped=[]
    for item in evidence:
        data=item.get('data')
        if item.get('status')!='completed' or not isinstance(data,dict):
            continue
        if item.get('scope')=='read_saved_setup_inventory' and isinstance(data.get('setups'),list):
            parents=[row for row in data['setups'] if isinstance(row,dict) and relevant(row)]
            scoped.append({**item,'data':{**data,'setups':parents,'setup_count':len(parents)}})
        elif item.get('scope')=='read_portfolio' and (assets or bot_ids) and isinstance(data.get('bots'),list):
            bots=[row for row in data['bots'] if not isinstance(row,dict) or (assets and row.get('symbol') in assets)
                  or row.get('bot_id') in relevant_bots]
            if bots:scoped.append({**item,'data':{**data,'bots':bots}})
        else:scoped.append(item)
    return tuple(scoped)


def conflict_safe_read_evidence(question, evidence):
    """Retain independent observations only for an attested exact instrument."""
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_catalog_symbol_mentions, positive_trading_pair_mentions
    assets=positive_catalog_symbol_mentions(question);requested=positive_trading_pair_mentions(question)
    ids={int(value) for value in re.findall(r'\bbot\s*#?\s*(\d+)\b',question,re.I)}
    permit_instruments=True
    if ids and not assets and not requested:
        subjects=set()
        for item in evidence:
            data=item.get('data')
            if item.get('status')!='completed' or not isinstance(data,dict):continue
            bots=data.get('bots',[]) if item.get('scope')=='read_portfolio' and isinstance(data.get('bots'),list) else [data] if item.get('scope') in {'read_linked_bot','read_bot_status'} else []
            for bot in bots:
                if not isinstance(bot,dict) or type(bot.get('bot_id')) is not int or bot['bot_id'] not in ids:continue
                symbol=bot.get('symbol');quote=bot.get('quote_currency') or bot.get('price_quote_currency')
                if symbol and quote:subjects.add((symbol,quote))
        permit_instruments=len(subjects)==1
        requested=subjects if permit_instruments else set()
    anchors={}; safe=[]
    for item in evidence:
        data=item.get('data')
        if not permit_instruments or item.get('scope')!='read_active_asset' or item.get('status')!='completed' or not isinstance(data,dict):
            continue
        symbol,quote=data.get('symbol'),data.get('quote_currency');market=data.get('market_id')
        meta=DEFAULT_ASSET_CATALOG.get(symbol) or {};kind=meta.get('asset_class');pair=(symbol,quote)
        if (assets and symbol not in assets) or (requested and pair not in requested):continue
        valid=(kind=='crypto' and type(market) is int and market>0 and quote in {'EUR','USDT'}
               and data.get('pair')==f'{symbol}/{quote}' or kind in {'stock','etf'} and market is None
               and quote==meta.get('quote_currency') and data.get('pair') is None)
        if valid:anchors.setdefault(pair,[]).append(item)
    for pair,observations in anchors.items():
        markets={(type(row['data'].get('market_id')),row['data'].get('market_id')) for row in observations}
        if len(markets)!=1:continue
        safe.extend(observations);market=observations[0]['data'].get('market_id')
        for item in evidence:
            data=item.get('data')
            if (item.get('scope') in {'read_active_setup','read_asset_scores'} and item.get('status')=='completed'
                    and isinstance(data,dict) and data.get('symbol')==pair[0] and data.get('quote_currency')==pair[1]
                    and data.get('pair')==f'{pair[0]}/{pair[1]}' and data.get('market_id')==market
                    and type(data.get('market_id')) is type(market)):
                safe.append(item)
    portfolios=[item for item in evidence if item.get('scope')=='read_portfolio' and item.get('status')=='completed' and isinstance(item.get('data'),dict)]
    selected_ids=set(ids)
    if not selected_ids:
        selected_ids={bot['bot_id'] for item in portfolios for bot in item['data'].get('bots',[])
            if isinstance(bot,dict) and type(bot.get('bot_id')) is int and (not assets or bot.get('symbol') in assets)}
    contradicted=any(item['data'].get('environment') not in (None,'paper')
        or any(not isinstance(bot,dict) or (bot.get('bot_id') in selected_ids and bot.get('is_live') is not False)
               for bot in item['data'].get('bots',[])) for item in portfolios
        if isinstance(item['data'].get('bots'),list) and any(isinstance(bot,dict) and bot.get('bot_id') in selected_ids for bot in item['data']['bots']))
    if not contradicted:
        safe.extend(item for item in portfolios if item['data'].get('environment') in (None,'paper')
            and isinstance(item['data'].get('bots'),list)
            and all(isinstance(bot,dict) and bot.get('is_live') is False for bot in item['data']['bots']))
    return tuple(safe)


def current_owner_source_conflicts(evidence, *, question=''):
    """Contradictory completed owner observations cannot grant a joined answer."""
    # Keep the original collection's authority before the question-scoped
    # projection changes its row count. A partial or malformed collection may
    # be observed, but it cannot restore a parent excluded by a complete read.
    filters=(('asset_filter','symbol'),('quote_currency_filter','quote_currency'),
             ('timeframe_filter','timeframe'))
    def complete_inventory(item):
        if item.get('scope')!='read_saved_setup_inventory' or item.get('status')!='completed':
            return None
        data=item.get('data')
        if (not isinstance(data,dict) or data.get('complete') is not True
                or not isinstance(data.get('setups'),list)
                or type(data.get('setup_count')) is not int
                or data['setup_count']!=len(data['setups'])
                or any(key not in data or data[key] is not None and type(data[key]) is not str
                       for key,_ in filters)):
            return None
        seen=set()
        for parent in data['setups']:
            sid=parent.get('setup_id') if isinstance(parent,dict) else None
            if (type(sid) is not int or sid<=0 or sid in seen
                    or any(data[key] is not None and not _inventory_filter_matches(key,data[key],parent.get(field))
                           for key,field in filters)):
                return None
            seen.add(sid)
        return data
    complete_inventories=[data for item in evidence if (data:=complete_inventory(item)) is not None]
    authoritative_rows={id(parent) for data in complete_inventories for parent in data['setups']}
    evidence = _current_question_source_rows(question,evidence)
    conflicts = set(_inventory_projection_conflicts(evidence)) - {'shape'}
    rows = [item for item in evidence if item.get('status') == 'completed'
            and isinstance(item.get('data'), dict)]
    direct_bots = [item['data'] for item in rows if item.get('scope') in {'read_linked_bot','read_bot_status'}]
    for item in rows:
        if item.get('scope') != 'read_portfolio':
            continue
        data=item['data']; bots=data.get('bots')
        if not isinstance(bots,list):
            continue
        if (data.get('environment') not in (None,'paper','live')
                or any(not isinstance(bot,dict) for bot in bots)):
            conflicts.add('portfolio_declaration')
            continue
        if any((data.get('environment')=='paper' and bot.get('is_live') is True)
               or (data.get('environment')=='live' and bot.get('is_live') is False) for bot in bots):
            conflicts.add('portfolio_environment')
        direct_bots.extend(bots)
    actor_parents={}
    for item in rows:
        if item.get('scope') != 'read_saved_setup_inventory':
            continue
        parents=item['data'].get('setups')
        if not isinstance(parents,list):
            continue
        for parent in parents:
            if not isinstance(parent,dict):
                continue  # The collection shape validator already rejects it.
            for field,key in (('linked_bots','bot_id'),('linked_strategies','strategy_id')):
                if field not in parent:
                    continue
                children=parent[field]
                if not isinstance(children,list):
                    conflicts.add('child_shape');continue
                seen=set()
                for child in children:
                    if (not isinstance(child,dict) or type(child.get(key)) is not int
                            or child[key]<=0 or child[key] in seen):
                        conflicts.add('child_identity');continue
                    seen.add(child[key])
                    identity=(field,child[key]);parent_id=parent.get('setup_id')
                    if identity in actor_parents and actor_parents[identity]!=parent_id:conflicts.add('child_multiple_parents')
                    actor_parents[identity]=parent_id
                    if field=='linked_bots' and (type(child.get('strategy_id')) is not int
                            or child['strategy_id']<=0 or type(child.get('is_live')) is not bool):
                        conflicts.add('child_identity')
                    expected={k:parent.get(k) for k in ('setup_id','symbol','pair','quote_currency','market_id')}
                    if any(k in child and (child[k]!=v or type(child[k]) is not type(v)) for k,v in expected.items()):
                        conflicts.add('child_parent')
                    if (field=='linked_bots' and child.get('price_quote_currency') is not None
                            and child['price_quote_currency']!=parent.get('quote_currency')):
                        conflicts.add('child_parent')
                    if field=='linked_bots':
                        for actual in direct_bots:
                            if actual.get('bot_id') != child['bot_id']:
                                continue
                            if type(actual.get('bot_id')) is not int:
                                conflicts.add('child_direct_identity')
                            if any(k in actual and actual[k] is not None and (actual[k]!=expected[k]
                                   or type(actual[k]) is not type(expected[k])) for k in ('setup_id',)):
                                conflicts.add('child_direct_parent')
                            if actual.get('symbol') is None:
                                continue  # Unbound legacy instrument metadata grants no current join.
                            if any(k in actual and actual[k] is not None and (actual[k]!=expected[k]
                                   or type(actual[k]) is not type(expected[k])) for k in ('pair','quote_currency','market_id')):
                                conflicts.add('child_direct_instrument')
                            if actual['symbol'] != parent.get('symbol'):
                                conflicts.add('child_direct_identity');continue
                            if any(k in child and k in actual and (child[k]!=actual[k]
                                   or type(child[k]) is not type(actual[k]))
                                   for k in ('strategy_id','mode','is_live','is_active','operational_status','name','price_quote_currency','risk_profile')):
                                conflicts.add('child_direct_state')
    # Separate direct status reads are observations, not successive authority
    # where the last one may silently replace a contradictory earlier one.
    direct_states={}
    relevant_actor_ids={key for field,key in actor_parents if field=='linked_bots'}
    state_fields=('setup_id','strategy_id','symbol','pair','quote_currency','market_id',
                  'name','price_quote_currency','is_live','is_active','mode','operational_status','risk_profile')
    for actual in direct_bots:
        bot_id=actual.get('bot_id')
        if type(bot_id) is not int or bot_id not in relevant_actor_ids:
            continue
        known=direct_states.setdefault(bot_id,{})
        for key in state_fields:
            if key not in actual or actual[key] is None:
                continue
            value=(type(actual[key]),actual[key])
            if key in known and known[key]!=value:
                conflicts.add('direct_actor_state')
            known.setdefault(key,value)
    # A decision ID is one saved event across current owner reads.
    from datetime import datetime, timedelta
    from backend.services.finn_v2_source_moment_claims import _utc
    def decision_moment_interval(value):
        if isinstance(value,datetime):
            instant=_utc(value)
            return (instant,instant+timedelta(microseconds=1)) if instant else None
        if not isinstance(value,str):
            return None
        # Bot status intentionally drops subseconds; history keeps them. A
        # coarser observation covers its stated second, while two fine source
        # observations must still agree at their own supported precision.
        match=re.search(r'[T ]\d{2}:\d{2}:\d{2}(?:\.(\d{1,6}))?(?:Z|[+-]\d{2}:\d{2})$',value)
        instant=_utc(value) if match else None
        if instant is None:
            return None
        digits=len(match.group(1) or '')
        width=timedelta(microseconds=10**(6-digits)) if digits else timedelta(seconds=1)
        return instant,instant+width
    def same_supported_moment(left,right):
        a,b=decision_moment_interval(left),decision_moment_interval(right)
        if a is None or b is None:
            return type(left) is type(right) and left==right
        return max(a[0],b[0])<min(a[1],b[1])
    decisions={}
    # A user-named bot can have a completed owner decision read even when the
    # optional setup inventory is unavailable. The same saved decision ID
    # must still agree across history and current bot status observations.
    from backend.services.finn_v2_bot_subject_claims import positive_bot_ids
    decision_actor_ids = relevant_actor_ids | positive_bot_ids(question)
    for item in rows:
        data=item['data'];scope=item.get('scope')
        candidates=([data.get('latest_decision')] if scope=='read_bot_status' else
            data.get('latest_bot_decisions') or [] if scope=='read_review_history' else [])
        for decision in candidates:
            if not isinstance(decision,dict):
                continue
            bot_id=decision.get('bot_id',data.get('bot_id'))
            decision_id=decision.get('decision_id')
            if (type(bot_id) is not int or bot_id not in decision_actor_ids
                    or type(decision_id) is not int or decision_id<=0):
                continue
            known=decisions.setdefault((bot_id,decision_id),{})
            fields={key:decision[key] for key in ('action','decision_at','pair','symbol','market_id',
                'is_live','decision_setup_id','decision_strategy_id','decision_market_id') if key in decision and decision[key] is not None}
            reason=decision.get('decision_reason') or decision.get('reason') or decision.get('safety_reason')
            if reason is not None:fields['saved_reason']=reason
            for key,value in fields.items():
                if key=='decision_at':
                    observed=known.setdefault(key,[])
                    if any(not same_supported_moment(value,prior) for prior in observed):
                        conflicts.add('saved_decision_state')
                    observed.append(value)
                    continue
                typed=(type(value),value)
                if key in known and known[key]!=typed:
                    conflicts.add('saved_decision_state')
                known.setdefault(key,typed)
    # Direct node observations belong to the same parent/instrument graph,
    # not merely to the source kind selected by one completing renderer.
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_catalog_symbol_mentions
    from backend.services.finn_v2_coach_source_fallback import _account_plan_configuration_matches
    parent_rows=[parent for item in rows if item.get('scope')=='read_saved_setup_inventory'
        and isinstance(item['data'].get('setups'),list) for parent in item['data']['setups']
        if id(parent) in authoritative_rows]
    parents={};known_parents={};known_children={}
    child_fields=(('linked_bots','bot_id'),('linked_strategies','strategy_id'))
    bot_fields=('strategy_id','is_live','mode','is_active','operational_status','name',
                'price_quote_currency','setup_id','symbol','pair','quote_currency','market_id','risk_profile')
    for parent in parent_rows:
        sid=parent['setup_id']
        known=known_parents.setdefault(sid,{})
        common={key:value for key,value in known.items() if key in parent}
        if not _account_plan_configuration_matches(common,parent):
            conflicts.add('inventory_configuration')
        for key,value in parent.items():
            known.setdefault(key,value)
        # A supplied empty child list is an absence claim. A missing legacy
        # list is unknown. Accumulate the first supplied value per field so
        # omitted, value A, value B is compared just like value A, value B.
        for field,key in child_fields:
            if field not in parent:
                continue
            children=parent[field]
            if not isinstance(children,list):
                conflicts.add('inventory_child_configuration');continue
            observed={}
            for child in children:
                child_id=child.get(key) if isinstance(child,dict) else None
                if type(child_id) is not int or child_id<=0 or child_id in observed:
                    conflicts.add('inventory_child_configuration');continue
                observed[child_id]=child
            identity=(sid,field)
            prior=known_children.get(identity)
            if prior is None:
                known_children[identity]={child_id:dict(child) for child_id,child in observed.items()}
                continue
            if prior.keys()!=observed.keys():
                conflicts.add('inventory_child_configuration')
            for child_id,child in observed.items():
                if child_id not in prior:
                    continue
                saved=prior[child_id]
                if field=='linked_bots':
                    if any(type(saved[name]) is not type(child[name]) or saved[name]!=child[name]
                           for name in bot_fields if name in saved and name in child
                           and saved[name] is not None and child[name] is not None):
                        conflicts.add('inventory_child_configuration')
                else:
                    common_child={name:value for name,value in saved.items() if name in child}
                    if not _account_plan_configuration_matches(
                            {'linked_strategies':[common_child]},child,strategy=True):
                        conflicts.add('inventory_child_configuration')
                    if any(type(saved[name]) is not type(child[name]) or saved[name]!=child[name]
                           for name in ('setup_id','symbol','pair','quote_currency','market_id')
                           if name in saved and name in child and saved[name] is not None and child[name] is not None):
                        conflicts.add('inventory_child_configuration')
                for name,value in child.items():
                    if value is not None and (name not in saved or saved[name] is None):
                        saved[name]=value
        parents.setdefault(sid,parent)
    strategy_parents={child['strategy_id']:parent for parent in parent_rows
        for child in (parent.get('linked_strategies') if isinstance(parent.get('linked_strategies'),list) else [])
        if isinstance(child,dict) and type(child.get('strategy_id')) is int}
    strategy_rows={}
    for parent in parent_rows:
        for child in (parent.get('linked_strategies') if isinstance(parent.get('linked_strategies'),list) else []):
            if not isinstance(child,dict) or type(child.get('strategy_id')) is not int:
                continue
            prior=strategy_rows.get(child['strategy_id'])
            if prior is not None:
                common={key:value for key,value in prior.items() if key in child}
                if not _account_plan_configuration_matches({'linked_strategies':[common]},child,strategy=True):
                    conflicts.add('inventory_configuration')
            strategy_rows.setdefault(child['strategy_id'],child)
    direct_nodes={}
    requested_assets=positive_catalog_symbol_mentions(question)
    for item in rows:
        scope=item.get('scope');data=item['data']
        key='setup_id' if scope=='read_active_setup' else 'strategy_id' if scope=='read_linked_strategy' else None
        if key is None or type(data.get(key)) is not int or data[key]<=0:
            continue
        if (data[key] not in (parents if scope=='read_active_setup' else strategy_parents)
                and data.get('symbol') not in requested_assets):
            continue  # An unrelated direct node cannot block this owner's question.
        identity=(scope,data[key]);known=direct_nodes.setdefault(identity,{})
        if known:
            common={field:value for field,value in known.items() if field in data}
            if not _account_plan_configuration_matches(
                    {'linked_strategies':[common]} if scope=='read_linked_strategy' else common,
                    data,strategy=scope=='read_linked_strategy'):
                conflicts.add('direct_node_repeated')
            if any(type(known[field]) is not type(data[field]) or known[field]!=data[field]
                   for field in ('setup_id','strategy_id','symbol','pair','quote_currency','market_id')
                   if field in known and field in data and known[field] is not None and data[field] is not None):
                conflicts.add('direct_node_repeated')
        for field,value in data.items():
            known.setdefault(field,value)
    for item in rows:
        data=item['data'];scope=item.get('scope')
        if scope not in {'read_active_setup','read_linked_strategy'}:continue
        sid=data.get('setup_id');strategy=data.get('strategy_id')
        parent=(strategy_parents.get(strategy) if scope=='read_linked_strategy' and type(strategy) is int else None) or (parents.get(sid) if type(sid) is int else None)
        relevant_asset=(any(parent_row.get('symbol')==data.get('symbol') for parent_row in parent_rows)
            or data.get('symbol') in requested_assets)
        if scope=='read_active_setup' and relevant_asset and sid is not None:
            for inventory in complete_inventories:
                if all(inventory[key] is None or _inventory_filter_matches(key,inventory[key],data.get(field))
                       for key,field in filters):
                    if type(sid) is not int or not any(row['setup_id']==sid for row in inventory['setups']):
                        conflicts.add('direct_setup_absent_from_inventory')
        if scope=='read_linked_strategy' and relevant_asset and sid is not None:
            for inventory in complete_inventories:
                if not all(inventory[key] is None or _inventory_filter_matches(key,inventory[key],data.get(field))
                           for key,field in filters):
                    continue
                matching=[row for row in inventory['setups'] if type(sid) is int and row['setup_id']==sid]
                if not matching:
                    conflicts.add('direct_strategy_absent_from_inventory')
                elif type(strategy) is int and isinstance(matching[0].get('linked_strategies'),list) and not any(
                        isinstance(child,dict) and type(child.get('strategy_id')) is int
                        and child['strategy_id']==strategy for child in matching[0]['linked_strategies']):
                    conflicts.add('direct_strategy_absent_from_inventory')
        if parent is None:
            continue
        for key in ('setup_id','symbol','pair','quote_currency','market_id'):
            if key in {'pair','quote_currency','market_id'} and parent.get(key) is None:
                # Legacy crypto inventory may omit the market; that absence
                # neither proves nor contradicts a direct current market.
                # A stock/ETF market ID, however, contradicts its canonical
                # catalog instrument, whose market ID is always null.
                if not (key=='market_id' and data.get(key) is not None
                        and (DEFAULT_ASSET_CATALOG.get(parent.get('symbol')) or {}).get('asset_class') in {'stock','etf'}):
                    continue
            if key in data and data[key] is not None and (data[key]!=parent.get(key) or type(data[key]) is not type(parent.get(key))):
                conflicts.add('direct_node_identity')
        if scope=='read_linked_strategy':
            known=parent.get('linked_strategies')
            if strategy is not None and (type(strategy) is not int or isinstance(known,list) and not any(isinstance(c,dict) and c.get('strategy_id')==strategy for c in known)):
                conflicts.add('direct_strategy_identity');continue
            child=next((c for c in known if isinstance(c,dict) and c.get('strategy_id')==strategy),None) if isinstance(known,list) else None
            if child is None:continue
            expected={**parent,'linked_strategies':[{k:v for k,v in child.items() if k in data}]}
        else:expected={k:v for k,v in parent.items() if k in data}
        if not _account_plan_configuration_matches(expected,data,strategy=scope=='read_linked_strategy'):
            conflicts.add('direct_node_configuration')
    # A complete parent child list is also an absence claim for direct bot
    # reads. The selected bot may be coherent while a second, unlisted bot
    # falsely claims that same relevant parent; filtering only selected IDs
    # would hide the incompatible edge. Missing legacy lists prove nothing.
    relevant_child_parents=None
    from backend.services.finn_v2_coach_evidence_plan import account_portfolio_coaching_request
    if not requested_assets and account_portfolio_coaching_request(question):
        from backend.services.finn_v2_coach_source_fallback import (
            _account_held_plan_parent, _account_paper_snapshot_amounts, _account_snapshot_facts,
        )
        account_portfolios=[item['data'] for item in rows if item.get('scope')=='read_portfolio'
            and not item.get('asset')]
        paper_snapshot=bool(account_portfolios and all(
            _account_paper_snapshot_amounts(data) is not None
            and _account_snapshot_facts(data)==_account_snapshot_facts(account_portfolios[0])
            for data in account_portfolios))
        held=(_account_held_plan_parent(tuple(rows),account_portfolios[0].get('bots'),question=question)
              if paper_snapshot else None)
        relevant_child_parents={held[0]['setup_id']} if held else set()
    for item in rows:
        if item.get('scope') not in {'read_linked_bot','read_bot_status'}:
            continue
        data=item['data'];sid=data.get('setup_id');bid=data.get('bot_id')
        parent=parents.get(sid) if type(sid) is int else None
        if parent is None or relevant_child_parents is not None and sid not in relevant_child_parents:
            continue  # An unbound or unrelated actor does not select this parent.
        if relevant_child_parents is None:
            # Outside a separately proved held-account parent, a legacy bot
            # with no confirmed market is only a saved bot reference. It may
            # report its own decision beside an EUR score, but cannot claim
            # this inventory's current pair or be negated by its child list.
            meta=DEFAULT_ASSET_CATALOG.get(parent.get('symbol')) or {}
            if item.get('scope')!='read_linked_bot' or (
                    meta.get('asset_class')=='crypto' and not (
                        data.get('pair')==parent.get('pair')
                        and type(data.get('market_id')) is int
                        and data['market_id']==parent.get('market_id')
                        and data.get('symbol') in (None,parent.get('symbol'))
                        and data.get('quote_currency') in (None,parent.get('quote_currency')))
                    or meta.get('asset_class') in {'stock','etf'} and not (
                        data.get('symbol')==parent.get('symbol')
                        and data.get('market_id') is None and parent.get('market_id') is None
                        and data.get('pair') in (None,parent.get('pair'))
                        and data.get('quote_currency') in (None,parent.get('quote_currency')))
                    or meta.get('asset_class') not in {'crypto','stock','etf'}):
                continue
        for inventory in complete_inventories:
            if not all(inventory[key] is None or _inventory_filter_matches(
                    key,inventory[key],parent.get(field)) for key,field in filters):
                continue
            saved=next((row for row in inventory['setups']
                if type(row.get('setup_id')) is int and row['setup_id']==sid),None)
            if saved is None or 'linked_bots' not in saved:
                continue
            children=saved['linked_bots']
            if (not isinstance(children,list) or type(bid) is not int or bid<=0
                    or not any(isinstance(child,dict) and type(child.get('bot_id')) is int
                               and child['bot_id']==bid for child in children)):
                conflicts.add('direct_bot_absent_from_inventory')
    return conflicts


def _inventory_projection_conflicts(evidence):
    """Compare complete owner collections and their declared filtered subsets.

    A subset cannot prove global uniqueness, but its positive rows and its
    complete absence claims must still agree with a covering collection.
    """
    filters = (('asset_filter', 'symbol'), ('quote_currency_filter', 'quote_currency'),
               ('timeframe_filter', 'timeframe'))
    identity = ('setup_id', 'name', 'symbol', 'pair', 'quote_currency', 'market_id')
    inventories, identities, conflicts = [], {}, set()
    for item in evidence:
        if item.get('scope') != 'read_saved_setup_inventory' or item.get('status') != 'completed':
            continue
        data = item.get('data')
        if (not isinstance(data, dict) or data.get('complete') is not True
                or not isinstance(data.get('setups'), list) or type(data.get('setup_count')) is not int
                or data['setup_count'] != len(data['setups'])
                or any(not isinstance(row, dict) for row in data['setups'])
                or any(key not in data or data[key] is not None and not isinstance(data[key], str)
                       for key, _ in filters)):
            conflicts.add('shape')
            continue
        seen = set()
        for row in data['setups']:
            sid = row.get('setup_id')
            if type(sid) is not int or sid <= 0 or sid in seen:
                conflicts.add('identity')
                continue
            seen.add(sid)
            values = tuple((type(row.get(key)), row.get(key)) for key in identity)
            if sid in identities and identities[sid] != values:
                conflicts.add('identity')
            identities[sid] = values
        if any(data[key] is not None and any(not _inventory_filter_matches(key,data[key],row.get(field)) for row in data['setups'])
               for key, field in filters):
            conflicts.add('membership')
        inventories.append(data)
    for covering in inventories:
        for subset in inventories:
            if not all(covering[key] is None or _inventory_filter_matches(key,covering[key],subset[key]) for key, _ in filters):
                continue
            projected = {row['setup_id']: row for row in covering['setups']
                         if type(row.get('setup_id')) is int and all(
                             subset[key] is None or _inventory_filter_matches(key,subset[key],row.get(field)) for key, field in filters)}
            actual = {row['setup_id']: row for row in subset['setups'] if type(row.get('setup_id')) is int}
            if projected.keys() != actual.keys():
                conflicts.add('membership')
            for sid in projected.keys() & actual.keys():
                for key in ('min_benchmark_score', 'max_benchmark_score'):
                    if key in projected[sid] and key in actual[sid] and projected[sid][key] != actual[sid][key]:
                        left, right = _number(projected[sid][key]), _number(actual[sid][key])
                        if left is None or right is None or Decimal(left.replace(',', '.')) != Decimal(right.replace(',', '.')):
                            conflicts.add('membership')
    return conflicts


def _unique_pair_inventory_parent(evidence, asset, quote):
    """An exact pair selects a plan only when complete owner reads prove uniqueness."""
    if _inventory_projection_conflicts(evidence):
        return None
    parents = []
    filters = (('asset_filter', 'symbol'), ('quote_currency_filter', 'quote_currency'),
               ('timeframe_filter', 'timeframe'))
    for item in evidence:
        if item.get('scope') != 'read_saved_setup_inventory':
            continue
        data = item.get('data')
        if item.get('status') != 'completed' or not isinstance(data, dict):
            return None
        if any(key not in data or data[key] is not None and not isinstance(data[key], str)
               for key, _ in filters):
            return None
        if data['asset_filter'] not in (None, asset) or data['quote_currency_filter'] not in (None, quote):
            continue
        if data['timeframe_filter'] is not None:
            continue  # A timeframe subset cannot prove uniqueness for the whole pair.
        rows = data.get('setups')
        if (data.get('complete') is not True or type(data.get('setup_count')) is not int
                or not isinstance(rows, list) or data['setup_count'] != len(rows)
                or any(not isinstance(row, dict) for row in rows)
                or any(data[key] is not None and any(row.get(field) != data[key] for row in rows)
                       for key, field in filters)):
            return None
        if any(row.get('symbol') == asset and (not isinstance(row.get('quote_currency'), str)
               or row.get('pair') != f"{asset}/{row['quote_currency']}") for row in rows):
            return None
        matched = [row for row in rows if row.get('symbol') == asset and row.get('pair') == f'{asset}/{quote}'
                   and row.get('quote_currency') == quote]
        if len(matched) != 1:
            return None
        parents.append(matched[0])
    identity = ('setup_id', 'name', 'symbol', 'pair', 'quote_currency', 'market_id')
    if not parents or any(any(type(row.get(key)) is not type(parents[0].get(key))
                             or row.get(key) != parents[0].get(key) for key in identity)
                          for row in parents[1:]):
        return None
    return parents[0]


def _unique_plan_inventory_child(evidence,parent):
    """Prove a unique current child without selecting a model-nominated bot."""
    found=[]
    for item in evidence:
        data=item.get('data')
        if item.get('scope')!='read_saved_setup_inventory' or item.get('status')!='completed' or not isinstance(data,dict):continue
        filters=(('asset_filter','symbol'),('quote_currency_filter','quote_currency'),('timeframe_filter','timeframe'))
        if any(data.get(key) is not None and not _inventory_filter_matches(key,data[key],parent.get(field)) for key,field in filters):continue
        if (data.get('complete') is not True or type(data.get('setup_count')) is not int
                or not isinstance(data.get('setups'),list) or data['setup_count']!=len(data['setups'])
                or any(not isinstance(row,dict) for row in data['setups'])
                or not all(key in data for key,_ in filters)):return None
        rows=[row for row in data['setups'] if type(row.get('setup_id')) is int and row['setup_id']==parent['setup_id']]
        if len(rows)!=1 or any(type(rows[0].get(key)) is not type(parent.get(key)) or rows[0].get(key)!=parent.get(key)
                for key in ('setup_id','name','symbol','pair','quote_currency','market_id')):return None
        children=rows[0].get('linked_bots');strategies=rows[0].get('linked_strategies')
        if not isinstance(children,list) or len(children)!=1 or not isinstance(children[0],dict) or children[0].get('is_live') is not False:return None
        child=children[0]
        if any(type(child.get(key)) is not int or child[key]<=0 for key in ('bot_id','strategy_id')):return None
        if (not isinstance(strategies,list) or len([row for row in strategies if isinstance(row,dict)
                and type(row.get('strategy_id')) is int and row['strategy_id']==child['strategy_id']])!=1):return None
        strategy = next(row for row in strategies if isinstance(row,dict) and row.get('strategy_id')==child['strategy_id'])
        if any(key in member and (type(member[key]) is not type(parent.get(key)) or member[key]!=parent.get(key))
                for member in (child,strategy) for key in ('setup_id','symbol','pair','quote_currency','market_id')):return None
        found.append((child['bot_id'],child['strategy_id']))
    return found[0] if found and all(child==found[0] for child in found) else None


def resolve_current_plan_sources(question,evidence,contract,*,previous=None,owner_user_id=None,conversation_id=None):
    """Resolve identity separately from conflicting/missing current sources.

    Returned rows are original owned reads. A page, model-selected plan or
    sibling read order never supplies subject authority.
    """
    from backend.services.asset_catalog_service import positive_trading_pair_mentions,DEFAULT_ASSET_CATALOG
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence,_account_snapshot_facts,_paper_inventory_parent
    from backend.services.finn_v2_verified_setup_reference import verified_selected_setup
    if not isinstance(question,str):return None
    kind=_plan_source_request_kind(question)
    if kind is None:
        return None
    outcome=dict(status='unresolved_subject',kind=kind,parent=None,evidence=(),conflicts=(),origin=None)
    if (not isinstance(contract,Mapping) or not isinstance(evidence,(list,tuple)) or any(not isinstance(row,dict) for row in evidence)
            or previous is not None and not isinstance(previous,Mapping)):
        return outcome
    setups=[row['data'] for row in evidence if row.get('scope')=='read_active_setup'
        and row.get('status')=='completed' and isinstance(row.get('data'),dict)]
    inventory_conflicts = _inventory_projection_conflicts(evidence)
    if 'identity' in inventory_conflicts:
        return outcome
    pairs=positive_trading_pair_mentions(question)
    prior=None
    held_certificate=None
    if kind=='held_position':
        assets=_read_asset_mentions(question)
        if len(assets)!=1:return outcome
        asset=next(iter(assets))
        portfolios=[row for row in evidence if row.get('scope')=='read_portfolio']
        if (not portfolios or any(row.get('status')!='completed' or row.get('asset') is not None
                or not isinstance(row.get('data'),dict) or _account_snapshot_facts(row['data']).get('environment')!='paper' for row in portfolios)):
            return outcome
        snapshot=portfolios[0]['data']
        if any(_account_snapshot_facts(row['data'])!=_account_snapshot_facts(snapshot) for row in portfolios[1:]):return outcome
        bots=snapshot.get('bots')
        if not isinstance(bots,list) or any(not isinstance(bot,dict) or bot.get('is_live') is not False for bot in bots):return outcome
        held=[]
        for bot in bots:
            if bot.get('symbol')!=asset:continue
            qty=_number(bot.get('position_qty'))
            if qty is None or Decimal(qty.replace(',','.'))<0:return outcome
            if Decimal(qty.replace(',','.'))>0:held.append(bot)
        if len(held)!=1:return outcome
        bid=held[0].get('bot_id');sid=held[0].get('setup_id')
        # All quotes are needed for an implicit focus. An explicit positive
        # pair can also be proved by a complete inventory of that exact pair.
        explicit_quote = next(iter(pairs))[1] if len(pairs)==1 and next(iter(pairs))[0]==asset else None
        inventories=tuple(row for row in evidence if row.get('scope')!='read_saved_setup_inventory'
            or isinstance(row.get('data'),dict) and row['data'].get('asset_filter') in (None,asset)
            and row['data'].get('quote_currency_filter') in ((None,explicit_quote) if explicit_quote else (None,))
            and row['data'].get('timeframe_filter') is None)
        held_certificate=_paper_inventory_parent(inventories,bots,selected_setup_id=sid,selected_bot_id=bid,allow_scoped_inventory=True)
        if not held_certificate:return outcome
        pair=held_certificate['pair']
        if pairs and pairs!={(asset,held_certificate['quote_currency'])}:return outcome
        candidates=[row for row in setups if type(row.get('setup_id')) is int and row['setup_id']==sid]
        if not candidates or any(any(type(row.get(key)) is not type(held_certificate.get(key)) or row.get(key)!=held_certificate.get(key)
                for key in ('setup_id','name','symbol','pair','quote_currency','market_id')) for row in candidates):return outcome
        origin='held_position'
    elif kind=='first_check':
        if len(pairs)!=1:return outcome
        asset,quote=next(iter(pairs));pair=f'{asset}/{quote}'
        selected_parent = _unique_pair_inventory_parent(evidence,asset,quote)
        if selected_parent is None:return outcome
        candidates=[row for row in setups if row.get('symbol')==asset and row.get('pair')==pair]
        if not candidates or any(any(type(row.get(key)) is not type(selected_parent.get(key)) or row.get(key)!=selected_parent.get(key)
                for key in ('setup_id','name','symbol','pair','quote_currency','market_id')) for row in candidates):return outcome
        sid=candidates[0].get('setup_id');origin='exact_user_pair'
    else:
        previous=previous or {}
        if (type(owner_user_id) is not int or owner_user_id<=0
                or type(previous.get('owner_user_id')) is not int or previous['owner_user_id']!=owner_user_id
                or not conversation_id or previous.get('conversation_id')!=conversation_id
                or previous.get('read_focus_is_immediate') is not True or previous.get('terminal_status')!='completed'):
            return outcome
        prior=verified_selected_setup(previous)
        if not prior:return outcome
        sid=prior[0];candidates=[row for row in setups if type(row.get('setup_id')) is int and row['setup_id']==sid]
        if not candidates:return outcome
        asset=candidates[0].get('symbol');pair=candidates[0].get('pair');origin='verified_previous_parent'
    identity=('setup_id','name','symbol','pair','quote_currency','market_id')
    parent=candidates[0]
    if (type(sid) is not int or sid<=0 or not isinstance(parent.get('name'),str) or not parent['name'].strip()
            or any(any(type(row.get(key)) is not type(parent.get(key)) or row.get(key)!=parent.get(key) for key in identity) for row in candidates)
            or prior and (sid,parent['name'])!=prior):return outcome
    asset=parent.get('symbol');quote=parent.get('quote_currency');pair=parent.get('pair');market=parent.get('market_id')
    if not isinstance(asset,str) or not isinstance(quote,str) or not isinstance(pair,str):return outcome
    meta=DEFAULT_ASSET_CATALOG.get(asset) or {}
    if (pair!=f'{asset}/{quote}' or (meta.get('asset_class')=='crypto' and (quote not in {'EUR','USDT'} or type(market) is not int or market<=0))
            or (meta.get('asset_class') in {'stock','etf'} and (quote!=meta.get('quote_currency') or market is not None))
            or meta.get('asset_class') not in {'crypto','stock','etf'}):return outcome
    prior_certificate=(previous or {}).get('verified_setup_subject') or {}
    if kind not in {'first_check','held_position'} and any(key in prior_certificate and (type(prior_certificate[key]) is not type(parent.get(key)) or prior_certificate[key]!=parent.get(key))
            for key in ('pair','quote_currency','market_id')):return outcome
    prior_rows=tuple(row for call in (previous or {}).get('tool_trace') or ()
        if isinstance(call,Mapping) for row in (call.get('result') or {}).get('results') or () if isinstance(row,dict))
    if kind not in {'first_check','held_position'}:
        # Older subject certificates omit instrument fields. They cannot erase
        # an instrument actually proved by the preceding owned source reads.
        for item in prior_rows:
            if item.get('status')!='completed' or not isinstance(item.get('data'),dict):continue
            data=item['data']
            rows=data.get('setups') if item.get('scope')=='read_saved_setup_inventory' else [data] if item.get('scope') in {'read_active_setup','read_linked_strategy','read_linked_bot'} else []
            for row in rows or ():
                if isinstance(row,dict) and type(row.get('setup_id')) is int and row['setup_id']==sid:
                    if any(key in row and not (item.get('scope')=='read_linked_bot' and row[key] is None)
                           and (type(row[key]) is not type(parent.get(key)) or row[key]!=parent.get(key))
                           for key in ('symbol','pair','quote_currency','market_id')):return outcome
    scoped=exact_pair_read_evidence(evidence,asset,pair)
    if scoped is None:return outcome
    # Select only the already proved parent, not another same-asset strategy.
    object_scopes={'read_active_setup','read_linked_strategy','read_linked_bot'}
    selected=tuple(row for row in scoped if row.get('scope') not in object_scopes
        or isinstance(row.get('data'),dict) and type(row['data'].get('setup_id')) is int and row['data']['setup_id']==sid)
    strategies=[row['data'] for row in selected if row.get('scope')=='read_linked_strategy' and row.get('status')=='completed' and isinstance(row.get('data'),dict)]
    linked=[row['data'] for row in selected if row.get('scope')=='read_linked_bot' and row.get('status')=='completed' and isinstance(row.get('data'),dict)]
    if (not strategies or not linked or any(type(row.get('strategy_id')) is not int or row['strategy_id']<=0 for row in strategies)
            or len({row['strategy_id'] for row in strategies})!=1
            or any(any(type(row.get(key)) is not type(parent.get(key)) or row.get(key)!=parent.get(key) for key in ('symbol','pair','quote_currency','market_id')) for row in strategies)):
        return outcome
    strategy_id=strategies[0]['strategy_id']
    if kind=='held_position' and strategy_id!=held[0]['strategy_id']:return outcome
    if (any(type(row.get('bot_id')) is not int or row['bot_id']<=0 or type(row.get('strategy_id')) is not int or row['strategy_id']!=strategy_id or row.get('is_live') is not False for row in linked)
            or len({row['bot_id'] for row in linked})!=1
            or any(row.get('symbol')!=asset or any(key in row and row[key] is not None and (type(row[key]) is not type(parent.get(key)) or row[key]!=parent.get(key)) for key in ('pair','quote_currency','market_id')) for row in linked)):
        return outcome
    if meta.get('asset_class')=='crypto' and any(any(type(row.get(key)) is not type(parent.get(key)) or row.get(key)!=parent.get(key) for key in ('pair','quote_currency','market_id')) for row in linked):return outcome
    current_child=(linked[0]['bot_id'],strategy_id)
    if kind=='held_position' and current_child!=(bid,held[0]['strategy_id']):return outcome
    inventory_child=_unique_plan_inventory_child(evidence,parent)
    current_graph_conflict = inventory_child is None and (bool(inventory_conflicts) or any(
        item.get('scope')=='read_saved_setup_inventory' and item.get('status')=='completed'
        and isinstance(item.get('data'),dict) and item['data'].get('complete') is True
        and all(item['data'].get(key) is None or _inventory_filter_matches(key,item['data'][key],parent.get(field))
                for key,field in (('asset_filter','symbol'),('quote_currency_filter','quote_currency'),('timeframe_filter','timeframe')))
        for item in evidence))
    prior_child=None
    if kind not in {'first_check','held_position'}:
        if prior_certificate.get('subject_kind')=='paper_bot':
            if any(type(prior_certificate.get(key)) is not int or prior_certificate[key]<=0 for key in ('bot_id','strategy_id')):return outcome
            prior_child=(prior_certificate['bot_id'],prior_certificate['strategy_id'])
        else:
            prior_child=_unique_plan_inventory_child(prior_rows,parent)
            if kind in {'rule_origin','alternative_rule_origin'} and prior_child is None and any(
                    item.get('scope')=='read_saved_setup_inventory' and item.get('status')=='completed'
                    and isinstance(item.get('data'),dict) and any(
                        isinstance(row,dict) and row.get('setup_id')==sid
                        for row in item['data'].get('setups') or ()) for item in prior_rows):
                return outcome  # A present failed prior graph is not absent evidence.
    if kind in {'rule_origin','alternative_rule_origin'}:
        expected_child=prior_child or inventory_child
        if expected_child is None or expected_child!=current_child or prior_child and inventory_child and prior_child!=inventory_child:return outcome
    bot_bound=not current_graph_conflict and not inventory_conflicts and (kind=='held_position' or current_child==inventory_child or current_child==prior_child)
    conflicts=['read_saved_setup_inventory'] if inventory_conflicts or current_graph_conflict else []
    for scope in ('read_active_setup','read_asset_scores','read_setup_market_matches'):
        rows=[row['data'] for row in selected if row.get('scope')==scope and row.get('status')=='completed' and isinstance(row.get('data'),dict)]
        keys=('min_benchmark_score','max_benchmark_score') if scope=='read_active_setup' else None
        facts=[{key:row.get(key) for key in keys} if keys else row for row in rows]
        if facts and any(row!=facts[0] for row in facts[1:]):conflicts.append(scope)
    inventory_groups={}
    for row in selected:
        if row.get('scope')!='read_saved_setup_inventory' or row.get('status')!='completed' or not isinstance(row.get('data'),dict):continue
        inv=row['data'];filters=tuple(inv.get(key) for key in ('asset_filter','quote_currency_filter','timeframe_filter'))
        if (any(value is not None and not isinstance(value,str) for value in filters)
                or inv.get('complete') is not True or type(inv.get('setup_count')) is not int
                or not isinstance(inv.get('setups'),list) or inv['setup_count']!=len(inv['setups'])
                or any(not isinstance(member,dict) for member in inv['setups'])):
            conflicts.append('read_saved_setup_inventory');continue
        inventory_groups.setdefault(filters,[]).append(inv)
    if any(any(inv!=group[0] for inv in group[1:]) for group in inventory_groups.values()):conflicts.append('read_saved_setup_inventory')
    return dict(status='conflicting_relevant_sources' if conflicts else 'unique_current_parent',kind=kind,
        parent={**parent,'bot_id':linked[0]['bot_id'],'strategy_id':strategy_id},evidence=selected,
        conflicts=tuple(sorted(set(conflicts))),origin=origin,bot_bound=bot_bound,inventory_graph_conflict=current_graph_conflict,
        topics=tuple((contract.get('coach_evidence_plan') or {}).get('topics') or ()),question=question)


def render_resolved_plan_sources(resolution,*,user_time_zone=None):
    """Use the shared numeric renderer, or name the known source conflict."""
    if not resolution or resolution.get('status')=='unresolved_subject':return None
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    parent=resolution['parent'];pair=parent['pair'];name=safe_setup_choice_name(parent['name'])
    kind=resolution['kind'];conflicts=set(resolution['conflicts'])
    requested_topics=tuple(topic for topic in resolution.get('topics') or () if topic in {'profile','setup','score','bot','portfolio'})
    if kind in {'first_check','held_position','score_snapshot_fit'} and not conflicts:
        topics=requested_topics or ('profile','setup','score')
        bot_reference=f" en bot {parent['bot_id']}" if 'bot' in topics else ''
        render_question = (resolution['question'] if kind == 'held_position'
                           else f'Wat betekenen mijn {pair}-planvoorwaarden{bot_reference}? Lees alleen.')
        body=render_coach_source_fallback(asset=parent['symbol'],topics=topics,
            evidence=resolution['evidence'],question=render_question,
            selected_setup_id=parent['setup_id'],user_time_zone=user_time_zone)
        if body:
            if kind=='score_snapshot_fit':
                body=body.rsplit('Volgende controle:',1)[0].rstrip()
                return ('Een nieuw uitleesmoment bewijst niet dat alle indicatoren opnieuw zijn waargenomen. '
                        'De toets hieronder geldt uitsluitend voor de laatst beschikbare momentopname. Voor een beoordeling van dit moment moeten de indicatorbronnen eerst opnieuw worden gecontroleerd. '+body+
                        '\nVolgende controle: controleer de bronupdates en een eventuele herberekening van de benchmark. Toets een daarna verkregen momentopname aan alle opgeslagen scoregrenzen en overige setupvoorwaarden.')
            return (f"Je huidige Paper-positie is via bot {parent['bot_id']} gekoppeld aan setup ‘{name}’ ({pair}). "
                    "Dit bewijst het aankoop-paar van een eerdere order niet. "+body) if kind=='held_position' else ("Een nieuw uitleesmoment bewijst niet dat alle indicatoren opnieuw zijn waargenomen. "+body if kind=='score_snapshot_fit' else body)
    graph_conflict=resolution.get('inventory_graph_conflict') is True
    lines=([f"De directe uitlezing noemt setup ‘{name}’ ({pair}). De huidige bronnen bevestigen niet eensluidend dat bot {parent['bot_id']} via zijn strategie aan deze setup is gekoppeld."]
           if graph_conflict else
           [f"Deze Paper-bot (bot {parent['bot_id']}) volgt setup ‘{name}’ ({pair}) via zijn gekoppelde strategie."])
    if 'read_active_setup' not in conflicts:
        bounds=('min_benchmark_score','max_benchmark_score')
        if any(key not in parent for key in bounds):return None
        lo,hi=(_number(parent.get(key)) for key in bounds)
        if any(parent[key] is not None and value is None for key,value in zip(bounds,(lo,hi))):return None
        if lo is not None and hi is not None and not 0<=Decimal(lo.replace(',','.'))<=Decimal(hi.replace(',','.'))<=100:return None
        if lo is not None and hi is not None and 0<=Decimal(lo.replace(',','.'))<=Decimal(hi.replace(',','.'))<=100:
            lines.append(f'De opgeslagen benchmarkscorevoorwaarde is {lo}–{hi}.')
        elif lo is None and hi is None:
            lines.append('In deze setup is geen numerieke benchmarkscoregrens opgeslagen.')
        elif lo is not None and 0<=Decimal(lo.replace(',','.'))<=100:
            lines.append(f'De opgeslagen benchmarkscore heeft een ondergrens van {lo}.')
        elif hi is not None and 0<=Decimal(hi.replace(',','.'))<=100:
            lines.append(f'De opgeslagen benchmarkscore heeft een bovengrens van {hi}.')
        else:return None
    if kind in {'rule_origin','alternative_rule_origin'}:
        lines.append('Deze setupvoorwaarde kan ik daardoor niet als bevestigde regel van die bot uitleggen. De oorspronkelijke reden voor deze grenzen blijkt niet uit de gelezen gegevens.'
                     if graph_conflict else
                     'De scorevoorwaarde staat op deze opgeslagen setup. Een andere setup krijgt daardoor niet automatisch zeggenschap over deze bot. De gelezen koppeling bewijst niet waarom juist deze grenzen oorspronkelijk zijn gekozen.')
    if 'read_saved_setup_inventory' in conflicts:
        lines.append('De gelezen setup-inventaris en directe bot-/strategiekoppeling spreken elkaar tegen; ik kan die koppeling daardoor niet als eensluidend bevestigen.'
                     if resolution.get('inventory_graph_conflict') else
                     'De huidige setup-inventarissen spreken elkaar tegen; ik kan de andere scoreband daardoor niet als huidige regel bevestigen.')
        invs=[row['data'] for row in resolution['evidence'] if row.get('scope')=='read_saved_setup_inventory'
            and row.get('status')=='completed' and isinstance(row.get('data'),dict) and isinstance(row['data'].get('setups'),list)]
        for inv in invs:
            for row in inv['setups']:
                if (isinstance(row,dict) and type(row.get('setup_id')) is int and row['setup_id']!=parent['setup_id']
                        and isinstance(row.get('name'),str) and any(
                            tuple(other.get(key) for key in ('asset_filter','quote_currency_filter','timeframe_filter'))==tuple(inv.get(key) for key in ('asset_filter','quote_currency_filter','timeframe_filter'))
                            and not any(isinstance(candidate,dict) and candidate.get('setup_id')==row['setup_id'] for candidate in other['setups']) for other in invs)):
                    detail=f"‘{safe_setup_choice_name(row['name'])}’ staat wel in de ene inventaris en niet in de andere."
                    if detail not in lines:lines.append(detail)
    other=[SCOPE_LABELS['nl'].get(scope,scope) for scope in sorted(conflicts-{'read_saved_setup_inventory'})]
    if other:lines.append('De huidige uitlezingen verschillen voor '+', '.join(other)+'. Die brongegevens moeten eerst met elkaar worden vergeleken.')
    # Keep the existing turn's requested same-parent facts, without importing
    # an inconsistent alternative plan's bounds into this bot's answer.
    if requested_topics and not graph_conflict and not (conflicts-{'read_saved_setup_inventory'}):
        details=render_coach_source_fallback(asset=parent['symbol'],topics=requested_topics,
            evidence=resolution['evidence'],question=f'Wat betekenen mijn {pair}-plan en bot {parent["bot_id"]}? Lees alleen.',
            selected_setup_id=parent['setup_id'],user_time_zone=user_time_zone)
        if details:lines.append(details)
    if conflicts:
        lines.append(f'Volgende controle: lees de tegenstrijdige bronnen opnieuw voor {pair} en deze bot. Vergelijk pas daarna de score met de volledige setupvoorwaarden.')
    elif kind=='first_check' or kind=='held_position':
        lines.append(f'Volgende controle: lees de benchmark voor {pair} opnieuw en toets die aan alle opgeslagen scoregrenzen en overige setupvoorwaarden.')
    return '\n'.join(lines)


def verified_plan_source_subject(resolution,answer,owner_user_id):
    """Mint focus only from the source proof; prose is a visibility check."""
    if (type(owner_user_id) is not int or owner_user_id<=0 or not resolution
            or resolution.get('status')=='unresolved_subject' or not resolution.get('parent')):return None
    from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
    parent=resolution['parent'];name=safe_setup_choice_name(parent['name']);pair=parent['pair']
    if resolution['origin']=='held_position':
        visible=f"Je huidige Paper-positie is via bot {parent['bot_id']} gekoppeld aan setup ‘{name}’ ({pair})"
        if visible not in answer:return None
    elif name not in answer or pair not in answer:return None
    certificate={key:parent[key] for key in ('setup_id','name','symbol','pair','quote_currency','market_id')}
    if resolution.get('bot_bound'):
        certificate.update({key:parent[key] for key in ('bot_id','strategy_id')})
    return certificate | {'owner_id':owner_user_id,'subject_origin':resolution['origin'],
        'subject_kind':'paper_bot' if resolution.get('bot_bound') else 'saved_plan'}
