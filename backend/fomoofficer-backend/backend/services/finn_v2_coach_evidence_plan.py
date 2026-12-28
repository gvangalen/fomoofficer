"""Source and answer coverage for a named, read-only coach question.

The plan identifies requested source domains; it never chooses an action or
substitutes user-stated values for owner-scoped reads.
"""

from __future__ import annotations

import re
import math
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass
from typing import Any, Mapping

from backend.services.asset_catalog_service import (
    catalog_position_intent_text, mentioned_catalog_symbols, positive_trading_pair_mentions,
)
from backend.services.finn_v2_bot_decision_advice_contract import asks_bot_decision_advice
from backend.services.finn_v2_paper_position_answer import asks_about_bot_decision
from backend.services.finn_v2_coach_source_fallback import asks_about_bot_plan_lineage, asks_about_bot_status
from backend.services.finn_v2_coach_source_fallback import _source_moment
from backend.services.finn_v2_profile_readback import _NL_VALUES


@dataclass(frozen=True)
class CoachEvidencePlan:
    topics: tuple[str, ...]
    read_tools: tuple[str, ...]
    decision_required: bool = False
    next_step_required: bool = False
    personal_plan_advice: bool = False


PERSONAL_DECISION_READS = (
    "read_active_asset", "read_saved_setup_inventory", "read_active_setup", "read_linked_strategy",
    "read_asset_scores", "read_market_snapshot", "read_linked_bot", "read_bot_status",
    "read_profile", "read_portfolio", "read_review_history",
)

_TOPICS = (
    ("profile", r"\b(?:profiel|traderstijl|traderprofiel|handelsstijl|risicoprofiel)\b",
     ("read_profile",)),
    ("setup", r"\b(?:setup|plan|tradeplan|handelsplan|strategie|strategy|weging|voorwaarden|scoreband|koopzone|scorezone|scorevoorwaarde\w*|instapvoorwaarde\w*)\b",
     ("read_active_setup", "read_linked_strategy")),
    ("score", r"\b(?:score\w*|benchmark\w*|indicator\w*)\b",
     ("read_asset_scores",)),
    ("bot", r"\b(?:bot\w*|automatisering|automation)\b",
     ("read_bot_status", "read_review_history")),
    ("report", r"\b(?:dagrapport|ochtendrapport|rapport|report)\b",
     ("read_latest_report",)),
    ("quote", r"\b(?:koers\w*|prijs\w*|quote)\b",
     ("read_market_snapshot",)),
    ("portfolio", r"\b(?:positie\w*|portefeuille|portfolio|kas|cash|saldo)\b",
     ("read_portfolio",)),
)

_ANSWER_CUES = {
    "profile": r"\b(?:profiel|handelsstijl|traderstijl|risico|FOMO|overtraden)\b",
    "setup": r"\b(?:setup|plan|tradeplan|handelsplan|strategie|band|weging|voorwaard\w*)\b",
    "score": r"\b(?:\w*score\w*|benchmark\w*|indicator\w*)\b",
    "bot": r"\b(?:bot\w*|automatisering|voorstel|besluit|beslissing)\b",
    "report": r"\b(?:rapport|momentopname)\b",
    "quote": r"\b(?:koers\w*|prijs\w*|quote)\b",
    "portfolio": r"\b(?:positie\w*|portefeuille|portfolio|kas|cash|saldo)\b",
}


_PERSONAL_PLAN_ADVICE = re.compile(
    r"\b(?:valt|komt|blijft)\s+(?:(?:de|die|deze|mijn)\s+)?(?:benchmark(?:score)?|score)\b"
    r"[^;.!?\n]{0,80}\b(?:binnen|in)\b[^;.!?\n]{0,45}\b(?:koopzone|scorezone|scoreband)\b|"
    r"\b(?:score\w*|benchmark\w*)\b(?:(?<=\d)\.(?=\d)|[^;.!?\n]){0,80}\b(?:genoeg|voldoende)\b|"
    r"\b(?:past|voldoet|voldoen)\b|"
    r"\b(?:wat|welke)\s+(?:is\s+)?(?:(?:nu|dan)\s+)?(?:de\s+)?"
    r"(?:(?:eerste|volgende)\s+)?(?:controle|stap|check)\b|"
    r"\b(?:wat\s+past\s+bij|wat\s+(?:vind|denk|raad)\s+(?:je|jij)|"
    r"wat\s+betekent|wat\s+doe\s+ik|zou\s+jij|"
    r"(?:moet|kan|zou)\s+ik|wat\s+(?:moet|kan|zou)\s+ik|welke\s+(?:volgende\s+)?stap|"
    r"wat\s+zegt\s+(?:dat|dit|mijn\s+\w+)\s+(?:voor|over)|"
    r"hoe\s+(?:kan|zou)\s+ik|hoe\s+kijk\s+je|"
    r"past\s+(?:dit|mijn)|verstandig|raadzaam|"
    r"beoordeel\w*|verbeter\w*|adviseer\w*|advies|"
    r"what\s+should\s+i|what\s+do\s+you\s+think|"
    r"was\s+h[aä]ltst\s+du|recommend\w*|improv\w*)\b", re.I,
)

SCORE_INSPECTION_VERBS = r"controleer|toets|bekijk|kijk|nagaan|check|review"


def personal_coach_decision_request(message: str, *, read_only: bool) -> bool:
    """One shared intent signal for an owner-specific coaching decision.

    This does not select an asset or authorize an action. Source selection and
    execution policy remain separate.
    """
    return bool(
        read_only
        and re.search(r"\b(?:mijn|mij|ik|me|my|our|ons|onze|mein\w*)\b", message, re.I)
        and _PERSONAL_PLAN_ADVICE.search(message)
    )


def account_portfolio_coaching_request(message: str, *, read_only: bool = True) -> bool:
    """Account interpretation is personal context, not a page-asset plan choice."""
    if (not read_only or mentioned_catalog_symbols(message)
            or not re.search(r"\b(?:portefeuille|portfolio)\b", message, re.I)
            or not personal_coach_decision_request(message, read_only=read_only)):
        return False
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    return facts.action_polarity in {"read", "evaluate"} and not facts.financial_execution_intent

_NARROW_PLAN_CHECK_QUESTION = re.compile(
    r"wat kan ik (?:nu )?(?:concreet )?(?:"
    r"controleren (?:bij|in|voor) mijn (?:opgeslagen )?[\w/-]+-?(?:plan|setup)|"
    r"(?:bij|in|voor) mijn (?:opgeslagen )?[\w/-]+-?(?:plan|setup)"
    r"(?: en strategie)? controleren"
    r")(?: [^?;]{1,80})?\?\s*"
    r"(?:(?:houd rekening met|betrek) mijn risicostijl[.;]\s*)?"
    r"(?:lees alleen(?:;\s*wijzig niets| en wijzig niets)?\.)?",
    re.I,
)


def _distinct_equal_evidence(rows: list[Any]) -> list[Any]:
    """Collapse repeated identical reads, retaining conflicting snapshots."""
    distinct: list[Any] = []
    for row in rows:
        if not any(row == prior for prior in distinct):
            distinct.append(row)
    return distinct


def explicitly_named_setup(message: str, rows: list[dict[str, Any]]) -> bool:
    """Accept only one clearly named saved setup, not an asset or pair mention."""
    normalized_message = " ".join(str(message or "").casefold().split())
    matched_ids = set()
    for row in rows:
        name = row.get("name")
        setup_id = row.get("setup_id")
        if not isinstance(name, str) or type(setup_id) is not int:
            continue
        normalized_name = " ".join(name.casefold().split())
        # Short labels such as "BTC" or "BTC plan" occur in ordinary pair
        # questions. They cannot establish an explicit plan selection.
        if len(normalized_name) < 12 or len(normalized_name.split()) < 3:
            continue
        if re.search(rf"(?<!\w){re.escape(normalized_name)}(?!\w)", normalized_message):
            matched_ids.add(setup_id)
    return len(matched_ids) == 1


def safe_setup_choice_name(name: str) -> str:
    return re.sub(r"[\x00-\x1f\x7f]+", " ", name).strip()[:100]


def _saved_score_bound(value: Any) -> Decimal | None:
    """Normalize typed setup scores and decimal strings from inventory rows."""
    if isinstance(value, bool) or value is None or not isinstance(value, (int, float, str)):
        return None
    try:
        score = Decimal(str(value))
    except InvalidOperation:
        return None
    return score if score.is_finite() else None


def _verified_paper_portfolio_total(portfolio: Mapping[str, Any]) -> str | None:
    """Render account-wide Paper totals only from a complete owner valuation."""
    bots = portfolio.get("bots")
    global_data = portfolio.get("global")
    if not isinstance(bots, list) or not isinstance(global_data, dict):
        return None
    amounts = [global_data.get(key) for key in (
        "cash_balance", "invested_value", "current_position_value",
    )]
    if (portfolio.get("valuation_status") != "available"
            or "paper_bot_portfolio_valuation" not in (portfolio.get("covered_scopes") or [])
            or global_data.get("currency") != "EUR" or not bots
            or not all(isinstance(bot, dict) and bot.get("is_live") is False for bot in bots)
            or not all(isinstance(value, (int, float)) and not isinstance(value, bool)
                       and math.isfinite(value) and value >= 0 for value in amounts)):
        return None

    def euros(value: float) -> str:
        return "€" + f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

    cash, invested, position_value = amounts
    return (f"Je Paper-botportefeuille als geheel heeft {euros(cash)} kas, "
            f"{euros(invested)} ingelegd en {euros(position_value)} aan huidige posities.")


def personal_trading_decision_request(message: str, *, named_asset_count: int, read_only: bool) -> bool:
    """An owner's buy/wait decision needs their saved plan even if not named.

    This is only an evidence requirement. It never picks a market, owner or
    plan, and cannot authorize an action or override an unresolved choice.
    """
    if not read_only or named_asset_count != 1:
        return False
    message = catalog_position_intent_text(message)
    # Historical proposal/fill reviews and Live account access already have
    # narrower identity, date and brokerage-consent contracts. Enrich current
    # coaching without bypassing those established boundaries.
    if re.search(
        r"\b(?:weekbot|\w*voorstel\w*|uitgevoerd\w*|gevuld\w*|rapport|report|live|"
        r"vorige|afgelopen|gisteren|op\s+\d|besluit\s+van|beslissing\s+van|botbesluit|botbeslissing|"
        r"score\w*|benchmark\w*|indicator\w*|weging\w*)\b", message, re.I
    ) or re.search(r"\b(?:onvoldoende|ontbrekend\w*)\s+(?:benchmark\w*|data|gegevens)\b", message, re.I):
        return False
    personal = personal_coach_decision_request(message, read_only=True)
    return bool(
        personal
        and re.search(r"\b(?:positie\w*|position\w*|plan|setup|strategie|strategy|\w*bot)\b", message, re.I)
        and (re.search(r"\b(?:kopen|bijkopen|instappen|verkopen|uitstappen|wachten|gekocht|buy|sell|wait)\b", message, re.I)
             or re.search(r"\b(?:verstandig|raadzaam)\b", message, re.I)
             or re.search(r"\b(?:positie\w*|position\w*)\b", message, re.I)
             and re.search(r"\b(?:doen|aanpak\w*|advies|adviseer\w*|aanrad\w*)\b", message, re.I))
    )


def personal_plan_advice_request(message: str, *, named_asset_count: int, read_only: bool) -> bool:
    """One read-only personal plan route, independent of the asset class."""
    return bool(
        read_only and named_asset_count == 1
        and (personal_coach_decision_request(message, read_only=read_only)
             or asks_bot_decision_advice(message, allow_other_domains=True))
        and (re.search(r"\b(?:setup|plan|tradeplan|handelsplan|strategie|strategy|koopzone|scorezone|scorevoorwaarde\w*|instapvoorwaarde\w*|scoreband)\b", message, re.I)
             or personal_trading_decision_request(message, named_asset_count=named_asset_count, read_only=read_only))
        and (_PERSONAL_PLAN_ADVICE.search(message)
             or asks_bot_decision_advice(message, allow_other_domains=True))
        and len(positive_trading_pair_mentions(message)) <= 1
    )


def coach_evidence_plan(message: str, *, named_asset_count: int, read_only: bool) -> CoachEvidencePlan | None:
    """Require a source bundle only for one explicitly named personal asset."""
    message = catalog_position_intent_text(message)
    named_bots = {int(value) for value in re.findall(
        r"\bbot\s*#?\s*(\d+)\b", message, re.I,
    )}
    named_pairs = {pair.upper() for pair in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", message, re.I,
    )}
    if (read_only and named_asset_count == 1 and len(named_bots) > 1
            and len(named_pairs) > 1
            and len({pair.split("/", 1)[0] for pair in named_pairs}) == 1
            and asks_about_bot_decision(message)):
        # Two named bots and two quoted markets are still one owner's
        # decision-history question. Require the history read even without a
        # first-person pronoun; never let one selected pair narrow both bots.
        return CoachEvidencePlan(topics=("bot",), read_tools=("read_review_history",))
    if not read_only or named_asset_count != 1 or not re.search(
        r"\b(?:mijn|mij|ik|me|my|our|ons|onze|mein\w*)\b", message, re.I,
    ):
        return None
    if len(positive_trading_pair_mentions(message)) > 1:
        return None
    chosen = [(name, tools) for name, pattern, tools in _TOPICS
              if re.search(pattern, message, re.I)]
    personal_plan_advice = personal_plan_advice_request(
        message, named_asset_count=named_asset_count, read_only=read_only,
    ) and not asks_about_bot_plan_lineage(message)
    decision_bundle = personal_trading_decision_request(
        message, named_asset_count=named_asset_count, read_only=read_only,
    )
    if decision_bundle:
        chosen = list(dict((name, tools) for name, tools in [
            *chosen, *((name, tools) for name, _pattern, tools in _TOPICS if name in {"setup", "score", "bot"})
        ]).items())
    if len(chosen) < 2 and not personal_plan_advice:
        return None
    topics = tuple(name for name, _ in chosen)
    reads = tuple(dict.fromkeys(tool for _, tools in chosen for tool in tools))
    if {"bot", "portfolio"} <= set(topics):
        # A combined execution/position question needs the bot's saved parent
        # as well as history and valuation. A narrow decision recap cannot
        # establish an order link or answer the current position component.
        reads = tuple(dict.fromkeys((*reads, "read_active_setup", "read_linked_strategy",
                                    "read_saved_setup_inventory")))
    if personal_plan_advice:
        # A plan recommendation depends on the exact saved plan and current
        # market. Account-wide profile, exposure and confirmed lessons are
        # added by the shared personal-context path, with their own selectors.
        reads = tuple(dict.fromkeys((
            *reads, "read_active_asset", "read_saved_setup_inventory",
            "read_active_setup", "read_linked_strategy",
            "read_asset_scores", "read_market_snapshot", "read_linked_bot",
            "read_bot_status",
            *(PERSONAL_DECISION_READS if decision_bundle else ()),
        )))
    pure_bot_lineage = (set(topics) == {"setup", "bot"}
                        and asks_about_bot_plan_lineage(message)
                        and not asks_about_bot_decision(message)
                        and not re.search(r"\b(?:profiel|traderstijl)\b", message, re.I)
                        and not asks_about_bot_status(message))
    if pure_bot_lineage:
        # This owner's portfolio bot row already contains its exact setup and
        # strategy parents. A separate latest-setup read can refer to another
        # plan for the same asset.
        reads = ("read_portfolio",)
    elif set(topics) == {"setup", "bot"} and asks_about_bot_plan_lineage(message) and asks_about_bot_status(message):
        # The owner-bound portfolio bot row carries both parents and its
        # operational status, with a common retrieval moment.
        reads = ("read_portfolio",)
    elif "bot" in topics and asks_about_bot_decision(message):
        # The portfolio bot list supplies the owner-bound bot ID and its
        # strategy/setup parents. An asset's most recent setup may belong to
        # a different bot, even when both use the same symbol.
        reads = tuple(dict.fromkeys((*reads, "read_portfolio")))
    return CoachEvidencePlan(
        topics=topics, read_tools=reads,
        decision_required="bot" in topics and bool(re.search(
            r"\b(?:besliss\w*|beoordel\w*|check\w*|blokkeer\w*|(?:bot)?reden\w*|waarom)\b",
            message, re.I,
        )),
        next_step_required=personal_coach_decision_request(message, read_only=read_only) or bool(re.search(
            r"\b(?:wat\s+(?:doe|moet|kan)\s+ik|vervolgstap|bij\s+(?:de\s+)?beursopening|"
            r"wat\s+nu|should\s+i\s+do|next\s+step)\b", message, re.I,
        )),
        personal_plan_advice=personal_plan_advice,
    )


