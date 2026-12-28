"""Public owner-source checks for the saved USD basis-amount subject."""

import asyncio
import json
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog


CASE = json.loads((Path(__file__).parent / "fixtures" /
                   "cfo_stock_current_decision_read_context.json").read_text())


def _trace():
    trace = deepcopy(CASE["tool_trace"])
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_linked_strategy" and row["status"] == "completed":
                row["data"]["currency"] = "USD"
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                for setup in row["data"]["setups"]:
                    for child in setup.get("linked_strategies") or []:
                        child["currency"] = "USD"
    return trace


def _answer(question, text, trace):
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=text, tool_trace=trace,
            turn_contract={"targets": [], "attempted_scopes": [row["scope"] for call in trace
                           for row in call["result"]["results"]]},
            answer_kind="free_text", uses_previous_response=False))
    return _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
        conversation_id="public-usd-strategy-scope", user_time_zone="Europe/Amsterdam")


def test_current_owner_aapl_strategy_amount_can_be_read_in_usd():
    answer = _answer("Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen.",
        "Het opgeslagen basisbedrag van mijn AAPL-strategie is $10.", _trace())
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "AAPL-strategie is $10" in answer.text
    by_bot = _answer("Wat is het basisbedrag van mijn Paper-bot 7953? Lees alleen.",
        "Het basisbedrag van mijn Paper-bot 7953 is $10.", _trace())
    assert by_bot.status == "completed", (by_bot.reason, by_bot.text)
    named = _answer("Wat is de basisinleg van mijn AAPL-strategie? Lees alleen.",
        "De basisinleg van strategie ‘Quality AAPL USD Rustig plan Strategie’ is $10.", _trace())
    assert named.status == "completed", (named.reason, named.text)


@pytest.mark.parametrize("draft", [
    "De basisinleg van mijn strategie ‘Ander AAPL plan’ is $10.",
    "De basisinleg van strategie #999 is $10.",
    "De basisinleg van setup #999 is $10.",
    "De basisinleg van setup ID 999 is $10.",
    "De basisinleg van bot 999 is $10.",
    "De basisinleg van bot met ID 999 is $10.",
    "De basisinleg van mijn Live-bot 7953 is $10.",
])
def test_claim_side_actor_must_match_requested_owner_graph(draft):
    question = "Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen."
    answer = _answer(question, draft, _trace())
    assert answer.status != "completed" or answer.text != draft


def test_question_and_answer_must_bind_the_same_explicit_paper_bot():
    question = "Wat is het basisbedrag van mijn Paper-bot 7953? Lees alleen."
    wrong = "Het basisbedrag van bot 999 is $10."
    answer = _answer(question, wrong, _trace())
    assert answer.status != "completed" or answer.text != wrong


@pytest.mark.parametrize("draft", [
    "De basisinleg van bot-ID 999 is $10.",
    "De basisinleg van botnummer 999 is $10.",
    "De basisinleg van setup ID: 999 is $10.",
    "De basisinleg van strategie-ID 999 is $10.",
    "De basisinleg van plan Ander AAPL plan is $10.",
    "De basisinleg van strategie Verkeerde Strategie is $10.",
    "De basisinleg van de andere AAPL-strategie is $10.",
    "De basisinleg van mijn Andere AAPL-strategie is $10.",
    "De basisinleg van het Groei-plan is $10.",
    "De basisinleg van mijn bot Rustr is $10.",
    "De basisinleg van het Live-plan is $10.",
])
def test_untrusted_usd_base_actor_wording_is_replaced_by_current_source(draft):
    question = "Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen."
    answer = _answer(question, draft, _trace())
    assert answer.status == "completed", (answer.reason, answer.text)
    assert answer.text == "Het opgeslagen basisbedrag van mijn AAPL-strategie is $10."


