"""Public synthetic regressions for compound position subjects and incidental fills."""

import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import asyncio
import pytest

from backend.services.asset_catalog_service import mentioned_catalog_symbols, positive_trading_pair_mentions
from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_run_service import _minimal_read_answer


FIXTURES = Path(__file__).parent / "fixtures"
SCREENSHOT_QUESTION = (
    "Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. "
    "Wat zou jij in mijn situatie doen? Lees alleen."
)


def test_stock_portfolio_eur_value_cannot_borrow_usd_quote_unit():
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier as V
    case = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    evidence = tuple(row for call in case["tool_trace"] for row in call["result"]["results"])
    def supported(answer):
        return V._amounts_supported(answer=answer, message=case["question"],
            previous_answer="", evidence=evidence)
    assert not supported("Je Paper-positie is 0,1 AAPL, met een huidige waardering van $8. De AAPL/USD-koers is $80.")
    assert not supported("Je Paper-positie is momenteel $8 waard.")
    assert not supported("Je Paper-positie is momenteel €80 waard.")
    for wrong_value in (
        "Mijn AAPL-positie heeft een positiewaarde van $8.",
        "Mijn huidige AAPL-positiewaarde is $8.",
        "De actuele waarde van mijn AAPL-positie is $8.",
        "De waarde van mijn Paper-positie is $8.",
        "Je positie in AAPL heeft nu een waarde van $8.",
        "De waarde van mijn Paper-positie in AAPL is $8. De AAPL/USD-koers is $80.",
        "De actuele positiewaarde van AAPL bedraagt $8. De AAPL/USD-koers is $80.",
    ):
        assert not supported(wrong_value), wrong_value
    assert supported("Je Paper-positie is 0,1 AAPL, met een huidige waardering van €8. De AAPL/USD-koers is $80.")
    assert supported("Je Paper-positie is 0,1 AAPL, met een huidige waardering van €8 en de quote is $80.")
    assert supported("De waarde van mijn Paper-positie is €8 en de AAPL/USD-koers is $80.")
    assert supported("De AAPL/USD-koers is 80 USD.")
    assert supported("De AAPL-koers is $80.")
    assert supported("De AAPL/USD-koers is USD 80.")
    assert not supported("De waarde van mijn Paper-positie is 8 USD.")
    assert not supported("De actuele positiewaarde van AAPL bedraagt 8 dollar.")
    assert not supported("De actuele waarde van mijn AAPL-positie is $80.")
    assert not supported("De actuele positiewaarde van AAPL volgens de koers is $80.")
    coincident = deepcopy(evidence)
    for row in coincident:
        if row.get("scope") == "read_market_snapshot" and row.get("status") == "completed":
            row["data"]["price"] = 8.0
    assert not V._amounts_supported(answer="De waarde van mijn Paper-positie is $8.",
        message=case["question"], previous_answer="", evidence=tuple(coincident))
    assert V._portfolio_valuation_unit_supported("De AAPL/USD-koers is $8.", tuple(coincident))
    wrong_market = deepcopy(evidence)
    for row in wrong_market:
        if row.get("scope") == "read_market_snapshot" and row.get("status") == "completed":
            row["data"]["pair"] = "AAPL/EUR"
    assert not V._portfolio_valuation_unit_supported("De AAPL/USD-koers is $80.", tuple(wrong_market))
    unknown_quote_time = deepcopy(evidence)
    for row in unknown_quote_time:
        if row.get("scope") == "read_market_snapshot" and row.get("status") == "completed":
            row["data"]["source_observed_at_utc"] = None
    assert not V._portfolio_valuation_unit_supported("De AAPL/USD-koers is $80.", tuple(unknown_quote_time))
    own_bot_id = next(row["data"]["bots"][0]["bot_id"] for row in evidence
                      if row.get("scope") == "read_portfolio" and row.get("status") == "completed")
    trace = deepcopy(evidence)
    for row in trace:
        if row.get("scope") == "read_portfolio" and row.get("status") == "completed":
            row["data"]["bots"].append(dict(row["data"]["bots"][0], bot_id=999,
                position_value_eur=3.0))
    assert V._portfolio_valuation_unit_supported(f"Bot {own_bot_id}: huidige waardering van €8.", tuple(trace))
    assert not V._portfolio_valuation_unit_supported(f"Bot {own_bot_id}: huidige waardering van €3.", tuple(trace))
    live = deepcopy(evidence)
    for row in live:
        if row.get("scope") == "read_portfolio" and row.get("status") == "completed":
            row["data"]["environment"] = "live"
            row["data"]["bots"][0]["is_live"] = True
    assert V._portfolio_valuation_unit_supported("Mijn Live-positie in AAPL heeft een huidige waardering van €8.", tuple(live))
    assert supported("De AAPL/USD-koers is $80. Een afzonderlijke USD-raming op basis van 0,1 AAPL × $80 is $8.")
    assert not supported("Een afzonderlijke USD-raming op basis van 0,1 AAPL × $80 is $9.")
    assert not supported("Een afzonderlijke USD-raming op basis van 0,2 AAPL × $80 is $16.")
    usd_strategy = deepcopy(evidence)
    for row in usd_strategy:
        if row.get("scope") == "read_linked_strategy" and row.get("status") == "completed":
            row["data"]["currency"] = "USD"
        if row.get("scope") == "read_saved_setup_inventory" and row.get("status") == "completed":
            for setup in row["data"]["setups"]:
                for child in setup.get("linked_strategies") or []:
                    child["currency"] = "USD"
    assert V._portfolio_valuation_unit_supported("De opgeslagen basisinleg is $10.", tuple(usd_strategy),
        user_message="Wat is de basisinleg van mijn AAPL-strategie? Lees alleen.")


