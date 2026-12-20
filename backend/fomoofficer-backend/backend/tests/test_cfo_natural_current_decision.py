"""Whole-question recovery from public synthetic owner sources, not ticker routes."""
import json
from pathlib import Path
from copy import deepcopy
from types import SimpleNamespace
import pytest
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject, _ordinary_current_request_consumed


@pytest.mark.parametrize('asset',['apple','aapl','bitcoin','btc','solana','sol','spy'])
def test_catalog_current_choice_clauses_are_consumed_as_a_whole(asset):
    aliases=r'apple|aapl|bitcoin|btc|solana|sol|spy'
    text=f'{asset} is vandaag goedkoper, maar mijn __cfo_subject__ koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met __cfo_subject__ doen? Lees alleen.'
    assert _ordinary_current_request_consumed(text,aliases,continued=False)
    for suffix in (' Gebruik plan Rustr.',' Koop nu voor mij.',' En mijn andere bot?',' Vorige maandag dan?'):
        assert not _ordinary_current_request_consumed(text+suffix,aliases,continued=False)


def loaded_fixture(name):
    x=json.loads((Path(__file__).parent/'fixtures'/name).read_text())
    assert x['synthetic_local_only'] is True
    return x


@pytest.mark.parametrize('fixture_name',[
    'cfo_stock_current_decision_read_context.json','cfo_current_position_read_context.json'])
def test_explicit_owned_paper_bot_current_choice_keeps_known_parent(fixture_name):
    f=loaded_fixture(fixture_name);contract=deepcopy(f['turn_contract']);trace=deepcopy(f['tool_trace'])
    rows=tuple(row for call in trace for row in (call.get('result')or{}).get('results',[]))
    bot=next(row['data'] for row in rows if row['scope']=='read_linked_bot' and row['status']=='completed')
    asset='Apple' if bot['symbol']=='AAPL' else 'Bitcoin'
    message=f'{asset} is vandaag goedkoper, maar mijn Paper-bot {bot["bot_id"]} koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.'
    contract['question']=message
    subject=ordinary_coach_recovery_subject(message,contract,rows,tool_trace=tuple(trace))
    assert subject is not None and subject[0]==bot['setup_id']
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',
            tool_trace=tuple(trace),turn_contract=contract,uses_previous_response=False))
    answer=_minimal_read_answer(message=message,prepared=prepared,owner_user_id=7,
        conversation_id='natural-owned-current-choice',user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed', (answer.reason,answer.text)
    assert '90–100' in answer.text and '50' in answer.text
    assert 'wacht' in answer.text.casefold() and 'Paper' in answer.text
    assert 'welk opgeslagen plan' not in answer.text.casefold()
    assert 'koop nu' not in answer.text.casefold()
    for suffix in (' Gebruik plan Rustr.',' Koop nu voor mij.',' En mijn andere bot?'):
        assert ordinary_coach_recovery_subject(message+suffix,contract,rows,tool_trace=tuple(trace)) is None