@pytest.mark.parametrize("question", [
    "Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen.",
    "Wat is het opgeslagen basisbedrag van mijn AAPL/EUR-strategie? Lees alleen.",
    "Wat is het opgeslagen basisbedrag van mijn AAPL-strategie Verkeerd? Lees alleen.",
    "Wat is het opgeslagen basisbedrag van mijn Live-bot 7953? Lees alleen.",
    "Wat is het opgeslagen basisbedrag van mijn Paper-bot 999? Lees alleen.",
])
def test_wrong_user_subject_never_selects_canonical_usd_base(question):
    answer = _answer(question, "De basisinleg is $10.", _trace())
    assert answer.status != "completed" or "$10" not in answer.text


@pytest.mark.parametrize("question,draft", [
    ("Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen.",
     "Het opgeslagen basisbedrag van mijn BTC-strategie is $10."),
    ("Wat is het opgeslagen basisbedrag van mijn Live-bot 7953? Lees alleen.",
     "Het opgeslagen basisbedrag van mijn Live-bot 7953 is $10."),
    ("Wat is het opgeslagen basisbedrag van mijn AAPL Live-bot? Lees alleen.",
     "Het opgeslagen basisbedrag van mijn AAPL Live-bot is $10."),
    ("Wat is het opgeslagen basisbedrag van bot 999? Lees alleen.",
     "Het opgeslagen basisbedrag van bot 999 is $10."),
    ("Wat is het opgeslagen basisbedrag van mijn setup ‘Ander AAPL plan’? Lees alleen.",
     "Het opgeslagen basisbedrag van setup ‘Ander AAPL plan’ is $10."),
    ("Wat is het opgeslagen basisbedrag van mijn AAPL/EUR-strategie? Lees alleen.",
     "Het opgeslagen basisbedrag van mijn AAPL/EUR-strategie is $10."),
])
def test_wrong_requested_owner_subject_never_uses_aapl_usd_strategy(question, draft):
    answer = _answer(question, draft, _trace())
    assert answer.status != "completed" or answer.text != draft


def test_same_asset_sibling_name_cannot_borrow_selected_strategy_amount():
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                sibling = deepcopy(row["data"]["setups"][0])
                sibling["setup_id"] = 999
                sibling["name"] = "Ander AAPL plan"
                sibling["linked_strategies"][0]["strategy_id"] = 998
                sibling["linked_strategies"][0]["base_amount"] = "20"
                row["data"]["setups"].append(sibling)
                row["data"]["setup_count"] = len(row["data"]["setups"])
    question = "Wat is de basisinleg van mijn setup ‘Ander AAPL plan’? Lees alleen."
    draft = "De basisinleg van mijn setup ‘Ander AAPL plan’ is $10."
    answer = _answer(question, draft, trace)
    assert answer.status != "completed" or answer.text != draft


def test_generic_same_asset_question_cannot_select_model_or_page_sibling():
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed" \
                    and row["data"].get("asset_filter") is None:
                sibling = deepcopy(row["data"]["setups"][0])
                sibling["setup_id"] = 999
                sibling["name"] = "Ander AAPL plan"
                sibling["linked_strategies"][0]["strategy_id"] = 998
                row["data"]["setups"].append(sibling)
                row["data"]["setup_count"] = len(row["data"]["setups"])
    question = "Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen."
    answer = _answer(question, "Het basisbedrag van mijn AAPL-strategie is $10.", trace)
    assert answer.status != "completed" or "$10" not in answer.text


def test_non_factual_question_cannot_keep_free_usd_base_actor_claim():
    question = "Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen."
    draft = "De basisinleg van het Groei-plan is $10."
    answer = _answer(question, draft, _trace())
    assert answer.status != "completed" or answer.text != draft


@pytest.mark.parametrize("draft", [
    "Het basisbedrag voor de entry van mijn BTC-strategie is $10.",
    "Het basisbedrag van mijn BTC-strategie bij deze koers is $10.",
])
def test_price_qualifier_cannot_hide_wrong_usd_basis_subject(draft):
    question = "Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen."
    answer = _answer(question, draft, _trace())
    assert answer.status != "completed" or answer.text != draft


