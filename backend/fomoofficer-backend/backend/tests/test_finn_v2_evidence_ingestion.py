from types import SimpleNamespace
import asyncio

import pytest

from backend.schemas.finn_v2_evidence_schema import IndicatorConfigurationData, TraderProfileData
from backend.schemas.finn_v2_tool_schema import ToolExecutionEnvelope
from backend.services.finn_v2_evidence_ingestion_service import FinnV2EvidenceIngestionService


class _RunRepo:
    async def get_by_id_for_user(self, *, run_id, user_id):
        return SimpleNamespace(id=run_id, user_id=user_id)


class _ToolCallRepo:
    def __init__(self, tool_name="read_profile"):
        self.tool_name = tool_name

    async def get_by_id(self, tool_call_id):
        return SimpleNamespace(id=tool_call_id, run_id="run-1", user_id=7, tool_name=self.tool_name)


class _ArtifactsRepo:
    def __init__(self):
        self.created = []

    async def get_by_tool_call_id(self, *, tool_call_id, user_id):
        return None

    async def create(self, **kwargs):
        row = SimpleNamespace(created_at=kwargs.get("created_at"), redacted_at=None, **kwargs)
        self.created.append(row)
        return row


def test_evidence_ingestion_creates_artifact_from_typed_tool_output():
    service = FinnV2EvidenceIngestionService(session=object())
    service.runs = _RunRepo()
    service.tool_calls = _ToolCallRepo()
    service.artifacts = _ArtifactsRepo()

    envelope = ToolExecutionEnvelope(
        tool_name="read_profile",
        status="completed",
        success=True,
        result=TraderProfileData(trader_profile={"trader_types": ["investor"]}, has_profile=True),
        source="users.ai_preferences",
        schema_name="TraderProfileData",
        availability="available",
        entity_type="profile",
    )

    artifact = asyncio.run(
        service.ingest_tool_result(
            user_id=7,
            run_id="run-1",
            trace_id="trace-1",
            tool_call_id=11,
            result=envelope,
        )
    )

    assert artifact.tool_name == "read_profile"
    assert artifact.information_scope.value == "profile"
    assert artifact.availability == "available"


@pytest.mark.parametrize(
    "owner_user_id,resolved_symbol",
    [(8, "BTC"), (7, "AAPL")],
)
def test_indicator_evidence_rejects_owner_or_asset_scope_mismatch(owner_user_id, resolved_symbol):
    service = FinnV2EvidenceIngestionService(session=object())
    service.runs = _RunRepo()
    service.tool_calls = _ToolCallRepo("read_indicator_configuration")
    service.artifacts = _ArtifactsRepo()
    envelope = ToolExecutionEnvelope(
        tool_name="read_indicator_configuration",
        status="completed",
        success=True,
        selector={"asset": "BTC"},
        asset="BTC",
        result=IndicatorConfigurationData(
            symbol=resolved_symbol,
            owner_user_id=owner_user_id,
            requested_symbol="BTC",
            resolved_symbol=resolved_symbol,
        ),
        schema_name="IndicatorConfigurationData",
    )

    with pytest.raises(ValueError, match="evidence_scope_mismatch"):
        asyncio.run(
            service.ingest_tool_result(
                user_id=7,
                run_id="run-1",
                trace_id="trace-1",
                tool_call_id=11,
                result=envelope,
            )
        )
    assert service.artifacts.created == []


def test_read_inventory_pair_scope_compares_base_and_attested_quote_separately():
    service = FinnV2EvidenceIngestionService(session=object())
    result = ToolExecutionEnvelope(
        tool_name="read_saved_setup_inventory", status="completed", success=True,
        selector={"asset": "ETH/EUR", "quote_currency": "EUR"}, asset="ETH",
        result={"asset_filter": "ETH", "quote_currency_filter": "EUR",
                "setups": [{"setup_id": 9, "symbol": "ETH", "market_id": 19,
                            "quote_currency": "EUR", "pair": "ETH/EUR",
                            "pair_identity": "verified"}],
                "setup_count": 1, "complete": True},
        schema_name="SavedSetupInventoryData",
    )
    service._validate_scope_provenance(user_id=7, result=result)
    wrong = result.model_copy(update={"selector": {"asset": "ETH/USDT", "quote_currency": "USDT"}})
    with pytest.raises(ValueError, match="evidence_scope_mismatch"):
        service._validate_scope_provenance(user_id=7, result=wrong)
    unverified_payload = result.result.model_dump()
    unverified = result.model_copy(update={"result": {
        **unverified_payload, "setups": [{**unverified_payload["setups"][0],
                                    "pair_identity": "unknown"}]}})
    with pytest.raises(ValueError, match="evidence_scope_mismatch"):
        service._validate_scope_provenance(user_id=7, result=unverified)
    # This read-only normalization must never become an action/effect bypass.
    action_like = result.model_copy(update={"tool_name": "execute_trade"})
    with pytest.raises(ValueError, match="evidence_scope_mismatch"):
        service._validate_scope_provenance(user_id=7, result=action_like)
