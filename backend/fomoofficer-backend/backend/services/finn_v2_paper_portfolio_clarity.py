"""Complete a personal Paper portfolio answer with verified cash distinctions."""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation
from typing import Any


def _eur(value: Any) -> Decimal | None:
    if isinstance(value, bool):
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not amount.is_finite() or amount < 0:
        return None
    try:
        return amount.quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def _display(amount: Decimal) -> str:
    return f"{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _labelled_euro_claims(answer: str, label: str) -> list[tuple[Decimal, bool, str, int]]:
    claims: list[tuple[Decimal, bool, str, int]] = []
    for match in re.finditer(label, answer, re.I):
        # Inspect the nearest explicit EUR amount around this exact label.
        # A nearby total-cash figure is not proof of the bot's own cash.
        start, end = match.span()
        boundaries = [item.span() for item in re.finditer(r"[.!?;](?=\s|$)|\n", answer)]
        clause_start = max((stop for _, stop in boundaries if stop <= start), default=0)
        clause_end = min((begin for begin, _ in boundaries if begin >= end), default=len(answer))
        offset = max(clause_start, start - 48)
        nearby = list(re.finditer(
            r"€\s*([0-9][0-9.,]*)", answer[offset:min(clause_end, end + 48)],
        ))
        if not nearby:
            continue
        nearest = min(nearby, key=lambda item: min(
            abs(offset + item.end() - start), abs(offset + item.start() - end),
        ))
        raw = nearest.group(1).rstrip(".,")
        if "," in raw:
            raw = raw.replace(".", "").replace(",", ".")
        elif "." in raw and len(raw.rsplit(".", 1)[-1]) == 3:
            raw = raw.replace(".", "")
        amount = _eur(raw)
        if amount is not None:
            local = answer[max(clause_start, start - 34):min(clause_end, end + 34)]
            aggregate = bool(re.search(
                r"\b(?:samen|gezamenlijk\w*|alle\s+(?:Paper[- ]?)?bots)\b"
                r"|\btotale?\s+(?:Paper[- ]?)?bot(?:kas|budgetlimiet)\b",
                local, re.I,
            ))
            claims.append((amount, aggregate, answer[clause_start:clause_end], start - clause_start))
    return claims