def test_wrong_stock_portfolio_dollar_unit_recovers_current_eur_owner_facts():
    case = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    draft = "Je Paper-positie is 0,1 AAPL, met een huidige waardering van $8. De AAPL/USD-koers is $80."
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=draft, tool_trace=case["tool_trace"],
            turn_contract=case["turn_contract"], answer_kind="free_text", uses_previous_response=False))
    answer = _minimal_read_answer(message=case["question"], prepared=prepared,
        owner_user_id=7, conversation_id="public-stock-role", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "€8,00" in answer.text and "$8" not in answer.text
    assert "AAPL/USD" in answer.text and "90–100" in answer.text


def test_current_position_risk_and_return_to_pair_are_closed_owner_read_subjects():
    current = ("Mijn Etherpositie staat rood. Wat zou jij doen met mijn plan en het risico "
               "als er geen automatische stop is? Lees alleen.")
    returning = "Terug naar mijn BTC/EUR-positie: welk plan hoort daarbij? Lees alleen."
    assert current_position_plan_request(current)
    assert current_position_plan_request(returning)
    for question in (current, returning):
        plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
        assert plan and {"read_portfolio", "read_active_setup", "read_linked_strategy"} <= set(plan.read_tools)
        for tail in ("Mijn bot heet Onbekend.", "Gebruik een ander plan.",
                     "Koop nu.", "Vorige maand was het anders."):
            assert not current_position_plan_request(question + " " + tail)


def test_return_to_owned_pair_reads_held_parent_before_model_sibling_name():
    from dataclasses import replace
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    from backend.tests.test_cfo_position_plan_parent import parent_executor
    question = "Terug naar mijn BTC/EUR-positie: welk plan hoort daarbij? Lees alleen."
    executor, calls = parent_executor()
    executor.position_plan_request = {"asset": "BTC", "quote": "EUR", "message": question}
    selected = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "BTC/EUR", "quote_currency": "EUR"})
    result = asyncio.run(executor(selected))
    assert result["position_plan_resolution"]["status"] == "resolved_current_parent"
    assert result["turn_request"]["target_ids"] == [77]
    dependent = [call for call in calls if call["tool_name"] in {
        "read_active_setup", "read_linked_strategy", "read_linked_bot"}]
    assert dependent and all(call["selector"]["setup_id"] == 77 for call in dependent)
    assert all(call["selector"].get("setup_name") != "Nieuw plan zonder positie"
               for call in dependent)

    # An explicit Main sibling is a different query. Its owner adapter must
    # report the missing sibling instead of returning the position parent 77.
    sibling = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "BTC/EUR", "quote_currency": "EUR", "setup_name": "Nieuw plan zonder positie"})
    sibling = replace(sibling, inputs={**sibling.inputs, "setup_id": 78})
    other, other_calls = parent_executor()
    other.position_plan_request = {"asset": "BTC", "quote": "EUR", "message": question}
    original = other.reads.execute_tool

    async def owner_read(**kwargs):
        read = await original(**kwargs)
        if kwargs["selector"].get("setup_id") == 78:
            return SimpleNamespace(result={}, success=False, as_of=None,
                selector=kwargs["selector"], availability="unavailable",
                freshness_status="unknown", source="owner_fixture", asset="BTC",
                error_codes=["setup_not_found"])
        return read

    other.reads = SimpleNamespace(execute_tool=owner_read)
    wrong = asyncio.run(other(sibling))
    assert "position_plan_resolution" not in wrong
    assert any(call["selector"].get("setup_id") == 78 for call in other_calls)
    assert not any(row["scope"] == "read_active_setup" and row["status"] == "completed"
                   for row in wrong["results"])


def test_compound_catalog_position_requires_the_same_owner_bundle_as_spaced_alias():
    assert mentioned_catalog_symbols(SCREENSHOT_QUESTION) == {"BTC"}
    assert current_position_plan_request(SCREENSHOT_QUESTION)
    plan = coach_evidence_plan(SCREENSHOT_QUESTION, named_asset_count=1, read_only=True)
    assert plan is not None
    assert {"read_portfolio", "read_saved_setup_inventory", "read_active_setup",
            "read_linked_strategy", "read_asset_scores", "read_bot_status"} <= set(plan.read_tools)


def test_compound_position_never_selects_unknown_multiasset_or_excluded_pair():
    assert mentioned_catalog_symbols("Mijn Fabelcoinpositie staat rood.") == set()
    assert mentioned_catalog_symbols("Mijn Bitcoinpositieweek staat rood.") == set()
    multiple = ("Mijn Bitcoinpositie en Solanapositie staan rood. "
                "Wat zou jij in mijn situatie doen? Lees alleen.")
    assert mentioned_catalog_symbols(multiple) == {"BTC", "SOL"}
    assert not current_position_plan_request(multiple)
    assert coach_evidence_plan(multiple, named_asset_count=2, read_only=True) is None
    excluded = SCREENSHOT_QUESTION + " Niet BTC/USDT."
    assert positive_trading_pair_mentions(excluded) == set()
    assert not current_position_plan_request(excluded)