def coach_answer_gap(plan: CoachEvidencePlan, answer: str) -> str | None:
    """Detect an omitted requested domain, including an explicit unavailable one."""
    for topic in plan.topics:
        if not re.search(_ANSWER_CUES[topic], answer, re.I):
            return f"coach_topic_missing:{topic}"
    if plan.decision_required and re.search(
        r"\b(?:reden|omdat|wegens|vanwege|door|geblokkeer\w*|blokkeer\w*)\b", answer, re.I,
    ) is None:
        return "coach_bot_decision_missing"
    if plan.next_step_required and not plan.personal_plan_advice and re.search(
        r"\b(?:controleer|wacht|bekijk|herbeoordeel|verander|pas\s+aan|"
        r"vergelijk|toets|bepaal|kies|ga\s+na|"
        r"doe|volgende\s+stap|bij\s+(?:de\s+)?beursopening|"
        r"check|wait|review|next\s+step)\b", answer, re.I,
    ) is None:
        return "coach_next_step_missing"
    if plan.personal_plan_advice and re.search(
        r"\b(?:controleer|bekijk|vergelijk|toets|herbeoordeel|bepaal|kies|ga\s+na|"
        r"wacht\s+(?:op|tot|met)|houd(?=[^.!?\n]{0,80}\baan\b)|pas\s+aan|check|review|compare|choose|"
        r"wait\s+(?:for|until)|pr[uü]f\w*|warte\s+auf)\b"
        r"[^.!?\n]{0,110}\b(?:score\w*|benchmark\w*|voorwaard\w*|regel\w*|"
        r"niveau\w*|band\w*|ondergrens|bovengrens|koopgrens|instapgrens|positie\w*|risico\w*|strategie\w*|setup\w*|"
        r"koers\w*|bron\w*|horizon\w*|doel\w*|budget\w*|markt\w*|"
        r"besliss\w*|besluit\w*|veiligheidscheck\w*|koopdag\w*|planning|schema|"
        r"condition\w*|rule\w*|level\w*|position\w*|risk\w*|strategy\w*|"
        r"price\w*|source\w*|goal\w*|market\w*|beding\w*|kurs\w*)\b",
        answer, re.I,
    ) is None:
        return "coach_plan_check_missing"
    return None