@pytest.mark.parametrize("draft", [
    "USD 10 is het basisbedrag van bot 999.",
    "De AAPL/USD-koers is $80; USD 10 is het basisbedrag van bot 999.",
])
def test_preposed_usd_basis_cannot_borrow_actor_without_portfolio(draft):
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    question = "Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen."
    answer = _answer(question, draft, trace)
    assert answer.status != "completed" or answer.text != draft


@pytest.mark.parametrize("draft", [
    "Het basisbedrag van mijn BTC-strategie, naast de AAPL-positiewaarde van €8, is $10.",
    "Het basisbedrag van mijn BTC-strategie, met €8 positie, is $10.",
    "Het basisbedrag van mijn BTC-strategie, na €10 kostprijs, is $10.",
])
def test_eur_side_fact_cannot_license_wrong_btc_usd_basis(draft):
    question = "Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen."
    answer = _answer(question, draft, _trace())
    assert answer.status != "completed" or answer.text != draft


@pytest.mark.parametrize("draft", [
    "Het basisbedrag, niet €10 maar USD 10, hoort bij bot 999.",
    "Het basisbedrag is €10 (USD 10 voor bot 999).",
    "Het basisbedrag is €10; USD 10 voor bot 999.",
])
def test_eur_correction_or_aside_cannot_license_wrong_bot_without_portfolio(draft):
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    question = "Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen."
    answer = _answer(question, draft, trace)
    assert answer.status != "completed" or answer.text != draft


@pytest.mark.parametrize("draft", [
    "De AAPL/USD-koers is $10.",
    "Het basisbedrag is €10; de AAPL/USD-koers is $10.",
    "Het basisbedrag is €10 (de AAPL/USD-koers is $10).",
    "De AAPL/EUR-koers is $80.",
    "De BTC/USD-koers is $80.",
])
def test_usd_strategy_base_never_certifies_an_unread_or_wrong_market_quote(draft):
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    answer = _answer(question, draft, trace)
    assert answer.status != "completed" or answer.text != draft


def test_exact_usd_market_quote_remains_available_without_portfolio():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)


@pytest.mark.parametrize("draft", [
    "AAPL/USD staat op $10.",
    "AAPL/USD noteert $10.",
    "AAPL/USD handelt op $10.",
    "AAPL/USD = $10.",
    "De waarde van AAPL/USD is $10.",
    "De AAPL/USD-koers is $10.",
])
def test_price_only_request_uses_market_fact_even_without_price_noun_in_draft(draft):
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    answer = _answer("Wat is de AAPL/USD-koers? Lees alleen.", draft, trace)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "$80" in answer.text
    assert "$10" not in answer.text


def test_price_only_request_without_completed_quote_cannot_borrow_usd_base():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] not in {"read_portfolio", "read_market_snapshot"}]
    answer = _answer("Wat is de AAPL/USD-koers? Lees alleen.",
                     "AAPL/USD staat op $10.", trace)
    assert answer.status != "completed"
    assert "$10" not in answer.text


def test_extra_requested_fact_cannot_complete_as_quote_only():
    answer = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.",
                     "De AAPL/USD-koers is $80.", _trace())
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "AAPL/USD-koers is $80" in answer.text
    assert "basisbedrag" in answer.text and "$10" in answer.text


def test_extra_requested_basis_without_parent_proof_cannot_complete_quote_only():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_saved_setup_inventory"]
    answer = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.",
                     "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed"


def test_compound_quote_and_eur_basis_keep_separate_units():
    answer = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.",
                     "De AAPL/USD-koers is $80.", deepcopy(CASE["tool_trace"]))
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "AAPL/USD-koers is $80" in answer.text
    assert "basisbedrag" in answer.text and "€10" in answer.text


