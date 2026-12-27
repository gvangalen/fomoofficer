"""Bounded, informational projection of an owner-bound collecting workflow.

This is context for Main's source choice, never a selector or action input.
The original navigation snapshot remains the authority for later state checks.
"""

from __future__ import annotations

from typing import Any, Mapping

from backend.domain.finn_v2_operation_registry import (
    FinnV2OperationRegistry,
    FinnV2OperationUnavailableError,
)


_PUBLIC_VALUE_FIELDS = frozenset({
    "asset", "symbol", "quote_currency", "setup_type", "timeframe",
})


def _public_canonical_value(field: str, value: object) -> str | None:
    if not isinstance(value, str) or not 1 <= len(value) <= 24:
        return None
    if field in {"asset", "symbol"}:
        from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
        return value if value in DEFAULT_ASSET_CATALOG else None
    if field == "quote_currency":
        return value if value in {"EUR", "USD", "USDT"} else None
    if field in {"setup_type", "timeframe"}:
        from backend.domain.finn_v2_setup_input_catalog import FinnV2SetupInputCatalog
        canonical = (FinnV2SetupInputCatalog.canonical_setup_type(value)
                     if field == "setup_type" else FinnV2SetupInputCatalog.canonical_timeframe(value))
        return value if canonical == value else None
    return None


def active_workflow_context(
    snapshot: Mapping[str, Any] | None,
    *,
    owner_user_id: int,
    conversation_id: str | None,
    run_id: str,
    message: str,
    offered_operations: tuple[str, ...],
) -> dict[str, Any] | None:
    """Project only a coherent collecting state from the server's entry snapshot."""
    if (type(owner_user_id) is not int or owner_user_id <= 0
            or not isinstance(conversation_id, str) or not conversation_id.strip()
            or not isinstance(run_id, str) or not run_id.strip()
            or not isinstance(message, str) or not message.strip()
            or not isinstance(snapshot, Mapping)
            or snapshot.get("owner_user_id") != owner_user_id
            or snapshot.get("conversation_id") != conversation_id
            or snapshot.get("run_id") != run_id
            or snapshot.get("message") != message):
        return None
    navigation = snapshot.get("navigation")
    if not isinstance(navigation, dict) or navigation.get("open_proposal_id") or navigation.get("proposal_revision"):
        return None
    state = navigation.get("active_guided_operation")
    if not isinstance(state, dict) or state.get("status") != "collecting" or state.get("open_proposal_id"):
        return None
    owner_state = snapshot.get("owner_state")
    if not isinstance(owner_state, dict) or owner_state.get("open_proposals") != []:
        return None
    previous_contract = owner_state.get("previous_contract")
    if (not isinstance(previous_contract, dict)
            or not isinstance(previous_contract.get("run_id"), str)
            or not previous_contract["run_id"]
            or previous_contract["run_id"] == run_id
            or snapshot.get("immediate_preceding_run_id") != previous_contract["run_id"]):
        return None
    previous_state = previous_contract.get("state")
    if (not isinstance(previous_state, dict)
            or previous_state.get("guided_state") != state):
        return None
    operation_id = state.get("operation_id")
    if not isinstance(operation_id, str) or operation_id not in offered_operations:
        return None
    try:
        contract = FinnV2OperationRegistry().require_supported(operation_id)
    except FinnV2OperationUnavailableError:
        return None
    if state.get("contract_version") != contract.version:
        return None
    allowed_fields = set(contract.input_fields)
    missing = state.get("missing_required_inputs")
    requested = state.get("next_missing_input")
    if (not isinstance(missing, list) or not missing or len(missing) > 32
            or any(not isinstance(field, str) or field not in allowed_fields for field in missing)
            or len(set(missing)) != len(missing)
            or requested not in missing):
        return None
    collected = state.get("collected_inputs")
    if not isinstance(collected, dict):
        return None
    values: dict[str, str] = {}
    for field in _PUBLIC_VALUE_FIELDS.intersection(allowed_fields):
        value = _public_canonical_value(field, collected.get(field))
        if value is not None:
            values[field] = value
    # ID, free-text, amount and control fields are never projected, including
    # their names. Their omission does not alter the actual guided state.
    safe_missing = [field for field in missing if not field.endswith("_id")]
    safe_requested = requested if not requested.endswith("_id") else None
    return {
        "operation_id": operation_id,
        "contract_version": contract.version,
        "status": "collecting",
        "saved": False,
        "confirmed": False,
        "collected_values": values,
        "missing_fields": safe_missing,
        "requested_field": safe_requested,
    }