def saved_score_condition_claim_gap(
    answer: str, *, lower: Decimal | None, upper: Decimal | None,
    current_score: Decimal | None = None, no_filter: bool = False,
) -> str | None:
    """Check score constraints and their logical direction, not one fit word.

    Source bounds are inclusive. Necessary conditions must include the saved
    interval; sufficient conditions must stay inside it. Unproved Boolean or
    predicate structure is recovered rather than treated as valid advice.
    This remains a bounded language check, not universal semantic proof.
    """
    # Dates/clocks are checked by the separate source-moment verifier. They
    # cannot also become score thresholds, e.g. "bronnen vanaf 19 december".
    from backend.services.finn_v2_source_moment_claims import _DATED_MOMENT, _DATE_ONLY, _ZONED_CLOCK
    plain = answer.replace("*", "")
    for source_moment in (_DATED_MOMENT, _DATE_ONLY, _ZONED_CLOCK):
        plain = source_moment.sub(lambda match: ' ' * len(match[0]), plain)
    plain = re.sub(r"(?<=\d),(?=\d)", ".", plain)
    number = r"(?<![\w.])(?:100|\d{1,2})(?:\.\d+)?(?![\w.]|\s*%|:\d)"
    fit = re.compile(
        r"\b(?:binnen|inside|within)\b[^;.!?\n]{0,65}\b(?:zone|band|range|koopzone|scorezone)\b|"
        r"\b(?:voldoet|voldoen|satisf(?:y|ies)|meets?|eligible|qualifies|genug|ausreichend|erfüllt|"
        r"genoeg|voldoende|sufficient|enough|geschikt|goed|vervuld|fulfilled|satisfied)\b|"
        r"\b(?:past|fits?|passt)\b[^;.!?\n]{0,55}\b(?:plan|setup|zone|range|band)\b|"
        r"\b(?:kan|mag|kunt|can|may|darf|kann)\b[^;.!?\n]{0,70}\b(?:kopen|bijkopen|instappen|buy|kaufen)\b", re.I)
    outside = re.compile(r"\b(?:buiten|outside)\b[^;.!?\n]{0,65}\b(?:zone|band|range|scorevoorwaarde|scorezone|koopzone|scoreband)\b", re.I)
    score_word = re.compile(r"\b(?:score|benchmark|scorezone|koopzone|scoreband)\w*\b", re.I)
    bridge = r"(?:\s+(?:(?:een|a|einen?)\s+)?(?:benchmark)?score(?:\s+(?:van|of|von))?)?\s*"
    operations = (
        (r"niet\s+(?:onder|lager\s+dan)|not\s+(?:below|less\s+than)|nicht\s+unter", 'lower', True),
        (r"vanaf|minstens|ten\s+minste|at\s+least|mindestens|ab|pas\s+bij", 'lower', True),
        (r"niet\s+(?:boven|hoger\s+dan)|not\s+(?:above|greater\s+than)|nicht\s+über", 'upper', True),
        (r"hoogstens|maximaal|ten\s+hoogste|at\s+most|up\s+to|höchstens", 'upper', True),
        (r"boven|meer\s+dan|above|greater\s+than|über", 'lower', False),
        (r"onder|minder\s+dan|below|less\s+than|unter", 'upper', False),
    )

    # (lower, upper, lower-inclusive, upper-inclusive), within score domain.
    domain = (Decimal(0), Decimal(100), True, True)
    def nonempty(interval):
        a,b,ai,bi = interval
        return a < b or a == b and ai and bi
    def subset(first, second):
        a,b,ai,bi = first; c,d,ci,di = second
        return (nonempty(first) and (a > c or a == c and (not ai or ci))
                and (b < d or b == d and (not bi or di)))
    def contains(interval, point):
        a,b,ai,bi = interval
        return (point > a or point == a and ai) and (point < b or point == b and bi)
    def intersect(intervals):
        a = max(i[0] for i in intervals); b = min(i[1] for i in intervals)
        return (a,b,all(i[2] for i in intervals if i[0] == a),
                all(i[3] for i in intervals if i[1] == b))

    criterion = None
    if not no_filter and (lower is not None or upper is not None):
        candidate = (lower if lower is not None else domain[0],
                     upper if upper is not None else domain[1], True, True)
        if subset(candidate, domain):
            criterion = candidate

    # Preserve a subordinate numeric condition over a comma. Independent
    # assertions (and contrast blocks) remain separate proof obligations.
    clauses = []
    for sentence in re.split(rf"(?<!\d)[.!?;\n]|[.!?;\n](?!\d)|\b(?:maar|but|however|aber|doch)\b|\ben\s+(?=laat\b)|(?=\b(?:{SCORE_INSPECTION_VERBS})\b)", plain, flags=re.I):
        pending = ''
        for fragment in re.split(r",(?!\d)|(?<!\d):|:(?!\d)", sentence):
            fragment = fragment.strip()
            if not fragment:
                continue
            candidate = ' '.join((pending, fragment)).strip()
            if (not fit.search(candidate) and score_word.search(candidate)
                    and re.search(r"\b(?:bij|als|zodra|wanneer|vanaf|minstens|maximaal|elke|iedere|if|when|once|at|each|sobald|bei)\b", candidate, re.I)
                    and re.search(number, candidate)):
                pending = candidate
            else:
                clauses.append(candidate); pending = ''
        if pending:
            clauses.append(pending)

    last_complete_check = False
    for clause in clauses:
        preceding_complete_check = last_complete_check
        last_complete_check = False
        if re.fullmatch(
            r'(?:pas\s+)?dan\s+voldoet\s+(?:de|die|je|jouw)\s+(?:benchmark)?score\s+aan\s+'
            r'(?:de|je|jouw)\s+(?:opgeslagen\s+)?(?:scorevoorwaarde|voorwaarde|scorezone|koopzone)',
            clause, re.I,
        ):
            if not preceding_complete_check:
                return 'score_condition_temporal_premise_unverified'
            continue  # The immediately preceding full-band check is its premise.
        evaluation = bool(fit.search(clause) or outside.search(clause))
        local_score = bool(score_word.search(clause))
        if not local_score:
            if re.search(r"€|\b(?:budget|kas|cash|positie|portefeuille|profiel|stijl|bedrag|inleg|percentage|procent|EUR|USD|USDT|portfolio|profile|style|amount|contribution|Stil|Betrag)\b", clause, re.I):
                continue
            if not (re.search(number, clause) and (
                    re.search(r"\b(?:zone|band|range|bereik|Bereich)\b", clause, re.I)
                    or score_word.search(plain) and re.search(r"\b(?:vanaf|minstens|hoogstens|maximaal|of\s+hoger|at\s+least|or\s+higher)\b", clause, re.I))):
                continue
        if re.search(r"\b(?:prijs|koers|price|kurs|entry|stop|target)\b", clause, re.I) and not local_score:
            continue
        readiness = re.search(
            r'\b(?:wacht(?:en)?|gepauzeerd|(?:opnieuw\s+)?(?:herbeoordelen|beoordelen))\b'
            r'[^0-9;.!?]{0,80}\b(?:tot|totdat|wanneer)\s+'
            r'(?:(?:de|je|jouw|mijn)\s+)?(?:'
            r'scorevoorwaarde(?:\s+van\s+(?:je|jouw|mijn)\s+(?:plan|setup))?\s+(?:is\s+)?(?:gehaald|vervuld)|'
            r'(?:benchmark(?:score)?|score)\s+(?:weer\s+)?binnen\s+(?:(?:je|jouw|de|mijn)\s+)?'
            r'(?:opgeslagen\s+)?(?:band|scoreband|scorezone|koopzone)\s+valt)'
            r'(?:\s+en\s+die\s+controle\s+bij\s+de\s+volgende\s+botcyclus\s+opnieuw\s+doen)?\s*$', clause, re.I)
        if (readiness and len(list(score_word.finditer(clause))) == 1
                and not re.search(number, clause)):
            prefix = re.sub(r'\bpast\s+bij\b', '', clause[:readiness.start()], flags=re.I)
            if not fit.search(prefix) and not score_word.search(prefix):
                if no_filter:
                    return 'score_condition_filter_invented'
                if criterion is None:
                    return 'score_condition_bounds_unverified'
                last_complete_check = True
                continue  # A readiness gate is not a measured-current assertion.
        check_only = bool(re.search(rf"\b(?:{SCORE_INSPECTION_VERBS}|prüf\w*)\b.*\b(?:of|whether|ob)\b", clause, re.I))
        necessity = (check_only or bool(re.search(r"\b(?:moet|must|muss|noodzakelijk|required)\b", clause, re.I))
                     and not re.search(r"\b(?:dan|dus|then|genoeg|voldoende|geschikt|goed|mag|kunt)\b", clause, re.I))
        conditional = bool(re.search(r"\b(?:als|wanneer|zodra|if|when|once|falls|sobald|vanaf|pas\s+bij|bij|at|bei|elke|iedere|each|any)\b", clause, re.I))
        prohibited_entry = False
        ranges = []
        spans = []
        for pattern in (
            rf"(?P<a>{number})\s*(?:[–—-]|tot(?:\s+en\s+met)?|through|to|bis)\s*(?P<b>{number})",
            rf"(?:tussen|between|zwischen)\s+(?P<a>{number})\s+(?:en|and|und)\s+(?P<b>{number})",
        ):
            for match in re.finditer(pattern, clause, re.I):
                ranges.append((Decimal(match['a']),Decimal(match['b']),True,True)); spans.append(match.span())
        remaining = clause
        for start,end in reversed(sorted(spans)):
            remaining = remaining[:start]+' '*(end-start)+remaining[end:]
        comparisons = []
        comparison_spans = []
        def add_comparison(match, direction, inclusive):
            comparison_spans.append(match.span())
            value = Decimal(match['n'])
            comparisons.append((value,domain[1],inclusive,True) if direction == 'lower'
                               else (domain[0],value,True,inclusive))
        for words,direction,inclusive in operations:
            pattern = rf"\b(?:{words}){bridge}(?P<n>{number})"
            for match in list(re.finditer(pattern, remaining, re.I)):
                add_comparison(match,direction,inclusive)
                start,end = match.span(); remaining = remaining[:start]+' '*(end-start)+remaining[end:]
        for operator,direction,inclusive in (('>=','lower',True),('≥','lower',True),('>','lower',False),('<=','upper',True),('≤','upper',True),('<','upper',False)):
            pattern = rf"(?<![<>=]){re.escape(operator)}(?!=){bridge}(?P<n>{number})"
            for match in list(re.finditer(pattern, remaining, re.I)):
                add_comparison(match,direction,inclusive)
                start,end=match.span(); remaining=remaining[:start]+' '*(end-start)+remaining[end:]
        for match in list(re.finditer(rf"(?P<n>{number})\s*(?:of\s+hoger|en\s+hoger|or\s+(?:higher|above)|and\s+above|oder\s+höher)", remaining, re.I)):
            add_comparison(match,'lower',True)
            start,end=match.span(); remaining=remaining[:start]+' '*(end-start)+remaining[end:]
        if conditional or evaluation:
            for match in list(re.finditer(rf"\b(?:score|benchmark)\s+(?P<n>{number})\s+(?:bereikt|haalt|reaches|erreicht)\b", remaining, re.I)):
                add_comparison(match,'lower',True)
                start,end=match.span(); remaining=remaining[:start]+' '*(end-start)+remaining[end:]
        predicates = list(fit.finditer(clause))
        if conditional and len(predicates) > 1:
            # This temporal proof applies equally to point, range, comparator
            # and nonnumeric antecedents. One cannot authorize a second claim.
            return 'score_condition_compound_predicates_unverified'
        if comparisons or ranges:
            if no_filter and check_only:
                return 'score_condition_filter_invented'
            if '__constraint__' in clause.casefold():
                return 'score_condition_predicate_unverified'
            proof = clause
            for start,end in reversed(sorted(set((*spans,*comparison_spans)))):
                proof = proof[:start]+' __constraint__ '+proof[end:]
            proof = ' '.join(proof.casefold().split())
            subject = r'(?:(?:de|die|mijn|je|jouw|the|my|der)\s+)?(?:[a-z][a-z0-9]*/[a-z]+[- ]?)?(?:benchmark(?:score)?|score)'
            target = r'(?:(?:mijn|je|jouw|de|het|my|your|the)\s+)?(?:(?:opgeslagen|saved)\s+)?(?:scorevoorwaarde|koopzone|scorezone|scoreband|plan|setup|score\s+condition|score\s+range)'
            constraints = r'__constraint__(?:\s+(?:en|and|und)\s+__constraint__)*'
            check_context = r'(?:(?:eerst|opnieuw)\s+|(?:vóór|voor|bij)\s+(?:een|de)\s+(?:nieuwe|volgende)\s+(?:beslissing|beoordeling|scoremeting|meting|botcontrole)\s+)*'
            score_temporal = r'(?:(?:nog|steeds|nu|dan|opnieuw)\s+)*'
            check_noun = r'(?:(?:praktische|eerste|volgende)\s+)*controle'
            nominal_check = (rf'(?:voor\s+(?:je|jouw|mijn)\s+[a-z][a-z0-9]*/[a-z]+-plan\s+is\s+de\s+{check_noun}|'
                             rf'(?:de|je)\s+{check_noun}\s+is)')
            check_form = (rf'(?:(?:{SCORE_INSPECTION_VERBS})\s+{check_context}|{nominal_check}\s+)of\s+'
                          rf'{subject}\s+{score_temporal}{check_context}(?:binnen\s+(?:(?:de|je|jouw)\s+(?:opgeslagen\s+)?(?:band|scoreband|scorezone)\s+)?)?{constraints}\s+'
                          r'(?:is|ligt|valt|blijft|bereikt)'
                          r'(?:\s+en\s+of\s+(?:de|je|jouw)\s+bot\s+(?:nog\s+)?(?:gepauzeerd|actief)\s+(?:staat|is))?')
            if re.fullmatch(check_form,proof,re.I):
                # A request to inspect a measurement is not a claim that the
                # tested relation is true, nor a sufficient entry condition.
                last_complete_check = criterion is not None and intersect((*comparisons,*ranges)) == criterion
                continue
            wait_form = (rf'wacht\s+met\s+(?:(?:een|de|je|die|handmatige|extra|nieuwe)\s+)*'
                         rf'(?:koop|aankoop|bijkoop|instap|kopen|bijkopen)\s+tot(?:dat)?\s+{subject}\s+'
                         rf'(?:binnen\s+(?:(?:je|jouw|de|mijn)\s+)?(?:opgeslagen\s+)?(?:band|scoreband|scorezone)\s+van\s+|binnen\s+)?'
                         rf'{constraints}\s+(?:valt|is|ligt|blijft|staat)')
            prohibited_form = (rf'(?:voeg\s+geen\s+(?:(?:handmatige|extra|nieuwe)\s+)*'
                               rf'(?:koop|aankoop|bijkoop)\s+toe|koop\s+niet)\s+(?:zolang|als|bij)\s+'
                               rf'{subject}\s+{constraints}\s+(?:staat|ligt|is|blijft)')
            wait_condition = re.fullmatch(wait_form,proof,re.I) is not None
            if wait_condition:
                # Only a complete saved-band premise can support a following
                # "pas dan" statement; a partial necessary limit cannot.
                last_complete_check = criterion is not None and intersect((*comparisons,*ranges)) == criterion
            prohibited_entry = re.fullmatch(prohibited_form,proof,re.I) is not None
            necessary_forms = (
                rf'{subject}\s+(?:moet|dient)\s+{constraints}\s+(?:zijn|blijven)(?:\s+om\s+te\s+voldoen(?:\s+aan\s+{target})?)?',
                rf'{subject}\s+must\s+(?:be|remain)\s+{constraints}(?:\s+to\s+(?:meet|satisfy)\s+{target})?',
                rf'{subject}\s+muss\s+{constraints}\s+sein',
                rf'(?:{SCORE_INSPECTION_VERBS})(?:\s+bij\s+de\s+volgende\s+(?:scoremeting|meting|beoordeling))?(?:\s+opnieuw)?\s+of\s+(?:{subject}\s+)?(?:is\s+|binnen\s+)?{constraints}(?:\s+(?:bereikt|blijft|valt|is|ligt|voldoet))?',
                rf'(?:check|review)\s+whether\s+(?:{subject}\s+)?(?:is\s+)?{constraints}',
            )
            necessity = wait_condition or any(re.fullmatch(form,proof,re.I) for form in necessary_forms)
            conditional = conditional or wait_condition or prohibited_entry
            predicates = list(fit.finditer(clause))
            if (len(predicates)>1 and (conditional or any(
                    start>predicates[0].end() for start,_ in comparison_spans))):
                # A hypothetical antecedent cannot authorize a separate current
                # assertion later in the same clause. Each needs its own proof.
                return 'score_condition_compound_predicates_unverified'
        points = [Decimal(m['n']) for m in re.finditer(
            rf"\b(?:score(?:\s+(?:van|of|von))?|bij|at|bei)\s+(?P<n>{number})", remaining, re.I)]
        if no_filter and check_only and points:
            return 'score_condition_filter_invented'
        current_fact = (not evaluation and not conditional and not necessity and bool(re.search(
            r"\b(?:gelezen|huidige|actuele|current|read|gelesene|aktuelle)\s+(?:benchmark)?score\b|"
            r"^\s*(?:de|mijn|je|jouw|the|my|der)\s+(?:benchmark)?score\s+(?:is|ligt|staat|bedraagt|lies|ist)\b", clause,re.I)))
        if not evaluation and not comparisons and not conditional and not (current_fact and ranges):
            continue  # A separate plan's declared range is not this plan's fit.
        if not evaluation and not comparisons and not ranges and not points:
            continue
        if current_fact and (comparisons or ranges):
            if current_score is None:
                return 'score_condition_current_measurement_unverified'
            if any(not contains(interval,current_score) for interval in (*comparisons,*ranges)):
                return 'score_condition_current_measurement_conflict'
            continue  # A measured inequality is not a sufficient entry rule.
        if no_filter:
            return 'score_condition_filter_invented'
        if lower is None and upper is None:
            return 'score_condition_bounds_unverified'
        allowed = (lower if lower is not None else domain[0],upper if upper is not None else domain[1],True,True)
        if not subset(allowed,domain):
            return 'score_condition_bounds_invalid'
        connective = re.sub(r"\b(?:of\s+hoger|of\s+lager|or\s+higher|or\s+lower|oder\s+höher)\b",'',clause,flags=re.I)
        if check_only:
            connective = re.sub(r"\b(?:of|whether|ob)\b",'',connective,count=1,flags=re.I)
        if re.search(r"\b(?:of|or|oder)\b",connective,re.I) and (comparisons or ranges or points):
            return 'score_condition_disjunction_unverified'
        outside_match = outside.search(remaining)
        outside_negative = bool(outside_match and not re.search(
            r"\b(?:niet|not|nicht)\s*$", remaining[:outside_match.start()],re.I))
        negated_predicate = any(re.search(
            r"\b(?:niet|not|nicht)\s+(?:(?:meer|langer|yet|longer)\s+)?$",
            remaining[:match.start()], re.I) for match in fit.finditer(remaining))
        negative_fit = prohibited_entry or outside_negative or negated_predicate or bool(re.search(
            r"\b(?:niet|not|nicht)\s+(?:aan|bij|binnen|inside|within|eligible|genoeg|voldoende|meet|satisfy)\b|"
            r"\b(?:voldoet|voldoen|meets?|satisfies|erfüllt)\s+(?:(?:nu|dan|nog|dus|daarom|ook|mijn\s+score|de\s+score)\s+)?(?:niet|not|nicht)\b", remaining, re.I))
        if negative_fit and len(list(fit.finditer(clause))) > 1:
            return 'score_condition_compound_polarity_unverified'
        negative_universal = bool(re.search(
            r"\bniet\s+(?:elke|iedere)\s+(?:hypothetische\s+)?(?:benchmark)?score\b",clause,re.I))
        if negative_universal and (negative_fit or not (comparisons or ranges)):
            return 'score_condition_quantifier_unverified'
        if comparisons:
            claimed = intersect(comparisons)
            if not nonempty(claimed):
                return 'score_condition_empty_interval'
            if negative_universal:
                if subset(claimed,allowed):
                    return 'score_condition_negative_universal_conflict'
            elif necessity:
                if not subset(allowed,claimed):
                    return 'score_condition_necessary_constraint_conflict'
            elif negative_fit:
                if nonempty(intersect((allowed,claimed))):
                    return 'score_condition_negative_interval_conflict'
            elif not subset(claimed,allowed):
                return 'score_condition_interval_conflict'
        variable_rule = conditional or bool(comparisons) or bool(re.match(
            r"\s*(?:een|elke|iedere|a|any|each)\s+(?:benchmark)?score\b",clause,re.I))
        for interval in ranges:
            if not subset(interval,domain):
                return 'score_condition_bounds_invalid'
            if necessity:
                if not subset(allowed,interval):
                    return 'score_condition_necessary_constraint_conflict'
                continue
            if negative_universal:
                if subset(interval,allowed):
                    return 'score_condition_negative_universal_conflict'
                continue
            if negative_fit and variable_rule and nonempty(intersect((allowed,interval))):
                return 'score_condition_negative_interval_conflict'
            if not negative_fit and not subset(interval,allowed):
                return 'score_condition_interval_conflict'
        if evaluation and not necessity:
            for point in points:
                if contains(allowed,point) == negative_fit:
                    return 'score_condition_point_conflict'
            # Printing the correct band never proves that the CURRENT score
            # meets it. Only a genuine conditional/quantified rule avoids this.
            if not variable_rule:
                if current_score is None:
                    return 'score_condition_current_fit_unverified'
                if contains(allowed,current_score) == negative_fit:
                    return 'score_condition_current_fit_conflict'
        if evaluation and not comparisons and not ranges and not points and conditional and not check_only:
            return 'score_condition_predicate_unverified'
    return None


@dataclass(frozen=True)
class SavedScoreConditionQuestion:
    # Request provenance only; never a measured score or persisted evidence.
    hypothetical_score: Decimal | None = None
    hypothetical_minimum: Decimal | None = None


