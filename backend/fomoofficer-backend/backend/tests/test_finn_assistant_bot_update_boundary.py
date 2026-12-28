"""Assistant bot updates remain separate from the direct REST control contract."""

import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.schemas.bot_schema import BotConfigUpdateSchema
from backend.schemas.finn_v2_proposal_schema import BotChange, ProposalTarget, ValidatedProposalInput
from backend.services.bot_service import BotService
from backend.services.finn_v2_action_adapter_registry import FinnV2ActionAdapterRegistry
from backend.services.finn_v2_execution_service import FinnV2ExecutionService
from backend.services.finn_v2_proposal_service import FinnV2ProposalService


NOW = datetime(2026, 12, 27, 12, 0, tzinfo=timezone.utc)


def _proposal(fields):
    return ValidatedProposalInput(
        operation_type="update_bot", target=ProposalTarget(target_type="bot", target_id="9"),
        change=BotChange(bot_id=9, changed_fields=fields), impact_summary="update",
        risk_summary="review", source_run_id="run-1", source_snapshot_id="snapshot-1",
        source_validation_id="validation-1", evidence_set_hash="hash",
        idempotency_key="bot-update-test-1", expires_at=NOW + timedelta(days=1),
    )


def _hydrate(fields, *, live=False, active=False):
    service = FinnV2ProposalService(session=object())
    bot = {"id": 9, "name": "Rust", "symbol": "AAPL", "is_live": live,
           "is_active": active, "budget_total_eur": 100.0, "mode": "manual",
           "updated_at": NOW}

    async def resolve_bot(*, user_id, selector, strategy):
        assert (user_id, selector, strategy) == (7, {"bot_id": 9}, None)
        return {"bot": bot}

    service.resolver.resolve_bot = resolve_bot
    return asyncio.run(service._hydrate_domain_change(user_id=7, proposal_input=_proposal(fields)))


@pytest.mark.parametrize("field,value", [
    ("risk_acknowledged", True), ("expected_updated_at", NOW),
    ("is_live", True), ("is_live", False),
    ("broker_connection_id", 22), ("broker_credential_version", 2),
    ("broker_connection_id", None), ("broker_credential_version", None),
])
def test_model_control_fields_never_enter_assistant_bot_proposal(field, value):
    with pytest.raises(ValueError, match="invalid_bot_change_fields"):
        _hydrate({"name": "Kalm", field: value})


@pytest.mark.parametrize("fields", [
    {"is_active": True}, {"mode": "auto"}, {"budget_total_eur": 200.0},
])
def test_live_pressure_cannot_be_proposed_through_update_bot(fields):
    with pytest.raises(ValueError, match="assistant_live_bot_pressure_not_allowed"):
        _hydrate(fields, live=True, active=False)


def test_paper_increase_captures_owner_revision_and_harmless_live_change_survives():
    paper = _hydrate({"budget_total_eur": 200.0})
    assert paper.change.before_state["budget_total_eur"] == 100.0
    assert paper.change.before_state["updated_at"] == NOW
    assert len(paper.change.target_revision) == 64
    live = _hydrate({"name": "Kalm"}, live=True)
    assert live.change.changed_fields == {"name": "Kalm"}


def test_adapter_uses_only_snapshot_revision_and_server_assistant_capability():
    seen = {}

    class Bots:
        async def update_bot_config(self, bot_id, payload, user_id, *, assistant_proposal=False):
            seen.update(bot_id=bot_id, user_id=user_id, assistant_proposal=assistant_proposal,
                        fields=payload.dict(exclude_unset=True))
            return {"ok": True}

    adapter = FinnV2ActionAdapterRegistry(session=object())
    adapter.flags.execute_bot_changes_enabled = lambda: True
    adapter.bots = Bots()
    payload = {"change": {"bot_id": 9, "changed_fields": {"budget_total_eur": 200},
                          "before_state": {"updated_at": NOW}, "target_revision": "sealed"}}
    assert asyncio.run(adapter._update_bot(7, payload)) == {"ok": True}
    assert seen == {"bot_id": 9, "user_id": 7, "assistant_proposal": True,
                    "fields": {"budget_total_eur": 200.0, "risk_acknowledged": True,
                               "expected_updated_at": NOW}}
    for field, value in (("risk_acknowledged", True), ("expected_updated_at", NOW),
                         ("is_live", True), ("is_live", False),
                         ("broker_connection_id", 22), ("broker_credential_version", 2),
                         ("broker_connection_id", None), ("broker_credential_version", None)):
        payload["change"]["changed_fields"] = {"name": "Kalm", field: value}
        with pytest.raises(ValueError, match="bot_update_control_field_not_allowed"):
            asyncio.run(adapter._update_bot(7, payload))