def complete_paper_portfolio_distinctions(
    question: str, answer: str, evidence: tuple[dict[str, Any], ...], *, locale: str,
) -> str | None:
    """Append only omitted facts from one complete, account-wide Paper snapshot.

    Bot cash is a component of total cash; a bot's budget is only a limit.
    Incomplete or conflicting reads leave the model answer alone.
    """
    if (not str(locale).lower().startswith("nl")
            or not re.search(r"\btotale?\s+Paper[- ]portefeuille\b", question, re.I)
            or not re.search(r"\b(?:profiel|traderprofiel|traderstijl|handelsstijl|tradeplan|plan)\b", question, re.I)):
        return answer
    if not any(row.get("scope") == "read_profile" and row.get("status") == "completed"
               and isinstance(row.get("data"), dict) and row["data"].get("has_profile") is True
               for row in evidence):
        return answer
    portfolios = [row["data"] for row in evidence
                  if row.get("scope") == "read_portfolio" and row.get("status") == "completed"
                  and not row.get("asset") and isinstance(row.get("data"), dict)
                  and row["data"].get("environment") == "paper"]
    if not portfolios:
        return answer
    portfolio = portfolios[0]
    if (portfolio.get("environment") != "paper"
            or portfolio.get("valuation_status") != "available"
            or "paper_bot_portfolio_valuation" not in (portfolio.get("covered_scopes") or [])):
        return answer
    global_data = portfolio.get("global")
    bots = portfolio.get("bots")
    if (not isinstance(global_data, dict) or global_data.get("currency") != "EUR"
            or not isinstance(bots, list) or not bots):
        return answer
    total_cash = _eur(global_data.get("cash_balance"))
    total_invested = _eur(global_data.get("invested_value"))
    bot_cash = Decimal("0.00")
    budget = Decimal("0.00")
    for bot in bots:
        if not isinstance(bot, dict) or bot.get("is_live") is not False:
            return answer
        cash_value = _eur(bot.get("paper_cash_eur"))
        budget_value = _eur(bot.get("budget_total_eur"))
        if cash_value is None or budget_value is None or not isinstance(bot.get("budget_limit_enabled"), bool):
            return answer
        bot_cash += cash_value
        if bot["budget_limit_enabled"]:
            budget += budget_value
    if total_cash is None or total_invested is None or bot_cash != total_cash:
        return answer
    # A model may read the same account-wide Paper portfolio through more
    # than one tool. Accept repeated reads only when every financial component
    # agrees; differing read timestamps alone do not change the balance.
    for other in portfolios[1:]:
        if (other.get("valuation_status") != "available"
                or "paper_bot_portfolio_valuation" not in (other.get("covered_scopes") or [])
                or not isinstance(other.get("global"), dict)
                or other["global"].get("currency") != "EUR"
                or _eur(other["global"].get("cash_balance")) != total_cash
                or _eur(other["global"].get("invested_value")) != total_invested
                or not isinstance(other.get("bots"), list)
                or len(other["bots"]) != len(bots)):
            return answer
        other_bots = {row.get("bot_id"): row for row in other["bots"]
                      if isinstance(row, dict) and type(row.get("bot_id")) is int}
        if len(other_bots) != len(bots) or any(
            type(bot.get("bot_id")) is not int
            or bot["bot_id"] not in other_bots
            or other_bots[bot["bot_id"]].get("is_live") is not False
            or other_bots[bot["bot_id"]].get("budget_limit_enabled") is not bot.get("budget_limit_enabled")
            or _eur(other_bots[bot["bot_id"]].get("paper_cash_eur")) != _eur(bot.get("paper_cash_eur"))
            or _eur(other_bots[bot["bot_id"]].get("budget_total_eur")) != _eur(bot.get("budget_total_eur"))
            for bot in bots
        ):
            return answer

    cash_claims = _labelled_euro_claims(answer, r"\bbotkas\b")
    budget_claims = _labelled_euro_claims(answer, r"\b(?:botbudgetlimiet|budgetlimiet|botbudget)\b")
    def claims_match(claims: list[tuple[Decimal, bool, str, int]], field: str, total: Decimal) -> bool:
        for value, aggregate, clause, label_position in claims:
            expected = total
            if not aggregate and len(bots) > 1:
                named = []
                for bot in bots:
                    name = str(bot.get("name") or "").strip()
                    if not name:
                        continue
                    for found in re.finditer(r"(?<!\w)" + re.escape(name) + r"(?!\w)", clause, re.I):
                        if found.end() <= label_position:
                            named.append((0, label_position - found.end(), bot))
                        else:
                            named.append((1, found.start() - label_position, bot))
                if named:
                    named.sort(key=lambda row: (row[0], row[1]))
                    if len(named) > 1 and named[0][:2] == named[1][:2]:
                        return False
                    chosen_bot = named[0][2]
                    bot_amount = _eur(chosen_bot.get(field))
                    if bot_amount is None:
                        return False
                    expected = bot_amount if field == "paper_cash_eur" or chosen_bot["budget_limit_enabled"] else Decimal("0.00")
            if value != expected:
                return False
        return True

    if (not claims_match(cash_claims, "paper_cash_eur", bot_cash)
            or not claims_match(budget_claims, "budget_total_eur", budget)):
        return None

    additions = []
    if not any(aggregate for _, aggregate, _, _ in cash_claims) and (len(bots) > 1 or not cash_claims):
        additions.append(
            f"De Paper-bots hebben samen €{_display(bot_cash)} botkas. "
            f"Dit zit al in de totale Paper-kas van €{_display(total_cash)}; "
            "tel het niet nog eens bij je portefeuille op."
        )
    if not any(aggregate for _, aggregate, _, _ in budget_claims) and (len(bots) > 1 or not budget_claims):
        if budget:
            additions.append(
                f"De gezamenlijke ingeschakelde botbudgetlimiet is €{_display(budget)}. "
                "Dat is een bestedingsgrens, geen kas of belegde positie."
            )
        else:
            additions.append("Er is geen botbudgetlimiet ingeschakeld; een limiet is geen kas of belegde positie.")
    return f"{answer.rstrip()}\n\n{' '.join(additions)}" if additions else answer
