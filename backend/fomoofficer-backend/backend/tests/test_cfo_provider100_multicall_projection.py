"""Public local two-call owner evidence and whole-answer consumer regressions."""

import json
from copy import deepcopy
from pathlib import Path

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_turn_contract import build_turn_contract


CASES = json.loads((Path(__file__).parent / "fixtures" /
                    "cfo_provider100_multicall_public_reads.json").read_text())


def _answer(turn, *, owner=7, trace=None, draft=None, current_plan=False):
    question = turn["question"]
    trace = tuple(deepcopy(trace if trace is not None else turn["tool_trace"]))
    contract = build_turn_contract(message=question, tool_trace=trace)
    if current_plan:
        # FrontDoor canonizes the server-verified deictic bot to its asset
        # before creating this existing coach contract. The user question is
        # left untouched for the final source and intent checks.
        contract["coach_evidence_plan"] = {"topics": ("setup", "bot"),
                                            "personal_plan_advice": True}
    prepared = FinnResponsesFrontDoorResult(
        response=FinnResponsesResult(
            text=draft or "Ik kan de bronnen voor deze vraag nog niet helemaal koppelen.",
            response_id="public-multicall-consumer", tool_trace=trace,
            turn_contract=contract, answer_kind="free_text"),
        proposal_analysis=None, locale="nl")
    return _minimal_read_answer(message=question, prepared=prepared,
        owner_user_id=owner, conversation_id="public-multicall",
        user_time_zone="Europe/Amsterdam")


def _rows(trace, scope):
    return [row for call in trace for row in call["result"]["results"]
            if row.get("scope") == scope]


def test_account_keeps_exact_match_score_from_second_completed_call():
    turn = CASES["account_portfolio"][0]
    answer = _answer(turn)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "€248,00" in answer.text and "€240,00" in answer.text
    assert "SOL/EUR-benchmarkscore is 50" in answer.text
    assert "90–100" in answer.text and "buiten" in answer.text
    assert "oudste indicatorbron" in answer.text
    assert "ontbreekt in deze uitlezing het botbesluit" in answer.text


def test_account_does_not_borrow_sibling_or_unavailable_market_match():
    turn = CASES["account_portfolio"][0]
    for change in ("sibling", "market", "unavailable", "changed_band", "contradictory_status"):
        trace = deepcopy(turn["tool_trace"])
        market = _rows(trace, "read_setup_market_matches")[0]
        if change == "sibling":
            market["data"]["matches"][0]["setup_id"] += 1
        elif change == "market":
            market["data"]["market_id"] += 1
        elif change == "changed_band":
            market["data"]["matches"][0]["components"]["benchmark"]["minimum"] = 0
        elif change == "contradictory_status":
            market["data"]["matches"][0]["status"] = "within_conditions"
        else:
            market["status"] = "unavailable"
        answer = _answer(turn, trace=trace)
        assert "SOL/EUR-benchmarkscore is 50" not in answer.text, (change, answer.text)


def test_selected_current_bot_two_calls_keep_one_coherent_owner_plan():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for trace in (turn["tool_trace"], list(reversed(turn["tool_trace"]))):
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status == "completed", (answer.reason, answer.text)
        assert "SOL/USDT" in answer.text and "90–100" in answer.text
        assert "50" in answer.text and "gepland voorstel" in answer.text
        assert "€8,00" in answer.text and "€10,00" in answer.text


def test_repeated_same_owner_marker_is_one_actor_not_one_call():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for extra_first in (False, True):
        trace = deepcopy(turn["tool_trace"])
        copy = deepcopy(trace[0])
        copy["call_id"] = "public-independent-repeat"
        trace.insert(0 if extra_first else len(trace), copy)
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status == "completed", (answer.reason, answer.text)
        assert "SOL/USDT" in answer.text and "90–100" in answer.text

    for field, value in (("owner_user_id", 999), ("bot_id", 999)):
        trace = deepcopy(turn["tool_trace"])
        copy = deepcopy(trace[0])
        copy["call_id"] = "public-conflicting-marker"
        copy["result"]["verified_current_bot_plan"][field] = value
        trace.append(copy)
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status != "completed", (field, answer.reason, answer.text)


def test_repeated_actor_material_conflict_cannot_use_the_first_copy():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for scope, field, changed in (
        ("read_active_setup", "market_id", 999),
        ("read_linked_strategy", "setup_id", 999),
        ("read_linked_bot", "pair", "SOL/EUR"),
        ("read_bot_status", "operational_status", "active"),
        ("read_asset_scores", "benchmark_score", 99),
    ):
        trace = deepcopy(turn["tool_trace"])
        copies = _rows(trace, scope)
        assert len(copies) >= 2
        copies[-1]["data"][field] = changed
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status != "completed", (scope, answer.reason, answer.text)


def test_repeated_saved_decision_or_score_clock_conflict_cannot_complete_plan():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for changed in ("decision", "score_clock"):
        trace = deepcopy(turn["tool_trace"])
        if changed == "decision":
            later = _rows(trace, "read_review_history")[-1]["data"]
            later["latest_bot_decisions"][0]["action"] = "hold"
        else:
            later = _rows(trace, "read_asset_scores")[-1]["data"]
            later["oldest_indicator_source_observed_at"] = "2026-12-20T04:46:33+00:00"
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status != "completed", (changed, answer.reason, answer.text)