@pytest.mark.parametrize("second_currency,second_amount", [
    ("EUR", 20), ("USD", 20), (None, 20), ("GBP", 20), ("EUR", None), ("EUR", "NaN"),
])
def test_compound_basis_never_selects_one_of_two_same_parent_strategies(
        second_currency, second_amount):
    trace = _trace()
    for call in trace:
        rows = call["result"]["results"]
        for row in list(rows):
            if row["scope"] == "read_linked_strategy" and row["status"] == "completed":
                other = deepcopy(row)
                other["data"]["strategy_id"] = 12051
                other["data"]["currency"] = second_currency
                other["data"]["base_amount"] = second_amount
                rows.append(other)
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                for setup in row["data"]["setups"]:
                    if setup.get("symbol") == "AAPL" and setup.get("pair") == "AAPL/USD":
                        other = deepcopy(setup["linked_strategies"][0])
                        other["strategy_id"] = 12051
                        other["currency"] = second_currency
                        other["base_amount"] = second_amount
                        setup["linked_strategies"].append(other)
    question = "Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed", (answer.reason, answer.text)


def test_compound_basis_rejects_an_unread_second_inventory_strategy():
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                for setup in row["data"]["setups"]:
                    if setup.get("symbol") == "AAPL" and setup.get("pair") == "AAPL/USD":
                        other = deepcopy(setup["linked_strategies"][0])
                        other["strategy_id"] = 12051
                        other["currency"] = "EUR"
                        setup["linked_strategies"].append(other)
    answer = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.",
                     "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed", (answer.reason, answer.text)


@pytest.mark.parametrize("selected", ["Paper-bot 7953", "strategie ID 12050"])
def test_explicit_owner_child_can_select_one_of_two_same_parent_strategies(selected):
    trace = _trace()
    for call in trace:
        rows = call["result"]["results"]
        for row in list(rows):
            if row["scope"] == "read_linked_strategy" and row["status"] == "completed":
                other = deepcopy(row)
                other["data"]["strategy_id"] = 12051
                other["data"]["currency"] = "EUR"
                other["data"]["base_amount"] = 20
                rows.append(other)
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                for setup in row["data"]["setups"]:
                    if setup.get("symbol") == "AAPL" and setup.get("pair") == "AAPL/USD":
                        other = deepcopy(setup["linked_strategies"][0])
                        other["strategy_id"] = 12051
                        other["currency"] = "EUR"
                        other["base_amount"] = 20
                        setup["linked_strategies"].append(other)
    question = f"Wat is de AAPL/USD-koers en mijn basisbedrag van mijn {selected}? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "$80" in answer.text and "$10" in answer.text and "€20" not in answer.text
    unknown = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag van mijn Paper-bot 999? Lees alleen.",
                      "De AAPL/USD-koers is $80.", trace)
    assert unknown.status != "completed"


def _two_same_strategy_bot_calls():
    trace = _trace()
    first_bot = next(row for call in trace for row in call["result"]["results"]
                     if row["scope"] == "read_linked_bot" and row["status"] == "completed")
    sibling = deepcopy(first_bot)
    sibling["data"]["bot_id"] = 7954
    sibling["data"]["name"] = "Second AAPL Paper bot"
    second_call = deepcopy(trace[0])
    second_call["call_id"] = "own-second-bot-read"
    second_call["result"]["results"] = [sibling]
    trace.append(second_call)
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                for setup in row["data"]["setups"]:
                    if setup.get("symbol") == "AAPL" and setup.get("pair") == "AAPL/USD":
                        child = deepcopy(setup["linked_bots"][0])
                        child["bot_id"] = 7954
                        child["name"] = "Second AAPL Paper bot"
                        setup["linked_bots"].append(child)
    return trace


def test_explicit_bot_uses_its_own_separate_read_with_coherent_sibling():
    trace = _two_same_strategy_bot_calls()
    question = "Wat is de AAPL/USD-koers en mijn basisbedrag van mijn Paper-bot 7953? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "$80" in answer.text and "$10" in answer.text
    assert "7953" in answer.text and "7954" not in answer.text
    generic = _answer("Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.",
                      "De AAPL/USD-koers is $80.", trace)
    assert generic.status == "completed", (generic.reason, generic.text)
    assert "7953" not in generic.text and "7954" not in generic.text