def test_unrelated_completed_paper_fill_cannot_erase_current_stock_coaching():
    stock = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    history = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in history["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    unrelated = next(deepcopy(row) for call in case["tool_trace"]
                     for row in call["result"]["results"]
                     if row["scope"] == "read_review_history" and row["data"].get("paper_fills"))
    trace = deepcopy(stock["tool_trace"])
    contract = deepcopy(stock["turn_contract"])
    own_bot = next(row["data"]["bot_id"] for call in trace
                   for row in call["result"]["results"]
                   if row["scope"] == "read_linked_bot" and row["status"] == "completed")
    question = (f"Apple is vandaag goedkoper, maar mijn Paper-bot {own_bot} koopt niet. "
                "Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.")
    contract["question"] = question

    def answer(calls, draft):
        prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
            response=SimpleNamespace(text=draft, tool_trace=tuple(calls), turn_contract=contract,
                                     uses_previous_response=False, answer_kind="free_text", model_led_coach=True))
        return _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
                                    conversation_id="public-incidental-fill", user_time_zone="Europe/Amsterdam")

    baseline = answer(trace, "Ik kan dit nog niet onderbouwen met betrouwbare gegevens.")
    assert baseline.status == "completed" and "90–100" in baseline.text
    trace.append({"name": "get_decision_history", "result": {"results": [unrelated]}})
    observed = answer(trace, baseline.text)
    assert observed.status == "completed", (observed.reason, observed.text)
    assert "90–100" in observed.text and "AAPL/USD" in observed.text
    assert "BTC" not in observed.text and "10303" not in observed.text
    wrong = answer(trace, "De BTC-uitvoering gebeurde om 10:09:17 UTC.")
    assert wrong.status == "completed" and wrong.text == observed.text
    assert "BTC" not in wrong.text and "10:09:17 UTC" not in wrong.text


def test_same_bot_incidental_fill_still_uses_only_typed_current_plan_facts():
    stock = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    history = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in history["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    fill_row = next(deepcopy(row) for call in case["tool_trace"]
                    for row in call["result"]["results"]
                    if row["scope"] == "read_review_history" and row["data"].get("paper_fills"))
    trace = deepcopy(stock["tool_trace"])
    bot_id = next(row["data"]["bot_id"] for call in trace
                  for row in call["result"]["results"] if row["scope"] == "read_linked_bot")
    fill_row["data"]["paper_fills"][0].update(bot_id=bot_id, symbol="AAPL")
    trace.append({"name": "get_decision_history", "result": {"results": [fill_row]}})
    question = (f"Apple is vandaag goedkoper, maar mijn Paper-bot {bot_id} koopt niet. "
                "Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.")
    contract = deepcopy(stock["turn_contract"])
    contract["question"] = question
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="De AAPL-uitvoering was om 10:09:17 UTC.",
                                 tool_trace=tuple(trace), turn_contract=contract,
                                 uses_previous_response=False, answer_kind="free_text", model_led_coach=True))
    answer = _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
                                  conversation_id="public-own-incidental-fill", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "90–100" in answer.text and "AAPL/USD" in answer.text
    assert "uitvoering" not in answer.text.casefold() and "10:09:17 UTC" not in answer.text


def test_historical_execution_plus_current_question_keeps_typed_fill_boundary():
    from backend.services.finn_v2_bot_decision_advice_contract import asks_bot_execution_readback
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    question = case["question"] + " Wat betekent dat voor mijn huidige plan?"
    assert asks_bot_execution_readback(question, allow_other_domains=True, include_inflected_past=True)
    answer = _minimal_read_answer(message=question,
        prepared=prepared_read(question, case["answer"], case["tool_trace"]),
        owner_user_id=7, conversation_id="public-historical-plus-plan",
        user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required"
    assert "2026-11-27 10:09:17 CET" in answer.text
    assert "10:09:17 UTC" not in answer.text


def test_past_order_question_with_plan_keeps_typed_history_boundary():
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    question = "Wat gebeurde met de order van mijn bot gisteren en wat betekent dat voor mijn plan? Lees alleen."
    answer = _minimal_read_answer(message=question,
        prepared=prepared_read(question, case["answer"], case["tool_trace"]),
        owner_user_id=7, conversation_id="public-past-order-plus-plan",
        user_time_zone="Europe/Amsterdam")
    assert answer.status in {"clarification_required", "unavailable"}
    assert "10:09:17 UTC" not in answer.text


@pytest.mark.parametrize("route", ["native_unspecified", "native_correct", "native_wrong_quote"])
def test_screenshot_question_frontdoor_binds_owner_position_not_usdt_page(monkeypatch, route):
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_cfo_position_plan_parent import parent_executor, parent_reads
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call
    import backend.services.finn_v2_responses_front_door as front_module

    fake = FakeResponses(
        response("position-read", calls=(tool_call("read", "get_active_plan_and_strategy",
            {"asset": "BTC", "quote_currency": "EUR" if route == "native_correct" else "USDT"}),)),
        response("position-answer", text="Ik controleer eerst het huidige plan van deze positie."),
    )
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="public-bitcoin-compound", model_led_coach=True,
    )
    source = parent_reads()
    inventory = source["results"][1]["data"]
    inventory["quote_currency_filter"] = None
    other = inventory["setups"][0]
    other.update(pair="BTC/USDT", quote_currency="USDT", market_id=3)
    executor, calls = parent_executor(source)
    executor.named_personal_pair = None
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    result = asyncio.run(front.run(
        message=SCREENSHOT_QUESTION, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None,
        workspace_hints={"page": "/bot", "symbol": "BTC", "quote_currency": "USDT",
                         "bot_id": 999, "time_zone": "Europe/Amsterdam"},
    ))
    assert result.model_owned_read_admission is not None
    assert result.proposal_analysis is None
    assert result.response.text == "Ik controleer eerst het huidige plan van deze positie."
    assert executor.position_plan_request is None
    assert not any(row["selector"].get("bot_id") == 999 for row in calls)
    submitted = [row["selector"].get("quote_currency") for row in calls
                 if row["tool_name"] == "read_active_setup"]
    assert submitted and submitted[-1] == ("EUR" if route == "native_correct" else "USDT")
    # The screenshot has no selected quote. A page hint and a Main-selected
    # USDT read cannot certify that the EUR position's saved parent was read.
    from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
    assert position_plan_inventory_target(SCREENSHOT_QUESTION, source, asset="BTC", quote=None) is None
    assert position_plan_inventory_target(SCREENSHOT_QUESTION, source, asset="BTC", quote="EUR")["setup_id"] == 77


