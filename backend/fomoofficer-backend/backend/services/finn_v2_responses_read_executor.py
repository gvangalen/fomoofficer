"""Expose existing owner-scoped FINN read adapters to the Responses loop."""

from __future__ import annotations

import asyncio
import os
from time import monotonic
import re
from datetime import datetime, timezone
from dataclasses import replace
from typing import Any, Callable

from backend.domain.macro_indicator_catalog import get_active_macro_indicator_definitions
from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry
from backend.domain.plan_price_comparison import compare_plan_entry_with_market
from backend.domain.finn_v2_tools import TOOL_FRESHNESS_MAX_AGE_SECONDS
from backend.domain.strategy_level_geometry import strategy_level_geometry
from backend.schemas.finn_v2_evidence_schema import ActiveSetupData
from backend.services.finn_v2_json_safety import to_json_safe
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCall
from backend.services.finn_v2_read_source_binding import UNPARTITIONED_ENVIRONMENT_READS
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.services.finn_v2_tool_adapters.display_source_moment import (
    amsterdam_source_moment, display_source_moment,
)


def _completed_owner_setup_certificate(evidence: dict[str, Any],
                                       shared_state: dict[str, Any]) -> dict[str, Any] | None:
    """Keep only the raw owner setup behind a completed setup read in this bundle."""
    data = evidence.get("data")
    owner_setup = shared_state.get("setup")
    if (evidence.get("status") != "completed" or not isinstance(data, dict)
            or not isinstance(owner_setup, dict)):
        return None
    setup_id = data.get("setup_id")
    raw_id = owner_setup.get("id") or owner_setup.get("setup_id")
    return dict(owner_setup) if type(setup_id) is int and setup_id > 0 and type(raw_id) is int and setup_id == raw_id else None


def _saved_asset_selection(data: Any, *, available: bool) -> dict[str, Any]:
    """The owner preference written by select_asset is the only persistence evidence."""
    unknown = {"status": "unknown", "symbol": None}
    if not available or not isinstance(data, dict) or "selected_asset" not in data:
        return unknown
    value = data["selected_asset"]
    if value is None or value == "":
        return {"status": "unset", "symbol": None}
    if not isinstance(value, str):
        return unknown
    symbol = value.strip().upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9._/-]{0,30}", symbol):
        return unknown
    return {"status": "saved", "symbol": symbol}