def test_separate_read_executor_bot_calls_keep_explicit_owner_actor():
    trace = _two_same_strategy_bot_calls()
    projections = {row["data"]["bot_id"]: deepcopy(row["data"])
                   for call in trace for row in call["result"]["results"]
                   if row["scope"] == "read_linked_bot" and row["status"] == "completed"}
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                      if row["scope"] != "read_linked_bot"]
    async def execute_tool(**kwargs):
        return SimpleNamespace(result=deepcopy(projections[kwargs["selector"]["bot_id"]]),
            success=True, as_of=None, selector=kwargs["selector"], availability="available",
            freshness_status="fresh", source="public_owner_fixture", asset="AAPL", error_codes=[])
    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="two-owner-bots")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    base = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {"asset": "AAPL"})
    for bot_id in (7953, 7954):
        call = replace(base, inputs={"asset": "AAPL", "setup_id": 16454,
                                     "strategy_id": 12050, "bot_id": bot_id},
                       read_tools=("read_linked_bot",))
        result = asyncio.run(executor(call))
        assert [(row["scope"], row["status"], row["data"]["bot_id"])
                for row in result["results"]] == [("read_linked_bot", "completed", bot_id)]
        trace.append({"call_id": f"actual-read-{bot_id}", "result": result})
    question = "Wat is de AAPL/USD-koers en mijn basisbedrag van mijn Paper-bot 7953? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "$80" in answer.text and "$10" in answer.text
    assert "7953" in answer.text and "7954" not in answer.text


@pytest.mark.parametrize("variant", ["same_id_conflict", "inventory_edge", "unknown_mode"])
def test_selected_bot_conflict_is_not_excused_by_another_owner_bot(variant):
    trace = _two_same_strategy_bot_calls()
    if variant == "same_id_conflict":
        sibling = next(row for call in trace if call.get("call_id") == "own-second-bot-read"
                       for row in call["result"]["results"])
        sibling["data"]["bot_id"] = 7953
        sibling["data"]["name"] = "Conflicting name for same bot"
    elif variant == "inventory_edge":
        for call in trace:
            for row in call["result"]["results"]:
                if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                    for setup in row["data"]["setups"]:
                        if setup.get("symbol") == "AAPL" and setup.get("pair") == "AAPL/USD":
                            setup["linked_bots"][0]["strategy_id"] = 999
    else:
        for call in trace:
            for row in call["result"]["results"]:
                if row["scope"] == "read_linked_bot" and row["data"].get("bot_id") == 7953:
                    row["data"]["is_live"] = None
    question = "Wat is de AAPL/USD-koers en mijn basisbedrag van mijn Paper-bot 7953? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed", (answer.reason, answer.text)


def test_other_extra_price_topic_cannot_complete_as_quote_only():
    answer = _answer("Wat is de AAPL/USD-koers en mijn stop? Lees alleen.",
                     "De AAPL/USD-koers is $80.", _trace())
    assert answer.status != "completed"


@pytest.mark.parametrize("question", [
    "Wat was de AAPL/USD-koers op 18 december 2026? Lees alleen.",
    "Wat was de AAPL/USD-koers op 2026-12-19? Lees alleen.",
    "Wat was de AAPL/USD-koers op 18 december 2026 in Europe/Amsterdam? Lees alleen.",
])
def test_current_quote_cannot_complete_a_historical_date_request(question):
    answer = _answer(question, "De AAPL/USD-koers is $80.", _trace())
    assert answer.status != "completed"
    assert "18 december" not in answer.text or "geen" in answer.text.lower()