def test_two_named_bots_with_one_explicit_pair_keep_separate_saved_decisions():
    question = ("Vergelijk bot 129 met mijn BTC/EUR-bot 304: wat betekent hun "
                "laatste besluit voor mijn plan? Lees alleen.")
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    assert plan is not None and set(plan.topics) == {"setup", "bot"}
    history = {"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [
            {"bot_id": 129, "symbol": "BTC", "bot_pair_bound": False, "pair": None,
             "action": "hold", "is_live": False,
             "decision_at": "2026-12-20T13:00:00+00:00"},
            {"bot_id": 304, "symbol": "BTC", "bot_pair_bound": True,
             "pair": "BTC/EUR", "action": "buy", "is_live": False,
             "decision_at": "2026-11-27T09:08:55+00:00"},
        ],
    }}
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="Ik kan de botten niet eenduidig vergelijken.",
            tool_trace=({"name": "get_decision_history", "result": {"results": [history]}},),
            turn_contract={"question": question, "coach_evidence_plan": {
                "topics": plan.topics, "read_tools": plan.read_tools}},
            uses_previous_response=False, answer_kind="free_text"))
    answer = _minimal_read_answer(message=question, prepared=prepared,
                                  owner_user_id=7, conversation_id="public-two-bots")
    assert "Bot #129" in answer.text and "Bot #304" in answer.text
    assert "vast handelspaar voor deze bot is niet bevestigd" in answer.text
    assert "vaste botpaar is BTC/EUR" in answer.text
    assert "Bot #129" in answer.text and "2026-12-20 13:00:00 UTC" in answer.text
    assert "Bot #304" in answer.text and "2026-11-27 09:08:55 UTC" in answer.text
    assert answer.text.index("2026-12-20 13:00:00 UTC") < answer.text.index("Bot #304")
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    assert current_source_moments_supported(answer.text, (history,), question=question,
                                            typed_recovery=True)
    assert not current_source_moments_supported(
        answer.text.replace("2026-12-20 13:00:00 UTC", "2026-12-20 14:00:00 UTC"),
        (history,), question=question, typed_recovery=True)


def test_two_pair_bound_bots_never_get_an_invented_unbound_bot_question():
    question = ("Vergelijk bot 129 met mijn BTC/EUR-bot 304: wat betekent hun "
                "laatste besluit voor mijn plan? Lees alleen.")
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    history = {"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [
            {"bot_id": 129, "symbol": "BTC", "bot_pair_bound": True,
             "pair": "BTC/EUR", "action": "hold", "is_live": False,
             "decision_at": "2026-12-20T13:00:00+00:00"},
            {"bot_id": 304, "symbol": "BTC", "bot_pair_bound": True,
             "pair": "BTC/EUR", "action": "buy", "is_live": False},
        ],
    }}
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="Ik kan de botten niet eenduidig vergelijken.",
            tool_trace=({"name": "get_decision_history", "result": {"results": [history]}},),
            turn_contract={"question": question, "coach_evidence_plan": {
                "topics": plan.topics, "read_tools": plan.read_tools}},
            uses_previous_response=False, answer_kind="free_text"))
    answer = _minimal_read_answer(message=question, prepared=prepared,
                                  owner_user_id=7, conversation_id="public-two-bound-bots")
    assert answer.status == "clarification_required"
    assert "Bot #129" in answer.text and "Bot #304" in answer.text
    assert answer.text.count("vaste botpaar is BTC/EUR") == 2
    assert "zonder bevestigd handelspaar" not in answer.text
    assert "Welke opgeslagen planrelatie" in answer.text
    assert "2026-12-20 13:00:00 UTC" in answer.text
    assert "beslismoment onbevestigd" in answer.text


def test_two_bot_projection_refuses_conflicting_decision_clock_for_one_actor():
    from backend.services.finn_v2_source_moment_partial import render_source_moment_partial
    question = "Vergelijk bot 129 met mijn BTC/EUR-bot 304: wat betekent hun laatste besluit? Lees alleen."
    rows = [
        {"bot_id": 129, "action": "hold", "is_live": False,
         "decision_at": "2026-12-20T13:00:00+00:00"},
        {"bot_id": 129, "action": "hold", "is_live": False,
         "decision_at": "2026-12-20T14:00:00+00:00"},
        {"bot_id": 304, "action": "buy", "is_live": False,
         "bot_pair_bound": True, "pair": "BTC/EUR",
         "decision_at": "2026-11-27T09:08:55+00:00"},
    ]
    evidence = ({"scope": "read_review_history", "status": "completed",
                 "data": {"latest_bot_decisions": rows}},)
    answer = render_source_moment_partial(question=question, evidence=evidence,
                                          require_facts=True)
    assert answer and "bot #129" in answer and "Bot #304" in answer
    assert "Voor bot #129 kan ik geen eenduidig opgeslagen besluit bevestigen" in answer
    assert "2026-12-20 13:00:00 UTC" not in answer
    assert "2026-12-20 14:00:00 UTC" not in answer
    assert "2026-11-27 09:08:55 UTC" in answer


def test_two_bot_projection_never_promotes_a_conflicting_pair_or_action_request():
    from backend.services.finn_v2_source_moment_partial import render_source_moment_partial
    evidence = ({"scope": "read_review_history", "status": "completed", "data": {
        "latest_bot_decisions": [
            {"bot_id": 129, "bot_pair_bound": False, "pair": None,
             "action": "hold", "is_live": False},
            {"bot_id": 304, "bot_pair_bound": True, "pair": "BTC/USDT",
             "action": "buy", "is_live": False},
        ],
    }},)
    question = "Vergelijk bot 129 met mijn BTC/EUR-bot 304: wat betekent hun laatste besluit? Lees alleen."
    answer = render_source_moment_partial(question=question, evidence=evidence, require_facts=True)
    assert answer is not None and "Bot #129" in answer and "Bot #304" in answer
    assert "BTC/EUR" not in answer and "vaste botpaar is BTC/USDT" in answer
    assert render_source_moment_partial(
        question="Vergelijk bot 129 met bot 304 en voer de koop uit.",
        evidence=evidence, require_facts=True,
    ) is None


