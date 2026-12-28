"""Local-only READ experiment: approved owner reads, natural model answer.

This module grants no action or selection authority. The catalog still validates
arguments and the existing read executor binds every personal query to the run
owner. A disabled flag leaves the ordinary FINN path unchanged.
"""

from __future__ import annotations

import os
import re
from dataclasses import replace
from typing import Any

from backend.domain.finn_v2_read_tool_names import READ_TOOL_NAMES
from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCall, FinnResponsesToolCatalog, FinnResponsesToolError,
)


_ASSET_TOKEN = re.compile(r"[A-Za-z0-9._-]{1,24}")
_CAPTION = re.compile(r"(?P<name>.+?)\s*\((?P<symbol>[A-Za-z0-9._-]{1,24})\)")


def _exact_catalog_names(asset: dict[str, Any]) -> set[str]:
    names = (asset.get("symbol"), asset.get("display_name"),
             *(asset.get("aliases") or ()))
    return {name.strip().casefold() for name in names
            if isinstance(name, str) and name.strip()}


async def _catalog_candidates(session: Any, reference: str) -> dict[str, bool | None] | None:
    """Return exact registered matches; None means the bounded search was incomplete."""
    from backend.infrastructure.repositories.asset_catalog_repository import AssetCatalogRepository
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG

    repo = AssetCatalogRepository(session)
    rows = await repo.lookup_exact_reference(reference, limit=101)
    if len(rows) >= 101:
        return None
    normalized = reference.casefold()
    candidates = {
        row["symbol"].upper(): row.get("is_active")
        if type(row.get("is_active")) is bool else None
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("symbol"), str)
        and normalized in _exact_catalog_names(row)
    }
    static = {
        symbol for symbol, row in DEFAULT_ASSET_CATALOG.items()
        if normalized in _exact_catalog_names(row)
    }
    if static:
        overrides = await repo.get_assets(sorted(static))
        for symbol in static:
            row = overrides.get(symbol) or {}
            active = row.get("is_active", True)
            candidates[symbol] = active if type(active) is bool else None
    return candidates


async def _owner_exact_symbol(session: Any, user_id: int, reference: str) -> bool | None:
    """A catalog-absent symbol may still exist in this owner's saved resources."""
    from backend.infrastructure.repositories.setup_repository import SetupRepository
    from backend.infrastructure.repositories.bot_repository import BotRepository

    setups = await SetupRepository(session).get_all_setups(user_id)
    bots = await BotRepository(session).get_bot_configs(user_id)
    if any(str(row.get("symbol") or "").casefold() == reference.casefold()
           for row in (*setups, *bots)):
        return True
    return None if len(setups) >= 200 else False


async def resolve_read_asset_reference(
    session: Any, *, user_id: int, raw: str,
) -> tuple[str, str | None, bool | None, str] | dict[str, Any]:
    """Normalize a model lookup, distinguishing unknown from zero owner rows."""
    reference = raw.strip()
    if not reference or len(reference) > 120 or any(ord(char) < 32 for char in reference):
        return {"status": "unavailable", "reason": "asset_reference_invalid", "results": []}
    base, separator, requested_quote = reference.rpartition("/")
    if separator:
        if not base or "/" in base or not _ASSET_TOKEN.fullmatch(requested_quote):
            return {"status": "unavailable", "reason": "asset_reference_invalid", "results": []}
        reference = base.strip()
        requested_quote = requested_quote.upper()
    else:
        requested_quote = None
    caption = _CAPTION.fullmatch(reference)
    labels = [reference] if caption is None else [caption["name"].strip(), caption["symbol"]]
    try:
        candidate_sets = []
        for label in labels:
            matches = await _catalog_candidates(session, label)
            if matches is None:
                return {"status": "unavailable", "reason": "asset_catalog_incomplete", "results": []}
            candidate_sets.append(matches)
        if caption is not None and not all(candidate_sets):
            return {"status": "unavailable", "reason": "asset_reference_caption_unverified",
                    "results": []}
        resolved: dict[str, bool | None] = dict(candidate_sets[0])
        for candidates in candidate_sets[1:]:
            resolved = {symbol: active for symbol, active in resolved.items()
                        if symbol in candidates}
        if caption is not None and not resolved:
            return {"status": "unavailable", "reason": "asset_reference_caption_conflict",
                    "results": []}
        resolution_source = "registered_catalog"
        if not resolved and caption is None and _ASSET_TOKEN.fullmatch(reference):
            own = await _owner_exact_symbol(session, user_id, reference)
            if own is None:
                return {"status": "unavailable", "reason": "asset_owner_lookup_incomplete", "results": []}
            if own:
                resolved[reference.upper()] = None
                resolution_source = "owner_exact_symbol"
    except Exception:
        return {"status": "unavailable", "reason": "asset_catalog_unavailable", "results": []}
    if not resolved:
        return {"status": "unavailable", "reason": "asset_reference_unresolved", "results": []}
    if len(resolved) > 1:
        return {"status": "needs_input", "reason": "asset_reference_ambiguous",
                "candidates": sorted(resolved)[:12], "results": []}
    symbol = next(iter(resolved))
    return symbol, requested_quote, resolved[symbol], resolution_source


