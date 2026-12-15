import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError
from backend.services import portfolio_allocation_proposal_service as service


PROFILE = {"risk_profiles": ["normal"], "investment_goals": ["wealth_building"]}
VALID = {"cash": 20, "stocks": 50, "crypto": 30, "explanation": "Saved profile and setups.", "assumptions": "External assets are unknown."}


def test_missing_profile_never_generates_arbitrary_percentages(monkeypatch):
    provider = AsyncMock()
    monkeypatch.setattr(service, "ask_gpt_structured_response_async", provider)
    assert asyncio.run(service.suggest_allocation({}, [], "nl")) == {"status": "needs_profile"}
    provider.assert_not_awaited()


@pytest.mark.parametrize("change", [{"cash": -1}, {"cash": 101}, {"cash": 20.5}, {"cash": True}, {"stocks": 49}, {"explanation": ""}])
def test_invalid_provider_allocations_are_rejected(change):
    with pytest.raises(ValidationError):
        service.AllocationProposal.parse_obj({**VALID, **change})


def test_evidence_is_bounded_and_contains_no_credentials(monkeypatch):
    # Use canonical values from the actual profile normalizer.
    from backend.services.trader_profile_service import RISK_PROFILE_VALUES, GOAL_VALUES
    profile = {"risk_profiles": [next(iter(RISK_PROFILE_VALUES))], "investment_goals": [next(iter(GOAL_VALUES))], "api_key": "never-send", "portfolio_goal": "existing goal"}
    provider = AsyncMock(return_value={"parsed": VALID})
    monkeypatch.setattr(service, "ask_gpt_structured_response_async", provider)
    setups = [{"id": i, "name": "owner setup", "symbol": "BTC", "secret": "never-send"} for i in range(45)]
    result = asyncio.run(service.suggest_allocation(profile, setups, "nl"))
    assert result["proposal"] == VALID
    assert result["setup_count"] == 40
    evidence = json.loads(provider.await_args.kwargs["prompt"])
    assert len(evidence["setups"]) == 40
    assert evidence["total_setup_count"] == 45
    assert "never-send" not in provider.await_args.kwargs["prompt"]
    assert evidence["saved_goal"] == "existing goal"
    assert "nl" in provider.await_args.kwargs["system_role"]


def test_provider_error_does_not_become_a_proposal(monkeypatch):
    from backend.services.trader_profile_service import RISK_PROFILE_VALUES, GOAL_VALUES
    profile = {"risk_profiles": [next(iter(RISK_PROFILE_VALUES))], "investment_goals": [next(iter(GOAL_VALUES))]}
    monkeypatch.setattr(service, "ask_gpt_structured_response_async", AsyncMock(return_value={"error": "timeout"}))
    with pytest.raises(ValueError):
        asyncio.run(service.suggest_allocation(profile, [], "en"))


def test_route_reads_only_authenticated_owners_profile_and_setups(monkeypatch):
    from backend.api import ai_assistant_api as api
    from backend.infrastructure.repositories.user_repository import UserRepository
    from backend.infrastructure.repositories.setup_repository import SetupRepository
    async def get_user(_self, owner):
        assert owner == 7
        return SimpleNamespace(ai_preferences={"owner": 7})
    async def get_setups(_self, owner):
        assert owner == 7
        return [{"id": 88}]
    provider = AsyncMock(return_value={"status": "needs_profile"})
    monkeypatch.setattr(UserRepository, "get_by_id", get_user)
    monkeypatch.setattr(SetupRepository, "get_user_setups", get_setups)
    monkeypatch.setattr(service, "suggest_allocation", provider)
    monkeypatch.setattr(api.allocation_proposal_limiter, "check_rate_limit", lambda owner: None)
    result = asyncio.run(api.portfolio_allocation_proposal(locale="nl", current_user={"id": 7}, db=object()))
    assert result == {"status": "needs_profile"}
    provider.assert_awaited_once_with({"owner": 7}, [{"id": 88}], "nl")


def test_cache_is_owner_and_input_bound_and_expires(monkeypatch):
    service._CACHE.clear()
    key = service.allocation_cache_key(7, {}, [{"id": 1}], "nl")
    result = {"status": "ready", "proposal": VALID}
    service.cache_allocation(key, result)
    assert service.cached_allocation(key) == result
    for other in [service.allocation_cache_key(8, {}, [{"id": 1}], "nl"), service.allocation_cache_key(7, {"portfolio_goal": "changed"}, [{"id": 1}], "nl"), service.allocation_cache_key(7, {}, [{"id": 2}], "nl")]:
        assert service.cached_allocation(other) is None
    monkeypatch.setattr(service, "monotonic", lambda: float("inf"))
    assert service.cached_allocation(key) is None
    service._CACHE.clear()


def test_invalid_provider_contract_gets_one_bounded_repair(monkeypatch):
    from backend.services.trader_profile_service import RISK_PROFILE_VALUES, GOAL_VALUES
    profile = {"risk_profiles": [RISK_PROFILE_VALUES[0]], "investment_goals": [GOAL_VALUES[0]]}
    provider = AsyncMock(side_effect=[{"parsed": {**VALID, "cash": 99}}, {"parsed": VALID}])
    monkeypatch.setattr(service, "ask_gpt_structured_response_async", provider)
    assert asyncio.run(service.suggest_allocation(profile, [], "nl"))["proposal"] == VALID
    assert provider.await_count == 2
    assert "previous response failed validation" in provider.await_args.kwargs["prompt"]


def test_invalid_repair_fails_closed_after_two_attempts(monkeypatch):
    from backend.services.trader_profile_service import RISK_PROFILE_VALUES, GOAL_VALUES
    profile = {"risk_profiles": [RISK_PROFILE_VALUES[0]], "investment_goals": [GOAL_VALUES[0]]}
    provider = AsyncMock(return_value={"parsed": {**VALID, "cash": 99}})
    monkeypatch.setattr(service, "ask_gpt_structured_response_async", provider)
    with pytest.raises(ValidationError):
        asyncio.run(service.suggest_allocation(profile, [], "nl"))
    assert provider.await_count == 2