def test_later_unavailable_same_actor_status_is_not_a_completed_copy():
    turn = CASES["selected_bot_history_followup_sol"][0]
    trace = deepcopy(turn["tool_trace"])
    _rows(trace, "read_bot_status")[-1]["status"] = "unavailable"
    answer = _answer(turn, trace=trace, current_plan=True)
    assert answer.status != "completed", (answer.reason, answer.text)


def test_later_unverified_focus_is_not_owner_absence_but_complete_absence_is():
    turn = CASES["selected_bot_history_followup_sol"][0]
    trace = deepcopy(turn["tool_trace"])
    later = _rows(trace, "read_portfolio")[-1]
    assert later["data"]["focus_status"] == "unverified_workspace_bot"
    assert _answer(turn, trace=trace, current_plan=True).status == "completed"
    later["data"]["focus_status"] = "resolved"
    assert _answer(turn, trace=trace, current_plan=True).status != "completed"


def test_focused_actor_then_complete_owner_with_zero_sibling_is_coherent():
    turn = CASES["selected_bot_history_followup_sol"][0]
    trace = deepcopy(turn["tool_trace"])
    first, later = _rows(trace, "read_portfolio")
    later["data"].clear()
    later["data"].update(deepcopy(first["data"]))
    sibling = deepcopy(CASES["selected_bot_history_followup_sol"][1]["tool_trace"][0]["result"]["results"][-1]["data"]["bots"][1])
    assert sibling["position_qty"] == 0
    later["data"]["bots"].append(sibling)
    later["data"].update(focused_bot_id=None, focus_status=None)
    answer = _answer(turn, trace=trace, current_plan=True)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "SOL/USDT" in answer.text and "90–100" in answer.text


def test_narrow_unverified_view_with_supplied_changed_actor_cannot_be_ignored():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for field, value in (("paper_cash_eur", 123), ("position_qty", 0.2),
                         ("position_value_eur", 99), ("invested_eur", 20),
                         ("price_as_of", "2026-12-20T05:04:33+00:00")):
        trace = deepcopy(turn["tool_trace"])
        first, later = _rows(trace, "read_portfolio")
        later["data"]["bots"] = [deepcopy(first["data"]["bots"][0])]
        later["data"]["bots"][0][field] = value
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status != "completed", (field, answer.reason, answer.text)


def test_followup_preserves_held_bot_cash_cost_and_separate_planned_fill():
    for key in ("selected_bot_history_followup_btc", "selected_bot_history_followup_sol"):
        turn = CASES[key][1]
        answer = _answer(turn)
        assert answer.status == "clarification_required", (answer.reason, answer.text)
        assert "botkas" in answer.text and "€240,00" in answer.text
        assert "Paper-portefeuille heeft €490,00 kas" in answer.text
        assert "positiewaarde van €8,00" in answer.text
        assert "kostprijs van €10,00" in answer.text
        assert "gepland" in answer.text and "zonder vastgelegde besliskoppeling" in answer.text


def test_followup_two_held_bots_cannot_choose_one_bot_cash_or_cost():
    turn = CASES["selected_bot_history_followup_btc"][1]
    trace = deepcopy(turn["tool_trace"])
    portfolio = _rows(trace, "read_portfolio")[0]["data"]
    portfolio["bots"][1]["position_qty"] = 0.1
    answer = _answer(turn, trace=trace)
    assert "De botkas van Paper-bot 12436" not in answer.text
    assert "kostprijs van €10,00" not in answer.text


def test_excluded_held_asset_or_pair_never_becomes_internal_bot_subject():
    from backend.services.finn_v2_guided_read_scope import unique_held_paper_read_subject
    turn = CASES["selected_bot_history_followup_sol"][1]
    for tail in ("Niet SOL/USDT.", "Niet Solana/USDT.", "Niet SOL.", "Niet Solana.",
                 "Ik bedoel BTC/EUR, niet SOL/USDT.", "Not SOL.", "Zonder SOL."):
        altered = deepcopy(turn)
        altered["question"] += " " + tail
        rows = tuple(row for call in altered["tool_trace"] for row in call["result"]["results"])
        assert unique_held_paper_read_subject(altered["question"], rows) is None, tail
        answer = _answer(altered)
        assert "De botkas van Paper-bot 12438" not in answer.text, (tail, answer.text)
        assert "huidige Paper-positie van bot 12438" not in answer.text, (tail, answer.text)
        assert "SOL/USDT-setup" not in answer.text, (tail, answer.text)
        assert "0,1 SOL" not in answer.text and "€8,00" not in answer.text, (tail, answer.text)