def test_yesterday_never_uses_a_quote_observed_today():
    trace = _trace()
    observed = datetime.now(ZoneInfo("Europe/Amsterdam")).replace(
        hour=12, minute=0, second=0, microsecond=0).astimezone(timezone.utc).isoformat()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["as_of"] = observed
                row["data"]["as_of"] = observed
                row["data"]["source_observed_at"] = observed
                row["data"]["source_observed_at_utc"] = observed
                row["data"]["source_observed_at_amsterdam"] = datetime.fromisoformat(
                    observed).astimezone(ZoneInfo("Europe/Amsterdam")).strftime("%Y-%m-%d %H:%M:%S %Z")
    answer = _answer("Wat was de AAPL/USD-koers gisteren? Lees alleen.",
                     "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed"


def test_matching_observation_day_can_answer_with_attributed_local_clock():
    answer = _answer("Wat was de AAPL/USD-koers op 20 december 2026? Lees alleen.",
                     "De AAPL/USD-koers is $80.", _trace())
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "20 december 2026" in answer.text and "$80" in answer.text
    assert "CET" in answer.text


@pytest.mark.parametrize("freshness,availability,expected_completed", [
    ("stale", "stale", True), ("unknown", "available", True),
    ("stale", "unavailable", False), ("unknown", "unavailable", False),
])
def test_historical_observation_certification_is_separate_from_current_age(
        freshness, availability, expected_completed):
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["freshness"] = freshness
                row["availability"] = availability
    historical = _answer("Wat was de AAPL/USD-koers op 20 december 2026? Lees alleen.",
                         "De AAPL/USD-koers is $80.", trace)
    assert (historical.status == "completed") is expected_completed, (historical.reason, historical.text)
    current = _answer("Wat is de AAPL/USD-koers? Lees alleen.",
                      "De AAPL/USD-koers is $80.", trace)
    assert current.status != "completed"


def test_stale_historical_observation_requires_consistent_real_clock_and_day():
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["freshness"] = "stale"
                row["availability"] = "stale"
                row["data"]["source_observed_at_utc"] = "2026-12-19T11:36:16+00:00"
    wrong_clock = _answer("Wat was de AAPL/USD-koers op 20 december 2026? Lees alleen.",
                          "De AAPL/USD-koers is $80.", trace)
    assert wrong_clock.status != "completed"
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["data"]["source_observed_at_utc"] = row["data"]["as_of"]
    wrong_day = _answer("Wat was de AAPL/USD-koers op 18 december 2026? Lees alleen.",
                        "De AAPL/USD-koers is $80.", trace)
    assert wrong_day.status != "completed"


def test_future_source_clock_cannot_certify_a_historical_observation():
    trace = _trace()
    observed = "2099-12-20T11:36:16+00:00"
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["as_of"] = observed
                row["freshness"] = "stale"
                row["availability"] = "stale"
                row["data"]["as_of"] = observed
                row["data"]["source_observed_at"] = observed
                row["data"]["source_observed_at_utc"] = observed
                row["data"]["source_observed_at_amsterdam"] = "2099-12-20 12:36:16 CET"
    answer = _answer("Wat was de AAPL/USD-koers op 20 december 2099? Lees alleen.",
                     "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed"


def test_requested_time_zone_controls_which_observation_day_matches():
    trace = _trace()
    observed = "2026-12-19T23:30:00+00:00"
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot" and row["status"] == "completed":
                row["as_of"] = observed
                row["data"]["as_of"] = observed
                row["data"]["source_observed_at"] = observed
                row["data"]["source_observed_at_utc"] = observed
                row["data"]["source_observed_at_amsterdam"] = datetime.fromisoformat(
                    observed).astimezone(ZoneInfo("Europe/Amsterdam")).strftime("%Y-%m-%d %H:%M:%S %Z")
    local = _answer("Wat was de AAPL/USD-koers op 20 december 2026 in Europe/Amsterdam? Lees alleen.",
                    "De AAPL/USD-koers is $80.", trace)
    assert local.status == "completed", (local.reason, local.text)
    assert "20 december 2026" in local.text and "CET" in local.text
    utc = _answer("Wat was de AAPL/USD-koers op 20 december 2026 UTC? Lees alleen.",
                  "De AAPL/USD-koers is $80.", trace)
    assert utc.status != "completed"


def test_matching_historical_quote_does_not_drop_an_extra_basis_request():
    answer = _answer("Wat was de AAPL/USD-koers op 20 december 2026 en mijn basisbedrag? Lees alleen.",
                     "De AAPL/USD-koers is $80.", _trace())
    assert answer.status != "completed"


def test_matching_day_does_not_certify_an_unread_requested_hour():
    answer = _answer("Wat was de AAPL/USD-koers op 20 december 2026 om 23:00 CET? Lees alleen.",
                     "De AAPL/USD-koers is $80.", _trace())
    assert answer.status != "completed"


def test_equal_strategy_base_and_market_quote_need_separate_source_roles():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot":
                row["data"]["price"] = 10
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $10.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)


def test_legacy_market_data_observation_aliases_ground_quote_without_utc_field():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot":
                row["data"].pop("source_observed_at_utc", None)
                row["data"].pop("source_observed_at", None)
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status == "completed", (answer.reason, answer.text)


@pytest.mark.parametrize("change", [
    {"quote_currency": "USDT"},
    {"pair": "AAPL/EUR"},
    {"market_id": 999},
    {"source_observed_at_utc": None},
    {"source_observed_at_utc": None, "source_observed_at": None, "as_of": None},
    {"as_of": "2026-12-20T12:36:16+00:00"},
    {"price": 10},
])
def test_usd_quote_requires_exact_unit_amount_and_source_moment(change):
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
        for row in call["result"]["results"]:
            if row["scope"] == "read_market_snapshot":
                row["data"].update(change)
                if "as_of" in change:
                    row["as_of"] = change["as_of"]
    question = "Wat is de AAPL/USD-koers? Lees alleen."
    answer = _answer(question, "De AAPL/USD-koers is $80.", trace)
    assert answer.status != "completed" or answer.text != "De AAPL/USD-koers is $80."


def test_unconfirmed_saved_level_currency_does_not_inherit_usd_from_quote():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
                                     if row["scope"] != "read_portfolio"]
    question = "Wat is de opgeslagen AAPL-instap? Lees alleen."
    answer = _answer(question, "De AAPL-instap is US$100.", trace)
    assert answer.status != "completed" or answer.text != "De AAPL-instap is US$100."


