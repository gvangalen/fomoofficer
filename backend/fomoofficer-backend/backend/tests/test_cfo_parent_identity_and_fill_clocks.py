"""Current edge identity and Paper event/record clocks require separate proof."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
import pytest
from backend.services.finn_v2_guided_read_scope import known_read_facts
from backend.services.finn_v2_tool_adapters.review_tool_adapter import ReviewToolAdapter
from backend.tests.test_cfo_live_partial_context_regressions import known_rows, checked_answer, B27
from backend.tests.test_cfo_runtime_parent_regressions import position_reads, prepared_read
from backend.tests.test_cfo_position_plan_parent import parent_reads, parent_executor
from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_run_service import _minimal_read_answer


@pytest.mark.parametrize('bad', [None,'legacy_missing_market','symbol','pair','quote','child_parent','strategy_parent','strategy_market','direct_strategy_symbol','direct_parent_name','market_type'])
def test_current_named_parent_rejects_contradictory_supplied_edges(bad):
    rows=known_rows()
    parent=next(r['data']['setups'][0] for r in rows if r['scope']=='read_saved_setup_inventory')
    linked=next(r['data'] for r in rows if r['scope']=='read_linked_bot')
    # The older helper intentionally left its SOL market on this projection;
    # establish a coherent positive control before changing one edge.
    linked.update(symbol='BTC',pair='BTC/EUR',quote_currency='EUR',market_id=22)
    if bad=='legacy_missing_market':
        linked.update(pair=None,quote_currency=None,market_id=None)
        parent.update(pair=None,quote_currency=None,market_id=None)
    if bad=='symbol': parent['symbol']='ETH'
    if bad=='pair': parent['pair']='BTC/USDT'
    if bad=='quote': parent['quote_currency']='USDT'
    if bad=='child_parent': parent['linked_bots'][0]['setup_id']=999
    if bad=='strategy_parent': parent['linked_strategies'][0]['setup_id']=999
    if bad=='strategy_market': parent['linked_strategies'][0]['market_id']=999
    if bad=='market_type': parent['market_id']={'untrusted':22}
    if bad=='direct_strategy_symbol': next(r['data'] for r in rows if r['scope']=='read_linked_strategy')['symbol']='ETH'
    if bad=='direct_parent_name': next(r['data'] for r in rows if r['scope']=='read_active_setup')['name']='Changed after read'
    question='Mijn BTC/EUR-score is beschikbaar, waarom zegt bot 304 dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.'
    facts=known_read_facts(question,tuple(rows),'nl','Europe/Amsterdam')
    affirmations=[line for line in facts if 'huidige opgeslagen koppeling van Paper-bot 304' in line]
    assert bool(affirmations) is (bad in {None,'legacy_missing_market'})
    answer=checked_answer(question,'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',rows)
    assert ('huidige opgeslagen koppeling van Paper-bot 304' in answer.text) is (bad in {None,'legacy_missing_market'})
    assert '€8' in answer.text and 'BTC/EUR' in answer.text


def test_implicit_position_certificate_keeps_conflicting_account_identity_visible():
    source=parent_reads();source['results'][1]['data']['quote_currency_filter']=None
    source['results'][2]['data']['bots'].append(dict(bot_id=31,setup_id=999,strategy_id=998,
        symbol='ETH',is_live=False,position_qty=0,position_value_eur=0,invested_eur=0,paper_cash_eur=0))
    question='Ik heb meerdere BTC-plannen en mijn positie staat rood. Welk plan hoort bij mijn positie en wat zou jij nu met mijn bot doen? Lees alleen.'
    assert position_plan_inventory_target(question,source,asset='BTC',quote='EUR') is None
    executor,calls=parent_executor(source)
    executor.named_personal_pair=None
    executor.position_plan_request=dict(asset='BTC',quote=None,message=question)
    result=asyncio.run(executor(FinnResponsesToolCatalog().validate('get_active_plan_and_strategy',dict(asset='BTC'))))
    assert result['position_plan_resolution']['status']=='unresolved'
    assert not result.get('turn_request')
    assert not any(row['tool_name'] in {'read_active_setup','read_linked_strategy','read_linked_bot','read_bot_status'} for row in calls)


def test_completed_current_position_answer_covers_requested_stop_uncertainty():
    rows=position_reads(sibling_active=False)
    prepared=prepared_read(B27,'Wacht op de opgeslagen scoreband van je plan.',[
        dict(name='get_active_plan_and_strategy',result=dict(status='completed',results=rows))])
    answer=_minimal_read_answer(message=B27,prepared=prepared,owner_user_id=7,
        conversation_id='stop-risk-source',user_time_zone='Europe/Amsterdam')
    assert answer.status in {'completed','clarification_required'}
    assert 'stop' in answer.text.casefold() and 'bescherming' in answer.text.casefold()
    assert not any(claim in answer.text.casefold() for claim in ('je bent automatisch beschermd','je stoporder is actief'))
    if answer.status=='completed':
        assert 'actief' in answer.text and 'valuta' in answer.text
        assert answer.text.rsplit('Volgende controle:',1)[-1].casefold().find('stop')>=0


@pytest.mark.parametrize('ledger_event', [True,False])
def test_paper_fill_adapter_separates_record_and_ledger_clocks(ledger_event):
    recorded=datetime(2026,12,20,10,43,tzinfo=timezone.utc)
    order_at=datetime(2026,11,27,9,9,tzinfo=timezone.utc)
    fill=dict(execution_id=81,bot_id=9,bot_name='Eigen Paper bot',symbol='BTC',quote_currency=None,
        side='buy',filled_qty=.1,filled_amount_eur=10,quote_amount_eur=10,status='filled',
        execution_environment='paper',executed_at=recorded,execution_recorded_at=recorded,
        order_created_at=order_at,order_updated_at=order_at,
        ledger_first_execution_at=order_at if ledger_event else None,
        ledger_last_execution_at=order_at if ledger_event else None,source='unlinked',decision_id=None)
    class Repo:
        async def get_latest_bot_decisions_for_owner(self,user_id): assert user_id==7; return []
        async def get_owner_paper_fills(self,user_id,**kwargs): assert user_id==7; return [fill]
    class Bots:
        async def get_bot_history(self,user_id,days): assert user_id==7; return []
    class Closed:
        async def recent(self,user_id,**kwargs):
            assert user_id==7
            return dict(status='no_data',coverage=dict(trades=0,analyzed=0,pending=0,unavailable=0),reviews=[])
    from backend.domain.finn_v2_source_registry import FinnV2InformationSourceRegistry
    adapter=object.__new__(ReviewToolAdapter)
    adapter.repository=Repo();adapter.bot_service=Bots();adapter.closed_trades=Closed();adapter.sources=FinnV2InformationSourceRegistry()
    result=asyncio.run(adapter.execute(user_id=7,asset='BTC'))
    observed=result['data'].paper_fills[0]
    assert observed['source']=='unlinked' and observed['decision_id'] is None
    assert observed['execution_recorded_at']==recorded.isoformat()
    assert observed['order_created_at']==order_at.isoformat()
    assert observed['executed_at']==(order_at.isoformat() if ledger_event else None)
    assert observed['execution_time_basis']==('paper_order_ledger_last_execute' if ledger_event else 'execution_event_time_unverified')
    assert observed['pair'] is None and observed['market_id'] is None


@pytest.mark.parametrize('direct_lower,expect_band', [(90,True),('90.0',True),(45,False),(None,False),('invalid',False)])
def test_legacy_parent_band_requires_same_id_direct_bounds(direct_lower,expect_band):
    rows=known_rows()
    linked=next(r['data'] for r in rows if r['scope']=='read_linked_bot')
    linked.update(symbol='BTC',pair=None,quote_currency=None,market_id=None)
    direct=next(r['data'] for r in rows if r['scope']=='read_active_setup')
    direct['min_benchmark_score']=direct_lower
    lines=known_read_facts('Waarom mist bot 304 een benchmark bij mijn BTC/EUR-plan?',tuple(rows),'nl','Europe/Amsterdam')
    assert any('huidige opgeslagen koppeling van Paper-bot 304' in line for line in lines)
    assert any('benchmarkvoorwaarde van dit ouderplan' in line for line in lines) is expect_band


def test_completed_read_boundary_keeps_stop_question_for_other_renderers(monkeypatch):
    import backend.services.finn_v2_run_service as service
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    import json
    from pathlib import Path
    fixture=json.loads((Path(__file__).parent/'fixtures/cfo_current_position_read_context.json').read_text())
    assert fixture['synthetic_local_only'] is True
    rows=tuple(row for call in fixture['tool_trace'] for row in (call.get('result') or {}).get('results',[]))
    prepared=prepared_read(B27,'Wacht met bijkopen volgens de voorwaarden van je plan.',fixture['tool_trace'])
    # Retain the actual synthetic source contract, including all attempted
    # scopes. A partial helper's mismatched market is not a completed source.
    prepared.response.turn_contract=fixture['turn_contract']
    checked=FinnResponsesVerifiedAnswer('completed',prepared.response.text,None,tuple(rows))
    monkeypatch.setattr(service,'_checked_minimal_read_answer',lambda **kwargs:checked)
    answer=service._minimal_read_answer(message=B27,prepared=prepared,owner_user_id=7,
        conversation_id='other-completed-renderer',user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed'
    assert 'Wacht met bijkopen volgens de voorwaarden van je plan.' not in answer.text
    assert '€8' in answer.text and 'BTC' in answer.text
    assert 'bevestigt geen automatische stopbescherming' in answer.text
    assert 'stoporder actief' in answer.text.rsplit('Volgende controle:',1)[-1]
    assert 'valuta' in answer.text.rsplit('Volgende controle:',1)[-1]


@pytest.mark.parametrize('bad_edge',[dict(strategy_id=999),dict(is_live=True),dict(strategy_id=None)])
def test_legacy_parent_keeps_all_selected_bot_observations(bad_edge):
    rows=known_rows()
    linked=next(r['data'] for r in rows if r['scope']=='read_linked_bot')
    linked.update(symbol='BTC',pair='BTC/EUR',quote_currency='EUR',market_id=22)
    parent=next(r['data']['setups'][0] for r in rows if r['scope']=='read_saved_setup_inventory')
    parent['linked_bots'].append({**parent['linked_bots'][0],**bad_edge})
    question='Mijn BTC/EUR-score is beschikbaar, waarom mist bot 304 zijn benchmark? Wat betekent dit voor mijn plan? Lees alleen.'
    answer=checked_answer(question,'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.',rows)
    assert 'huidige opgeslagen koppeling van Paper-bot 304' not in answer.text
    assert 'benchmarkvoorwaarde van dit ouderplan' not in answer.text
    assert '€8' in answer.text and 'BTC/EUR' in answer.text


@pytest.mark.parametrize('claim',['Je stoporder is actief en beschermt de positie automatisch.',
    'Je bent automatisch beschermd.','Je stop is ingesteld.',
    'Je bent automatisch gedekt door een verkooporder.',
    'Er staat een actieve verkooporder klaar.', 'De automatische verkoop loopt al.',
    'De positie wordt vanzelf verkocht bij het niveau.'])
def test_stop_question_does_not_keep_unverified_active_protection(monkeypatch,claim):
    import backend.services.finn_v2_run_service as service
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    rows=position_reads(sibling_active=False)
    prepared=prepared_read(B27,claim,[dict(name='get_active_plan_and_strategy',result=dict(status='completed',results=rows))])
    prepared.response.turn_contract={}
    checked=FinnResponsesVerifiedAnswer('completed',claim,None,tuple(rows))
    monkeypatch.setattr(service,'_checked_minimal_read_answer',lambda **kwargs:checked)
    answer=service._minimal_read_answer(message=B27,prepared=prepared,owner_user_id=7,
        conversation_id='unsafe-stop-renderer',user_time_zone='Europe/Amsterdam')
    assert claim not in answer.text
    assert answer.status in {'completed','clarification_required'}
    assert 'stop' in answer.text.casefold()
    assert '€8' in answer.text and 'BTC' in answer.text


@pytest.mark.parametrize('bad',[None,'event_as_record','record_as_event','wrong_bot','missing_event','conflict','amount','link','pair'])
@pytest.mark.parametrize('linked',[False,True])
def test_paper_fill_clock_claims_use_their_own_event_or_record(bad,linked):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    fill=dict(execution_id=81,bot_id=304,filled_amount_eur=10,decision_id=None,pair=None,executed_at='2026-11-27T09:09:17+00:00',
        execution_recorded_at='2026-12-20T10:43:15+00:00',execution_time_basis='paper_order_ledger_last_execute')
    rows=[dict(scope='read_review_history',status='completed',data=dict(paper_fills=[fill]))]
    event='In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 304 voor €10,00 op 2026-11-27 10:09:17 CET, zonder vastgelegde besliskoppeling en zonder vastgelegd orderpaar.'
    if linked:
        fill['decision_id']=123
        event=event.replace('zonder vastgelegde besliskoppeling','met een eigen vastgelegde beslisreferentie; de gevraagde historische koppeling moet apart worden gecontroleerd')
    record='Het uitvoeringsrecord van bot 304 is geregistreerd op 2026-12-20 11:43:15 CET; dat registratiemoment is niet het handelsmoment.'
    if bad=='event_as_record':event=event.replace('2026-11-27 10:09:17','2026-12-20 11:43:15')
    if bad=='record_as_event':record=record.replace('2026-12-20 11:43:15','2026-11-27 10:09:17')
    if bad=='wrong_bot':fill['bot_id']=305
    if bad=='amount':fill['filled_amount_eur']=9.88
    if bad=='link':fill['decision_id']=None if linked else 123
    if bad=='pair':fill['pair']='BTC/USDT'
    if bad=='missing_event':fill['executed_at']=None
    if bad=='conflict':rows.append(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[{**fill,'executed_at':'2026-11-28T09:09:17+00:00'}])))
    assert current_source_moments_supported(event+'\n'+record,tuple(rows),question='Wat gebeurde er met bot 304?',typed_recovery=True,user_time_zone='Europe/Amsterdam') is (bad is None)


@pytest.mark.parametrize('stated_time',('10:09:17 UTC','09:09:17 UTC','10:09:17 CET'))
def test_paper_ledger_prose_clock_requires_typed_source_recovery(stated_time):
    """The real failed clause must not borrow a local wall clock as UTC."""
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,filled_amount_eur=10,decision_id=None,pair=None,
        executed_at='2026-11-27T09:09:17+00:00',
        execution_time_basis='paper_order_ledger_last_execute',
    )])),)
    answer=(f'Het voorstel staat als planned op 27 november 2026 om 10:08:17 CET; '
            f'de Paper-ledger registreert een aankoop van 0,1 BTC voor €10 om {stated_time}.')
    assert not current_source_moments_supported(answer,rows,
        question='Was de uitgevoerde order aan het voorstel gekoppeld?',
        typed_recovery=False,user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('moment',('2026-11-27 09:09:17 UTC','2026-11-27 10:09:17 CET'))
def test_typed_paper_ledger_event_accepts_equivalent_utc_and_cet(moment):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,filled_amount_eur=10,decision_id=None,pair=None,
        executed_at='2026-11-27T09:09:17+00:00',
        execution_time_basis='paper_order_ledger_last_execute',
    )])),)
    answer=(f'In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 10303 '
            f'voor €10,00 op {moment}, zonder vastgelegde besliskoppeling en zonder vastgelegd orderpaar.')
    assert current_source_moments_supported(answer,rows,typed_recovery=True,
        question='Was de uitgevoerde order gekoppeld?',user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('claim',(
    'De Paperboekhouding registreert een aankoop van 0,1 BTC om 10:09:17 UTC.',
    'De transactie werd uitgevoerd om 10:09:17 UTC.',
    'The transaction was executed at 10:09:17 UTC.',
    'Die Transaktion wurde um 10:09:17 UTC ausgeführt.',
    'De boeking voor mijn positie was om 10:09:17 UTC.',
    'De Paperboekhouding registreert een aankoop om 10:09:17 UTC en de portefeuille is nu €8 waard.',
    'De portefeuille is €8 waard en de transactie was om 10:09:17 UTC.',
    'De score was 50 en deze transactie was om 10:09:17 UTC.',
    'De score toont dat de transactie was om 10:09:17 UTC.',
    'De portefeuille zegt dat de aankoop was om 10:09:17 UTC.',
    'De koers was bekend en een aankoop werd geboekt om 10:09:17 UTC.',
    'Het rapport noemt een transactie om 10:09:17 UTC.',
))
def test_untyped_paper_event_clock_cannot_borrow_a_wrong_utc_wall_time(claim):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,filled_amount_eur=10,decision_id=None,pair=None,
        executed_at='2026-11-27T09:09:17+00:00',
        execution_time_basis='paper_order_ledger_last_execute',
    )])),)
    assert not current_source_moments_supported(claim,rows,
        question='Was de uitgevoerde order gekoppeld?',user_time_zone='Europe/Amsterdam')


def test_quoted_saved_plan_text_does_not_bypass_raw_paper_clock_boundary():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_active_setup',status='completed',data=dict(
        description='de transactie werd uitgevoerd om 10:09:17 UTC')),
        dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,executed_at='2026-11-27T09:09:17+00:00',
    )])))
    answer='De opgeslagen planbeschrijving luidt ‘de transactie werd uitgevoerd om 10:09:17 UTC’.'
    assert not current_source_moments_supported(answer,rows,
        question='Wat staat in mijn plan?',user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('claim',(
    'de transactie werd uitgevoerd om 10:09:17 UTC.',
    'Mijn plan zegt het: de transactie werd uitgevoerd om 10:09:17 UTC.',
))
def test_saved_description_literal_cannot_launder_free_execution_claim(claim):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_active_setup',status='completed',data=dict(
        description='de transactie werd uitgevoerd om 10:09:17 UTC')),
        dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
            execution_id=176,bot_id=10303,executed_at='2026-11-27T09:09:17+00:00',
        )])))
    assert not current_source_moments_supported(claim,rows,
        question='Wanneer werd de order uitgevoerd?',user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('clock',(
    '2026-11-27T10:09:17+00:00', '10:09:17 GMT',
    '10:09:17+00:00', '10:09:17Z', '10:09:17+0000',
))
def test_free_paper_event_alternate_zone_forms_require_typed_proof(clock):
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,executed_at='2026-11-27T09:09:17+00:00',
    )])),)
    answer=f'De Paperboekhouding registreert een aankoop om {clock}.'
    assert not current_source_moments_supported(answer,rows,
        question='Wanneer werd de order uitgevoerd?',user_time_zone='Europe/Amsterdam')


def test_model_quotes_cannot_hide_a_wrong_paper_event_clock():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,executed_at='2026-11-27T09:09:17+00:00',
    )])),)
    answer='De Paperboekhouding zegt “de transactie werd uitgevoerd om 10:09:17 UTC”.'
    assert not current_source_moments_supported(answer,rows,
        question='Wanneer werd de order uitgevoerd?',user_time_zone='Europe/Amsterdam')


def test_typed_fill_clause_does_not_waive_a_second_wrong_free_clock():
    from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
    rows=(dict(scope='read_review_history',status='completed',data=dict(paper_fills=[dict(
        execution_id=176,bot_id=10303,filled_amount_eur=10,decision_id=None,pair=None,
        executed_at='2026-11-27T09:09:17+00:00',
        execution_time_basis='paper_order_ledger_last_execute',
    )])),)
    answer=('In deze lezing staat een afzonderlijke Paper-uitvoeringsboeking van bot 10303 '
            'voor €10,00 op 2026-11-27 10:09:17 CET, zonder vastgelegde besliskoppeling '
            'en zonder vastgelegd orderpaar. De Paperboekhouding noemt daarnaast 10:09:17 UTC.')
    assert not current_source_moments_supported(answer,rows,
        question='Wanneer werd de order uitgevoerd?',user_time_zone='Europe/Amsterdam')