def saved_score_condition_question(question: str, contract: Mapping[str, Any],
                                   evidence: tuple[dict[str, Any], ...]) -> SavedScoreConditionQuestion | None:
    """Affirm one whole condition question before typed advice takes over.

    This is only a scope proof for recovery, not another source/advice route.
    Extra, excluded or unrecognized subjects retain a directed clarification.
    """
    if any(marker in question.casefold() for marker in ('__target__','__instrument__')):
        return None
    targets=contract.get('targets') or []
    if len(targets)!=1 or not isinstance(targets[0],dict):
        return None
    target=targets[0];sid=target.get('setup_id')
    setups=[item['data'] for item in evidence if item.get('scope')=='read_active_setup'
            and item.get('status')=='completed' and isinstance(item.get('data'),dict)]
    if (type(sid) is not int or sid<=0 or not setups
            or any(row.get('setup_id')!=sid or row.get('name')!=target.get('name') for row in setups)):
        return None
    if any(any(row.get(key)!=setups[0].get(key) for key in ('symbol','pair','market_id',
            'min_benchmark_score','max_benchmark_score')) for row in setups[1:]):
        return None
    q=' '.join(question.casefold().split())
    q=re.sub(r'\s*lees alleen[.!]?\s*$','',q,flags=re.I).strip(' ?.!')
    strategies=[item['data'] for item in evidence if item.get('scope')=='read_linked_strategy'
                and item.get('status')=='completed' and isinstance(item.get('data'),dict)]
    if any(type(row.get('strategy_id')) is not int or row['strategy_id']<=0
           or type(row.get('setup_id')) is not int or row['setup_id']!=sid
           or any(row.get(key)!=setups[0].get(key) for key in ('symbol','pair','quote_currency','market_id'))
           for row in strategies):
        return None
    if strategies and any(any(row.get(key)!=strategies[0].get(key) for key in
            ('strategy_id','name','symbol','pair','quote_currency','market_id','setup_id')) for row in strategies[1:]):
        return None
    bindings=[('setup',sid, target.get('name')),('plan',sid,target.get('name'))]
    for item in evidence:
        row=item.get('data') or {}
        if (item.get('scope')=='read_linked_strategy' and item.get('status')=='completed'
                and isinstance(row,dict) and row.get('setup_id')==sid):
            bindings.extend((label,row.get('strategy_id'),row.get('name')) for label in ('strategie','strategy'))
    for kind,identity,name in bindings:
        if type(identity) is int and identity>0:
            q=re.sub(rf'\b{kind}\s*(?:id\s*|#\s*)?{identity}(?!\d)\b',' __target__ ',q)
        if isinstance(name,str) and name.strip():
            q=re.sub(rf'\b{kind}\s*[‘“"\']?{re.escape(name.casefold())}[’”"\']?(?!\w)',' __target__ ',q)
    q=re.sub(r'\b(?:mijn|je|deze|dit|my|your|this|meine?|deine?)\s+'
             r'(?:(?:opgeslagen|gekozen|huidige|saved|selected|current|gespeicherte?)\s+)?'
             r'(?:koopzone|scorezone|scoreband|plan|setup|strategie|strategy)\b',' __target__ ',q)
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
    asset=str(setups[0].get('symbol') or '').upper();pair=str(setups[0].get('pair') or '')
    meta=DEFAULT_ASSET_CATALOG.get(asset) or {}
    aliases=[asset,pair,*meta.get('aliases',[])]
    for alias in sorted((a for a in aliases if isinstance(a,str) and a),key=len,reverse=True):
        q=re.sub(rf'(?<!\w){re.escape(alias.casefold())}(?!\w)',' __instrument__ ',q)
    q=re.sub(r'\b(?:mijn|je|deze|dit)\s+(?:(?:opgeslagen|gekozen|huidige)\s+)?'
             r'__instrument__\s*[- ]\s*(?:plan|setup)\b', ' __instrument__ __target__ ', q)
    q=re.sub(r'(?<=\d),(?=\d)', '.', q)
    q=' '.join(q.replace(':',' ').replace(',',' ').split())
    if q.count('__target__')!=1:
        return None
    prefix=r'(?:(?:en|dan)\s+)?(?:(?:(?:als|wanneer)\s+(?:de\s+)?(?:beurs|markt)\s+(?:weer\s+)?(?:open\s+is|opent)|na\s+(?:de\s+)?(?:opening|volgende\s+(?:scoremeting|meting|beoordeling)))\s+)?'
    subject=r'(?:(?:de|die|deze|mijn)\s+)?(?:__instrument__\s*[- ]?\s*)?(?:score|benchmark(?:score)?)'
    temporal=r'(?:(?:dan|al|nu|nog|steeds|opnieuw)\s+)*'
    target_ref=r'(?:(?:mijn|je|de|het)\s+)?(?:__instrument__\s*[- ]?\s*)?__target__'
    forms=[rf'(?:voldoet|past)\s+{subject}\s+{temporal}(?:aan|bij)\s+{target_ref}',
           rf'(?:valt|komt|blijft)\s+{subject}\s+{temporal}(?:binnen|in)\s+{target_ref}',
           ]
    forms.append(rf'wat\s+(?:betekent|zegt)\s+{subject}\s+(?:voor|over)\s+{target_ref}(?:\s+en\s+(?:mijn|de)\s+volgende\s+(?:controle|check))?')
    hypothetical=rf'als\s+{subject}\s+(?:(?:later|straks)\s+)?(?P<point>\d+(?:[.,]\d+)?)\s+(?:is|wordt)\s+(?:past|valt|voldoet)\s+(?:die|hij|de\s+score)\s+{temporal}(?:nog\s+)?(?:bij|binnen|aan)\s+{target_ref}'
    if any(re.fullmatch(prefix+form,q,re.I) for form in forms):
        return SavedScoreConditionQuestion()
    numeric = (rf'is\s+{subject}\s+(?:(?P<operator>vanaf|bij|minstens)\s+)?'
               rf'(?P<value>\d+(?:[.,]\d+)?)(?P<higher>\s+of\s+hoger)?\s+'
               rf'(?:genoeg|voldoende)\s+voor\s+{target_ref}')
    if match := re.fullmatch(prefix+numeric,q,re.I):
        value = Decimal(match['value'].replace(',', '.'))
        if not 0 <= value <= 100:
            return None
        if match['operator'] in {'vanaf', 'minstens'} or match['higher']:
            return SavedScoreConditionQuestion(hypothetical_minimum=value)
        return SavedScoreConditionQuestion(hypothetical_score=value)
    if match := re.fullmatch(hypothetical,q,re.I):
        point = Decimal(match['point'].replace(',', '.'))
        if 0 <= point <= 100:
            return SavedScoreConditionQuestion(hypothetical_score=point)
    return None


def saved_score_condition_recovery_subject_matches(question: str, contract: Mapping[str, Any],
                                                   evidence: tuple[dict[str, Any], ...]) -> bool:
    return saved_score_condition_question(question, contract, evidence) is not None


def saved_score_condition_answer_gap(
    *, question: str, answer: str, evidence: tuple[dict[str, Any], ...],
) -> str | None:
    """Use only one consistent completed setup and its current exact score."""
    setups = [item['data'] for item in evidence if item.get('scope')=='read_active_setup'
              and item.get('status')=='completed' and isinstance(item.get('data'),dict)]
    if not setups:
        return None
    keys = ('setup_id','name','symbol','pair','quote_currency','market_id',
            'min_benchmark_score','max_benchmark_score','saved_market_condition')
    if any(any(row.get(key)!=setups[0].get(key) for key in keys) for row in setups[1:]):
        return saved_score_condition_claim_gap(answer,lower=None,upper=None)
    setup=setups[0]
    if type(setup.get('setup_id')) is not int or setup['setup_id']<=0:
        return saved_score_condition_claim_gap(answer,lower=None,upper=None)
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence
    asset = str(setup.get('symbol') or '').upper()
    meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    market = setup.get('market_id')
    pair = str(setup.get('pair') or '').upper()
    crypto = meta.get('asset_class') == 'crypto'
    if (not pair.startswith(asset+'/') or pair.count('/')!=1
            or (crypto and (type(market) is not int or market<=0 or pair.split('/')[1] not in {'EUR','USDT'}))
            or (meta.get('asset_class') in {'stock','etf'} and (market is not None or pair!=asset+'/'+str(meta.get('quote_currency'))))
            or meta.get('asset_class') not in {'crypto','stock','etf'}):
        return None  # Existing identity guards own unbound/invalid instruments.
    scoped = exact_pair_read_evidence(evidence,asset,question)
    if scoped is None:
        return None
    # A legacy stock read may omit a separate quote field: its canonical
    # catalog pair still proves the market quote, never saved price-level units.
    # Any explicitly contradictory field remains a contradiction.
    quote = pair.split('/')[1]
    for item in scoped:
        if item.get('scope') not in {'read_active_setup','read_asset_scores','read_active_asset'} or item.get('status')!='completed':
            continue
        row=item.get('data')
        if (not isinstance(row,dict) or str(row.get('symbol') or '').upper()!=asset
                or row.get('market_id')!=market or type(row.get('market_id')) is bool
                or row.get('quote_currency') not in (None,quote)
                or row.get('pair') not in (None,pair)
                or crypto and row.get('pair')!=pair):
            return None
    trace=({'result':{'results':list(scoped)}},)
    score=verified_coach_benchmark(question,trace)
    # A coherent saved interval remains a fact without a current measurement;
    # current-fit assertions still need the separately verified current score.
    # Linked strategies supply labels only. Amount curves retain their own
    # existing verifier and never waive a separate setup-entry assertion.
    strategies=[item['data'] for item in evidence if item.get('scope')=='read_linked_strategy'
                and item.get('status')=='completed' and isinstance(item.get('data'),dict)
                and item['data'].get('setup_id')==setup['setup_id']
                and type(item['data'].get('strategy_id')) is int
                and all(item['data'].get(key)==setup.get(key) for key in ('symbol','pair','market_id'))]
    condition=setup.get('saved_market_condition') or {}
    no_filter=(isinstance(condition,dict) and condition.get('kind')=='none' and condition.get('effect')=='no_score_filter'
               and all(setup.get(key) is None for key in ('min_benchmark_score','max_benchmark_score',
                   'min_market_score','max_market_score','min_macro_score','max_macro_score',
                   'min_technical_score','max_technical_score')))
    lower,upper=(_saved_score_bound(setup.get(key)) for key in ('min_benchmark_score','max_benchmark_score'))
    if any(setup.get(key) is not None and value is None for key,value in (
        ('min_benchmark_score',lower),('max_benchmark_score',upper))):
        return saved_score_condition_claim_gap(answer,lower=None,upper=None)
    text=answer
    for label in [setup.get('name'),*(row.get('name') for row in strategies)]:
        if isinstance(label,str) and label:
            for left,right in [('‘','’'),('“','”'),('"','"'),("'","'")]:
                text=text.replace(left+label+right,left+'[saved label]'+right)
    return saved_score_condition_claim_gap(text,lower=lower,upper=upper,
        current_score=Decimal(str(score)) if score is not None else None,no_filter=no_filter)

