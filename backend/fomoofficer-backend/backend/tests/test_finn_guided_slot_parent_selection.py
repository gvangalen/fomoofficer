"""A guided action may ask for an owner parent in a different registry domain."""

from types import SimpleNamespace

from backend.services.finn_v2_run_service import (
    _exact_guided_owner_slot_choice, _guided_slot_entity_domain,
)


def _target(*, entity_type="strategy", name="Matrix Bot Parent",
            status="resolved", source="explicit_name", owner_id=798):
    return SimpleNamespace(
        entity_type=entity_type, display_name=name,
        resolution_status=status, source=source, owner_id=owner_id,
    )


def test_create_bot_strategy_slot_accepts_exact_owner_parent_name():
    assert _guided_slot_entity_domain("strategy_id", "bot") == "strategy"
    owner_targets = [
        _target(entity_type="setup", status="ambiguous", source="owner_candidates"),
        _target(),
        _target(entity_type="bot", status="ambiguous", source="owner_candidates"),
    ]
    assert _exact_guided_owner_slot_choice(
        requested_slot="strategy_id", contract_domain="bot",
        explicit_targets=owner_targets, message="Matrix Bot Parent.", owner_user_id=798,
    )


def test_guided_parent_choice_rejects_wrong_domain_unresolved_and_ambiguous_names():
    arguments = dict(requested_slot="strategy_id", contract_domain="bot",
                     message="Matrix Bot Parent.", owner_user_id=798)
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(entity_type="bot")],
    )
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(status="ambiguous")],
    )
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(source="unverified")],
    )
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(owner_id=799)],
    )
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(), _target()],
    )
    assert not _exact_guided_owner_slot_choice(
        **arguments, explicit_targets=[_target(name="Other Strategy")],
    )


def test_guided_slot_domain_defaults_to_action_when_not_a_parent_id():
    assert _guided_slot_entity_domain("name", "bot") == "bot"
    assert _guided_slot_entity_domain("setup_id", "strategy") == "setup"
    assert _guided_slot_entity_domain("bot_id", "bot") == "bot"