def test_live_mode_and_named_other_actor_do_not_inherit_paper_held_facts():
    turn = CASES["selected_bot_history_followup_sol"][1]
    for tail in ("Ik bedoel mijn Live-bot.", "Ik bedoel bot genaamd Andere Bot."):
        altered = deepcopy(turn)
        altered["question"] += " " + tail
        answer = _answer(altered)
        assert "De botkas van Paper-bot 12438" not in answer.text
        assert "huidige Paper-positie van bot 12438" not in answer.text


def test_excluding_other_pair_preserves_positive_exact_held_pair():
    from backend.services.finn_v2_guided_read_scope import unique_held_paper_read_subject
    turn = CASES["selected_bot_history_followup_sol"][1]
    for tail in ("SOL/USDT, niet SOL/EUR.", "Ik bedoel SOL/USDT, niet SOL/EUR.",
                 "SOL/USDT, niet Solana/EUR."):
        altered = deepcopy(turn)
        altered["question"] += " " + tail
        rows = tuple(row for call in altered["tool_trace"] for row in call["result"]["results"])
        subject = unique_held_paper_read_subject(altered["question"], rows)
        assert subject and subject[0]["pair"] == "SOL/USDT"
        answer = _answer(altered)
        assert "De botkas van Paper-bot 12438 is €240,00" in answer.text


def test_focused_single_bot_view_and_named_other_bot_cannot_become_unique_held_owner():
    turn = CASES["selected_bot_history_followup_btc"][1]
    focused = deepcopy(turn["tool_trace"])
    portfolio = _rows(focused, "read_portfolio")[0]["data"]
    portfolio["bots"] = portfolio["bots"][:1]
    portfolio["focused_bot_id"] = portfolio["bots"][0]["bot_id"]
    portfolio["focus_status"] = "resolved"
    answer = _answer(turn, trace=focused)
    assert "De botkas van Paper-bot 12436" not in answer.text

    named = deepcopy(turn)
    named["question"] += " Ik bedoel bot genaamd Andere Bot."
    answer = _answer(named)
    assert "De botkas van Paper-bot 12436" not in answer.text


def test_second_complete_owner_view_missing_actor_or_changed_balance_blocks_completion():
    turn = CASES["selected_bot_history_followup_sol"][0]
    for changed in ("missing_actor", "balance"):
        trace = deepcopy(turn["tool_trace"])
        later = _rows(trace, "read_portfolio")[-1]["data"]
        earlier = _rows(trace, "read_portfolio")[0]["data"]
        later.clear()
        later.update(deepcopy(earlier))
        later["focused_bot_id"] = None
        later["focus_status"] = None
        earlier["focused_bot_id"] = None
        earlier["focus_status"] = None
        if changed == "missing_actor":
            later["bots"] = []
        else:
            later["global"]["cash_balance"] += 1
        answer = _answer(turn, trace=trace, current_plan=True)
        assert answer.status != "completed", (changed, answer.reason, answer.text)


def test_pair_switch_calendar_plan_separates_old_proposal_from_current_weekday():
    turn = CASES["eth_calendar_pair_switch"][0]
    answer = _answer(turn, draft=turn["previous_bad_answer"])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "ETH/EUR" in answer.text and "scoreband 0–100" in answer.text
    assert "geen onderscheidende koopdrempel" in answer.text
    assert "opgeslagen koopdag maandag" in answer.text
    assert "is het die koopdag" in answer.text
    assert "Vandaag is geen geplande koopdag" in answer.text
    assert "eerder gepland besluit" in answer.text
    assert "geen nieuw besluit of uitgevoerde order" in answer.text
    assert "toets bij de volgende beoordeling opnieuw of de ETH/EUR-benchmark" not in answer.text


def test_calendar_day_is_from_owner_read_clock_not_system_today():
    turn = CASES["eth_calendar_pair_switch"][0]
    trace = deepcopy(turn["tool_trace"])
    portfolio = _rows(trace, "read_portfolio")[0]["data"]
    portfolio["read_at"] = "2026-12-22T05:18:44+00:00"
    answer = _answer(turn, trace=trace, draft=turn["previous_bad_answer"])
    assert answer.status != "completed" or "is het niet die koopdag" in answer.text


def test_full_band_calendar_daily_and_monthly_do_not_promote_score_to_buy_gate():
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    turn = CASES["eth_calendar_pair_switch"][0]
    for frequency in ("daily", "monthly", None):
        trace = deepcopy(turn["tool_trace"])
        for row in _rows(trace, "read_active_setup"):
            row["data"]["dca_frequency"] = frequency
            row["data"]["dca_day"] = None
        for row in _rows(trace, "read_saved_setup_inventory"):
            for setup in row["data"].get("setups") or []:
                if setup.get("pair") == "ETH/EUR":
                    setup["dca_frequency"] = frequency
                    setup["dca_day"] = None
        rows = tuple(row for call in trace for row in call["result"]["results"])
        rendered = render_coach_source_fallback(asset="ETH",
            topics=("setup", "score", "bot", "portfolio", "profile"),
            evidence=rows, question=turn["question"], user_time_zone="Europe/Amsterdam")
        assert rendered and "geen onderscheidende koopdrempel" in rendered
        assert "scorevoorwaarde is wel vervuld" not in rendered
        assert "preciese huidige koopdag kan ik" not in rendered