def complete_personal_plan_next_check(
    plan: CoachEvidencePlan, answer: str, *, contract: Mapping[str, Any],
    tool_trace: tuple[dict[str, Any], ...], locale: str,
) -> str:
    """Replace an incomplete answer with a bounded, source-derived coach check.

    Never append to unverified model prose: it may contain a false score,
    position or order claim. Ambiguous source binding leaves the verifier in
    charge of rejecting the answer.
    """
    gap = coach_answer_gap(plan, answer)
    if (gap not in {None, "coach_plan_check_missing"}
            or not plan.personal_plan_advice
            or set(plan.topics) - {"setup", "score", "portfolio"}):
        return answer
    targets = contract.get("targets") or ()
    if len(targets) != 1 or not isinstance(targets[0], dict):
        return answer
    setup_id = targets[0].get("setup_id")
    name = targets[0].get("name")
    if (type(setup_id) is not int or not isinstance(name, str)
            or not name.strip() or len(name) > 100
            or re.search(r"[\x00-\x1f\x7f]", name)):
        return answer
    rows = [item for call in tool_trace
            for item in (call.get("result") or {}).get("results") or []
            if isinstance(item, dict)]
    setups = [item["data"] for item in rows
              if item.get("scope") == "read_active_setup"
              and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    if (len(setups) != 1 or setups[0].get("setup_id") != setup_id
            or setups[0].get("name") != name):
        return answer
    setup = setups[0]
    symbol = str(setup.get("symbol") or "").upper()
    quote = str(setup.get("quote_currency") or "").upper()
    pair = str(setup.get("trading_pair") or setup.get("pair") or "").upper()
    question = str(contract.get("question") or "")
    requested_pairs = {p.upper() for p in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", question, re.I,
    )}
    if (not symbol or not quote or pair != f"{symbol}/{quote}"
            or len(requested_pairs) != 1 or pair not in requested_pairs):
        return answer
    # A portfolio read is required, but an empty or aggregate response cannot
    # establish a position. State that limit rather than inventing exposure.
    portfolios = [item["data"] for item in rows if item.get("scope") == "read_portfolio"
                  and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    if "portfolio" in plan.topics and len(portfolios) != 1:
        return answer
    scores = [item for item in rows if item.get("scope") == "read_asset_scores"
              and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    if len(scores) != 1:
        return answer
    score_row = scores[0]["data"]
    score_pair = str(score_row.get("pair") or score_row.get("trading_pair") or "").upper()
    score_value = score_row.get("benchmark_score")
    lower = _saved_score_bound(setup.get("min_benchmark_score"))
    upper = _saved_score_bound(setup.get("max_benchmark_score")) if setup.get("max_benchmark_score") is not None else None
    if (str(score_row.get("symbol") or "").upper() != symbol
            or str(score_row.get("quote_currency") or "").upper() != quote
            or score_pair and score_pair != pair
            or score_row.get("market_id") != setup.get("market_id")
            or score_row.get("source_status") != "available"
            or not (scores[0].get("as_of") or score_row.get("as_of"))
            or not isinstance(score_value, (int, float)) or isinstance(score_value, bool)
            or not math.isfinite(score_value) or not 0 <= score_value <= 100 or lower is None
            or (setup.get("max_benchmark_score") is not None and upper is None)):
        return answer
    assets = [item["data"] for item in rows if item.get("scope") == "read_active_asset"
              and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    if len(assets) != 1 or str(assets[0].get("symbol") or "").upper() != symbol:
        return answer
    if str(assets[0].get("asset_class") or "").lower() == "crypto":
        if (type(setup.get("market_id")) is not int or setup["market_id"] <= 0
                or score_pair != pair or assets[0].get("market_id") != setup["market_id"]
                or str(assets[0].get("pair") or "").upper() != pair):
            return answer
    elif (str(assets[0].get("asset_class") or "").lower() not in {"etf", "stock"}
          or setup.get("market_id") is not None
          or str(assets[0].get("quote_currency") or "").upper() != quote):
        return answer
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language != "nl":
        return answer
    if re.search(r"\b(?:risicostijl|risicoprofiel)\b", question, re.I):
        profile_rows = [item["data"] for item in rows if item.get("scope") == "read_profile"
                        and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
        if len(profile_rows) != 1 or profile_rows[0].get("has_profile") is not True:
            return answer
        risks = (profile_rows[0].get("trader_profile") or {}).get("risk_profiles") or []
        risk_labels = {"conservative": "voorzichtig", "balanced": "gebalanceerd",
                       "aggressive": "offensief"}
        if not isinstance(risks, list) or not risks or any(r not in risk_labels for r in risks):
            return answer
        risk_text = f" Je opgeslagen risicoprofiel is {', '.join(risk_labels[r] for r in risks)}."
    else:
        risk_text = ""
    score = Decimal(str(score_value))
    normalized_answer = re.sub(r"(?<=\d),(?=\d)", ".", answer)
    relation_check = (r"\bonder\b.*\b(?:ondergrens|grens)\b" if score < lower else
                      r"\bboven\b.*\b(?:bovengrens|grens)\b" if upper is not None and score > upper else
                      r"\b(?:boven|bereikt|voldoet)\b.*\b(?:ondergrens|grens)\b")
    boundary = upper if upper is not None and score > upper else lower
    condition_gap = saved_score_condition_claim_gap(
        answer, lower=lower, upper=upper, current_score=score,
    )
    if condition_gap and not saved_score_condition_recovery_subject_matches(
        question, contract, tuple(rows),
    ):
        return answer  # Final verification asks for the unresolved subject.
    # Keep useful model coaching when its check is tied to this verified
    # plan and its numeric boundary. Bare 'check the score/position' cannot
    # satisfy that condition. The normal verifier still checks other claims.
    if (gap is None and saved_score_condition_claim_gap(answer, lower=lower, upper=upper, current_score=score) is None
            and name.casefold() in answer.casefold()) and re.search(
        rf"(?<![\d.]){re.escape(format(score.normalize(), 'f'))}(?!\d|[.,]\d)", normalized_answer,
    ) and any(
        re.search(r"\b(?:controleer|bekijk|vergelijk|toets|herbeoordeel)\b", sentence, re.I)
        and re.search(r"\b(?:score|grens|band|voorwaard)\w*\b", sentence, re.I)
        and re.search(relation_check, sentence, re.I)
        and re.search(rf"(?<![\d.]){re.escape(format(boundary.normalize(), 'f'))}(?!\d|[.,]\d)", sentence)
        for sentence in re.split(r"(?<!\d)[.!?\n]|[.!?\n](?!\d)", normalized_answer)
    ):
        return answer
    relation = (f"onder je opgeslagen ondergrens van {lower:g}" if score < lower else
                f"boven je opgeslagen bovengrens van {upper:g}" if upper is not None and score > upper else
                "binnen je opgeslagen scoreband" if upper is not None else
                f"op of boven je opgeslagen ondergrens van {lower:g}")
    source_moment = str(scores[0].get("as_of") or score_row.get("as_of"))
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)?", source_moment):
        return answer
    indicator_moment = score_row.get("oldest_indicator_source_observed_at")
    if indicator_moment is not None and not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)?",
        str(indicator_moment),
    ):
        return answer
    moment_text = (f"scoremoment {source_moment}; oudste indicatorbron {indicator_moment}"
                   if indicator_moment else f"scoremoment {source_moment}")
    portfolio_text = (" Je portefeuille is gelezen, maar daarmee is de door jou genoemde "
                      f"{pair}-positie niet vastgesteld." if "portfolio" in plan.topics else "")
    return (f"Voor je opgeslagen plan ‘{name}’ ({pair}) is de laatst beschikbare "
            f"benchmarkscore {score:g} ({moment_text}); die ligt {relation}."
            f"{risk_text}{portfolio_text} "
            "Controleer bij de volgende scoremeting of de score aan je opgeslagen grens voldoet "
            "en controleer de positie in je portefeuille voordat je iets wijzigt.")


def verified_ambiguous_plan_answer(
    plan: CoachEvidencePlan, message: str, *, tool_trace: tuple[dict[str, Any], ...],
    locale: str,
) -> str | None:
    """Ask which saved plan is meant when a portfolio question names only its asset."""
    if (not plan.personal_plan_advice or "portfolio" not in plan.topics
            or str(locale).split("-", 1)[0].lower() != "nl"):
        return None
    symbols = {symbol.upper() for symbol in mentioned_catalog_symbols(message)}
    if len(symbols) != 1:
        return None
    symbol = next(iter(symbols))
    named_pairs = {match.upper() for match in re.findall(
        r"\b[A-Z]{2,10}/(?:EUR|USDT|USD)\b", message, re.I,
    )}
    if len(named_pairs) > 1:
        return None
    pair = next(iter(named_pairs)) if named_pairs else None
    primary = [call for call in tool_trace
               if call.get("name") == "get_active_plan_and_strategy"
               and str((call.get("arguments") or call.get("inputs") or {}).get("asset")
                       or symbol).upper().split("/", 1)[0] == symbol
               and (call.get("arguments") or call.get("inputs") or {}).get("timeframe") in (None, "")
               and not {"setup_id", "setup_ids", "setup_name"}.intersection(
                   (call.get("arguments") or call.get("inputs") or {}).keys())
               and (not pair or str((call.get("arguments") or call.get("inputs") or {}).get(
                   "quote_currency") or pair.split("/", 1)[1]).upper() == pair.split("/", 1)[1])]
    assets = _distinct_equal_evidence([
        item["data"] for call in primary
        for item in (call.get("result") or {}).get("results") or []
        if isinstance(item, dict) and item.get("scope") == "read_active_asset"
        and item.get("status") == "completed" and isinstance(item.get("data"), dict)
    ])
    inventories = _distinct_equal_evidence([
        item["data"] for call in primary
        for item in (call.get("result") or {}).get("results") or []
        if isinstance(item, dict) and item.get("scope") == "read_saved_setup_inventory"
        and item.get("status") == "completed" and isinstance(item.get("data"), dict)
    ])
    if len(assets) != 1 or len(inventories) != 1:
        return None
    asset, inventory = assets[0], inventories[0]
    asset_class = str(asset.get("asset_class") or "").lower()
    quote = str(asset.get("quote_currency") or "").upper()
    if any(str((call.get("arguments") or call.get("inputs") or {}).get("quote_currency")
               or quote).upper() != quote for call in primary):
        return None
    if (str(asset.get("symbol") or "").upper() != symbol
            or asset_class not in {"crypto", "stock", "etf"}
            or not quote or inventory.get("complete") is not True
            or inventory.get("asset_filter") != symbol
            or inventory.get("timeframe_filter") is not None
            or not isinstance(inventory.get("setups"), list)):
        return None
    if asset_class == "crypto" and (
            pair != f"{symbol}/{quote}" or type(asset.get("market_id")) is not int
            or str(asset.get("pair") or "").upper() != pair):
        return None
    matches = []
    for row in inventory["setups"]:
        if not isinstance(row, dict) or type(row.get("setup_id")) is not int:
            return None
        if str(row.get("symbol") or "").upper() != symbol:
            continue
        if str(row.get("quote_currency") or "").upper() != quote:
            continue
        if asset_class == "crypto" and row.get("market_id") != asset.get("market_id"):
            continue
        if asset_class in {"stock", "etf"} and (
                row.get("market_id") is not None
                or row.get("pair") != f"{symbol}/{quote}"):
            return None
        matches.append(row)
    if len({row["setup_id"] for row in matches}) < 2:
        return None
    if explicitly_named_setup(message, matches):
        return None
    names = []
    for row in matches:
        name = row.get("name")
        if not isinstance(name, str) or not name.strip():
            return None
        safe_name = safe_setup_choice_name(name)
        if safe_name not in names:
            names.append(safe_name)
    if len(names) < 2:
        return None
    portfolio_totals = _distinct_equal_evidence([
        _verified_paper_portfolio_total(item["data"])
        for call in primary for item in (call.get("result") or {}).get("results") or []
        if isinstance(item, dict) and item.get("scope") == "read_portfolio"
        and item.get("status") == "completed" and item.get("asset") is None
        and isinstance(item.get("data"), dict)
    ])
    portfolio_sentence = (portfolio_totals[0] if len(portfolio_totals) == 1
                          and portfolio_totals[0] else
                          "Ik kan je totale Paper-kas en posities hier niet betrouwbaar vaststellen.")
    instrument = pair or symbol
    choices = ", ".join(names[:3])
    if len(names) > 3:
        choices += f" en {len(names) - 3} andere"
    return (f"{portfolio_sentence} Voor {instrument} heb je meerdere opgeslagen setups: "
            f"{choices}. Kies welke setup je met je portefeuille wilt vergelijken; "
            "dan controleer ik de voorwaarden ervan.")


def verified_missing_plan_answer(
    plan: CoachEvidencePlan, message: str, *,
    tool_trace: tuple[dict[str, Any], ...], locale: str,
    user_time_zone: str | None = None,
) -> str | None:
    """Explain a missing exact plan only from a complete owner setup inventory.

    A failed active-setup lookup does not prove absence: another setup for the
    same asset or another crypto quote may still exist.
    """
    if not plan.personal_plan_advice or set(plan.topics) - {"profile", "setup", "score", "quote", "portfolio"}:
        return None
    pairs = set(re.findall(r"\b([A-Z]{2,10})/(EUR|USDT)\b", message, re.I))
    if len(pairs) > 1:
        return None
    named_pair = next(iter(pairs), None)
    named_symbols = mentioned_catalog_symbols(message)
    if len(named_symbols) != 1:
        return None
    requested_symbol = next(iter(named_symbols))
    primary_calls = [call for call in tool_trace
                     if call.get("name") == "get_active_plan_and_strategy"]
    candidate_calls = [call for call in (primary_calls or list(tool_trace))
                       if str((call.get("arguments") or call.get("inputs") or {}).get("asset")
                              or requested_symbol).upper().split("/", 1)[0] == requested_symbol]
    assets = _distinct_equal_evidence([item["data"] for call in candidate_calls
              for item in (call.get("result") or {}).get("results") or []
              if isinstance(item, dict) and item.get("scope") == "read_active_asset"
              and item.get("status") == "completed" and isinstance(item.get("data"), dict)])
    if len(assets) != 1:
        return None
    asset = assets[0]
    symbol = str(asset.get("symbol") or "").upper()
    asset_class = str(asset.get("asset_class") or "").lower()
    quote = str(asset.get("quote_currency") or "").upper()
    if symbol != requested_symbol or asset_class not in {"crypto", "stock", "etf"}:
        return None
    # Extra model tool calls can select an unrelated workspace asset or an
    # invalid quote (for example SPY/EUR). Only the primary, exact asset read
    # can establish plan absence and its associated facts.
    subject_calls = [call for call in candidate_calls
                     if str((call.get("arguments") or call.get("inputs") or {}).get("asset")
                            or symbol).upper().partition("/")[2] in ("", quote)
                     if str((call.get("arguments") or call.get("inputs") or {}).get("quote_currency")
                            or quote).upper() == quote
                     and (call.get("arguments") or call.get("inputs") or {}).get("timeframe") in (None, "")
                     and "setup_ids" not in (call.get("arguments") or call.get("inputs") or {})]
    rows = _distinct_equal_evidence([item["data"]
            for call in subject_calls
            for item in (call.get("result") or {}).get("results") or []
            if isinstance(item, dict) and item.get("scope") == "read_saved_setup_inventory"
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)])
    if len(rows) != 1:
        return None
    inventory = rows[0]
    if inventory.get("complete") is not True:
        return None
    if named_pair:
        if asset_class != "crypto" or (symbol, quote) != tuple(value.upper() for value in named_pair):
            return None
        if str(asset.get("pair") or "").upper() != f"{symbol}/{quote}" or type(asset.get("market_id")) is not int:
            return None
    elif asset_class == "crypto":
        # A base-asset name alone never selects EUR over USDT.
        return None
    if (inventory.get("asset_filter") != symbol
            or inventory.get("timeframe_filter") is not None
            or not isinstance(inventory.get("setups"), list)):
        return None
    legacy_pair_unknown = False
    for setup in inventory["setups"]:
        if not isinstance(setup, dict) or type(setup.get("setup_id")) is not int:
            return None
        if str(setup.get("symbol") or "").upper() != symbol:
            continue
        if asset_class == "crypto":
            if setup.get("market_id") is None or not setup.get("quote_currency"):
                legacy_pair_unknown = True
                continue  # never claim pair absence from an asset-wide row
            if (setup.get("market_id") == asset.get("market_id")
                    and str(setup.get("quote_currency") or "").upper() == quote):
                return None
        else:
            # A catalog stock/ETF has one quote. Any saved row for that
            # symbol, even a malformed legacy row, disproves safe absence.
            return None
    instrument = (f"{symbol}/{quote}" if asset_class == "crypto" or
                  re.search(rf"\b{re.escape(symbol)}/{re.escape(quote)}\b", message, re.I)
                  else symbol)
    language = str(locale or "nl").split("-", 1)[0].lower()
    opening = {
        "nl": (f"Er is een opgeslagen {symbol}-setup zonder vastgelegd handelspaar. "
               f"Ik kan daardoor niet vaststellen of die bij {instrument} hoort."
               if legacy_pair_unknown else f"Voor {instrument} heb je nog geen opgeslagen setup."),
        "en": (f"You have a saved {symbol} setup without a recorded trading pair. "
               f"I cannot verify whether it belongs to {instrument}. Check its trading pair first."
               if legacy_pair_unknown else
               f"You have no saved setup for {instrument} yet. First choose the kind of plan you want, such as a swing setup or Smart DCA; then I can help work out its conditions."),
        "de": (f"Du hast ein gespeichertes {symbol}-Setup ohne Handelspaar. "
               f"Ich kann nicht prüfen, ob es zu {instrument} gehört. Prüfe zuerst das Handelspaar."
               if legacy_pair_unknown else
               f"Für {instrument} hast du noch kein gespeichertes Setup. Wähle zuerst die Art des Plans, etwa ein Swing-Setup oder Smart DCA; danach können wir die Bedingungen ausarbeiten."),
    }.get(language, f"Voor {instrument} heb je nog geen opgeslagen setup. Kies eerst welk soort plan je wilt maken.")
    if language != "nl":
        return opening if set(plan.topics) == {"setup"} else None
    facts: list[str] = []
    profile_styles: list[str] = []
    if "profile" in plan.topics:
        profiles = _distinct_equal_evidence([item["data"] for call in subject_calls
                    for item in (call.get("result") or {}).get("results") or []
                    if isinstance(item, dict) and item.get("scope") == "read_profile"
                    and item.get("status") == "completed" and isinstance(item.get("data"), dict)])
        if len(profiles) != 1:
            return None
        profile = profiles[0].get("trader_profile")
        if profiles[0].get("has_profile") is True and isinstance(profile, dict):
            styles = profile.get("trader_types", [])
            risks = profile.get("risk_profiles", [])
            if not isinstance(styles, list) or not isinstance(risks, list) or any(
                not isinstance(value, str) for value in (*styles, *risks)
            ):
                return None
            profile_facts = []
            if styles:
                profile_styles = styles
                profile_facts.append("handelsstijl " + ", ".join(_NL_VALUES.get(value, value) for value in styles))
            if risks:
                profile_facts.append("risico " + ", ".join(_NL_VALUES.get(value, value) for value in risks))
            if profile_facts:
                facts.append("Je opgeslagen profiel noemt " + " en ".join(profile_facts) + ".")
        else:
            facts.append("Je hebt nog geen bevestigde handelsstijl in je profiel staan.")
    if "score" in plan.topics:
        score_rows = _distinct_equal_evidence([item for call in subject_calls
                      for item in (call.get("result") or {}).get("results") or []
                      if isinstance(item, dict) and item.get("scope") == "read_asset_scores"
                      and (item.get("status") != "completed"
                           or isinstance(item.get("data"), dict)
                    and str(item["data"].get("symbol") or "").upper() == symbol)])
        if len(score_rows) != 1:
            return None
        score_data = score_rows[0].get("data") or {}
        score_available = score_data.get("source_status") == "available"
        score_quote = str(score_data.get("quote_currency") or "").upper()
        if (asset_class == "crypto" and (
                score_data.get("market_id") != asset.get("market_id")
                or str(score_data.get("pair") or "").upper() != instrument
                or score_quote != quote)
                or asset_class != "crypto" and (
                    score_quote not in ("", quote) or score_available and score_quote != quote)):
            return None
        score = score_data.get("benchmark_score")
        if (score_available and isinstance(score, (int, float))
                and not isinstance(score, bool) and math.isfinite(score)
                and (score_rows[0].get("as_of") or score_data.get("as_of"))):
            facts.append(f"De laatst beschikbare benchmarkscore is {float(score):g}/100. "
                         + ("Welke opgeslagen scoregrens bij dit paar hoort, kan ik pas na controle van het handelspaar vaststellen."
                            if legacy_pair_unknown else
                            "Er is nog geen opgeslagen scoregrens om die mee te vergelijken."))
        else:
            facts.append("Ik kan de benchmark nu niet betrouwbaar vaststellen; " +
                         ("ook de bijbehorende opgeslagen scoregrens is door het onbekende handelspaar niet vast te stellen."
                          if legacy_pair_unknown else
                          "er is ook nog geen opgeslagen scoregrens."))
    if "quote" in plan.topics:
        quote_rows = _distinct_equal_evidence([item["data"] for call in subject_calls
                      for item in (call.get("result") or {}).get("results") or []
                      if isinstance(item, dict) and item.get("scope") == "read_market_snapshot"
                      and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                      and str(item["data"].get("symbol") or "").upper() == symbol])
        if len(quote_rows) != 1:
            return None
        market = quote_rows[0]
        price = market.get("price")
        moment = _source_moment(market.get("source_observed_at_utc") or market.get("source_observed_at"), user_time_zone)
        if (str(market.get("quote_currency") or "").upper() != quote
                or not isinstance(price, (int, float)) or isinstance(price, bool)
                or not math.isfinite(price) or not moment
                or asset_class == "crypto" and (market.get("market_id") != asset.get("market_id")
                    or str(market.get("pair") or "").upper() != instrument)):
            return None
        facts.append(f"De laatst bekende koers is {float(price):g} {quote} (bronmoment {moment}).")
    if "portfolio" in plan.topics:
        portfolios = _distinct_equal_evidence([item["data"] for call in subject_calls
                     for item in (call.get("result") or {}).get("results") or []
                     if isinstance(item, dict) and item.get("scope") == "read_portfolio"
                     and item.get("status") == "completed" and isinstance(item.get("data"), dict)])
        if len(portfolios) != 1 or not isinstance(portfolios[0].get("bots"), list):
            return None
        portfolio = portfolios[0]
        bots = [bot for bot in portfolio["bots"] if isinstance(bot, dict)
                and bot.get("is_live") is False
                and str(bot.get("symbol") or "").upper().split("/", 1)[0] == symbol]
        summary = _verified_paper_portfolio_total(portfolio)
        if summary:
            facts.append(summary)
        else:
            facts.append("De gelezen botgegevens geven geen betrouwbare totale kas en positiewaarde voor je portefeuille.")
        if bots:
            facts.append(f"Voor {symbol} staan {len(bots)} Paper-bots in dit overzicht; controleer de positie en limiet bij de botdetails.")
        else:
            facts.append(f"Voor {symbol} staat hier geen Paper-botpositie; handmatige of brokerposities vallen buiten deze bron.")
    if re.search(r"\brisicostijl\b", message, re.I):
        profile_rows = _distinct_equal_evidence([item["data"] for call in subject_calls
                        for item in (call.get("result") or {}).get("results") or []
                        if isinstance(item, dict) and item.get("scope") == "read_profile"
                        and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                        and item["data"].get("has_profile") is True])
        risks = (profile_rows[0].get("trader_profile") or {}).get("risk_profiles") if len(profile_rows) == 1 else None
        labels = {"conservative": "voorzichtig", "balanced": "gebalanceerd", "aggressive": "offensief"}
        if not isinstance(risks, list) or not risks or any(risk not in labels for risk in risks):
            return None
        facts.append("Je opgeslagen risicostijl is " + ", ".join(labels[risk] for risk in risks) + ".")
    next_step = ("Controleer eerst welk handelspaar bij je bestaande setup hoort."
                 if legacy_pair_unknown else
                 f"Wil je voor {instrument} eerst een swing-setup uitwerken? Dan toetsen we de voorwaarden aan je risicostijl."
                 if "swing_trader" in profile_styles else
                 f"Wil je voor {instrument} eerst een DCA-setup uitwerken? Dan toetsen we de voorwaarden aan je risicostijl."
                 if "dca_investor" in profile_styles else
                 "Kies als volgende stap welk soort setup je wilt uitwerken, bijvoorbeeld een swing-setup of Smart DCA.")
    return " ".join((opening, *facts, next_step))