def _read_time_provenance(result: dict[str, Any]) -> dict[str, Any]:
    """Preserve the compact data-only model-view contract."""
    return project_read_time_provenance(result, omit_aggregate_items=True)


def workspace_navigation_hint(raw: Any) -> dict[str, Any]:
    """Bounded submitted UI data. Every identifier remains an untrusted lookup hint."""
    if not isinstance(raw, dict):
        return {}
    hint: dict[str, Any] = {
        "kind": "submitted_workspace_context",
        "authority": "navigation_hint_only",
    }
    route = raw.get("page")
    if isinstance(route, str) and re.fullmatch(r"/[A-Za-z0-9/_-]{1,100}", route):
        hint["route"] = route
    viewed = {key: raw[key] for key in ("bot_id", "setup_id", "strategy_id")
              if type(raw.get(key)) is int and 0 < raw[key] < 2**31}
    if viewed:
        hint["viewed_resource_ids"] = viewed
    instrument = {}
    for key in ("symbol", "quote_currency"):
        value = raw.get(key)
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,24}", value):
            instrument[key] = value
    pair = raw.get("pair")
    if isinstance(pair, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,24}/[A-Za-z0-9._-]{1,24}", pair):
        instrument["pair"] = pair
    elif "symbol" in instrument and "quote_currency" in instrument:
        instrument["pair"] = f"{instrument['symbol']}/{instrument['quote_currency']}"
    if instrument:
        hint["viewed_instrument"] = instrument
    if type(raw.get("is_live")) is bool:
        hint["viewed_environment"] = "live" if raw["is_live"] else "paper"
    elif raw.get("environment") in ("paper", "live"):
        hint["viewed_environment"] = raw["environment"]
    return hint if len(hint) > 2 else {}


def enabled() -> bool:
    """The existing private local lab switch; production has a separate gate."""
    return (os.getenv("APP_ENV") == "local_finn"
            and os.getenv("FINN_DATA_ONLY_READ_EXPERIMENT") == "1")


def _production_canary_owner() -> int | None:
    if (os.getenv("APP_ENV") != "production"
            or os.getenv("FINN_READ_COACH_CANARY_ENABLED") != "1"):
        return None
    raw = os.getenv("FINN_READ_COACH_CANARY_OWNER_IDS", "")
    if (not raw or not raw.isascii() or not raw.isdecimal()
            or raw[0] == "0" or len(raw) > 10):
        return None
    owner_id = int(raw)
    return owner_id if owner_id <= 2**31 - 1 else None


def designated_owner(user_id: int) -> bool:
    if type(user_id) is not int or user_id < 1:
        return False
    raw = os.getenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "")
    local_owner = bool(enabled() and raw.isascii() and raw.isdecimal()
                       and raw[0] != "0" and len(raw) <= 10
                       and int(raw) == user_id)
    return local_owner or _production_canary_owner() == user_id


def read_route_source(user_id: int) -> str | None:
    """Server-derived public route identity, never a client-provided selector."""
    if not designated_owner(user_id):
        return None
    return "local_data_only_read" if enabled() else "production_qa_read_canary"


