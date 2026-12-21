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
    """Prove the whole current-position subject before implicit parent choice.

    This is deliberately affirmative: arbitrary tails, historical qualifiers,
    other/named plans and instructions remain on the normal model/read route.
    No inventory default may stand in for an unrecognized subject.
    """
    pair = r"[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)"
    position = (rf"mijn\s+(?:(?:huidige|actuele)\s+)?(?:Paper[-\s]+)?"
                rf"(?:{pair}[-\s]+(?:Paper[-\s]+)?positie|positie\s+in\s+{pair})")
    own_plan = (rf"mijn\s+(?:opgeslagen\s+)?(?:{pair}[-\s]+)?"
                r"(?:(?:trade|handels)[-\s]*)?plan")
    subject = (rf"(?:(?:wat\s+(?:betekent|zegt)|hoe\s+past)\s+{position}\s+(?:voor|over|bij|binnen)\s+{own_plan}|"
               rf"hoe\s+staat\s+{position}\s+ervoor\s+en\s+wat\s+zou\s+(?:jij|je)\s+in\s+mijn\s+situatie\s+doen)")
    scope = (r"(?:(?:de|het|mijn)\s+)?(?:(?:actuele|huidige)\s+)?"
             r"(?:benchmark(?:score)?|score|botbesluit|botstatus|profiel|koers|Paper[-\s]+(?:positie|bot))")
    instruction = (rf"(?:lees\s+alleen|(?:gebruik|betrek|controleer)\s+"
                   rf"{scope}(?:(?:\s+en\s+|,\s*){scope})*)")
    if re.fullmatch(rf"\s*{subject}(?:\s*[?!.;]\s*{instruction})*\s*[?!.]?\s*", message, re.I):
        return True
    # A return to an explicitly named position pair asks for that owned
    # position's current parent. The pair still has to resolve through the
    # same complete portfolio and inventory proof before dependent reads.
    if re.fullmatch(
        rf"\s*terug\s+naar\s+mijn\s+{pair}[-\s]+positie\s*:\s*"
        rf"welk\s+plan\s+hoort\s+daarbij\s*\?(?:\s*lees\s+alleen\s*[.!?]?)?\s*",
        message, re.I,
    ):
        return True
    # The same position subject can name a base asset instead of a quote.
    # Consume the complete request; labels/other plans/actions cannot be
    # appended to obtain implicit parent selection.
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
    assets = mentioned_catalog_symbols(message)
    if len(assets) != 1:
        return False
    asset = next(iter(assets)); meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    q = " ".join(message.casefold().split())
    aliases = {asset, meta.get("display_name"), *(meta.get("aliases") or [])}
    for alias in sorted((str(v).casefold() for v in aliases if v), key=len, reverse=True):
        q = re.sub(rf"(?<!\w){re.escape(alias)}(?=positie|\b)", "__asset__", q)
    state = r"(?:rood|op\s+verlies|onder\s+water)"
    preamble = (
        rf"(?:__asset__\s+(?:daalt|zakt)\s+en\s+mijn\s+positie\s+staat\s+{state}|"
        rf"ik\s+heb\s+meerdere\s+__asset__[-\s]+(?:plannen|setups)\s+en\s+mijn\s+positie\s+staat\s+{state}|"
        rf"mijn\s+(?:(?:kleine|huidige|actuele)\s+)?__asset__[-\s]?positie\s+staat\s+{state}(?:\s+en\s+ik\s+heb\s+meerdere\s+(?:plannen|setups))?)"
    )
    intent = (
        r"(?:wat\s+zou\s+(?:jij|je)\s+in\s+mijn\s+situatie\s+doen|"
        r"welk\s+plan\s+hoort\s+bij\s+mijn\s+positie(?:\s+en\s+wat\s+zou\s+(?:jij|je)\s+nu\s+met\s+mijn\s+bot\s+doen)?|"
        r"wat\s+zou\s+(?:jij|je)\s+doen\s+met\s+mijn\s+plan\s+en\s+het\s+risico\s+als\s+er\s+geen\s+automatische\s+stop\s+is|"
        r"wat\s+zou\s+(?:jij|je)\s+doen\s+met\s+mijn\s+plan,\s*mijn\s+botvoorstel\s+en\s+het\s+risico\s+als\s+er\s+geen\s+automatische\s+stop\s+is)"
    )
    return re.fullmatch(rf"{preamble}\s*[?!.;]\s*{intent}(?:\s*[?!.;]\s*{instruction})*\s*[?!.]?", q, re.I) is not None


