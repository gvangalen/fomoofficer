"""Read-only coaching for a named pair, an open Paper position and a saved plan.

The pair's score, the owner's plan and a bot decision are separate facts. A
legacy bot without a verified pair binding must never inherit the pair score.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import json
import re
from typing import Any

from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, requested_catalog_trading_pair


def _requested_pair(message: str) -> tuple[str, str] | None:
    crypto = requested_catalog_trading_pair(message)
    if crypto:
        return crypto
    pairs = {(match.group(1).upper(), match.group(2).upper()) for match in re.finditer(
        r"\b([A-Z]{2,10})/([A-Z]{2,10})\b", message, re.I,
    ) if not re.search(r"\b(?:niet|geen|not)\s+$", message[max(0, match.start()-12):match.start()], re.I)}
    if len(pairs) != 1:
        return None
    asset, quote = next(iter(pairs))
    meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    if (meta.get("asset_class") in {"stock", "etf"}
            and quote == str(meta.get("quote_currency") or "").upper()):
        return asset, quote
    return None


def asks_pair_position_decision(message: str) -> bool:
    pair = _requested_pair(message)
    # Do not consume a second, actionable request as if it were only coaching.
    # The normal action-contract dispatcher must see that complete turn.
    mixed_action = bool(re.search(
        r"(?:^|[.!?;,]\s*)(?:(?:en|ook|daarnaast)\s+)?(?:"
        r"(?:schakel|reserveer|doe|plaats|voer|bevestig|koop|verkoop|activeer|start|"
        r"maak|wijzig|annuleer|zet|koppel|stop)\b[^.!?;]{0,80}"
        r"|(?:kan|kun|wil|zou)\s+je\b[^.!?;]{0,80}\b"
        r"(?:plaatsen|kopen|verkopen|activeren|reserveren|wijzigen|"
        r"aanzetten|inschakelen|uitschakelen|pauzeren|stopzetten|herstarten)\b)"
        r"(?=[.!?;]|$)", message, re.I,
    ))
    return bool(
        pair
        and re.search(r"\b(?:mijn|ik|my)\b", message, re.I)
        and re.search(r"\b(?:paper[-\s]?)?positie\w*\b", message, re.I)
        and re.search(r"\b(?:bijkopen|kopen|uitstappen|verkopen|wachten|buy|sell|wait|"
                      r"wat\s+(?:moet|kan|zou)\s+ik|wat\s+raad\s+je)\b", message, re.I)
        and re.search(r"\b(?:plan|setup|strategie|handelsplan|tradeplan)\b", message, re.I)
        and re.search(r"\b(?:score\w*|benchmark\w*|bot(?:besluit|beslissing|beoordeling)\w*|"
                      r"bot\s+(?:besluit|beslissing|beoordeling))\b", message, re.I)
        and not mixed_action
    )


def conflicts_trade_action_with_read_only(message: str) -> bool:
    """An imperative order plus an explicit read-only limit needs clarification."""
    return bool(
        re.search(r"(?:^|[.!?;]\s*|\ben\s+)(?:koop|verkoop|plaats)\s+nu\b[^.!?;]{0,100}",
                  message, re.I)
        and re.search(r"\b(?:lees|bekijk)\s+alleen\b|\balleen\s+lezen\b",
                      message, re.I)
    )


def render_conflicting_trade_read_only(message: str) -> str | None:
    if not conflicts_trade_action_with_read_only(message):
        return None
    requested = _requested_pair(message)
    subject = f"je {requested[0]}/{requested[1]}-plan" if requested else "je plan"
    return ("Je vraagt tegelijk om een order en om alleen te lezen. "
            "Ik voer daarom niets uit. Wil je dat ik " + subject
            + " alleen beoordeel, of wil je in een aparte stap een koopvoorstel?")


def _read(trace: tuple[dict, ...], scope: str) -> list[dict[str, Any]]:
    return [item["data"] for call in trace
            for item in (call.get("result") or {}).get("results") or []
            if isinstance(item, dict) and item.get("scope") == scope
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]


def _read_items(trace: tuple[dict, ...], scope: str) -> list[dict[str, Any]]:
    return [item for call in trace
            for item in (call.get("result") or {}).get("results") or []
            if isinstance(item, dict) and item.get("scope") == scope
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]


def _quoted(value: Any, limit: int) -> str:
    return json.dumps(" ".join(str(value or "").split())[:limit], ensure_ascii=False)


def _number(value: Any) -> Decimal | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return number if number.is_finite() else None


def _display(value: Decimal) -> str:
    return format(value.normalize(), "f").replace(".", ",")


def render_pair_position_decision(message: str, trace: tuple[dict, ...]) -> str | None:
    if not asks_pair_position_decision(message):
        return None
    requested = _requested_pair(message)
    if not requested:
        return None
    asset, quote = requested
    pair = f"{asset}/{quote}"
    inventory = _read(trace, "read_saved_setup_inventory")
    plans = [row for source in inventory if source.get("complete") is True
             for row in source.get("setups") or [] if isinstance(row, dict)
             and str(row.get("pair") or "").upper() == pair
             and str(row.get("symbol") or "").upper() == asset]
    # One exact saved plan is required to compare a score with a threshold.
    plan_ids = {row.get("setup_id") for row in plans if type(row.get("setup_id")) is int}
    plan = plans[0] if len(plans) == 1 and len(plan_ids) == 1 else None
    plan_market_id = plan.get("market_id") if plan else None
    is_crypto = (DEFAULT_ASSET_CATALOG.get(asset) or {}).get("asset_class") == "crypto"
    scores = [item for item in _read_items(trace, "read_asset_scores")
              for row in [item["data"]]
              if str(row.get("symbol") or "").upper() == asset
              and str(row.get("quote_currency") or "").upper() == quote
              and ((str(row.get("pair") or "").upper() == pair
                    and type(row.get("market_id")) is int) if is_crypto else
                   row.get("pair") in (None, "", pair) and row.get("market_id") is None)
              and (plan is None or plan_market_id == row.get("market_id"))
              and row.get("source_status") == "available"
              and _number(row.get("benchmark_score")) is not None
              and row.get("as_of")]
    score_item = scores[0] if len(scores) == 1 else None
    score = (_number(score_item["data"].get("benchmark_score"))
             if score_item and score_item.get("freshness") == "fresh" else None)
    portfolios = [row for row in _read(trace, "read_portfolio")
                  if row.get("environment") == "paper"]
    paper = portfolios[-1] if portfolios else None
    positions = [bot for bot in (paper or {}).get("bots") or []
                 if isinstance(bot, dict) and bot.get("is_live") is False
                 and str(bot.get("symbol") or "").upper() == asset
                 and (_number(bot.get("position_qty")) or 0) > 0]
    histories = _read(trace, "read_review_history")
    decisions = [row for source in histories for row in source.get("latest_bot_decisions") or []
                 if isinstance(row, dict) and row.get("is_live") is False
                 and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset]
    # A decision is mentionable only when one Paper bot is in scope. Its pair
    # relation is stated separately and never used to infer the pair's score.
    linked_ids = {bot.get("bot_id") for bot in (plan or {}).get("linked_bots") or []
                  if isinstance(bot, dict) and type(bot.get("bot_id")) is int}
    if linked_ids:
        decisions = [row for row in decisions if row.get("bot_id") in linked_ids]
    bot_ids = {row.get("bot_id") for row in decisions if type(row.get("bot_id")) is int}
    decision = decisions[0] if len(decisions) == 1 and len(bot_ids) == 1 else None

    if plan is None:
        plan_text = (f"Ik vind voor {pair} meerdere opgeslagen plannen; kies eerst welke setup je bedoelt."
                     if len(plan_ids) > 1 else
                     f"Ik kan voor {pair} geen eenduidig opgeslagen plan verifiëren.")
    else:
        low = _number(plan.get("min_benchmark_score"))
        high = _number(plan.get("max_benchmark_score"))
        band = (f" met scoreband {_display(low)}–{_display(high)}"
                if low is not None and high is not None else "")
        plan_text = f"Je opgeslagen {pair}-setup {_quoted(plan.get('name') or 'zonder naam', 100)}{band} is gelezen."
    score_moment = str((score_item or {}).get("data", {}).get("as_of") or "")[:25]
    score_text = (f"De laatst beschikbare {pair}-score is {_display(score)} (scorebron {score_moment})."
                  if score is not None else
                  f"De {pair}-score is niet vers of niet eenduidig verifieerbaar; ververs de analyse.")
    position_text = (f"Je Paper-portefeuille toont een open {asset}-positie; "
                     "het oorspronkelijke orderpaar is hiermee niet bewezen."
                     if positions else
                     "Ik kan je genoemde Paper-positie in deze uitlezing niet bevestigen.")
    if len(positions) == 1:
        position = positions[0]
        if str(position.get("price_quote_currency") or "").upper() == quote:
            position_text += f" De huidige waardering gebruikt {quote}."
        value, cost = _number(position.get("position_value_eur")), _number(position.get("invested_eur"))
        if value is not None and cost is not None and position.get("valuation_available") is True:
            position_text += (f" De huidige waarde is €{format(value, '.2f').replace('.', ',')}; "
                              f"de kostprijs is €{format(cost, '.2f').replace('.', ',')}.")
        if position.get("operational_status") == "paused":
            position_text += " Deze Paper-bot staat nu gepauzeerd."
    if decision is None:
        bot_text = (f"Ik zie meerdere recente Paper-botbesluiten voor {asset}; "
                    "noem de bot om zijn laatste besluit afzonderlijk te controleren."
                    if len(bot_ids) > 1 else
                    f"Ik kan geen recent Paper-botbesluit voor dit {asset}-plan verifiëren.")
    else:
        action = str(decision.get("action") or "").lower()
        state = str(decision.get("safety_state") or "").lower()
        status = str(decision.get("persistence_status") or "").lower()
        if state in {"blocked", "error"}:
            outcome = "deed geen koopvoorstel omdat de beoordeling geblokkeerd was"
        elif action == "hold":
            outcome = "deed geen koopvoorstel"
        elif action == "buy" and status in {"planned", "pending"}:
            outcome = "maakte een koopvoorstel; uitvoering is hiermee niet bewezen"
        else:
            outcome = "heeft een opgeslagen besluit; de uitvoeringsstatus is hier niet eenduidig"
        reason = str(decision.get("safety_reason") or decision.get("decision_reason") or "").strip()
        moment = str(decision.get("decision_at_amsterdam") or decision.get("decision_at") or "")[:40]
        bot_text = (f"Paper-bot {decision['bot_id']} {outcome}"
                    + (f" (besluit {moment})" if moment else " (beslismoment onbekend)") + ".")
        bot_text += " Dit besluit bewijst geen gevulde order."
        if reason:
            bot_text += f" Opgeslagen reden: {_quoted(reason.rstrip('.'), 180)}."
        if (decision.get("bot_pair_bound") is not True
                or str(decision.get("pair") or "").upper() != pair):
            bot_text += (f" Dit botbesluit is niet aantoonbaar aan {pair} gebonden; "
                         "ik gebruik de pairscore daarom niet als verklaring voor de bot.")

    low = _number(plan.get("min_benchmark_score")) if plan else None
    high = _number(plan.get("max_benchmark_score")) if plan else None
    if score is not None and low is not None and score < low:
        next_step = (f"Op basis van deze dagscore past bijkopen niet bij de scoreband van je {pair}-plan. "
                     "Controleer je opgeslagen uitstap- en stopregel voor de bestaande positie; "
                     "de lage score alleen bewijst geen uitstapsignaal.")
    elif score is not None and high is not None and score > high:
        next_step = ("De score ligt boven je ingestelde band. Controleer eerst de overige "
                     "instapvoorwaarden en je uitstapregel voordat je de positie wijzigt.")
    else:
        next_step = ("Controleer een verse score, de planvoorwaarden en je uitstapregel voor de open positie "
                     "voordat je over bijkopen of uitstappen beslist.")
    strategies = [row for row in _read(trace,"read_linked_strategy") if plan is not None
                  and row.get("setup_id")==plan.get("setup_id") and row.get("market_id")==plan_market_id
                  and str(row.get("pair") or "").upper()==pair]
    if len(strategies)==1 and _number(strategies[0].get("stop_loss")) is not None:
        strategy = strategies[0]
        stop = _display(_number(strategy["stop_loss"]))
        if strategy.get("price_currency_status") != "confirmed":
            next_step = (f"Bijkopen past nu niet bij je scorevoorwaarde. Je opgeslagen stopniveau is {stop}, "
                         "maar de valuta daarvan is niet bevestigd. Bevestig eerst de prijsvaluta van die "
                         "strategie voordat je dit niveau voor een uitstap gebruikt.") if score is not None and low is not None and score<low else next_step
        elif str(strategy.get("price_currency") or "").upper()==quote:
            next_step += f" Je opgeslagen stopniveau is {stop} {quote}; toets de actuele koers aan die uitstapregel."
    profiles = _read(trace,"read_profile")
    risk = ((profiles[-1].get("trader_profile") or {}).get("risk_profiles") or []) if profiles else []
    personal = " Dit past bij je opgeslagen voorzichtige risicostijl." if "conservative" in risk else ""
    return " ".join((plan_text, score_text, position_text, bot_text, next_step)) + personal
