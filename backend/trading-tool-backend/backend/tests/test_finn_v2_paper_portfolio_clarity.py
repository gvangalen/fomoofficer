from types import SimpleNamespace

from backend.services.finn_v2_paper_portfolio_clarity import complete_paper_portfolio_distinctions
from backend.services.finn_v2_run_service import _minimal_read_answer


QUESTION = (
    "Hoe staat mijn totale Paper-portefeuille ervoor en wat zegt dat voor mijn "
    "handelsstijl en tradeplan? Lees alleen; verander niets."
)
SECOND_QUESTION = (
    "Past mijn huidige totale Paper-portefeuille bij mijn opgeslagen traderprofiel, "
    "en welk controlepunt is nu het belangrijkst? Lees alleen; maak niets aan."
)


def _evidence():
    return (
        {"scope": "read_profile", "status": "completed", "data": {
            "has_profile": True, "trader_profile": {"trader_types": ["dca_investor"]},
        }},
        {"scope": "read_portfolio", "status": "completed", "asset": None, "data": {
            "environment": "paper", "valuation_status": "available",
            "covered_scopes": ["paper_bot_portfolio_valuation"],
            "global": {"currency": "EUR", "cash_balance": 10000, "invested_value": 0},
            "bots": [{"bot_id": 1, "is_live": False, "paper_cash_eur": 10000,
                      "budget_limit_enabled": True, "budget_total_eur": 1000}],
        }},
    )


def test_completes_browser_question_without_double_counting_cash():
    answer = "Je Paper-portefeuille heeft €10.000 kas en €0 belegd. Je DCA-plan is gepauzeerd."
    actual = complete_paper_portfolio_distinctions(QUESTION, answer, _evidence(), locale="nl")
    assert "€10.000,00 botkas" in actual
    assert "zit al in de totale Paper-kas" in actual
    assert "botbudgetlimiet is €1.000,00" in actual
    assert "geen kas of belegde positie" in actual


def test_only_missing_botcash_added_when_budget_was_explained():
    answer = "De botbudgetlimiet van €1.000 is een grens. Totale Paper-kas €10.000."
    actual = complete_paper_portfolio_distinctions(QUESTION, answer, _evidence(), locale="nl")
    assert "botkas" in actual
    assert actual.count("botbudgetlimiet") == 1


def test_second_exact_browser_question_gets_both_missing_facts():
    answer = "Je Paper-portefeuille heeft €10.000 kas en €0 belegd. Controleer je gepauzeerde DCA-bot."
    actual = complete_paper_portfolio_distinctions(
        SECOND_QUESTION, answer, _evidence(), locale="nl",
    )
    assert "€10.000,00 botkas" in actual
    assert "botbudgetlimiet is €1.000,00" in actual


def test_swapped_botcash_and_budget_claims_fail_closed():
    answer = (
        "De botkas is €1.000. De botbudgetlimiet is €10.000. "
        "Je profiel noemt DCA en de bot is gepauzeerd."
    )
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, answer, _evidence(), locale="nl",
    ) is None
    correct = "De botkas is €10.000. De botbudgetlimiet is €1.000."
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, correct, _evidence(), locale="nl",
    ) == correct


def test_multiple_bots_keep_correct_individual_claims_and_add_aggregate():
    rows = list(_evidence())
    rows[1] = {**rows[1], "data": {
        **rows[1]["data"],
        "global": {"currency": "EUR", "cash_balance": 3000, "invested_value": 0},
        "bots": [
            {"bot_id": 1, "name": "Bot A", "is_live": False, "paper_cash_eur": 1000,
             "budget_limit_enabled": True, "budget_total_eur": 500},
            {"bot_id": 2, "name": "Bot B", "is_live": False, "paper_cash_eur": 2000,
             "budget_limit_enabled": True, "budget_total_eur": 1000},
        ],
    }}
    answer = "Bot A heeft €1.000 botkas en €500 budgetlimiet. Bot B heeft €2.000 botkas en €1.000 budgetlimiet."
    actual = complete_paper_portfolio_distinctions(
        SECOND_QUESTION, answer, tuple(rows), locale="nl",
    )
    assert actual is not None and answer in actual
    assert "€3.000,00 botkas" in actual
    assert "botbudgetlimiet is €1.500,00" in actual
    swapped = "De bots hebben samen €1.500 botkas. De gezamenlijke botbudgetlimiet is €3.000."
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, swapped, tuple(rows), locale="nl",
    ) is None
    truthful = "De totale Paper-kas is €3.000, waarvan Bot A €1.000 botkas heeft en Bot B €2.000."
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, truthful, tuple(rows), locale="nl",
    ) is not None
    adjacent = "Bot A heeft €1.000 botkas en Bot B heeft €2.000 botkas."
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, adjacent, tuple(rows), locale="nl",
    ) is not None
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, "De botkas bedraagt €1.500.", tuple(rows), locale="nl",
    ) is None
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, "Bot A heeft €2.000 botkas.", tuple(rows), locale="nl",
    ) is None
    assert complete_paper_portfolio_distinctions(
        SECOND_QUESTION, "Bot Alpha heeft €1.000 botkas.", tuple(rows), locale="nl",
    ) is None