def test_current_held_plan_and_stop_survive_same_asset_other_bot_history():
    position = json.loads((FIXTURES / "cfo_current_position_read_context.json").read_text())
    history = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in history["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    other_history = next(deepcopy(row) for call in case["tool_trace"]
                         for row in call["result"]["results"]
                         if row["scope"] == "read_review_history" and row["data"].get("paper_fills"))
    trace = deepcopy(position["tool_trace"])
    trace.append({"name": "get_decision_history", "result": {"results": [other_history]}})
    question = position["question"]
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="Ik heb je portefeuille gelezen, maar kan de overige gegevens niet koppelen.",
            tool_trace=tuple(trace), turn_contract=position["turn_contract"],
            uses_previous_response=False, answer_kind="free_text", model_led_coach=True))
    answer = _minimal_read_answer(message=question, prepared=prepared,
                                  owner_user_id=7, conversation_id="public-same-asset-incidental",
                                  user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "BTC/EUR" in answer.text and "90–100" in answer.text
    assert "stoporder" in answer.text and "10:09:17 UTC" not in answer.text
    assert "10303" not in answer.text


def test_multiple_saved_plans_do_not_hide_unique_held_parent_with_incidental_fill():
    position = json.loads((FIXTURES / "cfo_current_position_read_context.json").read_text())
    history = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in history["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    other_history = next(deepcopy(row) for call in case["tool_trace"]
                         for row in call["result"]["results"]
                         if row["scope"] == "read_review_history" and row["data"].get("paper_fills"))
    question = ("Ik heb meerdere Bitcoin-plannen en mijn positie staat rood. Welk plan hoort bij "
                "mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.")
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    contract = deepcopy(position["turn_contract"])
    contract["question"] = question
    contract["coach_evidence_plan"].update(topics=plan.topics, read_tools=plan.read_tools)
    trace = deepcopy(position["tool_trace"])
    trace.append({"name": "get_decision_history", "result": {"results": [other_history]}})
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text="Ik heb de portefeuille gelezen. Welk plan bedoel je?",
            tool_trace=tuple(trace), turn_contract=contract,
            uses_previous_response=False, answer_kind="free_text", model_led_coach=True))
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="public-multiple-plans-held", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "via bot 7769 gekoppeld" in answer.text and "90–100" in answer.text
    assert "10303" not in answer.text and "Welk plan bedoel je" not in answer.text


def test_historical_question_retains_registered_cost_when_value_unavailable():
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    fixture = json.loads((FIXTURES / "cfo_wrong_zone_public_answers.json").read_text())
    case = next(row for row in fixture["cases"] if row["id"] == "historical_link_paper_ledger_clock")
    rows = [deepcopy(row) for call in case["tool_trace"] for row in call["result"]["results"]]
    for row in rows:
        if row.get("scope") == "read_portfolio":
            row["data"]["valuation_available"] = False
            row["data"]["valuation_as_of"] = None
            bot = row["data"]["bots"][0]
            bot["valuation_available"] = False
            bot["valuation_status"] = "unavailable"
            bot["position_value_eur"] = None
    question = ("Bot 10303 had een koopvoorstel op 27 november. Is de uitgevoerde order "
                "daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.")
    facts = known_read_facts(question, tuple(rows), "nl", user_time_zone="Europe/Amsterdam")
    assert any("geregistreerde kostprijs €10,00" in fact for fact in facts)
    assert any("positiewaarde niet geverifieerd" in fact for fact in facts)
    assert any("verifieerbare Paper-waardering nodig" in fact for fact in facts)
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    trace = deepcopy(case["tool_trace"])
    for call in trace:
        for row in call["result"]["results"]:
            if row.get("scope") == "read_portfolio":
                row["data"]["valuation_available"] = False
                row["data"]["valuation_as_of"] = None
                bot = row["data"]["bots"][0]
                bot["valuation_available"] = False
                bot["valuation_status"] = "unavailable"
                bot["position_value_eur"] = None
    delivered = _minimal_read_answer(message=question,
        prepared=prepared_read(question, case["answer"], trace),
        owner_user_id=7, conversation_id="public-cost-without-value",
        user_time_zone="Europe/Amsterdam")
    assert delivered.status == "clarification_required"
    assert "geregistreerde kostprijs €10,00" in delivered.text
    assert "positiewaarde niet geverifieerd" in delivered.text
    assert "verifieerbare Paper-waardering nodig" in delivered.text
    for row in rows:
        if row.get("scope") == "read_portfolio":
            row["data"]["bots"][0]["invested_eur"] = None
    no_cost = known_read_facts(question, tuple(rows), "nl", user_time_zone="Europe/Amsterdam")
    assert any("geregistreerde kostprijs niet geverifieerd" in fact for fact in no_cost)
    assert not any("geregistreerde kostprijs €10,00" in fact for fact in no_cost)


