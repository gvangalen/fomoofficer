"""Owner-bound answer for a bot hold plus an existing Paper position."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any

from backend.services.asset_catalog_service import mentioned_catalog_symbols
from backend.services.finn_v2_tool_adapters.display_source_moment import amsterdam_source_moment


def bot_position_coaching_asset(message: str) -> str | None:
    """Resolve one explicit personal asset without borrowing workspace context."""
    assets = mentioned_catalog_symbols(message)
    if len(assets) != 1 or not (
        re.search(r"\b(?:mijn|ik|me)\b", message, re.I)
        and re.search(r"\bbot\b", message, re.I)
        and re.search(r"\b(?:kocht\s+niet|niet\s+gekocht|geen\s+koop|geen\s+order)\b", message, re.I)
        and re.search(r"\b(?:positie|bedrag|portefeuille|heb\s+nog)\b", message, re.I)
        and re.search(r"\b(?:bijkopen|bij\s+kopen|plan\s+aanpassen|moet\s+ik)\b", message, re.I)
        and not re.search(r"\b(?:koop\s+nu|plaats\s+(?:een\s+)?order|activeer|wijzig\s+(?:mijn|de)\s+(?:bot|plan))\b", message, re.I)
    ):
        return None
    # A named pair is not interchangeable with another bot's pair. The
    # compact portfolio projection does not prove a bot's trading pair.
    if re.search(r"\b[A-Z][A-Z0-9]*/[A-Z0-9]+\b", message, re.I):
        return None
    return next(iter(assets))


def _read(result: dict[str, Any], scope: str) -> dict[str, Any] | None:
    rows = [item for item in result.get("results") or []
            if isinstance(item, dict) and item.get("scope") == scope]
    if len(rows) != 1 or rows[0].get("status") != "completed":
        return None
    data = rows[0].get("data")
    return data if isinstance(data, dict) else None


def _euro(value: Any) -> str | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite() or number < 0:
        return None
    return f"€{number:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def render_bot_position_coaching(
    portfolio_result: dict[str, Any], history_result: dict[str, Any], *, asset: str,
) -> str:
    """Keep each decision bound to its bot ID; never borrow a pair or score."""
    portfolio = _read(portfolio_result, "read_portfolio")
    history = _read(history_result, "read_review_history")
    if portfolio is None or portfolio.get("environment") != "paper" \
            or not isinstance(portfolio.get("bots"), list):
        return ("Ik kan je huidige Paper-positie niet controleren. Koop niet bij op basis van "
                "alleen de koersbeweging; open eerst je portefeuille en het botbesluit.")
    bots = [row for row in portfolio["bots"] if isinstance(row, dict)
            and row.get("is_live") is False
            and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
            and isinstance(row.get("bot_id"), int)]
    if not bots:
        return (f"In de uitgelezen Paper-botportefeuille kan ik geen {asset}-bot of "
                f"{asset}-positie bevestigen. Controleer eerst de juiste rekening en bot.")
    moment = amsterdam_source_moment(portfolio.get("read_at") or portfolio.get("read_at_utc"))
    lines = ["Ik zie in je Paper-botportefeuille " + (
        f"(uitgelezen op {moment}) " if moment else "") +
        f"{len(bots)} {asset}-bot{'s' if len(bots) != 1 else ''}. "
        "Die houd ik apart: een positie bij de ene bot bewijst geen koop door een andere."]
    decisions = (history or {}).get("latest_bot_decisions")
    decision_rows = decisions if isinstance(decisions, list) else []
    for bot in bots[:8]:
        bot_id = bot["bot_id"]
        label = f"{str(bot.get('name') or asset + '-bot').strip()} (bot {bot_id})"
        value = _euro(bot.get("position_value_eur"))
        quantity = bot.get("position_qty")
        try:
            held = Decimal(str(quantity)) > 0
        except (InvalidOperation, TypeError, ValueError):
            held = None
        position = (f"open {asset}-positie {value}" if held and value is not None else
                    f"{asset}-positie aanwezig; waarde niet verifieerbaar" if held else
                    f"geen open {asset}-positie" if held is False else
                    f"{asset}-positie niet verifieerbaar")
        state = str(bot.get("operational_status") or "").lower()
        state_text = "actief" if bot.get("is_active") is True else (
            "gepauzeerd" if state in {"paused", "stopped", "inactive"} or bot.get("is_active") is False
            else "status niet bevestigd")
        matching = [row for row in decision_rows if isinstance(row, dict)
                    and row.get("bot_id") == bot_id and row.get("is_live") is False
                    and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset]
        decision = "laatste besluit niet verifieerbaar"
        if len(matching) == 1:
            row = matching[0]
            action = str(row.get("action") or "").lower()
            at = amsterdam_source_moment(row.get("decision_at"))
            if action == "hold":
                decision = "laatste opgeslagen besluit: wachten, geen koop"
            elif action in {"buy", "sell"}:
                decision = f"laatste opgeslagen besluit: {'koop' if action == 'buy' else 'verkoop'}"
            if at:
                decision += f" ({at})"
            reason = str(row.get("safety_reason") or "").strip()
            if reason and len(reason) <= 300:
                decision += f"; opgeslagen reden: {reason}"
        lines.append(f"{label}: {state_text}; {position}; {decision}.")
    if len(bots) > 8:
        lines.append(f"Er zijn meer {asset}-bots; open het botdetail voor het volledige overzicht.")
    lines.append(
        "Mijn concrete stap: plaats nu geen extra koop alleen vanwege de genoemde koersbeweging en verruim "
        "je plan niet om alsnog een koop af te dwingen. Controleer per betrokken bot "
        "eerst de actuele status, opgeslagen koopvoorwaarden, het exacte handelspaar en een actuele, "
        "volledige benchmark. Beoordeel daarna de bestaande positie en je risicogrens "
        "apart. Zonder die controle kan ik bijkopen of een planwijziging niet onderbouwen."
    )
    return "\n\n".join(lines)


POSITION_PLAN_READS = ("read_active_setup", "read_linked_strategy", "read_asset_scores", "read_profile")


def current_position_plan_request(message: str) -> bool:
    """Current position lineage, excluding a different target or dated state."""
    from backend.services.finn_v2_bot_decision_advice_contract import requested_bot_environment
    from backend.services.finn_v2_source_moment_claims import _DATE_ONLY, _MONTH_PATTERN
    return bool(
        re.search(r"\b(?:mijn|my|mein\w*)\b", message, re.I)
        and re.search(r"\b(?:positie|position)\b", message, re.I)
        and requested_bot_environment(message) not in {"live", "ambiguous"}
        and not re.search(r"\blive\b", message, re.I)
        and not _DATE_ONLY.search(message)
        and not re.search(r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b", message, re.I)
        and not re.search(
            r"[\"'‘’“”]|\b(?:genaamd|named|called|heet|vergelijk|compare|alle|"
            r"(?:bot)?voorstel|proposal|draft|concept\w*|historisch\w*|historical|"
            r"gisteren|yesterday|gestern|vroeger|eerder|toen|vorige|afgelopen|previous|last|"
            r"betekende|was|waren|hield|had|held|op\s+(?:maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag))\b|"
            r"\b(?:setup|strategie|strategy|bot|plan)\s*(?:id\s*|#\s*)?\d+|"
            r"\b(?:ander\w*|other|alternativ\w*|nieuw\w*|new|onbekend\w*|unknown|"
            r"tweede|derde|second|third)\s+(?:(?:opgeslagen|saved)\s+)?"
            r"(?:plan|setup|strategie|strategy|bot)\b|"
            r"\b(?:plan|setup|strategie|strategy|bot)\s+(?:met\s+(?:de\s+)?naam)\b",
            message, re.I))


def position_plan_inventory_target(message: str, result: dict, *, asset: str, quote: str) -> dict | None:
    """Select a position's current parent only through complete owner lineage.

    A pairless portfolio row does not prove a historical order pair. Its
    current parent IDs need independent exact-instrument inventory proof.
    """
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_trading_pair_mentions
    if not current_position_plan_request(message) or positive_trading_pair_mentions(message) != {(asset, quote)}:
        return None
    portfolio = _read(result, "read_portfolio")
    inventory = _read(result, "read_saved_setup_inventory")
    instrument = _read(result, "read_active_asset")
    if (not portfolio or portfolio.get("environment") != "paper"
            or not inventory or inventory.get("complete") is not True
            or inventory.get("asset_filter") != asset
            or inventory.get("quote_currency_filter") != quote
            or inventory.get("timeframe_filter") is not None
            or not isinstance(inventory.get("setups"), list)
            or inventory.get("setup_count") != len(inventory["setups"])
            or not instrument or instrument.get("symbol") != asset
            or instrument.get("quote_currency") != quote):
        return None
    catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
    market = instrument.get("market_id")
    pair = f"{asset}/{quote}"
    if catalog.get("asset_class") == "crypto":
        if type(market) is not int or market <= 0 or instrument.get("pair") != pair:
            return None
    elif (catalog.get("asset_class") not in {"stock", "etf"}
          or quote != catalog.get("quote_currency") or market is not None
          or instrument.get("pair") is not None):
        return None
    bots = [bot for bot in portfolio.get("bots") or [] if isinstance(bot, dict)
            and str(bot.get("symbol") or "").upper().split("/")[0] == asset]
    if len(bots) != 1 or bots[0].get("is_live") is not False:
        return None
    bot = bots[0]
    if not all(type(bot.get(key)) is int and bot[key] > 0
               for key in ("setup_id", "strategy_id", "bot_id")):
        return None
    try:
        qty = Decimal(str(bot.get("position_qty")))
        if not qty.is_finite() or qty <= 0:
            return None
    except (InvalidOperation, ValueError, TypeError):
        return None
    if (bot.get("symbol") not in {asset, pair}
            or any(bot.get(key) not in (None, "", pair) for key in ("pair", "trading_pair"))
            or bot.get("quote_currency") not in (None, quote)
            or bot.get("market_id") not in (None, market)
            or (bot.get("market_id") is not None and type(bot["market_id"]) is not int)):
        return None
    rows = inventory["setups"]
    names = [str(row.get("name") or "") for row in rows if isinstance(row, dict)]
    names += [str(item.get("name") or "") for row in rows if isinstance(row, dict)
              for key in ("linked_strategies", "linked_bots")
              for item in row.get(key) or [] if isinstance(item, dict)]
    normalized = " ".join(message.casefold().split())
    if any(name.strip() and " ".join(name.casefold().split()) in normalized for name in names):
        return None
    parents = [row for row in rows if isinstance(row, dict)
               and type(row.get("setup_id")) is int and row["setup_id"] == bot["setup_id"]]
    if len(parents) != 1:
        return None
    parent = parents[0]
    linked_bots = parent.get("linked_bots")
    strategies = parent.get("linked_strategies")
    if (parent.get("symbol") != asset or parent.get("pair") != pair
            or parent.get("quote_currency") != quote or parent.get("market_id") != market
            or type(parent.get("market_id")) is not type(market)
            or not isinstance(linked_bots, list) or len(linked_bots) != 1
            or not isinstance(linked_bots[0], dict)
            or linked_bots[0].get("is_live") is not False
            or type(linked_bots[0].get("bot_id")) is not int
            or linked_bots[0]["bot_id"] != bot["bot_id"]
            or type(linked_bots[0].get("strategy_id")) is not int
            or linked_bots[0]["strategy_id"] != bot["strategy_id"]
            or not isinstance(strategies, list)
            or len([row for row in strategies if isinstance(row, dict)
                    and type(row.get("strategy_id")) is int
                    and row["strategy_id"] == bot["strategy_id"]]) != 1):
        return None
    return {"asset": asset, "quote_currency": quote, "environment": "paper",
            "setup_id": bot["setup_id"], "strategy_id": bot["strategy_id"], "bot_id": bot["bot_id"]}


def position_plan_read_target(message: str, portfolio_result: dict, *, asset: str) -> dict | None:
    """Use the sole owner Paper position's parents, with exact-pair proof.

    This cannot select among multiple bots or infer a legacy crypto quote.
    """
    portfolios = [row.get("data") for row in portfolio_result.get("results") or []
                  if row.get("scope") == "read_portfolio" and row.get("status") == "completed"]
    bots = [bot for data in portfolios if isinstance(data, dict)
            for bot in data.get("bots") or [] if isinstance(bot, dict)
            and bot.get("is_live") is False
            and str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset]
    if len(bots) != 1:
        return None
    bot = bots[0]
    if not all(type(bot.get(key)) is int and bot[key] > 0 for key in ("setup_id", "strategy_id", "bot_id")):
        return None
    written = {pair.upper() for pair in re.findall(r"\b[A-Z][A-Z0-9]*/[A-Z]+\b", message, re.I)}
    pair = str(bot.get("pair") or "").upper()
    if written and written != {pair}:
        return None
    return {"asset": asset, "setup_id": bot["setup_id"], "bot_id": bot["bot_id"], "environment": "paper",
            **({"quote_currency": pair.split("/", 1)[1]} if written else {})}