def complete_verified_plan_check(
    plan: CoachEvidencePlan, answer: str, *,
    contract: Mapping[str, Any], tool_trace: tuple[dict[str, Any], ...], locale: str,
) -> str:
    """Use a factual short answer if the model omitted the requested plan check.

    Replacing the whole answer avoids appending a correct fact to a conflicting
    model claim. Only the single owner-bound setup and exact score source qualify.
    """
    if not plan.personal_plan_advice or set(plan.topics) - {"setup", "score"}:
        return answer
    targets = contract.get("targets") or ()
    if len(targets) != 1 or not isinstance(targets[0], dict):
        return answer
    setup_id = targets[0].get("setup_id")
    raw_name = targets[0].get("name")
    if type(setup_id) is not int or not isinstance(raw_name, str):
        return answer
    name = re.sub(r"[\x00-\x1f\x7f]+", " ", raw_name).strip()
    if not name or name != raw_name.strip():
        return answer
    # A model can mention the plan name and still say it cannot read the
    # verified score band. For this narrow question render the checked facts.
    setups = [item["data"] for call in tool_trace
              for item in (call.get("result") or {}).get("results") or []
              if isinstance(item, dict) and item.get("scope") == "read_active_setup"
              and item.get("status") == "completed" and isinstance(item.get("data"), dict)
              and item["data"].get("setup_id") == setup_id]
    # A named plan may be in inventory while the active read selected another
    # setup. Compare every owner-bound row with this ID; conflicting snapshots
    # must not attach one plan's score band to another plan's name.
    setups.extend(
        row for call in tool_trace
        for item in (call.get("result") or {}).get("results") or []
        if isinstance(item, dict) and item.get("scope") == "read_saved_setup_inventory"
        and item.get("status") == "completed" and isinstance(item.get("data"), dict)
        for row in item["data"].get("setups") or []
        if isinstance(row, dict) and row.get("setup_id") == setup_id
    )
    if not setups or any(row.get("name") != name for row in setups):
        return answer
    setup: dict[str, Any] = {}
    for row in setups:
        if row.get("trading_pair") and row.get("pair") and row["trading_pair"] != row["pair"]:
            return answer
        normalized = dict(row)
        if row.get("trading_pair"):
            normalized["pair"] = row["trading_pair"]
        for key in ("symbol", "quote_currency", "market_id", "pair",
                    "min_benchmark_score", "max_benchmark_score"):
            if key in normalized and key in setup:
                if key in {"min_benchmark_score", "max_benchmark_score"}:
                    left, right = setup[key], normalized[key]
                    if left is None or right is None:
                        if left is not right:
                            return answer
                    elif (_saved_score_bound(left) is None
                          or _saved_score_bound(right) is None
                          or _saved_score_bound(left) != _saved_score_bound(right)):
                        return answer
                elif normalized[key] != setup[key]:
                    return answer
        for key, value in normalized.items():
            if key not in setup or setup[key] is None:
                setup[key] = value
    question = str(contract.get("question") or "")
    if not _NARROW_PLAN_CHECK_QUESTION.fullmatch(question.strip()):
        # A broader personal-context answer can contain exposure, lessons or
        # profile facts this narrow renderer cannot reconstruct safely.
        return answer
    if re.search(r"\b(?:profiel|portefeuille|portfolio|cash|kas|lessen?|doelen?)\b", question, re.I):
        return answer
    symbol = str(setup.get("symbol") or "").upper()
    quote = str(setup.get("quote_currency") or "").upper()
    pair = str(setup.get("trading_pair") or setup.get("pair") or "").upper()
    if not pair and symbol and quote:
        pair = f"{symbol}/{quote}"
    if not symbol or not quote or pair != f"{symbol}/{quote}":
        return answer
    setup_market_id = setup.get("market_id")
    asset_rows = [item["data"] for call in tool_trace
                  for item in (call.get("result") or {}).get("results") or []
                  if isinstance(item, dict) and item.get("scope") == "read_active_asset"
                  and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                  and str(item["data"].get("symbol") or "").upper() == symbol]
    if not asset_rows or any(row != asset_rows[0] for row in asset_rows[1:]):
        return answer
    asset_class = str(asset_rows[0].get("asset_class") or "").lower()
    if asset_class not in {"crypto", "stock", "etf"}:
        return answer
    market_bound = asset_class == "crypto"
    if market_bound and (type(setup_market_id) is not int or setup_market_id <= 0
                         or asset_rows[0].get("market_id") != setup_market_id
                         or str(asset_rows[0].get("pair") or "").upper() != pair):
        return answer
    if not market_bound and (setup_market_id is not None
                             or str(asset_rows[0].get("quote_currency") or "").upper() != quote):
        return answer
    scores = set()
    for call in tool_trace:
        selector_quote = str((call.get("inputs") or {}).get("quote_currency") or "").upper()
        for item in (call.get("result") or {}).get("results") or []:
            if (not isinstance(item, dict) or item.get("scope") != "read_asset_scores"
                    or item.get("status") != "completed" or not isinstance(item.get("data"), dict)):
                continue
            data = item["data"]
            typed_pair = str(data.get("pair") or data.get("trading_pair") or "").upper()
            typed_quote = str(data.get("quote_currency") or "").upper()
            score_market_id = data.get("market_id")
            if (str(data.get("symbol") or "").upper() != symbol
                    or selector_quote and selector_quote != quote
                    or typed_pair and typed_pair != pair
                    or typed_quote and typed_quote != quote
                    or market_bound and (score_market_id != setup_market_id
                                           or typed_pair != pair or typed_quote != quote)
                    or not market_bound and score_market_id is not None
                    or data.get("source_status") != "available"
                    or not (item.get("as_of") or data.get("as_of"))):
                continue
            value = data.get("benchmark_score")
            if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value):
                scores.add((float(value), str(item.get("as_of") or data.get("as_of"))))
    language = str(locale or "nl").split("-", 1)[0].lower()
    language = language if language in {"nl", "en", "de"} else "nl"
    risk_rows = _distinct_equal_evidence([item["data"] for call in tool_trace
                 for item in (call.get("result") or {}).get("results") or []
                 if isinstance(item, dict) and item.get("scope") == "read_profile"
                 and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                 and item["data"].get("has_profile") is True])
    raw_risks = ((risk_rows[0].get("trader_profile") or {}).get("risk_profiles")
                 if len(risk_rows) == 1 else None)
    risk_styles = (raw_risks if isinstance(raw_risks, list) and raw_risks
                   and all(isinstance(value, str) for value in raw_risks) else [])
    risk_labels = {
        "conservative": {"nl": "voorzichtig", "en": "conservative", "de": "vorsichtig"},
        "balanced": {"nl": "gebalanceerd", "en": "balanced", "de": "ausgewogen"},
        "aggressive": {"nl": "offensief", "en": "aggressive", "de": "offensiv"},
    }
    risk_requested = bool(re.search(r"\b(?:risicostijl|risk\s+style|risikostil)\b", question, re.I))
    if risk_requested and (not risk_styles or any(value not in risk_labels for value in risk_styles)):
        return answer
    profile_sentence = (
        {
            "nl": f"Je opgeslagen risicoprofiel noemt {', '.join(risk_labels[value]['nl'] for value in risk_styles)}.",
            "en": f"Your saved risk profile includes {', '.join(risk_labels[value]['en'] for value in risk_styles)}.",
            "de": f"Dein gespeichertes Risikoprofil nennt {', '.join(risk_labels[value]['de'] for value in risk_styles)}.",
        }[language] if risk_styles and all(value in risk_labels for value in risk_styles) else ""
    )
    strategy_requested = bool(re.search(r"\b(?:strateg\w*|strategy|strategie)\b", question, re.I))
    strategies = [item["data"] for call in tool_trace
                  for item in (call.get("result") or {}).get("results") or []
                  if isinstance(item, dict) and item.get("scope") == "read_linked_strategy"
                  and item.get("status") == "completed" and isinstance(item.get("data"), dict)
                  and item["data"].get("setup_id") == setup_id]
    if strategy_requested and (not strategies or any(row != strategies[0] for row in strategies[1:])):
        return answer
    strategy_name = str(strategies[0].get("name") or "").strip() if strategies else ""
    if strategy_requested and (not strategy_name or re.search(r"[\x00-\x1f\x7f]", strategy_name)):
        return answer
    strategy_sentence = (
        {"nl": f"Gekoppelde strategie: {strategy_name}.",
         "en": f"Linked strategy: {strategy_name}.",
         "de": f"Verknüpfte Strategie: {strategy_name}."}[language]
        if strategy_requested else ""
    )
    context = " ".join(part for part in (profile_sentence, strategy_sentence) if part)
    if len(scores) != 1:
        missing = {
            "nl": f"Voor je opgeslagen setup {name} ({pair}) kan ik de score nu niet aan dit handelspaar koppelen. Controleer eerst of de benchmark voor {pair} beschikbaar is.",
            "en": f"For your saved setup {name} ({pair}), I cannot verify a score for this market now. Check whether the benchmark for {pair} is available.",
            "de": f"Für dein gespeichertes Setup {name} ({pair}) kann ich derzeit keinen Score für diesen Markt bestätigen. Prüfe zuerst, ob die Benchmark für {pair} verfügbar ist.",
        }[language]
        return " ".join(part for part in (missing, context) if part)
    score = Decimal(str(next(iter(scores))[0]))
    lower = _saved_score_bound(setup.get("min_benchmark_score"))
    upper_raw = setup.get("max_benchmark_score")
    upper = _saved_score_bound(upper_raw) if upper_raw is not None else None
    if lower is None or upper_raw is not None and upper is None:
        return answer
    if score < lower:
        conclusion = {
            "nl": f"Dat ligt onder je opgeslagen ondergrens van {lower:g}. Controleer bij de volgende scoremeting of die grens is bereikt.",
            "en": f"That is below your saved lower bound of {lower:g}. Check at the next score update whether it has been reached.",
            "de": f"Das liegt unter deiner gespeicherten Untergrenze von {lower:g}. Prüfe beim nächsten Score-Update, ob diese Grenze erreicht ist.",
        }
    elif upper is not None and score > upper:
        conclusion = {
            "nl": f"Dat ligt boven je opgeslagen bovengrens van {upper:g}. Controleer bij de volgende scoremeting of de score weer binnen de band valt.",
            "en": f"That is above your saved upper bound of {upper:g}. Check at the next score update whether it returns to the band.",
            "de": f"Das liegt über deiner gespeicherten Obergrenze von {upper:g}. Prüfe beim nächsten Score-Update, ob der Wert wieder im Bereich liegt.",
        }
    else:
        conclusion = {
            "nl": "Dat voldoet aan de opgeslagen scoregrens. Controleer bij de volgende scoremeting of dit nog zo is.",
            "en": "That meets the saved score condition. Check at the next score update whether it still does.",
            "de": "Das erfüllt die gespeicherte Score-Bedingung. Prüfe beim nächsten Score-Update, ob das weiterhin gilt.",
        }
    score_day = next(iter(scores))[1]
    source_day = score_day[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}(?:T[^\s]+)?", score_day) else None
    source_note = ({"nl": f" (scorebron {source_day})", "en": f" (score date {source_day})",
                    "de": f" (Score-Datum {source_day})"}[language] if source_day else "")
    opening = {
        "nl": f"Voor je opgeslagen setup {name} ({pair}) is de laatst beschikbare benchmarkscore {score:g}{source_note}.",
        "en": f"For your saved setup {name} ({pair}), the latest available benchmark score is {score:g}{source_note}.",
        "de": f"Für dein gespeichertes Setup {name} ({pair}) liegt der zuletzt verfügbare Benchmark-Score bei {score:g}{source_note}.",
    }
    return " ".join(part for part in (opening[language], context, conclusion[language]) if part)