def test_score_change_since_previous_answer_requires_visible_score_baseline():
    from backend.tests.test_cfo_verified_score_comparison import comparison_rows, prior_response
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
    from backend.services.finn_v2_responses_loop import FinnResponsesResult
    question = "Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen."
    previous = prior_response()
    previous["answer"] = "Voor mijn strategie is de basisinleg €10 per aankoop."
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Ja. De score is veranderd.", response_id="draft",
            tool_trace=({"result": {"results": comparison_rows()}},), uses_previous_response=True,
            turn_contract={"targets": []}), proposal_analysis=None,
        previous_response=previous, locale="nl")
    answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
    assert answer.status == "clarification_required"
    assert answer.reason == "score_comparison_prior_answer_missing"
    assert "geen verifieerbare score" in answer.text
    assert "SOL/EUR" in answer.text and "25" in answer.text
    assert not answer.text.startswith("Ja")
    for denied in (
        "Ik kan SOL/EUR-score 50 niet bevestigen.",
        'Je vroeg: "SOL/EUR score 50", maar ik kan die score niet bevestigen.',
        "De score voor SOL/EUR was 50. Dat bleek onjuist; ik kan die score niet bevestigen.",
        "De score voor SOL/EUR was 50. Correctie: dat was alleen jouw vraag, niet een bevestigde score.",
    ):
        previous["answer"] = denied
        denied_answer = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
        assert denied_answer.status == "clarification_required"
        assert denied_answer.reason == "score_comparison_prior_answer_missing"
        assert not denied_answer.text.startswith("Ja")
    previous["answer"] = "De score was 50."
    verified = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
    assert verified.status == "completed" and verified.reason == "score_read_comparison"
    assert "van 50" in verified.text and "naar 25" in verified.text
    previous["answer"] = "De score voor BTC/USDT was 50."
    other_pair = next(row for row in previous["tool_trace"][0]["result"]["results"]
                      if row["scope"] == "read_asset_scores")
    other_pair["data"].update(symbol="BTC", quote_currency="USDT", pair="BTC/USDT", market_id=99)
    other_pair_answer = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
    assert other_pair_answer.status == "clarification_required"
    assert other_pair_answer.reason == "score_comparison_prior_answer_missing"
    assert "SOL/EUR" in other_pair_answer.text and not other_pair_answer.text.startswith("Ja")
    prior_setup = next(row for row in previous["tool_trace"][0]["result"]["results"]
                       if row["scope"] == "read_active_setup")
    prior_setup["data"]["setup_id"] = 999
    changed_plan = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
    assert changed_plan.status == "clarification_required"
    assert changed_plan.reason == "score_comparison_plan_changed"
    assert not changed_plan.text.startswith("Ja")