def _unique_held_paper_bot(portfolio: dict, *, asset: str) -> dict | None:
    """Find one held actor without treating zero-position siblings as parents."""
    rows = portfolio.get("bots")
    if (not isinstance(rows, list) or any(
            not isinstance(bot, dict) or bot.get("is_live") is not False for bot in rows)):
        return None
    all_ids = [bot.get("bot_id") for bot in rows]
    if any(type(bot_id) is not int or bot_id <= 0 for bot_id in all_ids) \
            or len(all_ids) != len(set(all_ids)):
        return None
    # A multi-bot selection requires the producer's complete bot-valuation
    # scope. Legacy singleton rows retain their existing parent contract.
    if len(rows) > 1 and "paper_bot_portfolio_valuation" not in (
            portfolio.get("covered_scopes") or []):
        return None
    held = []
    seen_ids = set()
    for bot in rows:
        if not isinstance(bot, dict):
            return None
        if str(bot.get("symbol") or "").upper().split("/", 1)[0] != asset:
            continue
        bot_id = bot.get("bot_id")
        if type(bot_id) is not int or bot_id <= 0 or bot_id in seen_ids:
            return None
        seen_ids.add(bot_id)
        try:
            qty = Decimal(str(bot.get("position_qty")))
        except (InvalidOperation, ValueError, TypeError):
            return None
        if not qty.is_finite() or qty < 0:
            return None
        if qty > 0:
            held.append(bot)
    return held[0] if len(held) == 1 else None


def _unique_explicit_pair_paper_bot(portfolio: dict, *, asset: str, pair: str) -> dict | None:
    """Choose a read target by its owned exact pair, without asserting a holding."""
    rows = portfolio.get("bots")
    if (not isinstance(rows, list) or any(not isinstance(bot, dict)
            or bot.get("is_live") is not False for bot in rows)):
        return None
    ids = [bot.get("bot_id") for bot in rows]
    if (any(type(bot_id) is not int or bot_id <= 0 for bot_id in ids)
            or len(ids) != len(set(ids))
            or len(rows) > 1 and "paper_bot_portfolio_valuation" not in
            (portfolio.get("covered_scopes") or [])):
        return None
    candidates = []
    for bot in rows:
        if bot.get("symbol") != asset:
            continue
        if str(bot.get("pair") or "").upper() != pair:
            continue
        if (bot.get("trading_pair") not in (None, "", pair)
                or bot.get("quote_currency") not in (None, pair.split("/", 1)[1])
                or any(type(bot.get(key)) is not int or bot[key] <= 0
                       for key in ("setup_id", "strategy_id", "bot_id"))):
            return None
        if bot.get("position_qty") is not None:
            try:
                qty = Decimal(str(bot["position_qty"]))
            except (InvalidOperation, ValueError, TypeError):
                return None
            if not qty.is_finite() or qty < 0:
                return None
        candidates.append(bot)
    return candidates[0] if len(candidates) == 1 else None