def test_fails_closed_for_incomplete_or_conflicting_snapshot():
    answer = "Je Paper-portefeuille heeft €10.000 kas."
    for changed in (
        {"environment": "live"},
        {"valuation_status": "mixed_environments"},
        {"global": {"currency": "EUR", "cash_balance": 9000, "invested_value": 0}},
        {"global": {"currency": "USD", "cash_balance": 10000, "invested_value": 0}},
        {"global": {"currency": "EUR", "cash_balance": 1e30, "invested_value": 0}},
        {"bots": [{"is_live": True, "paper_cash_eur": 10000,
                   "budget_limit_enabled": True, "budget_total_eur": 1000}]},
        {"bots": [{"is_live": False, "paper_cash_eur": 10000,
                   "budget_limit_enabled": True, "budget_total_eur": None}]},
    ):
        rows = list(_evidence())
        rows[1] = {**rows[1], "data": {**rows[1]["data"], **changed}}
        assert complete_paper_portfolio_distinctions(QUESTION, answer, tuple(rows), locale="nl") == answer
    assert complete_paper_portfolio_distinctions(QUESTION, answer, (_evidence()[1],), locale="nl") == answer
    repeated = {**_evidence()[1], "data": {**_evidence()[1]["data"], "read_at": "later"}}
    completed = complete_paper_portfolio_distinctions(QUESTION, answer, _evidence() + (repeated,), locale="nl")
    assert completed is not None and "€10.000,00 botkas" in completed
    changed = {**repeated, "data": {**repeated["data"], "bots": [
        {**repeated["data"]["bots"][0], "budget_total_eur": 2000},
    ]}}
    assert complete_paper_portfolio_distinctions(QUESTION, answer, _evidence() + (changed,), locale="nl") == answer


def test_minimal_live_answer_path_completes_verified_distinctions():
    prepared = SimpleNamespace(
        locale="nl", previous_response=None,
        response=SimpleNamespace(
            text="Je Paper-portefeuille heeft €10.000 kas en €0 belegd. Je DCA-plan is gepauzeerd.",
            tool_trace=({"name": "get_personal_coaching_context", "result": {
                "results": list(_evidence()),
            }},),
            uses_previous_response=False, turn_contract=None,
        ),
    )
    verified = _minimal_read_answer(message=QUESTION, prepared=prepared)
    assert verified.status == "completed", (verified.reason, verified.rejection_details)
    assert "botkas" in verified.text
    assert "botbudgetlimiet" in verified.text


def test_minimal_live_answer_accepts_repeated_owner_portfolio_reads():
    rows = _evidence()
    repeated = {**rows[1], "data": {**rows[1]["data"], "read_at": "later"}}
    prepared = SimpleNamespace(
        locale="nl", previous_response=None,
        response=SimpleNamespace(
            text="Je totale Paper-kas is €10.000 en je botbudgetlimiet €1.000.",
            tool_trace=(
                {"name": "get_profile_portfolio_and_bots", "result": {"results": list(rows)}},
                {"name": "get_portfolio_and_exposure", "result": {"results": [repeated]}},
            ),
            uses_previous_response=False, turn_contract=None,
        ),
    )
    verified = _minimal_read_answer(message=SECOND_QUESTION, prepared=prepared)
    assert verified.status == "completed", (verified.reason, verified.rejection_details)
    assert "€10.000,00 botkas" in verified.text
    assert "zit al in de totale Paper-kas" in verified.text