def test_visible_score_baseline_with_attested_source_clock_is_comparable():
    from backend.services.finn_v2_source_moment_claims import (
        verified_score_read_comparison, visible_score_baseline_asserted,
    )
    from backend.tests.test_cfo_verified_score_comparison import comparison_rows, prior_response
    previous = prior_response()
    current = tuple(comparison_rows(25))
    prior_rows = tuple(previous["tool_trace"][0]["result"]["results"])
    question = "Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen."
    positive = "De score voor SOL/EUR was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET."
    previous["answer"] = positive
    assert visible_score_baseline_asserted(positive, pair="SOL/EUR", value=50,
                                           evidence=prior_rows)
    assert verified_score_read_comparison(question=question, current=current, previous=previous,
        uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is not None
    date_only = "De score voor SOL/EUR was 50. De oudste indicatorbron was van 18 december 2026."
    previous["answer"] = date_only
    assert visible_score_baseline_asserted(date_only, pair="SOL/EUR", value=50,
                                           evidence=prior_rows)
    assert verified_score_read_comparison(question=question, current=current, previous=previous,
        uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is not None
    quoted_name = positive + " Je opgeslagen plan ‘Eigen plan’ heeft een band van 90–100."
    previous["answer"] = quoted_name
    assert visible_score_baseline_asserted(quoted_name, pair="SOL/EUR", value=50,
                                           evidence=prior_rows)
    assert verified_score_read_comparison(question=question, current=current, previous=previous,
        uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is not None
    composite = positive + " Je opgeslagen plan heeft een band van 90–100."
    previous["answer"] = composite
    assert visible_score_baseline_asserted(composite, pair="SOL/EUR", value=50,
                                           evidence=prior_rows)
    assert verified_score_read_comparison(question=question, current=current, previous=previous,
        uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is not None
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
    from backend.services.finn_v2_responses_loop import FinnResponsesResult
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Ik kan de wijziging niet zien.", response_id="draft",
            tool_trace=({"result": {"results": current}},), uses_previous_response=True,
            turn_contract={"targets": []}), proposal_analysis=None,
        previous_response=previous, locale="nl")
    delivered = _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
    assert delivered.status == "completed" and delivered.reason == "score_read_comparison"
    assert "van 50" in delivered.text and "naar 25" in delivered.text
    semicolon = "Laatst gelezen score voor SOL/EUR: 50/100; oudste indicatorbron 2026-12-18 13:02:08 UTC."
    previous["answer"] = semicolon
    assert visible_score_baseline_asserted(semicolon, pair="SOL/EUR", value=50,
                                           evidence=prior_rows)
    assert verified_score_read_comparison(question=question, current=current, previous=previous,
        uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is not None
    for denied in (
        "De score voor SOL/EUR was 50. De oudste indicatorbron is van 2026-12-18 15:02:08 CET.",
        "De score voor SOL/EUR was 50. Dat bleek onjuist; ik kan die score niet bevestigen.",
        "De score voor SOL/EUR was 50. Correctie: dat was alleen jouw vraag.",
        "De score voor SOL/EUR was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET. Je plan zegt dat dit niet zo is.",
        "De score voor SOL/EUR was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET. Het plan herroept die waarde.",
        "De score voor SOL/EUR was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET en het plan herroept die waarde.",
        "De score voor SOL/EUR was 50. Je opgeslagen plan heeft een band van 45–60.",
        "De score voor SOL/EUR was 50. De oudste indicatorbron was van 17 december 2026.",
        positive + " Er is geen stoporder bevestigd.",
        "De score was 50. Het BTC/USDT-plan vraagt een andere controle.",
        'Je vroeg: "De score voor SOL/EUR was 50." De oudste indicatorbron is van 2026-12-18 14:02:08 CET.',
        'Je opgeslagen plan ‘Eigen plan’ zegt: "De score voor SOL/EUR was 50."',
        "Als de score voor SOL/EUR 50 was, zou ik opnieuw controleren.",
    ):
        previous["answer"] = denied
        assert not visible_score_baseline_asserted(denied, pair="SOL/EUR", value=50,
                                                   evidence=prior_rows)
        assert verified_score_read_comparison(question=question, current=current, previous=previous,
            uses_previous_response=True, owner_user_id=7, conversation_id="conv-7") is None


def test_visible_score_baseline_clock_grammar_uses_the_same_controller_proof():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
    from backend.services.finn_v2_responses_loop import FinnResponsesResult
    from backend.tests.test_cfo_verified_score_comparison import comparison_rows, prior_response

    prior = prior_response()
    current = tuple(comparison_rows(25))
    question = "Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen."
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(text="Ik kan de wijziging niet zien.", response_id="draft",
            tool_trace=({"result": {"results": current}},), uses_previous_response=True,
            turn_contract={"targets": []}), proposal_analysis=None,
        previous_response=prior, locale="nl")
    attested = (
        "De oudste indicatorbron was 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron is 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron is van 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron was van 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron dateert van 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron: 2026-12-18 14:02:08 CET.",
        "De oudste indicatorbron was 2026-12-18 13:02:08 UTC.",
        "De oudste indicatorbron is 18 december 2026.",
        "De oudste indicatorbron dateert 18 december 2026.",
    )
    for source_clause in attested:
        prior["answer"] = "De score was 50. " + source_clause
        answer = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
        assert answer.status == "completed" and answer.reason == "score_read_comparison", (
            source_clause, answer.status, answer.reason, answer.text)
        assert "van 50" in answer.text and "naar 25" in answer.text
    unsupported = (
        "De oudste indicatorbron was 2026-12-18 15:02:08 CET.",
        "De oudste indicatorbron is 17 december 2026.",
        "De oudste indicatorbron was 2026-12-18 14:02:08 CET en het plan herroept die waarde.",
        "De oudste indicatorbron: 2026-12-18 14:02:08 CET. Je plan zegt dat dit niet zo is.",
        'De oudste indicatorbron was 2026-12-18 14:02:08 CET. Je vroeg: "De score was 50."',
    )
    for source_clause in unsupported:
        prior["answer"] = "De score was 50. " + source_clause
        answer = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="conv-7", user_time_zone="Europe/Amsterdam")
        assert answer.status == "clarification_required"
        assert answer.reason == "score_comparison_prior_answer_missing"
        assert not answer.text.startswith("Ja")


def test_incomplete_coach_reply_carries_only_proved_owner_setup_subject():
    from backend.services.finn_v2_verified_setup_reference import (
        verified_partial_coach_subject, verified_selected_setup,
    )
    from backend.services.finn_v2_run_service import _trusted_latest_factual_response
    fixture = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    question = ("Apple is vandaag goedkoper, maar mijn Paper-bot 7953 koopt niet. "
                "Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.")
    answer = "Huidige setup ‘Quality AAPL USD Rustig plan’ (AAPL/USD); de vervolgstap is nog niet bewezen."
    view = {"terminal_status": "clarification_required", "owner_user_id": 7,
            "answer": answer, "user_message": question,
            "tool_trace": fixture["tool_trace"], "turn_contract": fixture["turn_contract"]}
    subject = verified_partial_coach_subject(view)
    assert subject and subject["setup_id"] == 16454 and subject["subject_kind"] == "saved_plan"
    named_bot = deepcopy(view)
    named_bot["answer"] = "Paper bot 7953 hoort nu bij setup ‘Quality AAPL USD Rustig plan’ (AAPL/USD). Welke controle wil je?"
    bot_subject = verified_partial_coach_subject(named_bot)
    assert bot_subject and bot_subject["bot_id"] == 7953 and bot_subject["subject_kind"] == "paper_bot"
    state = {"terminal_status": "clarification_required", "verified_setup_subject": subject,
             "responses_exchange": {"answer_kind": "free_text", "tool_trace": fixture["tool_trace"],
                                    "turn_contract": fixture["turn_contract"]},
             "terminal_response": {"content": answer}}
    contract = SimpleNamespace(user_id=7, conversation_id="public-aapl-partial", run_id="prior",
                               state_json=state)
    previous = _trusted_latest_factual_response(contract, user_id=7,
                                                 conversation_id="public-aapl-partial")
    assert previous and previous["terminal_status"] == "clarification_required"
    assert verified_selected_setup(previous) == (16454, "Quality AAPL USD Rustig plan")
    assert _trusted_latest_factual_response(contract, user_id=8,
                                             conversation_id="public-aapl-partial") is None
    assert _trusted_latest_factual_response(contract, user_id=7,
                                             conversation_id="other-conversation") is None
    incomplete = deepcopy(view)
    incomplete["answer"] = "Welke setup bedoel je?"
    assert verified_partial_coach_subject(incomplete) is None


def test_immediate_partial_subject_reopens_fresh_plan_score_bot_reads():
    from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
    partial = {"owner_user_id": 7, "terminal_status": "clarification_required",
               "read_focus_is_immediate": True, "terminal_kind": "free_text",
               "verified_setup_subject": {"owner_id": 7, "setup_id": 16454,
                   "name": "Quality AAPL USD Rustig plan", "symbol": "AAPL",
                   "subject_origin": "partial_current_owner"},
               "turn_contract": {"coach_evidence_plan": {
                   "topics": ("setup", "score", "bot", "profile", "portfolio"),
                   "read_tools": ("read_active_setup", "read_linked_strategy", "read_asset_scores",
                                  "read_bot_status", "read_portfolio"),
                   "personal_plan_advice": True}}}
    followups = (
        "En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.",
        "Waarom gebruikt deze bot juist die scoreband? Lees alleen.",
        "Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.",
    )
    for question in followups:
        plan = _coaching_plan_for_question(question, partial,
            named_asset_count=0, read_only=True, owner_id=7)
        assert plan and "read_active_setup" in plan.read_tools, question
        assert "read_asset_scores" in plan.read_tools, question
    foreign = deepcopy(partial)
    foreign["verified_setup_subject"]["owner_id"] = 8
    assert _coaching_plan_for_question(followups[0], foreign,
        named_asset_count=0, read_only=True, owner_id=7) is None
    stale = deepcopy(partial)
    stale["read_focus_is_immediate"] = False
    assert _coaching_plan_for_question(followups[2], stale,
        named_asset_count=0, read_only=True, owner_id=7) is None


@pytest.mark.parametrize("route", ["legacy", "native"])
def test_partial_subject_frontdoor_rereads_owner_plan_instead_of_page_bot(monkeypatch, route):
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_cfo_position_plan_parent import parent_executor, parent_reads
    from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call
    import backend.services.finn_v2_responses_front_door as front_module

    source = parent_reads()
    own_setup = next(row["data"] for row in source["results"]
                     if row["scope"] == "read_saved_setup_inventory")["setups"][1]
    previous = {"owner_user_id": 7, "conversation_id": "public-short-followup",
                "terminal_status": "clarification_required", "terminal_kind": "free_text",
                "read_focus_is_immediate": True,
                "verified_setup_subject": {"owner_id": 7, "setup_id": 77,
                    "name": own_setup["name"], "symbol": "BTC", "pair": "BTC/EUR",
                    "subject_origin": "partial_current_owner"},
                "turn_contract": {"coach_evidence_plan": {"topics": ("setup", "score", "bot"),
                    "read_tools": ("read_active_setup", "read_asset_scores", "read_bot_status"),
                    "personal_plan_advice": True}},
                "answer": f"Setup ‘{own_setup['name']}’ (BTC/EUR) is gelezen; vervolgcontrole nodig.",
                "tool_trace": ({"status": "completed", "result": source},)}
    question = "En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen."
    fake = FakeResponses(
        response("partial-read", calls=(tool_call("read", "get_active_plan_and_strategy",
            {"asset": "BTC", "quote_currency": "EUR"}),)),
        response("partial-answer", text="Ik controleer de huidige score."),
    )
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="public-short-followup", model_led_coach=True)
    front.reads, calls = parent_executor(source)
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None, previous_response=previous,
        force_read_repair=route == "legacy",
        workspace_hints={"page": "/bot", "symbol": "BTC", "quote_currency": "USDT", "bot_id": 999}))
    assert result.response.tool_trace
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "Ik controleer de huidige score."
        assert not any(row["selector"].get("bot_id") == 999 for row in calls)
        assert any(row["tool_name"] == "read_active_setup"
                   and row["selector"].get("quote_currency") == "EUR" for row in calls)
        assert not any(row["selector"].get("setup_id") == 77 for row in calls)
        return
    assert any(row["tool_name"] == "read_active_setup" and row["selector"].get("setup_id") == 77
               for row in calls)
    assert any(row["tool_name"] == "read_asset_scores" for row in calls)
    assert not any(row["selector"].get("bot_id") == 999 for row in calls)