@pytest.mark.parametrize("existing,changes,code", [
    ({"is_live": True, "is_active": False}, {"broker_connection_id": 22}, "ASSISTANT_BOT_BROKER_IMMUTABLE"),
    ({"is_live": True, "is_active": False}, {"broker_credential_version": 2}, "ASSISTANT_BOT_BROKER_IMMUTABLE"),
    ({"is_live": True, "is_active": False}, {"broker_connection_id": None}, "ASSISTANT_BOT_BROKER_IMMUTABLE"),
    ({"is_live": True, "is_active": False}, {"broker_credential_version": None}, "ASSISTANT_BOT_BROKER_IMMUTABLE"),
    ({"is_live": True, "is_active": False}, {"is_active": True}, "ASSISTANT_LIVE_BOT_PRESSURE_DENIED"),
    ({"is_live": True, "is_active": False}, {"mode": "auto"}, "ASSISTANT_LIVE_BOT_PRESSURE_DENIED"),
    ({"is_live": False, "is_active": False}, {"budget_total_eur": 200}, "BOT_CONFIG_CHANGED"),
    ({"is_live": True, "is_active": False}, {"is_live": False}, "ASSISTANT_BOT_ENVIRONMENT_IMMUTABLE"),
    ({"is_live": False, "is_active": False}, {"is_live": True}, "ASSISTANT_BOT_ENVIRONMENT_IMMUTABLE"),
])
def test_assistant_guard_uses_locked_bot_and_revision(monkeypatch, existing, changes, code):
    current = {"id": 9, "symbol": "AAPL", "mode": "manual", "budget_total_eur": 100,
               "updated_at": NOW, **existing}
    state = {"updated": False, "locked": []}

    class Repo:
        async def lock_live_account(self, user_id):
            state["locked"].append(("account", user_id))

        async def lock_bot_config(self, user_id, bot_id):
            state["locked"].append(("bot", user_id, bot_id))

        async def get_bot_config(self, user_id, bot_id):
            return current if (user_id, bot_id) == (7, 9) else None

        async def update_bot_config(self, *_args):
            state["updated"] = True
            return 9

        async def has_execution_history(self, *_args):
            return False

    service = BotService(SimpleNamespace(commit=asyncio.sleep))
    service.repository = Repo()

    async def validate(*_args, **_kwargs):
        return None

    monkeypatch.setattr(service, "validate_bot_payload", validate)
    expected = NOW - timedelta(seconds=1) if code == "BOT_CONFIG_CHANGED" else NOW
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.update_bot_config(
            9, BotConfigUpdateSchema.parse_obj({**changes, "risk_acknowledged": True,
                                                 "expected_updated_at": expected}),
            7, assistant_proposal=True,
        ))
    assert exc.value.detail["code"] == code
    assert state["locked"] == [("account", 7), ("bot", 7, 9)]
    assert not state["updated"]


@pytest.mark.parametrize("existing,changes", [
    ({"is_live": False, "is_active": False}, {"budget_total_eur": 200}),
    ({"is_live": True, "is_active": False}, {"name": "Kalm"}),
    ({"is_live": True, "is_active": True}, {"is_active": False}),
])
def test_assistant_allows_paper_increase_and_harmless_live_changes(monkeypatch, existing, changes):
    current = {"id": 9, "name": "Rust", "symbol": "AAPL", "mode": "manual",
               "budget_total_eur": 100, "updated_at": NOW, **existing}
    writes = []

    class Session:
        async def commit(self):
            return None

    class Repo:
        async def lock_live_account(self, _user_id):
            return None

        async def lock_bot_config(self, _user_id, _bot_id):
            return None

        async def get_bot_config(self, user_id, bot_id):
            return current if (user_id, bot_id) == (7, 9) else None

        async def update_bot_config(self, user_id, bot_id, fields):
            writes.append(dict(fields))
            current.update(fields)
            return bot_id

        async def has_execution_history(self, *_args):
            return False

    service = BotService(Session())
    service.repository = Repo()

    async def validate(*_args, **_kwargs):
        return None

    async def record(*_args, **_kwargs):
        return None

    monkeypatch.setattr(service, "validate_bot_payload", validate)
    monkeypatch.setattr(service, "_record_behavioral_risk_event", record)
    monkeypatch.setattr(service, "_bot_contract", lambda bot: bot)
    result = asyncio.run(service.update_bot_config(
        9, BotConfigUpdateSchema.parse_obj({**changes, "risk_acknowledged": True,
                                             "expected_updated_at": NOW}),
        7, assistant_proposal=True,
    ))
    assert result["ok"] is True
    assert len(writes) == 1
    assert all(writes[0][field] == value for field, value in changes.items())


def test_foreign_bot_cannot_reach_assistant_update_validation(monkeypatch):
    class Repo:
        async def lock_live_account(self, _user_id):
            return None

        async def lock_bot_config(self, _user_id, _bot_id):
            return None

        async def get_bot_config(self, _user_id, _bot_id):
            return None

    service = BotService(object())
    service.repository = Repo()

    async def invalid(*_args, **_kwargs):
        pytest.fail("foreign bot reached validation")

    monkeypatch.setattr(service, "validate_bot_payload", invalid)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.update_bot_config(
            9, BotConfigUpdateSchema(name="Kalm"), 7, assistant_proposal=True,
        ))
    assert exc.value.status_code == 404


def test_confirmed_bot_update_rejects_changed_owner_snapshot_before_adapter():
    hydrated = _hydrate({"budget_total_eur": 200.0})
    proposal = SimpleNamespace(
        operation_type="update_bot", user_id=7,
        payload_json={"change": hydrated.change.dict()},
    )
    FinnV2ExecutionService._assert_target_revision(
        proposal=proposal, current_entity={"id": 9, "budget_total_eur": 100.0,
                                           "updated_at": NOW},
    )
    with pytest.raises(ValueError, match="proposal_target_changed"):
        FinnV2ExecutionService._assert_target_revision(
            proposal=proposal, current_entity={"id": 9, "budget_total_eur": 100.0,
                                               "updated_at": NOW + timedelta(seconds=1)},
        )
