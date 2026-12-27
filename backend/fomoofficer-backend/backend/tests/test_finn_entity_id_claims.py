from backend.services.finn_v2_entity_id_claims import explicit_entity_id_claims


def test_current_user_typed_ids_are_facts_not_intent():
    assert explicit_entity_id_claims("ja") == {}
    assert explicit_entity_id_claims("strategie met ID 91 voor setup ID 42") == {
        "strategy": frozenset({91}), "setup": frozenset({42}),
    }
    assert explicit_entity_id_claims("strategy #91 and setup nr. 42") == {
        "strategy": frozenset({91}), "setup": frozenset({42}),
    }
    assert explicit_entity_id_claims("bot ID 8") == {"bot": frozenset({8})}
    assert explicit_entity_id_claims("€91 voor strategie") == {}


def test_malformed_overflow_or_ambiguous_typed_id_fails_closed():
    for text in (
        "strategie ID 0", "strategie ID 091", "strategie ID -91",
        "strategie ID onbekend", "strategie ID", "strategie ID 9223372036854775808",
        "strategie ID 91 en strategie ID 92", "setup ID 42/43",
        "strategie ID 91, 999", "strategie ID 91 en 999",
        "strategie ID 91 of ID 999",
    ):
        assert explicit_entity_id_claims(text) is None, text
