import copy
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from backend.services.broker_account_performance_service import consume_page, initial_state, number, public_result

START = datetime(2026, 12, 1, tzinfo=timezone.utc)
END = START + timedelta(days=10)


def state(opening=1000, closing=1600):
    return initial_state({"captured_at": START, "source_as_of": START, "equity_eur": opening},
                         {"captured_at": END, "source_as_of": END, "equity_eur": closing,
                          "cash_total_eur": 100, "positions": {"BTC": .01}})


def event(kind, ident="one", **values):
    if kind in {"buy", "sell"}:
        values={**({"sentCurrency":"EUR","sentAmount":"500","receivedCurrency":"BTC","receivedAmount":"0.03"} if kind=="buy" else
                   {"sentCurrency":"BTC","sentAmount":"0.01","receivedCurrency":"EUR","receivedAmount":"120"}),**values}
    return {"transactionId": ident, "executedAt": (START + timedelta(days=1)).isoformat(),
            "type": kind, "feesAmount": "0", "feesCurrency": "EUR", **values}


def page(rows, current=1, total=1):
    return {"items": rows, "currentPage": current, "totalPages": total}


def test_manual_and_bot_trades_and_costs_are_in_equity_not_added_twice():
    rows = [event("buy", "manual", feesAmount="12.30"), event("sell", "bot", feesAmount="7.70"),
            event("deposit", "bank-in", receivedCurrency="EUR", receivedAmount="500"),
            event("withdrawal", "bank-out", sentCurrency="EUR", sentAmount="100")]
    result = public_result(consume_page(state(), page(rows)), status="ready")
    assert result["result_eur"] == 200  # 1600 - 1000 - 500 + 100; fees are already paid.
    assert result["deposits_eur"] == 500 and result["withdrawals_eur"] == 100
    assert result["fees_by_currency"] == {"EUR": 20}
    assert result["start_at"] == START.isoformat() and result["end_at"] == END.isoformat()
    assert result["coverage_complete"] is True and result["scope"] == "broker_spot_account"


def test_external_capital_does_not_create_profit_and_withdrawals_do_not_create_losses():
    assert public_result(consume_page(state(closing=1500), page([event("deposit", receivedCurrency="EUR", receivedAmount="500")])), status="ready")["result_eur"] == 0
    assert public_result(consume_page(state(closing=800), page([event("withdrawal", sentCurrency="EUR", sentAmount="200")])), status="ready")["result_eur"] == 0


@pytest.mark.parametrize("kind", ["buy", "sell", "convert_buy", "convert_sell", "staking", "rebate", "distribution", "affiliate"])
def test_internal_activity_does_not_change_external_capital(kind):
    result = public_result(consume_page(state(), page([event(kind, feesAmount="0.000001", feesCurrency="BTC")])), status="ready")
    assert result["result_eur"] == 600
    assert result["fees_by_currency"] == {"BTC": .000001}


@pytest.mark.parametrize("row,reason", [
    (event("deposit", receivedCurrency="BTC", receivedAmount="1", priceCurrency="EUR", priceAmount="50000"), "transfer_valuation_missing"),
    (event("withdrawal", sentCurrency="EUR", sentAmount="100", feesAmount="1"), "transfer_fee_basis_unknown"),
    (event("deposit", receivedCurrency="EUR", receivedAmount="100", feesAmount=None), "transfer_fee_basis_unknown"),
    (event("withdrawal_cancelled", receivedCurrency="EUR", receivedAmount="100"), "unsupported_movement"),
    (event("loan"), "unsupported_movement"), (event("fixed_staking"), "unsupported_movement"), (event("manually_assigned", subType="ACCOUNT_TRANSFER"), "unsupported_movement"),
    (event("buy", subAccountId="margin"), "unsupported_movement"), (event("buy", subAccountId=None), "unsupported_movement"),
])
def test_unverified_funding_never_turns_into_zero_or_profit(row, reason):
    result = public_result(consume_page(state(), page([row])), status="unavailable")
    assert result["result_eur"] is None and result["coverage_complete"] is False
    assert result["history_complete"] is True and result["reason"] == reason
    assert result["deposits_eur"] is None and result["withdrawals_eur"] is None and result["fees_by_currency"] == {}