def eligible(
    message: str, context: dict[str, Any], *, user_id: int,
    message_override: str | None = None,
    prior_state: dict[str, Any] | None = None,
) -> bool:
    """Server-designated local READ lab with no text-based action inference."""
    if not designated_owner(user_id) or message_override is not None or not message.strip():
        return False
    prior = prior_state or {}
    return bool(
        not context.get("open_proposal_id")
        and not context.get("operation_state")
        and not context.get("active_guided_operation")
        and not context.get("proposal_revision")
        and not context.get("proposal_correction_result")
        and not context.get("responses_clarification")
        and not context.get("setup_rule_block")
        and not context.get("strategy_rule_block")
        and not context.get("pending_independent_strategy")
        and not context.get("accepted_independent_strategy")
        and not context.get("guided_target_asset_constraint")
        and not context.get("setup_strategy_score_task_v1")
        and not prior.get("guided_state")
        and not prior.get("operation_state")
        and not prior.get("proposal_revision")
        and not prior.get("proposal_correction_result")
        and not prior.get("responses_clarification")
        and not prior.get("open_proposal_id")
        and not prior.get("setup_strategy_score_task_v1")
        and not prior.get("pending_independent_strategy")
        and not prior.get("accepted_independent_strategy")
    )


class DataOnlyReadCatalog:
    """The existing typed catalog, narrowed at definition and validation time."""

    def __init__(self) -> None:
        self.base = FinnResponsesToolCatalog()
        if not (READ_TOOL_NAMES - {"get_owner_resource_by_id"}).issubset(self.base.read_tools):
            raise RuntimeError("data_only_read_catalog_drift")

    def definitions(self) -> list[dict[str, Any]]:
        definitions = [item for item in self.base.definitions()
                       if item.get("name") in READ_TOOL_NAMES]
        definitions.append({
            "type": "function", "name": "get_owner_resource_by_id", "strict": True,
            "description": (
                "Read the current owner's exact saved setup, strategy or bot ID. "
                "The ID is only a lookup key; owner-bound rows and coverage "
                "determine its parent and fields. Never infer absence from an "
                "incomplete inventory."
            ),
            "parameters": {"type": "object", "additionalProperties": False,
                           "properties": {
                               "resource_kind": {"type": "string",
                                                 "enum": ["setup", "strategy", "bot"]},
                               "resource_id": {"type": "integer"},
                           }, "required": ["resource_kind", "resource_id"]},
        })
        return definitions

    def validate(self, name: str, arguments: dict[str, Any]) -> FinnResponsesToolCall:
        if name not in READ_TOOL_NAMES:
            raise FinnResponsesToolError("data_only_read_tool_denied")
        if name == "get_owner_resource_by_id":
            if (set(arguments) != {"resource_kind", "resource_id"}
                    or arguments.get("resource_kind") not in {"setup", "strategy", "bot"}
                    or type(arguments.get("resource_id")) is not int
                    or not 1 <= arguments["resource_id"] <= 2**31 - 1):
                raise FinnResponsesToolError("data_only_read_lookup_invalid")
            return FinnResponsesToolCall(
                name, None, dict(arguments), ("read_saved_setup_inventory",), (), (),
            )
        call = self.base.validate(name, arguments)
        if call.operation_id is not None or not call.read_tools:
            raise FinnResponsesToolError("data_only_read_operation_denied")
        return call