def verified_coach_benchmark(message: str, tool_trace: tuple[dict[str, Any], ...]) -> float | None:
    """One current benchmark on one proven saved instrument, never base-only."""
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
    rows = [row for call in tool_trace for row in (call.get("result") or {}).get("results") or []
            if isinstance(row, dict) and row.get("status") == "completed" and isinstance(row.get("data"), dict)]
    setups = [row["data"] for row in rows if row.get("scope") == "read_active_setup"]
    identities = {(row.get("setup_id"), row.get("name"), row.get("symbol"), row.get("pair"),
                   row.get("market_id"), row.get("timeframe"),
                   _saved_score_bound(row.get("min_benchmark_score")),
                   _saved_score_bound(row.get("max_benchmark_score"))) for row in setups}
    if not setups or len(identities) != 1:
        return None
    setup = setups[-1]
    symbol = str(setup.get("symbol") or "").upper()
    pair = str(setup.get("pair") or "").upper()
    market = setup.get("market_id")
    catalog = DEFAULT_ASSET_CATALOG.get(symbol) or {}
    if catalog.get("asset_class") == "crypto":
        if type(market) is not int or market <= 0:
            return None
    elif catalog.get("asset_class") in {"stock", "etf"}:
        if market is not None or pair != f"{symbol}/{catalog.get('quote_currency')}":
            return None
    else:
        return None
    written = {"/".join(value) for value in positive_trading_pair_mentions(message)}
    raw_written = bool(re.search(r"\b[A-Z][A-Z0-9]*/[A-Z]+\b", message, re.I))
    if not pair.startswith(symbol + "/") or (raw_written and written != {pair}):
        return None
    scores = set()
    for row in rows:
        data = row["data"]
        value = data.get("benchmark_score")
        source_pair = str(data.get("pair") or "").upper()
        if (catalog.get("asset_class") in {"stock", "etf"} and data.get("pair") is None
                and data.get("quote_currency") == catalog.get("quote_currency")):
            source_pair = f"{data.get('symbol')}/{data.get('quote_currency')}".upper()
        if (row.get("scope") == "read_asset_scores" and data.get("source_status") == "available"
                and source_pair == pair and data.get("market_id") == market
                and str(data.get("symbol") or "").upper() == symbol
                and isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value) and 0 <= value <= 100):
            scores.add(float(value))
    return next(iter(scores)) if len(scores) == 1 else None

def _ordinary_current_request_consumed(text: str, aliases: str, *, continued: bool) -> bool:
    """Consume the whole bounded request, including every extra clause.

    This grants only typed answer recovery. Unknown wording/labels belong to
    the ordinary resolver; absence of a forbidden word is never identity proof.
    """
    subject = r"(?:mijn\s+)?__cfo_subject__"
    score = rf"(?:(?:de|mijn)\s+)?(?:(?:actuele|huidige|gelezen|laatst\s+beschikbare)\s+)?(?:(?:{aliases})[-\s]+)?(?:benchmark(?:score)?|score)"
    sources = r"(?:(?:mijn|de|het)\s+)?(?:score|benchmark|botbesluit|profiel|handelsstijl|Paper[-\s]?positie)"
    reading = rf"(?:gebruik|lees|betrek)\s+{sources}(?:\s+en\s+{sources})*"
    forms = [
        rf"wat\s+zou\s+(?:jij|je)\s+(?:nu\s+)?doen\s+met\s+{subject}",
        rf"wat\s+betekent\s+(?:{score}|{subject})\s+voor\s+{subject}",
        rf"(?:en\s+)?wat\s+betekent\s+(?:dit|dat)\s+voor\s+{subject}",
        rf"past\s+{score}\s+(?:nu\s+)?bij\s+{subject}",
        rf"waarom\s+(?:kocht|koopt)\s+{subject}\s+niet",
        rf"{subject}\s+(?:heeft\s+(?:weer\s+)?niets\s+gekocht|(?:kocht|koopt)\s+niet)",
        rf"(?:{aliases})\s+(?:is|staat)\s+(?:(?:vandaag|nu)\s+)?(?:goedkoper|duurder|lager|hoger),\s*maar\s+{subject}\s+(?:kocht|koopt)\s+niet",
        r"zou\s+(?:jij|je)\s+(?:nu\s+)?handmatig\s+(?:instappen|bijkopen)\s+of\s+wachten",
        rf"(?:en\s+)?wat\s+moet\s+ik\s+met\s+{subject}\s+doen",
        r"is\s+dat\s+(?:nu\s+)?verstandig\s+voor\s+mij",
        rf"(?:ik\s+bedoel|ik\s+heb\s+het\s+over|het\s+gaat\s+om)\s+{subject}",
        rf"(?:met\s+)?{subject}\s+bedoel\s+ik",
        reading,
        r"lees\s+alleen",
    ]
    if continued:
        forms.extend([
            r"waarom\s+gebruikt\s+(?:hij|die|de\s+bot)\s+niet\s+(?:die|de|mijn)\s+andere\s+scoreband",
            r"waarom\s+past\s+(?:dat|dit)\s+bij\s+mijn\s+(?:(?:voorzichtige|bevestigde|opgeslagen)\s+)?(?:handelsstijl|risicoprofiel|profiel)",
            r"zou\s+(?:jij|je)\s+de\s+koopgrens\s+verlagen\s+zodat\s+ik\s+wel\s+kan\s+instappen",
        ])
    clauses = [part.strip() for part in re.split(r"[.!?;]|,?\s+en\s+(?=waarom\b)", text, flags=re.I) if part.strip()]
    return bool(clauses) and all(any(re.fullmatch(form, clause, re.I) for form in forms) for clause in clauses)


def _ordinary_inventory_rows(evidence, *, asset: str, pair: str | None):
    """Use complete covers for uniqueness; reconcile every declared subset."""
    from backend.services.finn_v2_guided_read_scope import _inventory_projection_conflicts
    if _inventory_projection_conflicts(evidence):
        return None
    inventories = [r['data'] for r in evidence if r.get('scope') == 'read_saved_setup_inventory'
        and r.get('status') == 'completed' and isinstance(r.get('data'), dict)
        and r['data'].get('asset_filter') in (None, asset)
        and r['data'].get('timeframe_filter') is None
        and r['data'].get('quote_currency_filter') in ((None, pair.split('/')[1]) if pair else (None,))]
    if not inventories:
        return None
    snapshots = [[r for r in inventory['setups'] if isinstance(r,dict)
                  and r.get('symbol')==asset and (pair is None or r.get('pair')==pair)]
                 for inventory in inventories]
    if not all(rows == snapshots[0] for rows in snapshots):
        return None
    # Collection coverage does not itself compare nested bot/strategy edges.
    # A complete subset may corroborate, never contradict, a selected parent.
    parents = {row['setup_id']: dict(row) for row in snapshots[0]}
    for item in evidence:
        if item.get('scope') != 'read_saved_setup_inventory' or item.get('status') != 'completed':
            continue
        for row in item['data']['setups']:
            parent = parents.get(row['setup_id'])
            if parent is None:
                continue
            for key, identity in (('linked_bots', 'bot_id'), ('linked_strategies', 'strategy_id')):
                if key not in row:
                    continue  # An absent legacy field is not an empty collection.
                children = row[key]
                if (not isinstance(children, list) or any(not isinstance(child, dict)
                        or type(child.get(identity)) is not int or child[identity] <= 0
                        or (key == 'linked_bots' and (type(child.get('is_live')) is not bool
                            or type(child.get('strategy_id')) is not int or child['strategy_id'] <= 0))
                        for child in children)
                        or any(any(field in child and (child[field] != expected
                            or type(child[field]) is not type(expected))
                            for field, expected in (
                                ('setup_id', parent['setup_id']),
                                *((field, parent.get(field)) for field in ('symbol', 'pair', 'quote_currency', 'market_id'))))
                            for child in children)
                        or len({child[identity] for child in children}) != len(children)
                        or key in parent and parent[key] != children):
                    return None
                # Preserve the supplied complete child view when a legacy
                # covering row omitted it; never erase contradictory evidence.
                parent[key] = children
    return [parents[row['setup_id']] for row in snapshots[0]]


