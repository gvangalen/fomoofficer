"""An accepted raw judge cannot waive a wrong explicit source time zone."""
import json
from pathlib import Path
import pytest
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported


@pytest.mark.parametrize('case_index',[0,1,2,3])
def test_original_provider_clock_mismatch_is_rejected_even_with_correct_footer(case_index):
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=fixture['cases'][case_index]
    evidence=tuple(row for call in case['tool_trace'] for row in (call.get('result')or{}).get('results',[]))
    assert fixture['synthetic_local_only']
    assert evidence
    diagnostics=[]
    assert not current_source_moments_supported(case['answer'],evidence,question=case['question'],
        user_time_zone='Europe/Amsterdam',diagnostics=diagnostics)
    assert diagnostics


def test_paper_ledger_clock_rejection_recovers_typed_cet_event():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=next(row for row in fixture['cases'] if row['id']=='historical_link_paper_ledger_clock')
    prepared=prepared_read(case['question'],case['answer'],case['tool_trace'])
    answer=_minimal_read_answer(message=case['question'],prepared=prepared,owner_user_id=7,
        conversation_id='synthetic-ledger-clock',user_time_zone='Europe/Amsterdam')
    assert '10:09:17 UTC' not in answer.text
    assert '2026-11-27 10:09:17 CET' in answer.text
    assert 'zonder vastgelegde besliskoppeling' in answer.text
    assert answer.status=='clarification_required'


def test_corrected_free_compound_clock_uses_typed_source_completion():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=next(row for row in fixture['cases'] if row['id']=='historical_link_paper_ledger_clock')
    evidence=tuple(row for call in case['tool_trace'] for row in (call.get('result')or{}).get('results',[]))
    corrected=case['answer'].replace(
        'de Paper-ledger registreert een aankoop van **0,1 BTC voor €10** om **10:09:17 UTC**.',
        'In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 10303 '
        'voor €10,00 op 2026-11-27 10:09:17 CET, zonder vastgelegde besliskoppeling '
        'en zonder vastgelegd orderpaar.',
    )
    assert corrected != case['answer']
    # Even a corrected free fill clause cannot certify the other clocks in
    # this composite model sentence. The source-only path carries each fact.
    assert not current_source_moments_supported(corrected,evidence,question=case['question'],
        user_time_zone='Europe/Amsterdam')
    answer=_minimal_read_answer(message=case['question'],
        prepared=prepared_read(case['question'],corrected,case['tool_trace']),
        owner_user_id=7,conversation_id='synthetic-ledger-clock',
        user_time_zone='Europe/Amsterdam')
    assert '2026-11-27 10:09:17 CET' in answer.text
    assert '€8,00' in answer.text and '€10,00' in answer.text
    assert 'gepland' in answer.text and 'zonder vastgelegde besliskoppeling' in answer.text
    assert '10:09:17 UTC' not in answer.text


@pytest.mark.parametrize('claim',(
    'De Paperboekhouding registreert een aankoop om 2026-11-27T10:09:17+00:00.',
    'De transactie vond om 10:09:17 GMT plaats.',
    'De order werd om 10:09:17Z uitgevoerd.',
    'De Paper-aankoop was om 10:09:17+0000.',
    'De uitvoering was rond het middaguur.',
    'De Paperboekhouding noemt 17:12:58 CET als tijd van de aankoop.',
))
def test_historical_paper_fill_answer_uses_owner_typed_facts_regardless_of_model_clock(claim):
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=next(row for row in fixture['cases'] if row['id']=='historical_link_paper_ledger_clock')
    old='de Paper-ledger registreert een aankoop van **0,1 BTC voor €10** om **10:09:17 UTC**.'
    raw=case['answer'].replace(old,claim)
    assert raw != case['answer']
    answer=_minimal_read_answer(message=case['question'],
        prepared=prepared_read(case['question'],raw,case['tool_trace']),
        owner_user_id=7,conversation_id='synthetic-ledger-clock',
        user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required'
    assert claim not in answer.text
    assert '2026-11-27 10:09:17 CET' in answer.text
    assert '€8,00' in answer.text and '€10,00' in answer.text
    assert 'gepland' in answer.text and 'zonder vastgelegde besliskoppeling' in answer.text


@pytest.mark.parametrize(('locale', 'question', 'raw', 'expected'), (
    ('en', 'When was the transaction of bot 10303 executed? Read only.',
     'The transaction occurred at noon.', 'Which execution date or execution ID'),
    ('de', 'Wann wurde die Transaktion von Bot 10303 ausgeführt? Nur lesen.',
     'Die Transaktion fand mittags statt.', 'Welches Ausführungsdatum oder welche Ausführungs-ID'),
    ('nl', 'Wanneer werd de transactie van bot 999 uitgevoerd? Lees alleen.',
     'Dat gebeurde rond het middaguur.', 'Welke uitvoeringsdatum of welk uitvoerings-ID'),
))
def test_source_only_paper_history_always_has_safe_question_when_facts_cannot_match(
        locale, question, raw, expected):
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=next(row for row in fixture['cases'] if row['id']=='historical_link_paper_ledger_clock')
    prepared=prepared_read(question,raw,case['tool_trace'])
    prepared.locale=locale
    answer=_minimal_read_answer(message=question,prepared=prepared,owner_user_id=7,
        conversation_id='synthetic-ledger-clock',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required'
    assert expected in answer.text
    assert answer.clarification and answer.clarification['question'] in answer.text
    assert raw not in answer.text
    if '999' in question:
        assert '10303' not in answer.text
        assert '2026-11-27 10:09:17 CET' not in answer.text


def test_source_only_paper_history_keeps_matching_bot_typed_facts():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.tests.test_cfo_runtime_parent_regressions import prepared_read
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_wrong_zone_public_answers.json').read_text())
    case=next(row for row in fixture['cases'] if row['id']=='historical_link_paper_ledger_clock')
    question='Wanneer werd de transactie van bot 10303 uitgevoerd? Lees alleen.'
    answer=_minimal_read_answer(message=question,
        prepared=prepared_read(question,'Dat gebeurde rond het middaguur.',case['tool_trace']),
        owner_user_id=7,conversation_id='synthetic-ledger-clock',user_time_zone='Europe/Amsterdam')
    assert answer.status=='clarification_required'
    assert '2026-11-27 10:09:17 CET' in answer.text
    assert '10303' in answer.text
    assert 'middaguur' not in answer.text
