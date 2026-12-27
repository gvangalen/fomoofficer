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
    assert explicit_entity_id_claims("strategy_id=91 setup_id:42") == {
        "strategy": frozenset({91}), "setup": frozenset({42}),
    }
    assert explicit_entity_id_claims("strategy ID 91 en budget €400") == {
        "strategy": frozenset({91}),
    }
    assert explicit_entity_id_claims("€91 voor strategie") == {}


def test_malformed_overflow_or_ambiguous_typed_id_fails_closed():
    for text in (
        "strategie ID 0", "strategie ID 091", "strategie ID -91",
        "strategie ID onbekend", "strategie ID", "strategie ID 9223372036854775808",
        "strategie ID 91 en strategie ID 92", "setup ID 42/43",
        "strategie ID 91, 999", "strategie ID 91 en 999",
        "strategie ID 91 of ID 999",
        "strategie ID 91 999", "strategie ID 91, en ID 999",
        "strategy_id=999 91", "setup_id:43, en ID 42",
    ):
        assert explicit_entity_id_claims(text) is None, text


def test_typed_domain_and_value_separator_combinations_fail_as_one_ambiguous_claim():
    labels = ("strategie ID", "strategy #", "setup nr.", "bot ID", "strategy_id=", "setup_id:")
    continuations = (" 999", ", 999", " en 999", ", en ID 999", ", en ID999",
                     " / 999", " & ID 999")
    for label in labels:
        for continuation in continuations:
            text = f"{label}91{continuation}"
            assert explicit_entity_id_claims(text) is None, text


def test_canonical_current_claims_remain_typed_and_independent_of_budget():
    for label, kind in (("strategy_id=", "strategy"), ("setup_id:", "setup"),
                        ("bot_id=", "bot")):
        assert explicit_entity_id_claims(f"{label}91 en budget €400") == {
            kind: frozenset({91}),
        }