def test_partial_plan_followups_finish_with_fresh_source_bound_answers():
    from dataclasses import asdict
    from backend.services.finn_v2_responses_front_door import _coaching_plan_for_question
    from backend.services.finn_v2_turn_contract import build_turn_contract

    fixture = json.loads((FIXTURES / "cfo_stock_current_decision_read_context.json").read_text())
    prior = {"owner_user_id": 7, "conversation_id": "public-aapl-continuity",
             "terminal_status": "clarification_required", "terminal_kind": "free_text",
             "read_focus_is_immediate": True,
             "verified_setup_subject": {"owner_id": 7, "setup_id": 16454,
                 "name": "Quality AAPL USD Rustig plan", "symbol": "AAPL",
                 "subject_origin": "partial_current_owner"},
             "turn_contract": fixture["turn_contract"],
             "answer": "Setup ‘Quality AAPL USD Rustig plan’ (AAPL/USD) is gelezen; vervolgcontrole nodig.",
             "tool_trace": fixture["tool_trace"]}
    questions = (
        "En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.",
        "Waarom gebruikt deze bot juist die scoreband? Lees alleen.",
        "Zou jij de koopgrens verlagen zodat ik wel kan instappen? Lees alleen.",
    )
    for question in questions:
        contract = build_turn_contract(message=question, tool_trace=fixture["tool_trace"])
        plan = _coaching_plan_for_question(question, prior,
            named_asset_count=0, read_only=True, owner_id=7)
        assert plan and "read_active_setup" in plan.read_tools
        contract["coach_evidence_plan"] = asdict(plan)
        prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=prior,
            response=SimpleNamespace(text="Ik weet het niet.",
                tool_trace=fixture["tool_trace"], turn_contract=contract,
                uses_previous_response=True, answer_kind="free_text", model_led_coach=True))
        answer = _minimal_read_answer(message=question, prepared=prepared,
            owner_user_id=7, conversation_id="public-aapl-continuity",
            user_time_zone="Europe/Amsterdam")
        assert answer.status == "completed", (question, answer.reason, answer.text)
        assert "Quality AAPL USD Rustig plan" in answer.text
        assert "AAPL/USD" in answer.text and "90–100" in answer.text
        assert "score is 50" in answer.text
        assert "Welk plan" not in answer.text and "Welk bot" not in answer.text
        if "verlagen" in question:
            assert "grens niet verlagen" in answer.text