def _asset_context(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Bind the resolved subject and owner preference without guessing across scopes."""
    def completed(scope: str) -> dict[str, Any]:
        matches = [row for row in rows if row.get("scope") == scope]
        if len(matches) != 1 or matches[0].get("status") != "completed":
            return {}
        return matches[0]

    subject = completed("read_active_asset")
    saved = completed("read_user_preferences").get("data")
    instrument = subject.get("data")
    return {
        "lookup_subject": {
            "symbol": instrument.get("symbol") if isinstance(instrument, dict) else None,
            "source": subject.get("resolution_source"),
        },
        "saved_selection": saved or {"status": "unknown", "symbol": None},
        "state_change": "none",
    }


class FinnResponsesReadExecutor:
    @staticmethod
    def _personal_lesson_projection(data: dict[str, Any]) -> dict[str, Any]:
        """Keep only owner-confirmed reflections in general coach context."""
        lessons = []
        reviews = data.get("closed_trades")
        for review in (reviews[:5] if isinstance(reviews, list) else []):
            if not isinstance(review, dict):
                continue
            lesson = review.get("confirmed_lesson")
            if not isinstance(lesson, dict) or lesson.get("source") != "user_confirmed_reflection_not_trade_fact_or_original_plan":
                continue
            if not lesson.get("lesson_text") or not lesson.get("confirmed_at"):
                continue
            lessons.append({
                "review_id": review.get("review_id"),
                "symbol": review.get("symbol"),
                "bot_id": review.get("bot_id"),
                "environment": review.get("environment"),
                "exit_at": review.get("exit_at"),
                "confirmed_lesson": {
                    "lesson_text": re.sub(
                        r"[\x00-\x1f\x7f]+", " ", str(lesson["lesson_text"]),
                    ).strip()[:500],
                    "confirmed_at": lesson["confirmed_at"],
                    "source": lesson["source"],
                },
            })
        return {
            "closed_trade_status": data.get("closed_trade_status", "no_data"),
            "closed_trade_coverage": data.get("closed_trade_coverage") or {},
            "review_window_days": 30,
            "reviews_inspected": min(len(reviews), 5) if isinstance(reviews, list) else 0,
            "more_trades_in_window": (
                isinstance(reviews, list)
                and (data.get("closed_trade_coverage") or {}).get("trades", 0) > len(reviews)
            ),
            "closed_trades": lessons,
            "confirmed_lesson_count": len(lessons),
        }

    @staticmethod
    def _facts_only_local_experiment() -> bool:
        return (
            os.getenv("APP_ENV") == "local_finn"
            and (
                os.getenv("FINN_SIMPLE_COACH_EXPERIMENT") == "1"
                or os.getenv("FINN_FACTS_ONLY_TOOL_RESULTS_EXPERIMENT") == "1"
            )
        )

    @staticmethod
    def _setup_facts_for_local_experiment(data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        saved = data.get("data") if isinstance(data.get("data"), dict) else data
        fields = (
            "name", "symbol", "timeframe", "setup_type", "description",
            "dca_frequency", "dca_trigger_mode", "dca_day_name", "dca_month_day", "min_investment",
            "min_benchmark_score", "max_benchmark_score", "saved_market_condition",
        )
        return {
            "fields": {key: saved[key] for key in fields if saved.get(key) is not None},
            "available_setup_fields": [
                key for key in fields if key in getattr(ActiveSetupData, "model_fields", ActiveSetupData.__fields__)
            ],
            "not_recorded_fields": [
                key for key in fields if saved.get(key) is None and (
                    (key == "dca_day_name" and saved.get("dca_frequency") == "weekly")
                    or (key == "dca_month_day" and saved.get("dca_frequency") == "monthly")
                )
            ],
            "setups": [
                {key: row[key] for key in ("name", "symbol", "timeframe", "setup_type")
                 if row.get(key) is not None}
                for row in saved.get("setups") or [] if isinstance(row, dict)
            ],
        }

    def __init__(
        self, *, session: Any = None, session_factory: Callable[[], Any] | None = None,
        user_id: int, run_id: str,
    ) -> None:
        if session is None and session_factory is None:
            raise ValueError("read_session_required")
        self.user_id = user_id
        self.run_id = run_id
        self.session_factory = session_factory
        self.reads = FinnV2ToolExecutionService(session) if session is not None else None
        self.verified_review_id: int | None = None
        self.named_personal_asset: str | None = None
        self.named_personal_pair: str | None = None
        self.position_plan_request: dict[str, str | None] | None = None
        self.account_plan_question: str | None = None
        # One executor belongs to one owner and one Responses run. Keep only
        # facts read in this run so separate plan and market calls can be
        # compared without borrowing a prior conversation's market price.
        self._plan_price_sources: list[dict[str, Any]] = []

    async def _optional_observation(self, read, *, deadline: float):
        """Use the remaining tool budget and isolate any cancelled SQL read."""
        from sqlalchemy.exc import SQLAlchemyError
        from backend.infrastructure.repositories.bot_repository import BotRepository

        async def fetch():
            factory = getattr(self, "session_factory", None)
            if factory is not None:
                async with factory() as session:
                    return await read(BotRepository(session))
            session = getattr(getattr(self, "reads", None), "session", None)
            if session is not None:
                return await read(BotRepository(session))
            return None

        remaining = min(1.25, deadline - monotonic())
        if remaining <= 0:
            return None
        try:
            return await asyncio.wait_for(fetch(), timeout=remaining)
        except (asyncio.TimeoutError, SQLAlchemyError):
            if (getattr(self, "session_factory", None) is None
                    and getattr(getattr(self, "reads", None), "session", None) is not None):
                # Match the tool service cancellation boundary for the shared
                # session. Never keep using an interrupted SQL transaction.
                await self.reads.session.rollback()
            return None

    async def refresh_status_context(self, turn: dict, subject: dict) -> dict | None:
        from backend.services.finn_v2_bot_snapshot import reread_prior_status

        if not any(isinstance(item, dict) and item.get("scope") in {
                "read_bot_status", "read_saved_setup_inventory", "read_portfolio"}
                for item in turn.get("immediate_bot_reads") or []):
            return None
        return await self._optional_observation(
            lambda repo: reread_prior_status(repo, self.user_id, turn, subject), deadline=monotonic() + 1.25)

    async def _current_period_parent(self, pair, period, options):
        from backend.services.finn_v2_direct_plan import fresh_setup_for_period
        from backend.infrastructure.repositories.setup_repository import SetupRepository

        async def lookup(repo):
            return await fresh_setup_for_period(SetupRepository(repo.session), owner=self.user_id,
                                                pair=pair, period=period, options=options)
        return await self._optional_observation(lookup, deadline=monotonic() + 1.25)

    async def __call__(self, call: FinnResponsesToolCall) -> dict[str, Any]:
        if call.name == "answer_directly":
            return {
                "status": "completed", "results": [],
                "evidence_boundary": (
                    "Explain only the preceding verified answer and its already verified evidence. "
                    "Do not turn a stored DCA setup into a saved strategy or infer personal fit "
                    "that the preceding answer explicitly withheld. No new facts were fetched."
                    if call.inputs.get("uses_previous_response") else
                    "No owner-scoped or market facts have been fetched. General educational explanation "
                    "is allowed. For any judgment about this user's plan, profile, portfolio, indicators "
                    "or current market, call relevant FINN read tools before the final answer."
                ),
            }
        if call.operation_id is not None:
            return {
                "status": "unavailable",
                "reason": "proposal_runtime_not_connected",
                "missing_inputs": list(call.missing_inputs),
            }
        started = monotonic()
        results: list[dict[str, Any]] = []
        shared_state: dict[str, Any] = {}
        completed_owner_setup_read: dict[str, Any] | None = None
        from backend.services.finn_v2_bot_position_coach_answer import (
            current_position_plan_request, position_plan_inventory_target, position_plan_read_target,
        )
        position_scope = getattr(self, "position_plan_request", None)
        implicit_position_quote = isinstance(position_scope, dict) and position_scope.get("quote") is None
        position_prelude = (("read_saved_setup_inventory", "read_portfolio", "read_active_asset")
                            if implicit_position_quote else ("read_active_asset", "read_saved_setup_inventory", "read_portfolio"))
        position_parent = None
        position_attempted = False
        position_bound_reads = {
            "read_active_setup", "read_linked_strategy", "read_linked_strategies",
            "read_linked_bot", "read_bot_status", "read_review_history",
        }
        if not (isinstance(position_scope, dict)
                and "read_active_setup" in call.read_tools
                and call.selection_scope not in {"collection", "collection_member", "unresolved"}
                and not any(call.inputs.get(key) is not None for key in (
                    "setup_id", "strategy_id", "bot_id", "setup_name", "strategy_name",
                ))
                and not any(ref.get("kind") in {
                    "saved_setup_name", "saved_strategy_name", "saved_bot_name",
                } for ref in call.user_reference)
                and call.inputs.get("reference") not in {"previous_response", "previous_confirmed_action"}
                and current_position_plan_request(position_scope.get("message", ""))
                and position_scope.get("asset") == self.named_personal_asset
                and (self.named_personal_pair is None if implicit_position_quote else
                     f"{position_scope.get('asset')}/{position_scope.get('quote')}" == self.named_personal_pair)
                and not call.inputs.get("_selected_feed_setup_id")
                and call.inputs.get("environment") in {None, "paper"}):
            position_scope = None
        if position_scope:
            position_asset = str(position_scope["asset"]).upper()
            position_quote = str(position_scope.get("quote") or "").upper()
            selected_asset = str(call.inputs.get("asset") or "").upper()
            selected_quote = str(call.inputs.get("quote_currency") or "").upper()
            selected_environment = str(call.inputs.get("environment") or "").lower()
            compatible_assets = {position_asset}
            if position_quote:
                compatible_assets.add(f"{position_asset}/{position_quote}")
            if ((selected_asset and selected_asset not in compatible_assets)
                    or (selected_quote and selected_quote != position_quote)
                    or (selected_environment and selected_environment != "paper")):
                # Main may read a different owner asset, quote or account mode.
                # A position parent cannot silently replace that source choice.
                position_scope = None
        if position_scope:
            # A position parent is a default only for an unselected plan read.
            # Explicit Main target/name selectors retain their own owner read.
            # Prelude rows stay in this same call's evidence trace.
            position_inputs = dict(call.inputs)
            position_inputs.setdefault("asset", position_scope["asset"])
            position_inputs.setdefault("environment", "paper")
            if position_scope.get("quote"):
                position_inputs.setdefault("quote_currency", position_scope["quote"])
            call = replace(call, inputs=position_inputs,
                read_tools=tuple(dict.fromkeys((*position_prelude, *call.read_tools))))
        named_plan_inventory = (call.name == "get_active_plan_and_strategy"
                                and isinstance(call.inputs.get("setup_name"), str)
                                and bool(call.inputs["setup_name"].strip())
                                and not call.inputs.get("_selected_feed_setup_id"))
        if named_plan_inventory:
            # A literal name needs owner-wide uniqueness proof. Supplement the
            # existing read, retaining its exact primary sources and selectors.
            call = replace(call,
                primary_read_tools=call.primary_read_tools or call.read_tools,
                read_tools=tuple(dict.fromkeys((*call.read_tools, "read_saved_setup_inventory"))),
                personal_context_reads=tuple(dict.fromkeys((*call.personal_context_reads, "read_saved_setup_inventory"))))
        # Preserve the selected tool's exact sources. Optional personal reads
        # are bounded separately and may fail without shortening core reads.
        subject = None
        if call.name == "get_active_plan_and_strategy" and not position_scope:
            from backend.services.finn_v2_direct_plan import requested_dimensions

            dimensions = requested_dimensions(call)
            if dimensions:
                pair, period = dimensions
                options = []
                current = await self._current_period_parent(pair, period, options)
                if not current and options:
                    return {"tool": call.name, "status": "unavailable", "results": [],
                            "reason": "ambiguous_saved_plan", "current_owner_chart_options": options,
                            "scope_boundary": (
                                "No subject selected. When the request and measured facts uniquely "
                                "identify one of these current chart coordinates, repeat the detail "
                                "READ with its chart timeframe. Otherwise ask the user to select. "
                                "These alternatives alone do not prove bot state or execution.")}
                if not current:
                    return {"tool": call.name, "status": "unavailable", "results": [],
                            "reason": "plan_parent_not_unique_or_changed"}
                # Current owner query only. The previous observation is not a
                # candidate selector, even in a verified follow-up.
                subject = current
                call = replace(call, inputs={**call.inputs, "setup_id": current["id"]})
        primary_reads = set(call.primary_read_tools or call.read_tools)
        if position_scope:
            primary_reads.update(position_prelude)
            primary_reads.update(position_bound_reads.intersection(call.read_tools))
        supplemental_reads = set(call.personal_context_reads) - primary_reads
        for read_tool in call.read_tools:
            if read_tool == "read_active_setup":
                completed_owner_setup_read = None
            if call.excluded_read_environments and read_tool in UNPARTITIONED_ENVIRONMENT_READS:
                # These aggregate/historical sources do not attest each row's
                # execution environment. Do not fetch them and then filter free
                # text; expose honest capability absence to Main instead.
                results.append({"scope": read_tool, "status": "unavailable",
                    "availability": "unavailable", "freshness": "unknown",
                    "source": "read_environment_capability", "as_of": None,
                    "data": None, "reason": "read_environment_scope_not_supported"})
                continue
            if position_scope and implicit_position_quote and read_tool == "read_active_asset" and not position_attempted:
                # Read only this owner position's recorded parent instrument.
                # The inventory/instrument certificate is checked below before
                # any dependent plan, status or history read is permitted.
                candidate = position_plan_read_target(position_scope["message"], {"results": results}, asset=position_scope["asset"])
                if candidate:
                    call = replace(call, inputs={**call.inputs, **candidate})
                else:
                    position_attempted = True
            if position_scope and not implicit_position_quote and read_tool not in position_prelude and not position_attempted:
                position_attempted = True
                position_parent = position_plan_inventory_target(
                    position_scope["message"], {"results": results},
                    asset=position_scope["asset"], quote=position_scope["quote"],
                    read_subject_only=True,
                )
                if position_parent:
                    call = replace(call, inputs={**call.inputs, **position_parent})
            if (position_scope and position_attempted and not position_parent
                    and read_tool in (position_bound_reads | ({"read_active_asset", "read_asset_scores", "read_market_snapshot", "read_setup_market_matches"} if implicit_position_quote else set()))):
                # Explicitly not executed: no newest-setup/first-bot fallback
                # is allowed after a missing or ambiguous parent proof.
                results.append({"scope": read_tool, "status": "unavailable",
                    "availability": "unavailable", "freshness": "unknown",
                    "source": "current_position_parent_resolution", "as_of": None,
                    "asset": position_scope["asset"], "data": None,
                    "reason": "position_plan_parent_unresolved"})
                continue
            selector = {key: value for key, value in call.inputs.items()
                        if key != "_verified_coach_read_pair"}
            verified_pair = getattr(self, "named_personal_pair", None)
            if (verified_pair and selector.get("asset")
                    and f"{selector['asset']}/{selector.get('quote_currency', '')}".upper()
                    == verified_pair.upper()):
                # This pair came from the user's message or a server-owned
                # follow-up choice, not from model arguments or page defaults.
                selector = {**selector, "_verified_coach_read_pair": verified_pair.upper()}
            supplemental = read_tool in supplemental_reads
            read_timeout = (1.5 if supplemental else 3.0
                            if call.name == "get_personal_coaching_context" else 6.0)
            if supplemental:
                # Supplemental facts are account-level context. Do not let
                # the exact plan tool's asset selector turn total exposure or
                # profile/review memory into a partial asset snapshot.
                selector = (
                    {"environment": call.inputs["environment"]}
                    if read_tool == "read_portfolio" and call.inputs.get("environment")
                    else {}
                )
            if call.name == "get_active_asset_context" and read_tool == "read_user_preferences":
                # Never scope an account preference by a market, page or model argument.
                selector = {}
            if named_plan_inventory and read_tool == "read_saved_setup_inventory":
                selector = {}  # Owner comes exclusively from this executor.
            if (read_tool == "read_confirmed_lessons" and self.named_personal_asset
                    and not selector.get("asset")):
                # This comes from the user's current message and the server's
                # asset catalog, never from a model-supplied account selector.
                selector = {**selector, "asset": self.named_personal_asset}
                if self.named_personal_pair:
                    # A review may store only its base symbol. Bind a named
                    # trading pair to the opening Paper order instead.
                    selector["pair"] = self.named_personal_pair
            if read_tool == "read_portfolio" and (call.name in {
                "get_profile_portfolio_and_bots", "get_personal_asset_outlook",
                "get_active_plan_and_strategy",
            }
            or call.evaluation_operation_id in {
                "evaluate_plan", "evaluate_setup", "evaluate_strategy", "evaluate_bot",
            }):
                # Personal plan advice needs the owner's account-wide exposure;
                # the selected setup asset remains scoped on the other reads.
                selector = {key: value for key, value in call.inputs.items() if key != "asset"}
                if call.name == "get_active_plan_and_strategy":
                    # Quote currency also belongs to the selected instrument,
                    # not to the owner's total portfolio.
                    selector = ({"environment": call.inputs["environment"]}
                                if call.inputs.get("environment") else {})
                if call.name == "get_personal_asset_outlook":
                    # This source is Paper-only. It cannot silently return
                    # Paper facts under an explicit Live selector.
                    if selector.get("environment") not in {None, "paper"}:
                        results.append({"scope": read_tool, "status": "unavailable",
                                        "data": None, "reason": "read_environment_not_supported",
                                        "submitted_read_selector": {"environment": selector["environment"]}})
                        continue
                    selector = {**selector, "environment": "paper"}
            if read_tool == "read_portfolio" and call.name == "get_personal_coaching_context":
                from backend.services.finn_v2_coach_source_fallback import _account_plan_request_consumed
                question = getattr(self, "account_plan_question", None)
                if (not selector.get("environment") and _account_plan_request_consumed(question)
                        and re.search(r"\bPaper[-\s]?(?:portefeuille|portfolio)\b", question, re.I)):
                    selector = {"environment": "paper"}  # Explicit user mode, never the page.
            if position_scope and read_tool == "read_portfolio":
                selector = {"environment": "paper"}
            if (read_tool == "read_review_history" and call.name == "get_closed_trade_review"
                    and self.verified_review_id is not None):
                selector = {**call.inputs, "_verified_review_id": self.verified_review_id}
            # Extra bot history belongs to an explicit plan/bot read. A
            # supplemental inventory must not consume the parent resolver's
            # remaining budget or expose unrelated operational data.
            observe = ((read_tool == "read_saved_setup_inventory" and call.name == "get_saved_setup_inventory"
                        and not supplemental and not position_scope)
                       or (read_tool == "read_portfolio"
                           and call.name in {"get_saved_bots", "get_portfolio_and_exposure"}
                           and not position_scope and not selector.get("historical_date")))
            deadline = monotonic() + read_timeout if observe else None
            if getattr(self, "session_factory", None) is not None:
                async with self.session_factory() as session:
                    result = await FinnV2ToolExecutionService(session).execute_tool(
                        run_id=self.run_id, user_id=self.user_id, tool_name=read_tool,
                        selector={k: v for k, v in selector.items() if k != "_verified_coach_read_pair"},
                        verified_coach_read_pair=selector.get("_verified_coach_read_pair"),
                        completed_owner_setup_read=(completed_owner_setup_read
                                                    if read_tool == "read_setup_market_matches" else None),
                        shared_state=shared_state, timeout_seconds=read_timeout,
                    )
                    data = to_json_safe(result.result) if result.success else None
                    as_of = str(result.as_of) if getattr(result, "as_of", None) else self._as_of(data)
            else:
                result = await self.reads.execute_tool(
                    run_id=self.run_id, user_id=self.user_id, tool_name=read_tool,
                    selector={k: v for k, v in selector.items() if k != "_verified_coach_read_pair"},
                    verified_coach_read_pair=selector.get("_verified_coach_read_pair"),
                    completed_owner_setup_read=(completed_owner_setup_read
                                                if read_tool == "read_setup_market_matches" else None),
                    shared_state=shared_state, timeout_seconds=read_timeout,
                )
                data = to_json_safe(result.result) if result.success else None
                as_of = str(result.as_of) if getattr(result, "as_of", None) else self._as_of(data)
            if deadline is not None and isinstance(data, dict):
                from backend.services.finn_v2_bot_snapshot import attach_bot_snapshots, mark_unobserved
                mark_unobserved(read_tool, data)
                await self._optional_observation(
                    lambda repo: attach_bot_snapshots(repo, self.user_id, read_tool, data), deadline=deadline)
            clicked_setup_id = call.inputs.get("_clicked_setup_id")
            selected_setup_id = clicked_setup_id or call.inputs.get("_selected_feed_setup_id")
            if (type(selected_setup_id) is int and selected_setup_id > 0
                    and read_tool in {"read_active_setup", "read_linked_strategy",
                                      "read_linked_bot", "read_bot_status"}
                    and (not result.success and read_tool == "read_active_setup"
                         or result.success and str((getattr(result, "selector", None) or {}).get("setup_id"))
                         != str(selected_setup_id))):
                # Never substitute a different owner setup for an explicit UI selection.
                return {"status": "unavailable", "tool": call.name,
                        "reason": "clicked_setup_conflict" if clicked_setup_id else "selected_feed_setup_conflict",
                        "results": []}
            if read_tool == "read_linked_strategy" and isinstance(data, dict):
                data = {**data, "level_geometry": strategy_level_geometry(
                    data.get("entry"), data.get("stop_loss"), data.get("targets"),
                )}
            if read_tool == "read_linked_strategies" and isinstance(data, dict):
                data = {**data, "strategies": [
                    {**row, "level_geometry": strategy_level_geometry(
                        row.get("entry"), row.get("stop_loss"), row.get("targets"),
                    )}
                    for row in data.get("strategies") or [] if isinstance(row, dict)
                ]}
            if read_tool == "read_market_snapshot" and isinstance(data, dict):
                # Preserve the exact provider instant for freshness checks in
                # the tool service; format only the model-facing evidence.
                source_instant = data.get("source_observed_at_utc")
                data = {
                    **data,
                    "as_of": display_source_moment(data.get("as_of")),
                    "source_observed_at": display_source_moment(data.get("source_observed_at")),
                    "source_observed_at_utc": str(source_instant) if source_instant else None,
                    "source_observed_at_amsterdam": amsterdam_source_moment(source_instant),
                }
                as_of = display_source_moment(as_of)
            if read_tool == "read_portfolio" and isinstance(data, dict):
                data = {
                    **data,
                    "read_at_utc": display_source_moment(data.get("read_at")),
                    "read_at_amsterdam": amsterdam_source_moment(data.get("read_at")),
                    "valuation_as_of_utc": display_source_moment(data.get("valuation_as_of")),
                    "valuation_as_of_amsterdam": amsterdam_source_moment(data.get("valuation_as_of")),
                }
            if (read_tool == "read_review_history" and isinstance(data, dict)
                    and (supplemental
                         or call.name in {"get_personal_coaching_context", "get_personal_asset_outlook"})):
                data = self._personal_lesson_projection(data)
            if read_tool == "read_active_setup" and self._facts_only_local_experiment():
                data = self._setup_facts_for_local_experiment(data)
            evidence = {
                "scope": read_tool,
                "status": "completed" if result.success else "unavailable",
                "availability": result.availability,
                "freshness": result.freshness_status,
                "source": result.source,
                "as_of": as_of,
                "asset": result.asset or selector.get("asset"),
                "data": data,
                "reason": result.error_codes[0] if result.error_codes else None,
                "submitted_read_selector": {key: value for key, value in selector.items()
                                            if key in {"asset", "quote_currency", "environment", "pair"}},
            }
            if (read_tool == "read_portfolio" and result.success
                    and selector.get("environment") in {"paper", "live"}
                    and (not isinstance(data, dict)
                         or data.get("environment") != selector["environment"])):
                evidence.update(status="unavailable", availability="unavailable", data=None,
                                reason="portfolio_environment_unverified")
            if read_tool == "read_portfolio":
                # The producer labels the selected population and its financial source.
                evidence["aggregate_scope"] = (
                    data.get("aggregate_scope", "unavailable")
                    if isinstance(data, dict) else "unavailable")
                evidence["aggregate_basis"] = (
                    data.get("aggregate_basis") if isinstance(data, dict) else None)
            if position_parent and result.success and isinstance(data, dict):
                key_ids = {
                    "read_active_setup": ("setup_id",),
                    "read_linked_strategy": ("setup_id", "strategy_id"),
                    "read_linked_bot": ("setup_id", "strategy_id", "bot_id"),
                    "read_bot_status": ("bot_id",),
                }.get(read_tool, ())
                instrument = next(row["data"] for row in results if row["scope"] == "read_active_asset")
                mismatch = any(type(data.get(key)) is not int or data[key] != position_parent[key] for key in key_ids)
                if read_tool in {"read_active_setup", "read_linked_strategy", "read_linked_bot",
                                 "read_asset_scores", "read_market_snapshot"}:
                    mismatch |= (data.get("symbol") != position_scope["asset"]
                        or data.get("market_id") != instrument.get("market_id")
                        or type(data.get("market_id")) is not type(instrument.get("market_id"))
                        or data.get("quote_currency") not in (None, position_scope["quote"])
                        or data.get("pair") not in (None, f"{position_scope['asset']}/{position_scope['quote']}"))
                if mismatch:
                    evidence.update(status="unavailable", availability="unavailable", data=None,
                                    reason="position_plan_parent_changed")
            if read_tool in {"read_asset_scores", "read_setup_market_matches"} and result.success and evidence["status"] == "completed":
                # as_of is the daily score report date; this is the moment its
                # component-source freshness was checked for this conversation.
                evidence["checked_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                from backend.services.finn_v2_source_moment_claims import score_temporality
                evidence["score_temporality"] = score_temporality(data, evidence["checked_at"])
                evidence["freshness_basis"] = "report_date_only_not_indicator_observation"
            if read_tool == "read_active_asset" and result.success:
                evidence["resolution_source"] = shared_state.get("resolution_source")
            if call.name == "get_active_asset_context" and read_tool == "read_user_preferences":
                # Do not expose unrelated preferences or forward the lookup asset
                # as the subject of the owner-bound preference row.
                evidence["asset"] = None
                evidence["data"] = _saved_asset_selection(
                    data, available=(result.success and result.availability == "available"
                                     and result.freshness_status != "stale"),
                )
            results.append(evidence)
            if read_tool == "read_active_setup":
                completed_owner_setup_read = _completed_owner_setup_certificate(evidence, shared_state)
            if position_scope and implicit_position_quote and read_tool == "read_active_asset":
                position_attempted = True
                quote = data.get("quote_currency") if result.success and isinstance(data, dict) else None
                position_parent = position_plan_inventory_target(position_scope["message"], {"results": results},
                    asset=position_scope["asset"], quote=quote) if isinstance(quote, str) else None
                if position_parent:
                    position_scope = {**position_scope, "quote": quote}
                    call = replace(call, inputs={**call.inputs, **position_parent})
            if read_tool == "read_indicator_configuration":
                results.append(self._macro_catalog_evidence())
        if call.name == "get_personal_coaching_context" and getattr(self, "account_plan_question", None):
            from backend.services.finn_v2_coach_source_fallback import account_held_plan_read_target, _account_plan_configuration_matches
            target = account_held_plan_read_target(self.account_plan_question, tuple(results))
            if target:
                parent = next(setup for item in results if item.get('scope') == 'read_saved_setup_inventory'
                    and item.get('status') == 'completed' for setup in item['data']['setups']
                    if setup.get('setup_id') == target['setup_id'])
                # This ID chain came from actual owner reads, not model input.
                # Fetch the same existing exact-plan scopes before returning
                # the account context, even when the model would answer early.
                scopes = ("read_active_asset", "read_active_setup", "read_linked_strategy",
                          "read_asset_scores", "read_linked_bot", "read_bot_status", "read_review_history")
                # Preserve base facts inside the outer 18-second tool limit.
                budget = max(0.0, 17.0 - (monotonic() - started))
                try:
                    if budget <= 0:
                        raise asyncio.TimeoutError
                    dependent = await asyncio.wait_for(self(FinnResponsesToolCall(
                        name="get_active_plan_and_strategy", operation_id=None, inputs=target,
                        read_tools=scopes, required_inputs=(), missing_inputs=())), timeout=budget)
                except asyncio.TimeoutError:
                    dependent = {"results": [{"scope": scope, "status": "unavailable",
                        "availability": "unavailable", "data": None,
                        "reason": "account_plan_read_budget_exhausted"} for scope in scopes]}
                for row in dependent.get("results") or []:
                    data = row.get("data")
                    if row.get("status") == "completed" and isinstance(data, dict):
                        ids = {"read_active_setup": ("setup_id",),
                            "read_linked_strategy": ("setup_id", "strategy_id"),
                            "read_linked_bot": ("setup_id", "strategy_id", "bot_id"),
                            "read_bot_status": ("bot_id",)}.get(row.get("scope"), ())
                        mismatch = any(type(data.get(key)) is not int or data[key] != target[key] for key in ids)
                        if row.get("scope") in {"read_active_asset", "read_active_setup", "read_linked_strategy",
                                                "read_linked_bot", "read_asset_scores"}:
                            pair = (None if row.get("scope") == "read_active_asset" and target['market_id'] is None
                                    else f"{target['asset']}/{target['quote_currency']}")
                            legacy_stock_bot = row.get('scope') == 'read_linked_bot' and target['market_id'] is None
                            mismatch |= (data.get("symbol") != target["asset"]
                                or data.get("quote_currency") not in ((None, target["quote_currency"]) if legacy_stock_bot else (target["quote_currency"],))
                                or data.get("pair") not in ((None, pair) if legacy_stock_bot else (pair,))
                                or data.get("market_id") != target['market_id']
                                or type(data.get("market_id")) is not type(target['market_id']))
                        if row.get('scope') in {'read_active_setup','read_linked_strategy'}:
                            mismatch |= not _account_plan_configuration_matches(parent,data,
                                strategy=row['scope']=='read_linked_strategy')
                        if mismatch:
                            row = {**row, "status": "unavailable", "availability": "unavailable",
                                   "data": None, "reason": "account_held_plan_parent_changed"}
                    results.append(row)
        if subject is not None:
            from backend.services.finn_v2_direct_plan import checked_parent
            if not checked_parent(results, subject=subject, owner=self.user_id):
                return {"tool": call.name, "status": "unavailable", "results": [],
                        "reason": "plan_graph_or_measurement_unverified"}
        self._add_plan_price_comparisons(results)
        if not hasattr(self, "_plan_price_sources"):
            self._plan_price_sources = []
        self._plan_price_sources.extend(
            item for item in results
            if item.get("scope") in {"read_linked_strategy", "read_market_snapshot"}
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)
        )
        missing_linked_bot = (
            call.name == "get_active_plan_and_strategy"
            and all(any(item["scope"] == scope and item["status"] == "completed"
                        for item in results) for scope in (
                "read_active_setup", "read_linked_strategy", "read_asset_scores",
                "read_setup_market_matches", "read_market_snapshot"))
            and {item["scope"] for item in results
                 if item["scope"] in {"read_linked_bot", "read_bot_status"}}
            == {"read_linked_bot", "read_bot_status"}
            and all(item["status"] == "unavailable" and item["reason"] == "bot_not_resolved"
                    for item in results
                    if item["scope"] in {"read_linked_bot", "read_bot_status"})
            and all(item["status"] == "completed" for item in results
                    if item["scope"] == "read_latest_report")
        )
        output = {
            "status": "completed" if missing_linked_bot or all(
                item["status"] == "completed" for item in results
                if item["scope"] in primary_reads
            ) else "partial",
            "tool": call.name,
            "results": results,
        }
        if position_scope:
            parent_changed = any(row.get("reason") == "position_plan_parent_changed" for row in results)
            output["position_plan_resolution"] = {
                "status": ("parent_changed" if parent_changed else "resolved_current_parent"
                           if position_parent else "unresolved"),
                **(position_parent or {}),
                "historical_order_pair_proven": False,
            }
            if position_parent and not parent_changed:
                output["turn_request"] = {"target_ids": [position_parent["setup_id"]],
                    "focused_setup_id": position_parent["setup_id"],
                    "focused_strategy_id": position_parent["strategy_id"], "answer_type": "explain"}
        if call.primary_read_tools:
            output["primary_read_scopes"] = list(call.primary_read_tools)
        if supplemental_reads:
            output["personal_context_boundary"] = (
                "Supplemental profile, portfolio, plan inventory or reflection facts are "
                "owner-bound context for the current coaching question. They do not replace "
                "the selected tool's exact-source evidence, prove a behavior pattern, or "
                "authorize an action. A user-confirmed lesson is a reflection, not an "
                "instruction or original plan. Do not use a base-only crypto review to "
                "claim a lesson for a particular trading pair."
            )
        if missing_linked_bot and any(item["status"] == "unavailable" for item in results):
            output["linked_bot_status"] = "no_bot_linked_to_selected_strategy"
        comparisons = self._current_plan_price_comparisons(self._plan_price_sources)
        if comparisons:
            output["plan_price_comparisons"] = comparisons
            output["plan_price_boundary"] = (
                "Use only a comparison with status=available and its typed relation_to_entry. "
                "An unavailable comparison does not establish which price is higher."
            )
        if call.name == "get_active_asset_context":
            output["asset_context"] = _asset_context(results)
        if call.name == "get_my_profile_and_risk_style":
            output["evidence_boundary"] = (
                "These are saved owner preferences, not a suitability assessment or a trading "
                "recommendation. If asked what FINN can help with, briefly offer to explain "
                "saved choices, examine a plan with additional evidence, or prepare an action "
                "for explicit confirmation. Do not infer that a particular strategy, method, "
                "asset, timeframe or expected growth is safe or suitable from profile labels. "
                "Do not promise protected returns or secure investment methods. "
                "For profile discovery, use profile_form_fields and what the trader already "
                "told you. Name the relevant field in one open question about the user's "
                "next unknown choice. Never treat a question or example as a saved preference."
            )
        if call.name == "get_decision_history":
            output["evidence_boundary"] = (
                "If read_review_history.selected_feed_decision is present, it is the exact "
                "owner-verified historical Paper decision selected by the trader. Discuss that "
                "decision first, with its saved calendar time and paper_order_status. "
                "Only decision_clock.zone_verified=true attests an instant or an Amsterdam/UTC "
                "conversion; otherwise the saved decision calendar has unknown time zone. "
                "A later latest_bot_decisions row does not negate it. A closed_trades row is "
                "separate proof of a completed trade, not proof that the selected decision "
                "never occurred when absent. "
                "A saved daily report is a snapshot from its generation time, not the latest "
                "bot check or market quote. When a later bot check exists, name both source "
                "moments separately when their source zones are verified. Call the earlier decision a report snapshot, not "
                "'stale data' or 'verouderde data' solely because it came from that report. "
                "When comparing its price with a current market read, keep each source "
                "clock separate. State a full date, clock time and requested local zone "
                "only for an attested source instant; an unknown-zone saved calendar "
                "is not UTC, CET or CEST. The report market's source_clock likewise "
                "does not attest a quote instant when zone_verified is false. "
                "read_review_history.latest_bot_decisions contains the exact "
                "latest saved decision for each owner bot, including older "
                "decisions and their saved calendar clocks. Match an explicit bot name, "
                "asset and Paper/Live mode to those rows. If several bots match, "
                "ask which bot the user means. The portfolio read alone does "
                "not contain decision history. read_review_history.paper_fills "
                "contains bounded, owner-verified Paper executions. A filled "
                "execution proves a fill; a saved decision does not. Match bot ID, "
                "market_id (when available), asset, side and executed_at before answering about a purchase or "
                "sale. order_quote_amount_eur is the requested order amount, not "
                "independently calculated proceeds. Absence from this bounded "
                "recent list does not prove that no older fill exists. The action "
                "(for example hold) "
                "does not replace the saved safety_state. If safety_state is "
                "blocked or error, say the trade was blocked, no order was "
                "placed, and give the saved safety_reason when present. Do not "
                "invent a missing reason or treat hold as approval to trade. "
                "Do not shorten a dated report source to a day "
                "and month merely because the user's question omitted the year."
            )
        if any(item.get("scope") in {"read_bot_status", "read_saved_setup_inventory"}
               for item in results) or call.name in {"get_saved_bots", "get_portfolio_and_exposure"}:
            output["bot_observation_scope"] = (
                "bot_snapshot belongs only to its containing bot. An absent snapshot or unverified "
                "read_clock leaves the current measurement unavailable; never substitute an older "
                "setting or a portfolio valuation clock. For operational questions with evidence, "
                "give the measured setting with read_clock date, time and zone, and report "
                "last_execution separately with environment and booking_clock when proven. "
                "read_clock dates the retrieved enabled/paused setting, not a worker heartbeat. "
                "A decision or schedule is not an execution; do not infer a past decision's "
                "environment from today's configuration. last_run_clock refers to the worker. "
                "A linked_ledger_fill establishes only the most recent verified booking on "
                "this plan's bot ledger for that environment. booking_clock is neither the "
                "broker timestamp nor proof of a trade now. All other coverage (including "
                "no_verified_fill) means no proof here, never that a bot has never traded. "
                "The saved status, decision and latest booking have independent clocks. "
                "The focused evidence window covers at most 256 newest execution ledger rows. "
                "latest_attested_booking, when supplied alongside an unavailable last_execution, "
                "is an earlier verified posting for the exact graph. A newer unresolved record "
                "prevents certifying the latest actual execution. State this limitation. "
                "paper_bot_booking proves a Paper order posting for this bot and market ONLY; "
                "no decision binds it to the saved strategy. Report it separately, never as that "
                "plan's fill, signal or current purchase. A retrieval is not an event. "
                "Tie every assertion to the matching parent and environment. For a freshness "
                "comparison report the dated configuration read first. Distinguish a newly "
                "retrieved record from a new underlying event: a different retrieval time "
                "does not establish a source change. Use comparable source instants and "
                "identities for any change claim. A history row without the relevant links "
                "cannot substitute for the selected bot's proven execution."
            )
        if any(item.get("scope") == "read_bot_status" for item in results):
            output["decision_reason_boundary"] = (
                "latest_decision.decision_reason is the saved explanation for that decision. "
                "guardrail_reason is a separate execution/safety outcome, not its causal reason. "
                "Use the saved reason when explaining why the bot decided; name an execution "
                "block separately and never turn 'no proposal' into a quoted saved reason. "
                "If decision_reason is absent, say the saved explanation is unavailable."
            )
        if call.name == "get_active_plan_and_strategy" and call.inputs.get("setup_name"):
            output["selected_setup_boundary"] = (
                "The user has selected a specific existing setup by name. Explain that "
                "selected setup; do not ask them to choose it again or treat another setup's "
                "score band as its rule. A no_score_filter condition is an intentional saved "
                "plan fact, not a missing score range to invent. Use this setup's linked "
                "bot status and latest_decision.decision_reason when available to explain "
                "the saved outcome separately from its current plan rules. Finish with one "
                "specific check within this chosen plan, not a request to choose another plan."
            )
        if call.name == "get_personal_coaching_context":
            output["evidence_boundary"] = (
                "These are owner-scoped saved facts and at most five latest active "
                "user-confirmed trade lessons across all time. "
                "Use the saved profile and exact setup relations for current preferences "
                "and plans. A confirmed_lesson is user-written reflection text, not an "
                "original plan, independently proven behavior pattern, or instruction to "
                "change account state. Zero matching lessons means none in this bounded "
                "selection, not none in the account. Give the confirmation date and count "
                "before describing any possible trend. For a named pair, use only "
                "lessons whose opening trade has that exact trading_pair; a base-only "
                "crypto symbol cannot prove a pair-specific lesson. If reviews or a source are unavailable, "
                "state that limitation without inventing memories. Distinguish Paper cash, "
                "invested value and bot budgets. Do not copy raw internal fields into the "
                "user-facing answer or propose an order from memory alone."
            )
        if call.name == "get_closed_trade_review":
            weekly = next((
                (item.get("data") or {}).get("weekly_reflection")
                for item in results if item.get("scope") == "read_review_history"
                and isinstance(item.get("data"), dict)
                and isinstance((item.get("data") or {}).get("weekly_reflection"), dict)
            ), None)
            review_rows = [
                row for item in results if item.get("scope") == "read_review_history"
                for row in ((item.get("data") or {}).get("closed_trades") or [])
                if isinstance(row, dict)
            ]
            ambiguous_lesson = self.verified_review_id is None and sum(
                bool(row.get("confirmed_lesson")) for row in review_rows
            ) > 1
            output["evidence_boundary"] = (
                "The closed_trades row is the typed, owner-scoped dossier. A confirmed_lesson "
                "is the user's saved reflection text, not an order fact, an original trade plan, "
                "or an instruction to FINN. When asked to read it back, quote or paraphrase only "
                "that lesson and the supported dossier facts. has_original_plan states whether "
                "a pre-entry plan was proven; do not infer a plan from the lesson. "
                "plan_source_evidence contains the entry decision's source-currency levels; "
                "order_plan_evidence contains the separately recorded plan target and its "
                "own currency/FX when present. Keep both targets and their currencies "
                "distinct; never infer a conversion or full plan adherence from them. "
                "The separate owner-scoped portfolio read gives current balances and exposure; "
                "do not present them as balances at the historical exit time."
                + (
                    f" The selected saved weekly reflection covers {weekly['week_start']} through "
                    f"{weekly['week_end']}. Name that period when discussing it; do not replace it "
                    "with a newer week. Its observed_patterns are attention themes, not proof "
                    "of full plan adherence."
                    if weekly and weekly.get("week_start") and weekly.get("week_end") else ""
                )
                + (
                    " Multiple confirmed lessons are present without a verified review ID. "
                    "Do not treat one as 'this lesson': identify each by review ID or ask which review the user means."
                    if ambiguous_lesson else ""
                )
            )
        if any(item["scope"] == "read_active_setup" and item["status"] == "completed" for item in results):
            output["evidence_boundary"] = (
                "saved_market_condition is derived from the owner's persisted score bounds. "
                "A preset is a configured setup eligibility condition, not merely the user's "
                "free-text description. The description is background, not an execution rule. "
                "DCA schedule belongs to the setup; amount and execution rules belong to a "
                "linked strategy. Eligibility on a scheduled day does not guarantee a purchase. "
                "Without a fresh verified current score and execution evidence, do not assert "
                "that the condition is met or that an order will be placed."
            )
        if any(item["scope"] == "read_forward_returns" and item["status"] == "completed" for item in results):
            output["evidence_boundary"] = (
                output.get("evidence_boundary", "") +
                " Historical returns are measured week, month, quarter and year periods, "
                "not predicted future performance. A current-period value is incomplete. "
                "The source is keyed by base asset and does not verify the exact chart quote currency. "
                "Use it as dated asset context; do not claim it is a TradingView candle series "
                "or the exact selected pair's return."
            ).strip()
        if call.evaluation_operation_id:
            contract = FinnV2OperationRegistry().require_supported(call.evaluation_operation_id)
            if contract.mode != "EVALUATE":
                return {"status": "unavailable", "reason": "evaluation_contract_invalid"}
            completed = {item["scope"] for item in results if item["status"] == "completed"}
            output["evaluation_operation_id"] = contract.operation_id
            if "hypothetical_change" in contract.optional_inputs and call.inputs.get("hypothetical_change"):
                output["hypothetical_scenario"] = {
                    "change": call.inputs["hypothetical_change"],
                    "status": "user_proposed_not_saved",
                    "assessment": "not_established_by_scenario_alone",
                }
            def scope_available(scope: str, tool: str) -> bool:
                for item in results:
                    if item["scope"] != tool or item["status"] != "completed":
                        continue
                    if scope == "profile" and not (
                        isinstance(item.get("data"), dict)
                        and item["data"].get("has_profile") is True
                    ):
                        return False
                    if TOOL_FRESHNESS_MAX_AGE_SECONDS.get(tool) is not None:
                        return item.get("freshness") == "fresh" and bool(item.get("as_of"))
                    return True
                return False

            output["missing_required_scopes"] = [
                scope for scope, tool in contract.scope_tool_bindings
                if scope in contract.required_scopes and not scope_available(scope, tool)
            ]
            output["assessment_status"] = (
                "insufficient_evidence" if output["missing_required_scopes"]
                else "evidence_collected_not_yet_judged"
            )
            available_scopes = {
                scope for scope, tool in contract.scope_tool_bindings
                if scope_available(scope, tool)
            }
            dimensions = (("full_assessment", contract.required_scopes),) + contract.evidence_dimensions
            output["evidence_coverage"] = {
                name: {
                    "status": "available" if set(scopes) <= available_scopes else "incomplete",
                    "missing_scopes": [scope for scope in scopes if scope not in available_scopes],
                }
                for name, scopes in dimensions
            }
            output["resolved_entity_kinds"] = {
                "setup": "read_active_setup" in completed,
                "strategy": "read_linked_strategy" in completed,
                "bot": "read_linked_bot" in completed,
            }
            output["assessment_boundary"] = (
                "These are owner-scoped source facts, not an assessment. A saved setup is not a "
                "saved strategy. When assessment_status is insufficient_evidence, do not assert "
                "personal suitability, risk alignment, or a trading recommendation. Explain which "
                "required source is missing and what the user can decide next. Write a brief coach "
                "answer with a conclusion, a reason and one relevant next step; do not enumerate "
                "profile fields or suggest an indicator unless the user asked for one. "
                "Static level_geometry from a verified linked strategy may be explained even "
                "when live market sources are missing. Its ratios do not establish current "
                "entry conditions, probability of success, or personal suitability. When the "
                "user requests a review, distinguish one verifiable structural strength from "
                "one concrete missing or risky condition and one next check; do not replace "
                "that review with only a missing-data statement."
            )
            if contract.operation_id == "evaluate_indicator_configuration":
                output["assessment_boundary"] += (
                    " A saved configuration and the catalog can establish which indicator "
                    "is not configured even when live market snapshots are unavailable. If the "
                    "user asks for a missing indicator, name at most one catalog-supported "
                    "candidate and explain its general role. Do not claim it improves returns "
                    "or is personally suitable without a separate assessment."
                )
            if contract.operation_id == "evaluate_portfolio":
                output["assessment_boundary"] += (
                    " A Paper bot is configuration, not a live position or executed trade; "
                    "is_active does not override is_live=false. A budget limit is not available "
                    "cash, invested capital, or realized performance. An empty profile limits "
                    "personal suitability assessment, even when the profile read succeeded. "
                    "Do not suggest putting money to work merely because invested value is zero."
                )
        if call.name == "get_active_plan_and_strategy":
            output["evidence_boundary"] = (
                "This reads saved setup and strategy configuration, source-verified "
                "Score 2.0 components, a separately dated latest market quote, "
                "and the linked bot status with its latest decision when available, "
                "not an owner-scoped risk evaluation. A price in indicator evidence is "
                "a historical score measurement; use only read_market_snapshot for the "
                "latest quoted price, and state its full source date including year, "
                "clock time, time zone and freshness. "
                "A numeric dca_day is a stored weekday code, "
                "not a user-facing day; use dca_day_name and translate it into the answer language. "
                "A chart timeframe, DCA frequency, and broad profile goal do not record the "
                "owner's holding horizon. Ask for the intended period before classifying the "
                "saved setup as long-term accumulation or short-term trading. "
                "Stored entry, stop-loss, target and amount values "
                "must be described as existing settings, never as an instruction to trade at "
                "those levels or as proof that this plan suits the user's goals or risk style. "
                "price_currency_status=unconfirmed means the saved level currency is "
                "unknown; the base amount currency is separate. Compare a current price "
                "with entry only when market_price_comparison.status=available, using its "
                "typed relation_to_entry. Otherwise say the comparison is unavailable. "
                "For a factual readback, answer only the fields the user asked about; do not add "
                "an unsolicited suitability warning or suggest a trade. For a question about "
                "an extra amount outside a scheduled DCA purchase, compare it with the saved "
                "strategy base amount and cadence when those fields were read; keep that "
                "comparison separate from a judgment about available cash or suitability. "
                "For a question about "
                "following a rule the user says they have, distinguish that user statement "
                "from verified saved fields. Give a brief conditional process answer: what "
                "the rule would require checking and why FOMO alone does not prove its "
                "conditions are met. Do not recite unrelated setup fields. Do not claim "
                "the current market satisfies the rule. If the user asks whether a trade "
                "is personally suitable now, say which evaluation is still needed."
            )
            if output.get("linked_bot_status") == "no_bot_linked_to_selected_strategy":
                output["evidence_boundary"] += (
                    " The saved plan, score and quote remain available without a linked bot. "
                    "Do not infer a bot decision or call an absent bot inactive."
                )
        if call.name in {"get_portfolio_and_exposure", "get_saved_bots"}:
            output["evidence_boundary"] = (
                "For an exact requested pair, data.pair_match_completeness=unknown_marketless_owner_rows "
                "means some owner bots have no attested saved market; an empty bots list does not prove absence. "
                "bots[].saved_pair is a bot market identity only when "
                "bots[].saved_pair_identity=verified; conflicting or unverified rows remain unknown. "
                "bots[].linked_plan_pair_status=verified requires matching saved setup and strategy markets; "
                "conflict or base_asset_only does not attest that linked plan's exact pair. "
                "For a saved bot, bots[].operational_status=paused means it is paused; "
                "do not call that bot inactive, removed, or broken. "
                "Each bots[].budget_total_eur is that saved bot's own budget limit. "
                "For a manual Paper bot, budget_total_eur=0 disables only that optional cap; "
                "it does not itself prevent orders and does not supply cash. A paused bot or "
                "missing Paper cash is a separate reason why an order cannot run. "
                "global.total_budget_limit is the sum across the selected bots, not a "
                "separate budget for one bot. When asked about a particular bot's budget, "
                "use its matching bot row and never say its budget is missing when that "
                "field is present. A budget limit is not available cash or invested capital. "
                "bots[].paper_cash_eur, when present, is virtual simulation cash for that "
                "specific Paper bot, never broker cash. For global cash or equity, "
                "data.aggregate_scope names the selected population and data.aggregate_basis "
                "names its source. Paper bot-ledger totals are not owner-wide available capital "
                "or a broker balance. A null global.cash_balance does not license a sum "
                "from bot budgets or other scopes. "
                "For Live, the full broker account is counted once. available_cash_eur is "
                "broker free EUR, while reserved_cash_eur is not available to allocate. "
                "A Live bot's cash_eur is an explicit display allocation of free EUR, "
                "not an exchange reservation or permission to spend. A Live bot without "
                "an allocation has unknown cash. If a broker holding cannot be priced "
                "or reconciled, do not infer the missing total from bot budgets. "
                "balance_time_basis=retrieval means the balance time is when FINN fetched "
                "it, not a provider timestamp. When price_quote_currency is not EUR, a raw "
                "market price cannot be treated as a EUR position value without a "
                "verified FX conversion; explain the unavailable valuation plainly. "
                "A result_eur is realized plus unrealized ledger P&L, "
                "not a return percentage. Never call a change in equity investment return "
                "without accounting for deposits and withdrawals. "
                "For a named bot, use that bot row's strategy_name, setup_name and mode "
                "when present; missing fields do not prove that no link exists. "
                "data.read_at is when FINN fetched the records, not the date of a market price. "
                "Use data.read_at_amsterdam for the user-facing Paper portfolio read time; "
                "if also stating UTC, use data.read_at_utc for that same instant. "
                "A bot's price_as_of is its market-price date; the outer as_of is the oldest "
                "required price date when a valuation is available. If valuation_available is "
                "false, do not infer cash or equity from budgets. Translate technical field "
                "names such as as_of into natural language."
            )
        if any(item["scope"] == "read_asset_scores" and item["status"] == "completed" for item in results):
            output["evidence_boundary"] = (
                output.get("evidence_boundary", "") +
                " When comparing current scores for different saved pairs, name each pair "
                "and its report date or available indicator stored registration date. "
                "Those dates do not attest a physical observation clock. A score without "
                "its own pair and dated source context must not be presented as a fresh "
                "cross-plan comparison."
            ).strip()
        if any(item["scope"] == "read_linked_bot" and item["status"] == "completed" for item in results):
            output["evidence_boundary"] = (
                output.get("evidence_boundary", "") +
                " budget_limit_enabled=false means that this bot's optional total budget cap "
                "is disabled; it does not itself block a manual Paper order. "
                "paper_initial_cash_eur is starting virtual cash, not proof of current cash. "
                "A budget cap is distinct from current Paper cash and from whether the bot is paused."
            ).strip()
        if any(item["scope"] == "read_latest_report" and item["status"] == "completed" for item in results):
            output["evidence_boundary"] = " ".join(filter(None, (
                output.get("evidence_boundary"),
                "The owner-read daily report is a historical snapshot. When comparing it "
                "with the current market quote, state each source moment with the full "
                "date including year, clock time and explicit time zone. For the report "
                "generation time use data.generated_at_amsterdam, which is converted "
                "from data.generated_at UTC; never copy the UTC clock into CET or CEST. "
                "For a report asset's saved quote source use market_snapshot."
                "source_observed_at_amsterdam when the user asks for CET or CEST. "
                "Never describe "
                "the report price as the latest market price.",
            )))
        if any(
            item["scope"] in {"read_asset_scores", "read_setup_market_matches"}
            and item["status"] == "completed"
            for item in results
        ):
            score_boundary = (
                "Scores are source-verified last-available Score 2.0 snapshots, not live observations. "
                "The report date and backend score-check instant are separate from each "
                "indicator's stored registration date. These stored source dates have "
                "unknown observation clock time, precision and time zone; no oldest "
                "physical observation instant is attested. "
                "Never call a score/current components fresh or current on the basis of "
                "as_of, checked_at, tool freshness or a newer price. Component fresh means "
                "eligible under each source-specific age policy, not newly measured today. "
                "Only reported_scores with a fresh component_source_status are available. "
                "A null component is unknown, not zero. "
                "Use one short paragraph without headings or a raw backend inventory. "
                "A benchmark_score is available only when all three components are fresh. "
                "Do not infer a trading signal or personal suitability from a score alone."
            )
            output["evidence_boundary"] = " ".join(filter(None, (
                output.get("evidence_boundary"), score_boundary,
            )))
        if self._facts_only_local_experiment():
            output.pop("evidence_boundary", None)
            output.pop("assessment_boundary", None)
            if call.name == "get_my_profile_and_risk_style":
                output["evidence_kind"] = "saved_profile_preferences"
                output["assessment_status"] = "not_assessed"
            elif call.name == "get_active_plan_and_strategy":
                output["evidence_kind"] = "saved_plan_configuration"
                output["assessment_status"] = "not_assessed"
        return output

    @staticmethod
    def _add_plan_price_comparisons(results: list[dict[str, Any]]) -> None:
        markets = [
            item for item in results
            if item["scope"] == "read_market_snapshot" and item["status"] == "completed"
            and isinstance(item.get("data"), dict)
        ]
        for item in results:
            if item["scope"] != "read_linked_strategy" or item["status"] != "completed":
                continue
            strategy = item.get("data")
            if not isinstance(strategy, dict) or strategy.get("entry") is None:
                continue
            matching = [
                market for market in markets
                if str(market["data"].get("symbol") or "").upper()
                == str(strategy.get("symbol") or "").upper()
            ]
            candidates = [
                compare_plan_entry_with_market(strategy, market["data"])
                for market in matching
            ]
            available = [candidate for candidate in candidates if candidate["status"] == "available"]
            item["data"] = {
                **strategy,
                "market_price_comparison": (
                    max(available, key=lambda candidate: candidate["market_price_as_of"])
                    if available else candidates[-1] if candidates
                    else compare_plan_entry_with_market(strategy, None)
                ),
            }

    @staticmethod
    def _current_plan_price_comparisons(
        evidence: list[dict[str, Any]] | tuple[dict[str, Any], ...],
    ) -> list[dict[str, Any]]:
        strategy_groups: dict[tuple[Any, Any], list[dict[str, Any]]] = {}
        for item in evidence:
            if (item.get("scope") == "read_linked_strategy"
                    and item.get("status") == "completed"
                    and isinstance(item.get("data"), dict)):
                row = item["data"]
                strategy_groups.setdefault((row.get("setup_id"), row.get("strategy_id")), []).append(row)
        markets = [item["data"] for item in evidence
                   if item.get("scope") == "read_market_snapshot" and item.get("status") == "completed"
                   and isinstance(item.get("data"), dict)]
        comparisons = []
        for group in strategy_groups.values():
            strategy = group[-1]
            if strategy.get("entry") is None:
                continue
            identity = {"setup_id": strategy.get("setup_id"),
                        "strategy_id": strategy.get("strategy_id"), "symbol": strategy.get("symbol")}
            strategy_signatures = {
                repr((row.get("symbol"), row.get("entry"), row.get("stop_loss"),
                      row.get("targets"), row.get("price_currency"), row.get("price_currency_status")))
                for row in group
            }
            if len(strategy_signatures) != 1:
                comparisons.append({"status": "unavailable", "reason": "conflicting_evidence", **identity})
                continue
            matches = [market for market in markets
                       if str(market.get("symbol") or "").upper()
                       == str(strategy.get("symbol") or "").upper()]
            source_rows: dict[str, set[str]] = {}
            for market in matches:
                observed = market.get("as_of") or market.get("source_observed_at")
                if observed is not None:
                    try:
                        moment = observed if isinstance(observed, datetime) else datetime.fromisoformat(
                            str(observed).replace("Z", "+00:00")
                        )
                        if moment.tzinfo is None:
                            moment = moment.replace(tzinfo=timezone.utc)
                        source_key = moment.astimezone(timezone.utc).isoformat()
                    except ValueError:
                        source_key = str(observed)
                    source_rows.setdefault(source_key, set()).add(
                        repr((market.get("price"), market.get("quote_currency")))
                    )
            if any(len(values) > 1 for values in source_rows.values()):
                comparisons.append({"status": "unavailable", "reason": "conflicting_evidence", **identity})
                continue
            candidates = [compare_plan_entry_with_market(strategy, market) for market in matches]
            available = [item for item in candidates if item["status"] == "available"]
            # The pure comparator has already parsed the provider time and
            # checked quote, age and value. A later invalid row must not hide
            # an earlier still-current verified quote.
            comparisons.append(
                max(available, key=lambda item: item["market_price_as_of"])
                if available else candidates[-1] if candidates
                else compare_plan_entry_with_market(strategy, None)
            )
        return comparisons

    @staticmethod
    def _as_of(data: Any) -> str | None:
        if isinstance(data, dict):
            value = data.get("as_of") or data.get("timestamp")
            if value:
                return str(value)
        return None

    @staticmethod
    def _macro_catalog_evidence() -> dict[str, Any]:
        return {
            "scope": "available_macro_indicator_catalog",
            "status": "completed", "availability": "available", "freshness": "not_applicable",
            "source": "macro_indicator_catalog", "as_of": None, "asset": None,
            "data": {
                "supported_options": [
                    {"name": item["name"], "display_name": item["display_name"]}
                    for item in get_active_macro_indicator_definitions()
                ],
                "proposal_operation_id": "create_indicator_configuration",
            },
            "reason": None,
        }