class DataOnlyOwnerLookup:
    """Resolve an untrusted ID through existing owner-filtered repositories.

    The SQL lookup supplies only the exact parent setup selector. The saved
    fields still come from the normal typed inventory read in this turn.
    """

    def __init__(self, *, read_executor, session_factory, user_id: int) -> None:
        self.read_executor = read_executor
        self.session_factory = session_factory
        self.user_id = user_id
        self.quote_filter_values = {
            item["name"]: (frozenset(
                value for value in item["parameters"]["properties"]["quote_currency"]["enum"]
                if isinstance(value, str))
                if "enum" in item["parameters"]["properties"]["quote_currency"] else None)
            for item in DataOnlyReadCatalog().definitions()
            if "quote_currency" in item.get("parameters", {}).get("properties", {})
        }

    async def __call__(self, call: FinnResponsesToolCall) -> dict[str, Any]:
        if call.name != "get_owner_resource_by_id":
            if call.name not in READ_TOOL_NAMES or call.operation_id is not None:
                raise FinnResponsesToolError("data_only_read_tool_denied")
            raw_asset = call.inputs.get("asset")
            if isinstance(raw_asset, str) and raw_asset.strip():
                async with self.session_factory() as session:
                    reference = await resolve_read_asset_reference(
                        session, user_id=self.user_id, raw=raw_asset)
                if isinstance(reference, dict):
                    return reference
                symbol, pair_quote, registered_active, resolution_source = reference
                selected_quote = call.inputs.get("quote_currency")
                if pair_quote and isinstance(selected_quote, str) and pair_quote != selected_quote.upper():
                    return {"status": "unavailable", "reason": "asset_reference_pair_conflict",
                            "results": []}
                if pair_quote and call.name not in self.quote_filter_values:
                    return {"status": "unavailable", "reason": "asset_reference_pair_filter_unavailable",
                            "results": []}
                if (pair_quote and self.quote_filter_values[call.name] is not None
                        and pair_quote not in self.quote_filter_values[call.name]):
                    return {"status": "unavailable", "reason": "asset_reference_quote_invalid",
                            "results": []}
                call = replace(call, inputs={**call.inputs, "asset": symbol,
                                             **({"quote_currency": pair_quote}
                                                if pair_quote else {})})
            result = await self.read_executor(call)
            if not isinstance(result, dict):
                return result
            if isinstance(raw_asset, str) and raw_asset.strip():
                result = {**result, "asset_reference": {
                    "symbol": symbol, "registered_active": registered_active,
                    "resolution_source": resolution_source,
                    "authority": "lookup_only_not_trading_permission",
                }}
            return result
        kind = call.inputs["resource_kind"]
        resource_id = call.inputs["resource_id"]
        async with self.session_factory() as session:
            if kind == "setup":
                from backend.infrastructure.repositories.setup_repository import SetupRepository
                row = await SetupRepository(session).get_setup_by_id(resource_id, self.user_id)
                setup_id = resource_id if row is not None else None
            elif kind == "strategy":
                from backend.infrastructure.repositories.strategy_repository import StrategyRepository
                row = await StrategyRepository(session).get_raw_strategy_with_setup(
                    resource_id, self.user_id)
                setup_id = row.get("setup_id") if row else None
            else:
                from backend.infrastructure.repositories.bot_repository import BotRepository
                row = await BotRepository(session).get_bot_config(self.user_id, resource_id)
                setup_id = row.get("setup_id") if row else None
        if type(setup_id) is not int or setup_id < 1:
            return {"status": "unavailable", "reason": "owner_resource_not_found",
                    "requested_resource": {"kind": kind, "id": resource_id},
                    "results": []}
        # This selector is derived from the exact owner SQL row; the model
        # cannot place setup_ids in the ordinary catalog's read arguments.
        inventory_call = FinnResponsesToolCall(
            name="get_saved_setup_inventory", operation_id=None,
            inputs={"setup_ids": [setup_id]},
            read_tools=("read_saved_setup_inventory",),
            required_inputs=(), missing_inputs=(),
        )
        source = await self.read_executor(inventory_call)
        if not isinstance(source, dict):
            raise FinnResponsesToolError("data_only_read_result_invalid")
        # A point lookup proves owner membership, not that the trader selected
        # this object among their plans. Keep the unfiltered candidate read in
        # the same model-visible result so a model-picked ID cannot conceal
        # same-owner siblings. Its own coverage flags remain authoritative.
        candidate_call = FinnResponsesToolCall(
            name="get_saved_setup_inventory", operation_id=None, inputs={},
            read_tools=("read_saved_setup_inventory",),
            required_inputs=(), missing_inputs=(),
        )
        candidates = await self.read_executor(candidate_call)
        if not isinstance(candidates, dict):
            raise FinnResponsesToolError("data_only_read_result_invalid")
        candidate_model_data = {
            key: value for key, value in candidates.items()
            if key not in {"evidence_boundary", "assessment_boundary"}
        }
        return {**source, "owner_lookup": {
            "requested_kind": kind, "requested_id": resource_id,
            "owner_bound_setup_id": setup_id,
            "selection_authority": "lookup_only",
        }, "owner_candidate_inventory": candidate_model_data}