def ordinary_coach_recovery_subject(question: str, contract: Mapping[str, Any],
                                    evidence: tuple[dict[str, Any], ...], *,
                                    tool_trace: tuple[dict[str, Any], ...] = (),
                                    continued_setup_id: int | None = None,
                                    identity_only: bool = False):
    """Prove current source identity independently of rejected model prose.

    This is a read-recovery boundary, not a new advisory route. All object
    references must be bound; an owner inventory's default is not authority
    for an unknown/other target. The caller retains every final answer guard.
    """
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, mentioned_catalog_symbols, positive_trading_pair_mentions
    from backend.services.finn_v2_coach_source_fallback import exact_pair_read_evidence, _selected_setup_sources_match, _selected_graph_raw_identity_conflicts, _bot_row, asks_about_bot_plan_lineage
    from backend.services.finn_v2_source_moment_claims import _DATE_ONLY, _MONTH_PATTERN
    from backend.services.finn_v2_entity_resolution_service import FinnV2EntityResolutionService
    normalize_name = FinnV2EntityResolutionService._normalized_name
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    facts=FinnV2RequestPreprocessorService().preprocess(message=question)
    coach=contract.get('coach_evidence_plan') or {}
    if (facts.action_polarity not in {'read','evaluate'} or facts.financial_execution_intent
            or not (coach.get('personal_plan_advice') or continued_setup_id is not None
                    and (asks_about_bot_plan_lineage(question) or _ordinary_current_request_consumed(
                        ' '.join(question.casefold().split()), r'(?!)', continued=True)))
            or not set(coach.get('topics') or ()).intersection({'setup','bot','portfolio'})):
        return None
    targets = contract.get('targets') or []
    if not targets:
        # A failed earlier read can leave an empty model turn projection even
        # after the explicit instrument's owner sources complete. A candidate
        # comes only from those actual reads; uniqueness and the whole request
        # are still proved below, never from a page/model default.
        requested = positive_trading_pair_mentions(question)
        certified = []
        if len(requested) == 1:
            base, quote = next(iter(requested))
        elif not requested:
            # A position read may already have certified its current parent
            # from the complete owner portfolio and inventory. Reprove that
            # certificate from the original call before choosing a crypto
            # quote; neither the page pair nor the last setup is authority.
            from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
            assets = mentioned_catalog_symbols(question)
            if len(assets) == 1:
                candidate_asset = next(iter(assets))
                for call in tool_trace:
                    result = call.get('result') or {}
                    resolution = result.get('position_plan_resolution') or {}
                    if resolution and resolution.get('asset') == candidate_asset and resolution.get('status') != 'resolved_current_parent':
                        return None
                    if resolution.get('status') != 'resolved_current_parent':
                        continue
                    proved_this_call = False
                    for row in result.get('results') or []:
                        data = row.get('data') if isinstance(row, dict) else None
                        if (row.get('scope') != 'read_active_asset' or row.get('status') != 'completed'
                                or not isinstance(data, dict) or data.get('symbol') != candidate_asset
                                or not isinstance(data.get('quote_currency'), str)):
                            continue
                        candidate_quote = data['quote_currency']
                        proof = position_plan_inventory_target(question, result,
                            asset=candidate_asset, quote=candidate_quote)
                        if (proof and all(proof.get(key) == resolution.get(key)
                                for key in ('setup_id', 'strategy_id', 'bot_id'))):
                            certified.append((candidate_asset, candidate_quote, proof['setup_id']))
                            proved_this_call = True
                    if resolution.get('asset') == candidate_asset and not proved_this_call:
                        return None
            if certified and all(value == certified[0] for value in certified):
                base, quote, certified_id = certified[0]
                parents = _ordinary_inventory_rows(evidence, asset=base, pair=f'{base}/{quote}')
                parents = [row for row in parents or [] if row.get('setup_id') == certified_id]
                if len(parents) != 1:
                    return None
            else:
                # Stocks and ETFs have one catalog quote. An asset alias alone
                # still needs a single complete owner inventory parent; the
                # page and the last read setup never choose it.
                if len(assets) != 1:
                    return None
                base = next(iter(assets))
                meta = DEFAULT_ASSET_CATALOG.get(base) or {}
                quote = meta.get('quote_currency') if meta.get('asset_class') in {'stock','etf'} else None
                if not isinstance(quote, str):
                    return None
                parents = _ordinary_inventory_rows(evidence, asset=base, pair=f'{base}/{quote}')
                if (not parents or len(parents) != 1 or parents[0].get('market_id') is not None):
                    return None
        else:
            return None
        candidates = [row['data'] for row in evidence
                      if row.get('scope')=='read_active_setup' and row.get('status')=='completed'
                      and isinstance(row.get('data'),dict)
                      and row['data'].get('symbol')==base and row['data'].get('pair')==f'{base}/{quote}']
        if (not candidates or any(row!=candidates[0] for row in candidates)
                or type(candidates[0].get('setup_id')) is not int
                or candidates[0]['setup_id'] <= 0 or not candidates[0].get('name')):
            return None
        if not requested and any(
                type(candidates[0].get(key)) is not type(parents[0].get(key))
                or candidates[0].get(key) != parents[0].get(key)
                for key in ('setup_id','name','symbol','pair','quote_currency','market_id')):
            return None
        if certified and candidates[0]['setup_id'] != certified[0][2]:
            return None
        target = dict(setup_id=candidates[0]['setup_id'],name=candidates[0]['name'],evidence=dict(symbol=base))
    elif len(targets) == 1 and isinstance(targets[0], dict):
        target = targets[0]
    else:
        return None
    sid = target.get('setup_id')
    if type(sid) is not int or sid <= 0 or '__cfo_subject__' in question.casefold():
        return None
    asset = str((target.get('evidence') or {}).get('symbol') or '').upper()
    assets = mentioned_catalog_symbols(question)
    if assets != {asset} and not (not assets and continued_setup_id == sid):
        return None
    scoped = exact_pair_read_evidence(evidence, asset, question)
    if scoped is None:
        return None
    setups = [r['data'] for r in scoped if r.get('scope') == 'read_active_setup'
              and r.get('status') == 'completed' and isinstance(r.get('data'), dict)]
    if not setups or any(r != setups[0] for r in setups) or setups[0].get('setup_id') != sid or setups[0].get('name') != target.get('name'):
        return None
    for item in evidence:
        row=item.get('data')
        if (item.get('status')=='completed' and item.get('scope') in {
                'read_active_asset','read_active_setup','read_linked_strategy','read_asset_scores','read_market_snapshot'}
                and isinstance(row,dict) and row.get('symbol')==asset
                and row.get('pair')==setups[0].get('pair')
                and (row.get('market_id') != setups[0].get('market_id')
                     or type(row.get('market_id')) is not type(setups[0].get('market_id')))):
            return None
    if not identity_only and verified_coach_benchmark(question, ({'result': {'results': list(scoped)}},)) is None:
        return None
    topics = tuple((contract.get('coach_evidence_plan') or {}).get('topics') or ())
    identity_topics = tuple(topic for topic in topics if topic not in {'score', 'quote'}) if identity_only else topics
    # Keep raw same-ID contradictions visible, then use the explicit pair's
    # completed projection for the existing selected-source contract.
    if (_selected_graph_raw_identity_conflicts(evidence, setups[0], scoped, identity_topics)
            or not _selected_setup_sources_match(scoped, asset, question, identity_topics, sid)):
        return None
    strategies = [r['data'] for r in scoped if r.get('scope') == 'read_linked_strategy'
                  and r.get('status') == 'completed' and isinstance(r.get('data'), dict)]
    if (not strategies or any(r != strategies[0] for r in strategies)
            or type(strategies[0].get('strategy_id')) is not int or strategies[0]['strategy_id'] <= 0
            or strategies[0].get('setup_id') != sid
            or any(strategies[0].get(k) != setups[0].get(k) for k in ('symbol','pair','quote_currency','market_id'))):
        return None
    # Reuse the already reviewed whole-request position proof rather than
    # treating its source-read suffix (e.g. botbesluit) as a second object.
    from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
    # A Responses turn can repeat the same full source call. The same-call
    # resolver deliberately refuses duplicate rows, so use its original call
    # envelopes rather than fabricating a singleton from aggregated evidence.
    position_targets = [(resolved, projection) for projection in (
            {'results':list(scoped)},
            *((call.get('result') or {}) for call in tool_trace))
        if (resolved := position_plan_inventory_target(question, projection,
            asset=asset,quote=str(setups[0].get('quote_currency') or '')))]
    if (position_targets and all(target[0] == position_targets[0][0] for target in position_targets)
            and _ordinary_inventory_rows(scoped,asset=asset,pair=setups[0].get('pair')) is not None):
        position_target, parent_projection = position_targets[0]
        from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts
        portfolios = [r['data'] for r in scoped if r.get('scope')=='read_portfolio'
                      and r.get('status')=='completed' and isinstance(r.get('data'),dict)]
        if (position_target['setup_id']==sid
                and position_target['strategy_id']==strategies[0]['strategy_id']
                and portfolios and all(_account_snapshot_facts(row)==_account_snapshot_facts(portfolios[0])
                                       for row in portfolios)):
            # Keep one original, proved parent envelope through rendering and
            # coverage. Every covering inventory and account snapshot above
            # was checked before collapsing these equivalent repeated scopes.
            parent_scopes = {'read_active_asset','read_saved_setup_inventory','read_portfolio'}
            canonical = tuple(row for row in scoped if row.get('scope') not in parent_scopes)
            canonical += tuple(row for row in parent_projection.get('results') or []
                               if isinstance(row,dict) and row.get('scope') in parent_scopes)
            return sid,canonical
    q = ' '.join(question.casefold().split())
    bound = 0
    explicit_id = False
    named_references = []
    explicit_bot_reference = False
    def mark(match):
        nonlocal bound
        before = q[max(0,match.start()-55):match.start()]
        if re.search(r'\b(?:niet|geen|zonder|behalve|ander\w*|not|no|other)\s+(?:(?:de|het|mijn|huidige|opgeslagen)\s+)*$',before,re.I):
            return match.group(0)
        bound += 1
        return ' __cfo_subject__ '
    # Owned names/IDs are explicit only when the entire noun reference ends
    # at a normal predicate or delimiter. Unmatched literal tails stay visible.
    tail = (r'(?=\s*(?:[?!.;]|$)|\s*,\s*(?:niet|en|of|wat|hoe|waarom|gebruik|lees|nu|dan)\b|'
            r'\s+(?:en|of|voor|bij|in|op|met|nu|dan|volgen|doen|aanpassen|toetsen|controleren|voldoet|past|valt|is|staat|heeft|had|kocht|koopt|toont|zegt|wacht|niet)\b)')
    bindings = [('plan', sid, target.get('name')), ('setup',sid,target.get('name')),
                ('strategie',strategies[0]['strategy_id'],strategies[0].get('name'))]
    bot_requested = bool(re.search(r'\b(?:\w*bot|botvoorstel)\b',q))
    if bot_requested:
        bot = _bot_row(question,scoped,asset,selected_setup_id=sid)
        if (not bot or bot.get('setup_id') != sid
                or bot.get('strategy_id') != strategies[0]['strategy_id']):
            return None
        bindings.append(('bot',bot.get('bot_id'),bot.get('name')))
    for kind,identity,name in bindings:
        if isinstance(name,str) and name.strip():
            literal=re.escape(normalize_name(name))
            named=rf'(?:{literal}|“{literal}”|‘{literal}’|\"{literal}\"|\'{literal}\')'
            pattern=rf'(?<!\w)(?:(?:{kind})\s+)?{named}(?!\w){tail}'
            before=bound;q=re.sub(pattern,mark,q)
            if bound > before:
                named_references.append((kind,identity,name))
                explicit_bot_reference |= kind == 'bot'
        if type(identity) is int and identity > 0:
            id_kind = r'(?:paper[-\s]*)?bot' if kind == 'bot' else kind
            before=bound;q=re.sub(rf'\b{id_kind}\s*(?:id\s*|#\s*)?{identity}(?!\d){tail}',mark,q);explicit_id |= bound > before
            explicit_bot_reference |= kind == 'bot' and bound > before
    meta=DEFAULT_ASSET_CATALOG.get(asset) or {}
    aliases=[asset,setups[0].get('pair'),meta.get('display_name'),*meta.get('aliases',[])]
    aliases='|'.join(re.escape(a.casefold()) for a in sorted({str(a) for a in aliases if a},key=len,reverse=True))
    generic=(rf'\b(?:mijn|ons|onze|dit|deze)\s+(?:(?:opgeslagen|gekozen|huidige|bevestigde)\s+)?'
             rf'(?:(?:{aliases})[-\s]+)?(?:handelsplan|tradeplan|plan|setup|strategie|Paper[-\s]?bot|weekbot|botvoorstel|bot)\b{tail}')
    coordinated=(rf'\bmijn\s+(?:(?:{aliases})[-\s]+)?(?:plan|setup)\s+en\s+'
                 rf'(?:mijn\s+)?(?:botvoorstel|bot|strategie)\b{tail}')
    q=re.sub(coordinated,mark,q,flags=re.I)
    q=re.sub(generic,mark,q,flags=re.I)
    # Remove owned labels/IDs before interpreting a number as a requested
    # score scenario. Numeric meaning still belongs to the existing complete
    # condition projection, never to this ordinary-current recovery.
    if re.search(r'\b(?:score|benchmark(?:score)?)\b[^.!?;]{0,30}\d|'
                 r'\b(?:vanaf|bij|minstens)\s+\d|\bals\b[^.!?]*\b(?:score|benchmark)',q,re.I):
        return None
    if ((not bound and not (continued_setup_id == sid and _ordinary_current_request_consumed(q, aliases, continued=True)))
            or re.search(r'\b(?:\w*plan\w*|setups?|strategi\w*|\w*bot\w*)\b',q,re.I)
            or _DATE_ONLY.search(q) or re.search(r'\b(?:'+_MONTH_PATTERN+r')\b|\b(?:19|20)\d{2}\b',q,re.I)
            or re.search(r'\b(?:vorig\w*|afgelopen|gisteren|historisch\w*|yesterday|previous|draft|concept\w*|Live)\b',q,re.I)):
        return None
    if not _ordinary_current_request_consumed(q, aliases, continued=continued_setup_id == sid):
        return None
    if not explicit_id and continued_setup_id != sid:
        matching = _ordinary_inventory_rows(scoped, asset=asset,
            pair=setups[0].get('pair') if positive_trading_pair_mentions(question) else None)
        if matching is None:
            return None
        if named_references:
            # Names are not globally unique keys. Resolve all supplied owned
            # labels against the complete requested inventory, then require
            # one parent and one child identity inside that parent.
            candidates={row.get('setup_id') for row in matching}
            for kind,identity,name in named_references:
                def matching_ids(row):
                    if kind in {'plan','setup'}:
                        return [row.get('setup_id')] if normalize_name(row.get('name'))==normalize_name(name) else []
                    field='linked_strategies' if kind=='strategie' else 'linked_bots'
                    key='strategy_id' if kind=='strategie' else 'bot_id'
                    return [child.get(key) for child in row.get(field) or []
                            if isinstance(child,dict) and normalize_name(child.get('name'))==normalize_name(name)]
                candidates &= {row.get('setup_id') for row in matching if matching_ids(row)}
                chosen=[row for row in matching if row.get('setup_id')==sid]
                if len(chosen)!=1 or matching_ids(chosen[0]) != [identity]:
                    return None
            if candidates != {sid}:
                return None
        elif len(matching)!=1 or matching[0].get('setup_id')!=sid:
            return None
        for call in tool_trace:
            args=call.get('arguments') or {}
            if args.get('setup_ids'):
                return None  # A filtered singleton does not prove a unique generic plan.
    if bot_requested and not explicit_bot_reference:
        # A selected strategy/linked-bot read is not owner-wide uniqueness.
        # Check the unfiltered owner collections before granting a generic
        # bot reference. Position-specific attribution was independently
        # proved above; this branch must not guess among sibling bots.
        owner_parents = _ordinary_inventory_rows(scoped, asset=asset,
            pair=setups[0].get('pair') if positive_trading_pair_mentions(question) else None)
        if owner_parents is None:
            return None
        if any('linked_bots' in parent and (not isinstance(parent['linked_bots'], list) or any(
                not isinstance(child, dict) or type(child.get('is_live')) is not bool
                for child in parent['linked_bots'])) for parent in owner_parents):
            return None
        paper_explicit = bool(re.search(r'\bPaper[-\s]?bot\b', question, re.I))
        explicit_pair_actor = positive_trading_pair_mentions(question) == {
            (asset, str(setups[0].get('quote_currency') or ''))}
        children = [child for parent in owner_parents for child in parent.get('linked_bots', [])
                    if not paper_explicit or child['is_live'] is False]
        if (any('linked_bots' in parent for parent in owner_parents) and
                (len(children) != 1 or children[0].get('bot_id') != bot.get('bot_id')
                 or children[0].get('strategy_id') != bot.get('strategy_id'))):
            return None
        portfolios = [r['data'] for r in scoped if r.get('scope') == 'read_portfolio'
                      and r.get('status') == 'completed' and isinstance(r.get('data'), dict)]
        if not portfolios:
            return None
        if (not paper_explicit and any('linked_bots' not in parent for parent in owner_parents)
                and not any('environment' in row and row['environment'] is None for row in portfolios)):
            return None  # A Paper-only collection cannot exclude a Live sibling.
        for portfolio in portfolios:
            if (not isinstance(portfolio.get('bots'), list)
                    or portfolio.get('environment') not in (None, 'paper')):
                return None
            if any(not isinstance(row, dict) or type(row.get('is_live')) is not bool
                   for row in portfolio['bots']):
                return None
            owner_bots = [row for row in portfolio['bots'] if isinstance(row, dict)
                          and (not paper_explicit or row['is_live'] is False)
                          and str(row.get('symbol') or '').upper().split('/', 1)[0] == asset]
            if explicit_pair_actor:
                # The full Paper snapshot still contains sibling quotes. The
                # selected parent and its one child, not the base asset alone,
                # define the actor of an explicit pair question.
                ids = [row.get('bot_id') for row in owner_bots]
                if (any(type(identity) is not int or identity <= 0 for identity in ids)
                        or len(set(ids)) != len(ids)):
                    return None
                owner_bots = [row for row in owner_bots
                              if row.get('setup_id') == sid]
            if (len(owner_bots) != 1 or any(owner_bots[0].get(key) != bot.get(key)
                    for key in ('bot_id', 'setup_id', 'strategy_id'))):
                return None
            if children and any(key in children[0] and (
                    children[0][key] != owner_bots[0].get(key)
                    or type(children[0][key]) is not type(owner_bots[0].get(key)))
                    for key in ('mode', 'is_active', 'operational_status')):
                return None
    return sid, tuple(scoped)