def position_plan_inventory_target(message: str, result: dict, *, asset: str, quote: str,
                                   read_subject_only: bool = False) -> dict | None:
    """Select a position's current parent only through complete owner lineage.

    A pairless portfolio row does not prove a historical order pair. Its
    current parent IDs need independent exact-instrument inventory proof.
    """
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_trading_pair_mentions
    requested = positive_trading_pair_mentions(message)
    if (not current_position_plan_request(message)
            or requested and requested != {(asset, quote)}
            or not requested and mentioned_catalog_symbols(message) != {asset}):
        return None
    portfolio = _read(result, "read_portfolio")
    inventory = _read(result, "read_saved_setup_inventory")
    instrument = _read(result, "read_active_asset")
    from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
    if (not portfolio or _account_snapshot_facts(portfolio).get("environment") != "paper"
            or not inventory or inventory.get("complete") is not True
            or inventory.get("asset_filter") != asset
            or inventory.get("quote_currency_filter") not in ({quote} if requested else {None})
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
    bots = portfolio.get("bots")
    if read_subject_only and requested:
        if (not isinstance(bots, list) or any(not isinstance(bot, dict)
                or bot.get("is_live") is not False for bot in bots)):
            return None
        ids = [bot.get("bot_id") for bot in bots]
        if (any(type(bot_id) is not int or bot_id <= 0 for bot_id in ids)
                or len(ids) != len(set(ids))
                or len(bots) > 1 and "paper_bot_portfolio_valuation" not in
                (portfolio.get("covered_scopes") or [])):
            return None
        def independently_other_instrument(bot: dict) -> bool:
            """Exclude only a coherent, explicitly different owner instrument."""
            symbol = bot.get("symbol")
            if symbol != asset:
                return (isinstance(symbol, str) and symbol in DEFAULT_ASSET_CATALOG
                    and all(bot.get(key) in (None, "") or str(bot[key]).startswith(f"{symbol}/")
                            for key in ("pair", "trading_pair")))
            other_pair = bot.get("pair")
            return (isinstance(other_pair, str) and other_pair != pair
                and other_pair.startswith(f"{asset}/")
                and bot.get("trading_pair") in (None, "", other_pair)
                and bot.get("quote_currency") in (None, other_pair.split("/", 1)[1])
                and bot.get("price_quote_currency") in (None, other_pair.split("/", 1)[1]))
        candidates = [bot for bot in bots if not independently_other_instrument(bot)]
        # Count possible owner actors before validating quantity or parent
        # rows. A malformed second actor cannot create false uniqueness.
        if len(candidates) != 1:
            if any(bot.get("symbol") != asset for bot in candidates):
                return None
            held = _unique_held_paper_bot(portfolio, asset=asset)
            if held is None or held not in candidates:
                return None
            candidates = [held]  # Complete positive holding is separate proof.
    else:
        bot = _unique_held_paper_bot(portfolio, asset=asset)
        candidates = [bot] if bot is not None else []
    if not candidates:
        return None
    rows = inventory["setups"]
    names = [str(row.get("name") or "") for row in rows if isinstance(row, dict)]
    names += [str(item.get("name") or "") for row in rows if isinstance(row, dict)
              for key in ("linked_strategies", "linked_bots")
              for item in row.get(key) or [] if isinstance(item, dict)]
    normalized = " ".join(message.casefold().split())
    if any(name.strip() and " ".join(name.casefold().split()) in normalized for name in names):
        return None
    # Share the same graph certificate with answer coverage/rendering. The
    # independently resolved instrument can prove a current parent even when
    # the compact portfolio omitted its quote; it proves no historical fill
    # pair, purchase attribution or valuation by itself.
    from backend.services.finn_v2_coach_source_fallback import _paper_inventory_parent
    proved = []
    for bot in candidates:
        if not all(type(bot.get(key)) is int and bot[key] > 0
                   for key in ("setup_id", "strategy_id", "bot_id")):
            continue
        if not read_subject_only:
            try:
                qty = Decimal(str(bot.get("position_qty")))
                if not qty.is_finite() or qty <= 0:
                    continue
            except (InvalidOperation, ValueError, TypeError):
                continue
        elif bot.get("position_qty") is not None:
            try:
                qty = Decimal(str(bot["position_qty"]))
                if not qty.is_finite() or qty < 0:
                    continue
            except (InvalidOperation, ValueError, TypeError):
                continue
        if (bot.get("symbol") != asset
                or any(bot.get(key) not in (None, "", pair) for key in ("pair", "trading_pair"))
                or bot.get("quote_currency") not in (None, quote)
                or bot.get("market_id") not in (None, market)
                or (bot.get("market_id") is not None and type(bot["market_id"]) is not int)):
            continue
        parent = _paper_inventory_parent(tuple(result.get("results") or []), bots,
            selected_setup_id=bot["setup_id"], selected_bot_id=bot["bot_id"],
            allow_scoped_inventory=True, instrument=instrument)
        if parent is not None:
            proved.append(bot)
    if len(proved) != 1:
        return None
    bot = proved[0]
    return {"asset": asset, "quote_currency": quote, "environment": "paper",
            "setup_id": bot["setup_id"], "strategy_id": bot["strategy_id"], "bot_id": bot["bot_id"]}



def position_plan_read_target(message: str, portfolio_result: dict, *, asset: str) -> dict | None:
    """Use the sole owner Paper position's parents, with exact-pair proof.

    This cannot select among multiple bots or infer a legacy crypto quote.
    """
    portfolios = [row.get("data") for row in portfolio_result.get("results") or []
                  if row.get("scope") == "read_portfolio" and row.get("status") == "completed"]
    if len(portfolios) != 1 or not isinstance(portfolios[0], dict):
        return None
    written = {pair.upper() for pair in re.findall(r"\b[A-Z][A-Z0-9]*/[A-Z]+\b", message, re.I)}
    if len(written) > 1 or any(pair.split("/", 1)[0] != asset for pair in written):
        return None
    bot = (_unique_explicit_pair_paper_bot(portfolios[0], asset=asset, pair=next(iter(written)))
           if written else _unique_held_paper_bot(portfolios[0], asset=asset))
    if bot is None:
        return None
    if not all(type(bot.get(key)) is int and bot[key] > 0 for key in ("setup_id", "strategy_id", "bot_id")):
        return None
    pair = str(bot.get("pair") or "").upper()
    if written and written != {pair}:
        return None
    return {"asset": asset, "setup_id": bot["setup_id"], "bot_id": bot["bot_id"], "environment": "paper",
            **({"quote_currency": pair.split("/", 1)[1]} if written else {})}