def test_incoherent_current_strategy_instrument_cannot_ground_usd_amount():
    trace = _trace()
    for call in trace:
        for row in call["result"]["results"]:
            if row["scope"] == "read_linked_strategy" and row["status"] == "completed":
                row["data"]["symbol"] = "BTC"
    question = "Wat is de basisinleg van mijn AAPL-strategie? Lees alleen."
    draft = "De basisinleg van mijn AAPL-strategie is $10."
    answer = _answer(question, draft, trace)
    assert answer.status != "completed" or answer.text != draft


def test_missing_optional_portfolio_does_not_bypass_requested_strategy_identity():
    trace = _trace()
    for call in trace:
        call["result"]["results"] = [row for row in call["result"]["results"]
            if row["scope"] != "read_portfolio"]
    wrong = _answer("Wat is de basisinleg van mijn BTC-strategie? Lees alleen.",
        "De basisinleg van mijn BTC-strategie is $10.", trace)
    assert wrong.status != "completed" or "BTC-strategie is $10" not in wrong.text
    correct = _answer("Wat is de basisinleg van mijn AAPL-strategie? Lees alleen.",
        "De basisinleg van mijn AAPL-strategie is $10.", trace)
    assert correct.status == "completed", (correct.reason, correct.text)


def test_inventory_child_currency_or_amount_conflict_cannot_ground_current_usd_amount():
    question = "Wat is de basisinleg van mijn AAPL-strategie? Lees alleen."
    draft = "De basisinleg van mijn AAPL-strategie is $10."
    for field, altered in (("currency", "EUR"), ("base_amount", "20")):
        trace = _trace()
        for call in trace:
            for row in call["result"]["results"]:
                if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                    row["data"]["setups"][0]["linked_strategies"][0][field] = altered
        answer = _answer(question, draft, trace)
        assert answer.status != "completed" or answer.text != draft, field
