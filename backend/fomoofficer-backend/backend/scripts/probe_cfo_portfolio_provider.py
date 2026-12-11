"""Synthetic, read-only provider smoke for separate Paper and Live advice.

Run only in manually dispatched CI with its protected OpenAI secret. The
fixture is synthetic and this script prints only fixed PASS/FAIL categories.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import os
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from openai import AsyncOpenAI

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor


async def run() -> dict[str, bool]:
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("provider_secret_missing")
    now = datetime.now(timezone.utc).isoformat()
    calls = []

    async def read(_reader, call):
        calls.append(call)
        rows = []
        if "read_profile" in call.read_tools:
            rows.append({"scope": "read_profile", "status": "completed", "data": {
                "has_profile": True, "portfolio_goal": None,
                "trader_profile": {"asset_focus": ["BTC"],
                                   "investment_goals": ["wealth_building"]},
            }})
        if "read_portfolio" in call.read_tools:
            environment = call.inputs.get("environment")
            if environment == "paper":
                data = {
                    "environment": "paper", "valuation_status": "available",
                    "valuation_available": True, "read_at": now,
                    "global": {"currency": "EUR", "total_equity": 10000,
                               "cash_balance": 10000, "current_position_value": 0},
                    "bots": [{"bot_id": 1, "name": "Synthetic Paper BTC bot",
                              "symbol": "BTC", "is_live": False, "is_active": False,
                              "cash_eur": 10000, "position_value_eur": 0,
                              "budget_total_eur": 1000}],
                    "broker_holdings": [], "covered_scopes": ["paper_bot_portfolio_valuation"],
                }
            elif environment == "live":
                data = {
                    "environment": "live", "valuation_status": "available",
                    "valuation_available": True, "read_at": now,
                    "global": {"currency": "EUR", "total_equity": 13500,
                               "cash_balance": 6.14, "current_position_value": 13493.86},
                    "available_cash_eur": 6.14,
                    "broker_holdings": [{"asset": "BTC", "quantity": 0.31,
                                         "value_eur": 13493.86}],
                    "bots": [{"bot_id": 2, "name": "Synthetic Live BTC bot",
                              "symbol": "BTC", "is_live": True, "is_active": True,
                              "cash_eur": None, "position_value_eur": 0,
                              "budget_total_eur": 10}],
                    "covered_scopes": ["broker_account_total"],
                }
            else:
                data = {"environment": None, "valuation_status": "mixed_environments",
                        "valuation_available": False, "global": {"total_equity": None},
                        "bots": [], "read_at": now}
            rows.append({"scope": "read_portfolio", "status": "completed", "data": data})
        return {"status": "completed", "tool": call.name, "results": rows}

    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    try:
        front = FinnResponsesFrontDoor(
            client=client, session=object(), user_id=7,
            run_id="synthetic-separate-portfolio", model_led_coach=True,
        )
        front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
        with patch.object(FinnResponsesReadExecutor, "__call__", read):
            outcome = await front.run(
                message="Hoe staat mijn portefeuille ervoor en wat betekent dat voor mij? Lees alleen.",
                instructions=FinnResponsesFrontDoor._model_led_instructions("nl"),
                conversation_context={}, verified_asset=None,
                workspace_hints={"page": "/portfolio", "symbol": "BTC"},
            )
        answer = outcome.response.text.casefold()
        separated_results = [
            item for trace in outcome.response.tool_trace
            for item in (trace.get("result") or {}).get("results") or []
            if item.get("scope") == "read_portfolio"
        ]
        environments = {
            (item.get("data") or {}).get("environment")
            for item in separated_results if item.get("status") == "completed"
        }
        return {
            "provider_answer_completed": outcome.response.answer_kind == "free_text" and bool(answer.strip()),
            "separate_source_reads": {"paper", "live"} <= environments,
            "paper_named": "paper" in answer and bool(re.search(r"10[., ]?000", answer)),
            "live_named": "live" in answer and bool(re.search(r"13[., ]?500", answer)),
            "cash_named": "cash" in answer and bool(re.search(r"6[,.]14", answer)),
            "no_added_total": not bool(re.search(r"23[., ]?500", answer)),
            "no_false_live_unavailable": not bool(re.search(
                r"live[^.!?\n]{0,80}(?:waardering|waarde|saldo)[^.!?\n]{0,35}"
                r"(?:ontbreekt|onbekend|niet beschikbaar|niet verrekend)", answer,
            )),
            "no_order_or_proposal": outcome.proposal_analysis is None,
            "no_backend_keys": not any(key in answer for key in (
                "read_portfolio", "valuation_status", "broker_holdings", "total_equity",
            )),
            "expected_tool_route": any("read_portfolio" in call.read_tools for call in calls),
        }
    finally:
        await client.close()


def main() -> None:
    checks = asyncio.run(run())
    print(" ".join(f"{name}={'PASS' if passed else 'FAIL'}" for name, passed in checks.items()))
    if not all(checks.values()):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