@pytest.mark.parametrize("at", [START, START - timedelta(seconds=30), START + timedelta(seconds=30), END, END + timedelta(seconds=30), END - timedelta(seconds=30)])
def test_transactions_near_either_retrieval_boundary_are_uncertain(at):
    row = event("deposit", executedAt=at.isoformat(), receivedCurrency="EUR", receivedAmount="100")
    result = public_result(consume_page(state(), page([row])), status="unavailable")
    assert result["reason"] == "boundary_uncertain" and result["result_eur"] is None


@pytest.mark.parametrize("value", [None, True, False, "NaN", "Infinity", "-1", "1e25", {}, []])
def test_invalid_or_missing_amount_is_not_zero(value):
    with pytest.raises(ValueError):
        number(value)


def test_decimal_cashflows_and_real_zero_remain_exact():
    result = consume_page(state(opening="0.1", closing="0.3"), page([event("deposit", receivedCurrency="EUR", receivedAmount="0.2")]))
    assert result["deposits_eur"] == "0.2"
    assert public_result(result, status="ready")["result_eur"] == 0


@pytest.mark.parametrize("status", ["syncing", "retry", "unavailable"])
def test_partial_or_unavailable_state_cannot_publish_pnl(status):
    ready = consume_page(state(), page([]))
    assert public_result(ready, status=status)["result_eur"] is None


def test_multi_page_progress_has_no_partial_result_and_cannot_double_count():
    rows = [event("buy", str(i)) for i in range(100)]
    original = state()
    next_state = consume_page(original, page(rows, total=2))
    assert original == state()
    assert public_result(next_state, status="syncing")["result_eur"] is None
    assert next_state["count"] == 100 and not next_state["complete"]
    with pytest.raises(ValueError):
        consume_page(next_state, page([rows[0]], current=2, total=2))
    ready = consume_page(next_state, page([event("sell", "last")], current=2, total=2))
    assert public_result(ready, status="ready")["result_eur"] == 600


@pytest.mark.parametrize("response", [page([], current=True), page([], total=True), page([], current=0), page([], total=-1), page([], total=201), page([event("buy")], total=0), page([event("buy")], total=2), page([{}]), page([event("buy", transactionId="bad id")]), page([event("buy", executedAt="2026-12-01")]), page([event("buy", executedAt=(START-timedelta(days=1)).isoformat())])])
def test_provider_envelope_or_timestamp_errors_do_not_advance_scan(response):
    source = state()
    with pytest.raises(ValueError):
        consume_page(source, response)
    assert source == state()


def test_page_total_cannot_change_mid_scan():
    next_state = consume_page(state(), page([event("buy", str(i)) for i in range(100)], total=2))
    with pytest.raises(ValueError):
        consume_page(next_state, page([], current=2, total=3))


def test_stale_completed_result_is_a_dated_value_not_a_current_claim():
    ready = consume_page(state(), page([]))
    ready["completed_at"] = datetime.now(timezone.utc).isoformat()
    result = public_result(ready, status="stale")
    assert result["result_eur"] == 600 and result["end_at"] == END.isoformat()
    assert result["sync_required"] is False


def test_empty_last_page_cannot_attest_a_nonempty_multi_page_history():
    next_state = consume_page(state(), page([event("buy",str(i)) for i in range(100)],total=2))
    with pytest.raises(ValueError,match="history_invalid"):
        consume_page(next_state,page([],current=2,total=2))


def test_missing_fee_breakdown_never_becomes_a_zero_fee_total_but_equity_result_is_valid():
    ready=consume_page(state(),page([event('buy',feesAmount=None)]))
    result=public_result(ready,status='ready')
    assert result['result_eur']==600 and result['fees_complete'] is False
    assert result['fees_by_currency']=={}


def test_rebated_trading_fee_is_net_fee_fact_not_a_second_profit_adjustment():
    ready=consume_page(state(),page([event('rebate',feesAmount='-2',feesCurrency='EUR')]))
    result=public_result(ready,status='ready')
    assert result['result_eur']==600 and result['fees_by_currency']=={'EUR':-2}


def test_stale_source_opening_rejection_advances_past_its_actual_snapshot():
    source=state()
    source["start_guard_at"]=(START-timedelta(seconds=180)).isoformat()
    raw=event("deposit",executedAt=(START-timedelta(seconds=120)).isoformat(),receivedCurrency="EUR",receivedAmount="500")
    rejected=consume_page(source,page([raw]))
    assert rejected["reason"]=="boundary_uncertain"
    assert rejected["opening_boundary_after"]==START.isoformat()
