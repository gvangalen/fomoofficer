"""One Main choice, with owner-bound proposal handoff and unchanged READ text."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from backend.services import finn_v2_responses_front_door as front_module
from backend.services.finn_v2_entity_resolution_service import CanonicalEntityTarget
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_loop import FinnResponsesError


class _Session:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def commit(self):
        return None


class _Progress:
    def __init__(self, _session):
        pass

    async def record_responses_progress(self, **_kwargs):
        return None


class _Resolver:
    owner_ids = []
    bot_source = "explicit_name"
    owner_override = None
    conflicting_domain_status = "not_found"
    selected_domain = "bot"

    def __init__(self, _session):
        pass

    async def resolve_canonical_target(self, *, user_id, entity_type, **_kwargs):
        self.owner_ids.append(user_id)
        if entity_type == self.selected_domain:
            return CanonicalEntityTarget(
                entity_type=entity_type, entity_id=17, display_name="Rust",
                owner_id=self.owner_override or user_id, source=self.bot_source,
                resolution_status="resolved",
            )
        if entity_type == "strategy" and self.conflicting_domain_status != "not_found":
            return CanonicalEntityTarget(
                entity_type="strategy", owner_id=user_id, source="explicit_name",
                resolution_status=self.conflicting_domain_status,
            )
        return CanonicalEntityTarget(
            entity_type=entity_type, owner_id=user_id,
            resolution_status="not_found",
        )


class _Reads:
    session_factory = _Session

    def __init__(self):
        self.calls = []

    async def __call__(self, call):
        self.calls.append(call)
        return {"status": "completed", "results": []}


def _function(call_id, name, arguments):
    return SimpleNamespace(type="function_call", call_id=call_id,
                           name=name, arguments=json.dumps(arguments))


def _response(response_id, *, calls=(), text=""):
    return SimpleNamespace(id=response_id, status="completed", output_text=text,
                           output=list(calls))


class _Provider:
    def __init__(self, *items):
        self.items = list(items)
        self.requests = []

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.items.pop(0)


def _front(monkeypatch, provider):
    monkeypatch.setattr(front_module, "FinnV2EntityResolutionService", _Resolver)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    _Resolver.owner_ids = []
    _Resolver.bot_source = "explicit_name"
    _Resolver.owner_override = None
    _Resolver.conflicting_domain_status = "not_found"
    _Resolver.selected_domain = "bot"
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    front.reads = _Reads()
    return front


def _proposal(changes=None, *, message="Pas mijn bot Rust aan: budget naar €200.",
              literal="€200", field="budget_total_eur", evidence=True):
    return _function("p1", "propose_update_bot", {
        "operation_id": "update_bot", "inputs": {
            "changed_fields": changes if changes is not None else {"budget_total_eur": 200},
        },
        **({"field_evidence": [{"field": field, "span": literal}]}
           if evidence else {}),
    })


def test_ambiguous_update_main_can_choose_read_without_proposal(monkeypatch):
    message = ("Beoordeel mijn BTC-plan en actieve BTC-bot. Noem de gezamenlijke "
               "Paper-kas en positie zonder iets te wijzigen. Noem ook de laatste "
               "BTC-botbeslissing.")
    provider = _Provider(_response("main", text="Dit is mijn oorspronkelijke READ-antwoord."))
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert result.response.text == "Dit is mijn oorspronkelijke READ-antwoord."
    assert not any(item["name"].startswith("propose_")
                   for item in provider.requests[0]["tools"])


def test_ambiguous_update_main_can_still_choose_read(monkeypatch):
    provider = _Provider(_response("main", text="Ik leg uit wat dit budget betekent."))
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert result.response.text == "Ik leg uit wat dit budget betekent."
    assert {item["name"] for item in provider.requests[0]["tools"]
            if item["name"].startswith("propose_")} == {
        "propose_update_setup", "propose_update_strategy", "propose_update_bot",
    }


def test_ambiguous_update_main_can_handoff_one_owner_bound_proposal(monkeypatch):
    message = "Pas mijn bot Rust aan: budget naar €200."
    provider = _Provider(
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="Ik leg eerst een voorstel voor."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.model_owned_read_admission is None
    assert result.proposal_analysis is not None
    plan = result.proposal_analysis.request_plan
    assert plan.selector_source == "responses_tool_call"
    assert plan.operation_id == "update_bot"
    assert plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"budget_total_eur": 200},
    }
    assert _Resolver.owner_ids == [7, 7, 7]
    assert result.response.tool_trace[0]["status"] == "validation_pending"
    assert provider.requests[0]["tool_choice"] == "auto"


def test_false_update_polarity_cannot_turn_read_question_into_proposal(monkeypatch):
    message = ("Beoordeel mijn BTC-plan en actieve BTC-bot. Noem de gezamenlijke "
               "Paper-kas en positie zonder iets te wijzigen. Noem ook de laatste "
               "BTC-botbeslissing.")
    provider = _Provider(
        _response("proposal", calls=(_proposal(),)),
    )
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert front.reads.calls == []
    assert _Resolver.owner_ids == []


@pytest.mark.parametrize("changes,source", [
    ({"budget_total_eur": 999}, "explicit_name"),
    ({"budget_total_eur": 200}, "active_runtime_context"),
])
def test_model_only_change_or_context_only_target_never_becomes_proposal(
    monkeypatch, changes, source,
):
    provider = _Provider(
        _response("proposal", calls=(_proposal(changes),)),
        _response("main", text="Een voorstel is gemaakt."),
    )
    front = _front(monkeypatch, provider)
    _Resolver.bot_source = source
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert result.response.tool_trace[0]["status"] == "unavailable"


def test_denied_model_change_can_continue_to_owner_read(monkeypatch):
    provider = _Provider(
        _response("proposal", calls=(_proposal({"budget_total_eur": 999}),)),
        _response("read", calls=(_function("r1", "get_saved_bots", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main", text="De gevraagde wijziging is niet als voorstel aangemaakt."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert [item["status"] for item in result.response.tool_trace] == [
        "unavailable", "completed",
    ]
    assert len(front.reads.calls) == 1


@pytest.mark.parametrize("other", [
    _function("r1", "get_saved_bots", {"environment": "paper"}),
    _function("p2", "propose_update_setup", {
        "operation_id": "update_setup", "inputs": {"changed_fields": {"timeframe": "1D"}},
    }),
])
def test_mixed_proposal_frame_fails_before_any_read_or_proposal(monkeypatch, other):
    provider = _Provider(_response("mixed", calls=(other, _proposal())))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_mixed_proposal_frame"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan: budget naar €200.",
            conversation_context={}, locale="nl",
        ))
    assert front.reads.calls == []
    assert _Resolver.owner_ids == []


def test_prior_completed_read_can_support_later_single_proposal_frame(monkeypatch):
    provider = _Provider(
        _response("read", calls=(_function("r1", "get_saved_bots", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="Het voorstel vereist bevestiging."),
    )
    front = _front(monkeypatch, provider)
    seen = []
    original = front.proposals.from_call

    def observe(**kwargs):
        seen.append(kwargs["read_context"])
        return original(**kwargs)

    monkeypatch.setattr(front.proposals, "from_call", observe)
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert front.reads.calls and front.reads.calls[0].name == "get_saved_bots"
    assert len(seen) == 1 and len(seen[0]) == 1
    assert result.response.tool_trace[0]["status"] == "completed"
    assert result.response.tool_trace[1]["status"] == "validation_pending"


def test_foreign_owner_target_cannot_enter_proposal_analysis(monkeypatch):
    provider = _Provider(
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="De wijziging is niet als voorstel opgeslagen."),
    )
    front = _front(monkeypatch, provider)
    _Resolver.owner_override = 99
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert result.response.tool_trace[0]["result"]["reason"] == "proposal_owner_target_unverified"


@pytest.mark.parametrize("other_status", ["ambiguous", "invalid_type", "resolved"])
def test_explicit_other_domain_target_blocks_shared_proposal(monkeypatch, other_status):
    provider = _Provider(
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="Er is geen voorstel vastgelegd."),
    )
    front = _front(monkeypatch, provider)
    _Resolver.conflicting_domain_status = other_status
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.response.tool_trace[0]["result"]["reason"] == "proposal_owner_target_unverified"


def test_shared_proposal_uses_user_fields_and_target_not_old_operation_guess(monkeypatch):
    from backend.services.finn_v2_operation_classification_service import FinnV2OperationClassificationService

    original = FinnV2OperationClassificationService._explicit_mutation_operation

    def old_guess_is_wrong(**_kwargs):
        return original(**_kwargs) if _kwargs.get("direct_only") else "update_setup"

    monkeypatch.setattr(FinnV2OperationClassificationService, "_explicit_mutation_operation", old_guess_is_wrong)
    provider = _Provider(
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="Het voorstel vereist bevestiging."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_id == "update_bot"


def test_natural_rename_uses_exact_current_user_value_not_old_polarity(monkeypatch):
    message = "Hernoem mijn bot Rust naar Kalm."
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"name": "Kalm"}, message=message, literal="Kalm", field="name",
        ),)),
        _response("main", text="Dit voorstel vraagt om bevestiging."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"name": "Kalm"},
    }


def test_real_provider_clause_quote_can_prove_name_without_phrase_parser(monkeypatch):
    message = "Hernoem mijn bot Rust naar Kalm."
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"name": "Kalm"}, message=message, literal=message, field="name",
        ),)),
        _response("main", text="Dit voorstel vraagt om bevestiging."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"name": "Kalm"},
    }


@pytest.mark.parametrize("literal", ["weekly", "wekelijks"])
def test_existing_bot_cadence_value_can_enter_shared_confirmable_update(monkeypatch, literal):
    message = f"Pas mijn bot Rust aan: cadence {literal}."
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"cadence": "weekly"}, message=message, literal=literal, field="cadence",
        ),)),
        _response("main", text="Dit voorstel vraagt om bevestiging."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"cadence": "weekly"},
    }


@pytest.mark.parametrize("domain,message,field,value,literal", [
    ("setup", "Pas mijn setup Rust aan: timeframe naar 4H.", "timeframe", "4H",
     "Pas mijn setup Rust aan: timeframe naar 4H."),
    ("strategy", "Hernoem mijn strategie Rust naar Kalm.", "name", "Kalm",
     "Hernoem mijn strategie Rust naar Kalm."),
])
def test_shared_proposal_catalog_reaches_other_owner_bound_update_domains(
    monkeypatch, domain, message, field, value, literal,
):
    _front_message = _function("p1", f"propose_update_{domain}", {
        "operation_id": f"update_{domain}", "draft_intent": "new",
        "inputs": {"changed_fields": {field: value}},
        "field_evidence": [{"field": field, "span": literal}],
    })
    provider = _Provider(
        _response("proposal", calls=(_front_message,)),
        _response("main", text="Dit voorstel vraagt om bevestiging."),
    )
    front = _front(monkeypatch, provider)
    _Resolver.selected_domain = domain
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        f"{domain}_id": 17, "changed_fields": {field: value},
    }


@pytest.mark.parametrize("message,literal,changes,field", [
    ("Pas mijn bot Rust aan: budget naar $200.", "$200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Hernoem mijn bot Rust naar Kalm.", "Rust", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: budget naar 200.", "200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €2000.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Hernoem mijn bot Rust naar Kalmer.", "Kalm", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: cadence onbekend.", "onbekend", {"cadence": "weekly"}, "cadence"),
    ("Hernoem mijn bot Rust naar Kalm.", "Hernoem mijn bot Rust", {"name": "Kalm"}, "name"),
    ("Hernoem mijn bot Rust naar Kalmer.", "Hernoem mijn bot Rust naar Kalmer.", {"name": "Kalm"}, "name"),
    ("Hernoem mijn bot Rust naar Kalm en Kalm.", "Hernoem mijn bot Rust naar Kalm en Kalm.", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: budget naar €2000.", "Pas mijn bot Rust aan: budget naar €2000.", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €200.50.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €200,50.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -€200.", "-€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -200 EUR.", "-200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +€200.", "+€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +200 EUR.", "+200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar −€200.", "−€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar －200 EUR.", "－200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -200 EUR.", "200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar - €200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar –€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar —€200.", "—€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‐€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‑€200.", "‑€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‒€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ﹘€200.", "﹘€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +200 EUR.", "200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar −€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar $200.50.", "Pas mijn bot Rust aan: budget naar $200.50.", {"budget_total_eur": 200.5}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget van €100 naar €200.", "budget van €100 naar €200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget $150 of €200.", "budget $150 of €200", {"budget_total_eur": 200}, "budget_total_eur"),
])
def test_unsupported_or_mismatched_user_value_evidence_is_inert(
    monkeypatch, message, literal, changes, field,
):
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            changes, message=message, literal=literal, field=field,
        ),)),
        _response("main", text="Er is geen voorstel vastgelegd."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.response.tool_trace[0]["status"] == "unavailable"


def test_prior_only_name_quote_cannot_prove_current_update(monkeypatch):
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"name": "Kalm"}, literal="Hernoem mijn bot Rust naar Kalm.", field="name",
        ),)),
        _response("main", text="Er is geen voorstel vastgelegd."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Welke naam past bij mijn bot Rust?", conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.response.tool_trace[0]["status"] == "unavailable"


def test_two_fields_cannot_reuse_overlapping_user_quote():
    message = "Hernoem bot Rust naar Kalm en zet cadence weekly."
    assert FinnResponsesFrontDoor._native_user_changed_fields(
        message=message, changes={"name": "Kalm", "cadence": "weekly"},
        evidence=(
            {"field": "name", "span": message},
            {"field": "cadence", "span": "cadence weekly"},
        ),
    ) is None


@pytest.mark.parametrize("field,value,message,literal", [
    ("budget_total_eur", 200, "Pas mijn bot Rust aan: budget naar €200.",
     "Pas mijn bot Rust aan: budget naar €200."),
    ("cadence", "weekly", "Pas mijn bot Rust aan: cadence wekelijks.",
     "Pas mijn bot Rust aan: cadence wekelijks."),
])
def test_clause_quote_proves_one_typed_bot_field(monkeypatch, field, value, message, literal):
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {field: value}, message=message, literal=literal, field=field,
        ),)),
        _response("main", text="Dit voorstel vraagt om bevestiging."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {field: value},
    }


def test_missing_user_value_evidence_never_executes_proposal(monkeypatch):
    provider = _Provider(_response("proposal", calls=(_proposal(evidence=False),)))
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(_front(monkeypatch, provider).run(
            message="Pas mijn bot Rust aan: budget naar €200.",
            conversation_context={}, locale="nl",
        ))


def test_shared_tool_contract_advertises_only_proven_update_fields():
    from backend.services.finn_v2_responses_tool_catalog import (
        FinnResponsesToolCatalog, FinnResponsesToolError,
    )

    catalog = FinnResponsesToolCatalog(individual_proposals=True)
    supported = {
        "propose_update_setup": {"name", "timeframe"},
        "propose_update_strategy": {"name", "timeframe"},
        "propose_update_bot": {"name", "budget_total_eur", "cadence"},
    }
    definitions = {item["name"]: item for item in catalog.definitions()}
    for tool, fields in supported.items():
        payload = definitions[tool]["parameters"]["properties"]["payload"]
        assert set(payload["properties"]["inputs"]["properties"]["changed_fields"]["properties"]) == fields
        assert set(payload["properties"]["field_evidence"]["items"]["properties"]["field"]["enum"]) == fields
    with pytest.raises(FinnResponsesToolError, match="proposal_field_evidence_invalid"):
        catalog.validate("propose_update_bot", {
            "operation_id": "update_bot", "draft_intent": "new",
            "inputs": {"changed_fields": {"unsupported_field": "weekly"}},
            "field_evidence": [{"field": "unsupported_field", "span": "weekly"}],
        })
    with pytest.raises(FinnResponsesToolError, match="proposal_field_evidence_ambiguous"):
        catalog.validate("propose_update_bot", {
            "operation_id": "update_bot", "draft_intent": "new",
            "inputs": {"changed_fields": {"name": "weekly", "cadence": "weekly"}},
            "field_evidence": [
                {"field": "name", "span": "weekly"},
                {"field": "cadence", "span": "weekly"},
            ],
        })


def test_extra_changed_field_without_evidence_fails_before_tool_execution(monkeypatch):
    message = "Hernoem mijn bot Rust naar Kalm."
    provider = _Provider(_response("proposal", calls=(_proposal(
        {"name": "Kalm", "budget_total_eur": 200},
        message=message, literal="Kalm", field="name",
    ),)))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert front.reads.calls == []


@pytest.mark.parametrize("message", [
    "Verwijder mijn bot Rust.",
    "Deactiveer mijn bot Rust.",
    "Maak een nieuwe BTC-setup.",
])
def test_direct_actions_keep_the_existing_legacy_route(message):
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert not FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True,
    )


def test_direct_strategy_base_amount_update_keeps_existing_legacy_action_path():
    from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry
    from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    message = "Wijzig mijn strategie Rust: basisinleg naar €200."
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert not FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True,
    )
    typed = FinnV2OperationStateService().explicit_inputs(
        contract=FinnV2OperationRegistry().require_supported("update_strategy"),
        message=message, explicit_asset=None,
    )
    assert typed["changed_fields"] == {"base_amount": 200.0}


def test_pending_proposal_never_enters_shared_choice():
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    message = "Pas mijn bot Rust aan: budget naar €200."
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert not FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={"open_proposal_id": "owner-proposal"},
        facts=facts, model_led_coach=True,
    )


def test_individual_proposal_trace_requires_typed_analysis_override():
    from backend.services.finn_v2_run_service import FinnV2RunService

    selected = ({"name": "propose_update_bot", "status": "validation_pending"},)
    denied = ({"name": "propose_update_bot", "status": "unavailable"},)
    assert FinnV2RunService._unanalysed_proposal_selected(selected)
    assert not FinnV2RunService._unanalysed_proposal_selected(denied)


def test_selected_decision_history_keeps_report_day_and_bot_minute_separate(monkeypatch):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 26, 12, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(front_module, "datetime", FixedDateTime)
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "selection_scope": "single_subject",
        }),)),
        _response("main", text="Dit is mijn antwoord uit de gelezen bronnen."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message=("Het dagrapport van 2026-12-15 05:21 CET noemt AAPL. Wat doe ik met "
                 "mijn AAPL-botbesluit van 14 december om 23:45 CET? Wachten of kopen? Lees alleen."),
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    inputs = front.reads.calls[0].inputs
    assert inputs["report_date"] == "2026-12-15"
    assert inputs["_decision_window_start_utc"] == "2026-12-14T22:45:00+00:00"
    assert inputs["_decision_window_end_utc"] == inputs["_decision_window_start_utc"]


def test_catalog_valid_main_report_date_survives_undated_report_clause(monkeypatch):
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "report_date": "2026-11-19",
            "selection_scope": "single_subject",
        }),)),
        _response("main", text="Ik onderscheid het rapport van de botcheck."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Op 2026-11-19 vond de botcheck plaats; vergelijk met het rapport van 05:21.",
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["report_date"] == "2026-11-19"


def test_catalog_valid_main_date_selects_an_older_report_without_parser_date(monkeypatch):
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "report_date": "2026-11-19",
            "selection_scope": "single_subject",
        }),)),
        _response("main", text="Ik onderscheid het gekozen oudere rapport van de botcheck."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Controleer het oudere AAPL-rapport met mijn laatste botcheck.",
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["report_date"] == "2026-11-19"
    assert "report_date_unresolved" not in front.reads.calls[0].inputs


def test_main_report_date_conflicting_with_explicit_report_day_is_unavailable():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog

    call = FinnResponsesToolCatalog().validate("get_decision_history", {
        "asset": "AAPL", "report_date": "2026-11-19",
    })
    bound = FinnResponsesFrontDoor._bind_explicit_report_evidence(
        call, message="Controleer mijn rapport van 2026-12-15 voor AAPL.",
        read_only=True,
    )
    assert "report_date" not in bound.inputs
    assert bound.inputs["report_date_unresolved"] is True


def test_selected_portfolio_read_binds_requested_historical_day(monkeypatch):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    import backend.services.finn_v2_historical_paper_portfolio as paper_module

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 14, 12, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(paper_module, "datetime", FixedDateTime)
    provider = _Provider(
        _response("portfolio", calls=(_function("p1", "get_portfolio_and_exposure", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main", text="Ik kan de historische momentopname bespreken."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message=("Hoe stond mijn totale Paper-portefeuille er zondagavond 13 december voor, "
                 "inclusief ETH-positie en cash, en wat is één passende volgende controle voor mijn plan?"),
        workspace_hints={"page": "/portfolio", "time_zone": "Europe/Amsterdam"},
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["historical_date"] == "2026-12-13"
    assert front.reads.calls[0].inputs["historical_time_zone_name"] == "Europe/Amsterdam"


@pytest.mark.parametrize("message", [
    "Lees geen gegevens uit mijn Live-account; vergelijk mijn Paper-kas en positie.",
    "Mijn Live-account moet buiten beschouwing blijven; lees mijn Paper-portefeuille.",
    "Ik bedoel mijn Live-account niet; bespreek mijn Paper-positie.",
])
def test_existing_live_exclusion_keeps_main_selected_paper_read(monkeypatch, message):
    provider = _Provider(
        _response("portfolio", calls=(_function("r1", "get_portfolio_and_exposure", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main", text="Ik bespreek alleen de Paper-bron."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["environment"] == "paper"
    assert front._requested_portfolio_environments(message) == {"paper"}


@pytest.mark.parametrize("context,last_run", [
    ({}, "newer-run"),
    ({"open_proposal_id": "new-proposal"}, "run-1"),
    ({"proposal_revision": {"proposal_id": "new-proposal"}}, "run-1"),
    ({"active_guided_operation": {"operation_id": "update_bot"}}, "run-1"),
    ({"operation_state": {"operation_id": "update_bot", "status": "collecting"}}, "run-1"),
])
def test_shared_proposal_handoff_rechecks_locked_current_state(context, last_run):
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    class Conversations:
        def __init__(self):
            self.calls = []

        async def get_by_id_for_user(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(last_run_id=last_run, context_json=context)

    conversations = Conversations()
    orchestrator = SimpleNamespace(conversations=conversations)
    with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
        asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
            orchestrator, conversation_id="conversation-1", user_id=7, run_id="run-1",
        ))
    assert conversations.calls == [{
        "conversation_id": "conversation-1", "user_id": 7, "for_update": True,
        "populate_existing": True,
    }]


def test_shared_proposal_handoff_accepts_only_current_owner_conversation():
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    class Conversations:
        async def get_by_id_for_user(self, **kwargs):
            assert kwargs == {
                "conversation_id": "conversation-1", "user_id": 7, "for_update": True,
                "populate_existing": True,
            }
            return SimpleNamespace(last_run_id="run-1", context_json={
                "operation_state": {"operation_id": "update_bot", "status": "completed"},
            })

    asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
        SimpleNamespace(conversations=Conversations()),
        conversation_id="conversation-1", user_id=7, run_id="run-1",
    ))


@pytest.mark.parametrize("context,last_run", [
    ({"open_proposal_id": "new-proposal"}, "run-1"),
    ({"active_guided_operation": {"operation_id": "update_bot"}}, "run-1"),
    ({}, "newer-run"),
])
def test_state_changed_during_main_wait_cannot_persist_proposal_selection(
    monkeypatch, context, last_run,
):
    from unittest.mock import AsyncMock
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    front = _front(monkeypatch, _Provider(
        _response("proposal", calls=(_proposal(),)),
        _response("main", text="Bevestiging nodig."),
    ))
    selected = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    )).proposal_analysis
    assert selected is not None
    run = SimpleNamespace(
        status="planned", conversation_id="conversation-1",
        message="Pas mijn bot Rust aan: budget naar €200.",
        client_context_json={}, workspace_hints_json={},
    )
    orchestrator = FinnV2OrchestratorService.__new__(FinnV2OrchestratorService)
    orchestrator.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run))
    orchestrator.flags = SimpleNamespace(
        is_tool_registry_enabled=lambda: True, is_state_assembly_enabled=lambda: True,
    )
    orchestrator.conversations = SimpleNamespace(get_by_id_for_user=AsyncMock(
        return_value=SimpleNamespace(context_json=context, last_run_id=last_run),
    ))
    orchestrator.runtime_contracts = SimpleNamespace(record_initial_intent=AsyncMock())
    orchestrator.selector_started = None
    orchestrator._append_trace = AsyncMock()
    orchestrator._load_continuation_context = AsyncMock(return_value={})
    orchestrator._record_phase_timestamp = AsyncMock()
    orchestrator._commit_persistence_boundary = AsyncMock()

    with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
        asyncio.run(orchestrator.execute_run(
            user_id=7, run_id="run-1", trace_id="trace-1", analysis_override=selected,
            shared_main_proposal_handoff=True,
        ))
    orchestrator.runtime_contracts.record_initial_intent.assert_not_awaited()
    orchestrator.conversations.get_by_id_for_user.assert_awaited_once_with(
        conversation_id="conversation-1", user_id=7, for_update=True,
        populate_existing=True,
    )


def test_locked_shared_handoff_refreshes_cached_identity_after_second_session_update(
    monkeypatch, tmp_path,
):
    """The ORM identity map must not hide a newer run or proposal state."""
    from sqlalchemy import JSON, Integer, String, create_engine
    from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
    import backend.infrastructure.repositories.finn_v2_conversation_repository as repo_module
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError

    class Base(DeclarativeBase):
        pass

    class Conversation(Base):
        __tablename__ = "finn_v2_conversations"
        id: Mapped[str] = mapped_column(String, primary_key=True)
        user_id: Mapped[int] = mapped_column(Integer, nullable=False)
        last_run_id: Mapped[str] = mapped_column(String)
        context_json: Mapped[dict] = mapped_column(JSON)

    monkeypatch.setattr(repo_module, "FinnV2Conversation", Conversation)
    engine = create_engine(f"sqlite:///{tmp_path / 'identity-map.db'}")
    Base.metadata.create_all(engine)

    class AsyncExecute:
        def __init__(self, session):
            self.session = session

        async def execute(self, statement):
            return self.session.execute(statement)

    try:
        with Session(engine, expire_on_commit=False, autoflush=False) as first, \
                Session(engine, expire_on_commit=False) as second:
            first.add(Conversation(id="conversation-1", user_id=7,
                                   last_run_id="run-1", context_json={}))
            first.commit()
            repository = repo_module.FinnV2ConversationRepository(AsyncExecute(first))
            cached = asyncio.run(repository.get_by_id_for_user("conversation-1", 7))
            first.commit()  # Retain ORM identity while releasing the read transaction.
            newer = second.get(Conversation, "conversation-1")
            newer.last_run_id = "newer-run"
            newer.context_json = {"open_proposal_id": "new-proposal"}
            second.commit()
            stale = asyncio.run(repository.get_by_id_for_user("conversation-1", 7, for_update=True))
            assert stale is cached and stale.last_run_id == "run-1"
            orchestrator = SimpleNamespace(conversations=repository)
            with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
                asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
                    orchestrator, conversation_id="conversation-1", user_id=7, run_id="run-1",
                ))
            assert cached.last_run_id == "newer-run"
            assert cached.context_json == {"open_proposal_id": "new-proposal"}
    finally:
        engine.dispose()


def test_qa_natural_rename_current_value_reaches_confirmation_only(monkeypatch):
    message = "Hernoem mijn bot Rust naar Kalm."
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"name": "Kalm"}, message=message, literal="Kalm", field="name",
        ),)),
        _response("main", text="Na bevestiging kan deze naam veranderen."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"name": "Kalm"},
    }
    assert result.response.tool_trace[0]["result"]["confirmation_required"] is True
    assert result.model_owned_read_admission is None
    assert front.reads.calls == []


def test_qa_natural_rename_wrong_user_span_never_selects_proposal(monkeypatch):
    message = "Hernoem mijn bot Rust naar Kalm."
    provider = _Provider(
        _response("proposal", calls=(_proposal(
            {"name": "Kalm"}, message=message, literal="Rust", field="name",
        ),)),
        _response("main", text="Ik heb geen voorstel aangemaakt."),
    )
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.response.tool_trace[0]["status"] == "unavailable"
    assert result.response.tool_trace[0]["result"]["reason"] == "proposal_model_change_unverified"
