"""Public regressions from the owner-visible 830a live QA handoff."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from backend.services.bot_service import BotService
from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
from backend.services.finn_v2_guided_read_scope import render_selected_setup_source_recovery
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.tests.test_cfo_score_temporality import score_evidence


SAVED = 'Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.'


def test_latest_status_repository_selects_persisted_reason_under_same_owner():
    class Session:
        async def execute(self, query, parameters):
            assert 'reason_json' in str(query)
            assert 'user_id=:user_id AND bot_id=:bot_id' in str(query)
            assert parameters == {'user_id': 17, 'bot_id': 130}
            return SimpleNamespace(fetchone=lambda: SimpleNamespace(_mapping={'reason_json': [SAVED]}))
    result=asyncio.run(BotRepository(Session()).get_latest_bot_decision(17,130))
    assert result['reason_json']==[SAVED]


@pytest.mark.parametrize('status,is_exit', [('no_proposal',False),('skipped',False),('executed',True)])
def test_bot_status_separates_saved_cause_from_guardrail_outcome(status,is_exit):
    class Decisions:
        async def get_latest_bot_decision(self, user_id, bot_id):
            assert (user_id,bot_id)==(17,130)
            return dict(id=901,bot_id=130,action='sell' if is_exit else 'hold',
                        status='planned' if status=='no_proposal' else status,decision_kind='paper_exit' if is_exit else 'assessment',
                        decision_ts=datetime(2026,12,18,20,45,18,tzinfo=timezone.utc),
                        scores_json={'guardrails_result': {'allowed': False, 'original_amount_eur': 0, 'adjusted_amount_eur': 0, 'reason': 'Er is voor deze beslissing geen koopvoorstel.'}} if status=='no_proposal' else {},reason_json=[SAVED])
    adapter=BotToolAdapter();adapter.repository=Decisions();adapter.bot_service=BotService(object())
    latest=asyncio.run(adapter.execute_status(user_id=17,bot={'id':130,'is_live':False}))['data'].latest_decision
    assert latest['decision_reason']==latest['reason']==SAVED
    if status=='no_proposal':
        assert latest['guardrail_reason']=='Er is voor deze beslissing geen koopvoorstel.'
        assert latest['safety_state']=='no_proposal'
    if is_exit:
        assert latest['guardrail_reason'] is None
        assert latest['safety_state'] is None


def selected_plan(pair='BTC/EUR',band=(None,None)):
    asset,quote=pair.split('/')
    name=f'QA {pair} dagkoop 27 nov | handmatige Paper-test'
    data=dict(setup_id=77,name=name,symbol=asset,pair=pair,quote_currency=quote,
              market_id=None if asset in {'AAPL','MSFT'} else 22,timeframe='4H',setup_type='trade',
              min_benchmark_score=band[0],max_benchmark_score=band[1])
    contract=dict(answer_type='explain',question=name,targets=[dict(setup_id=77,name=name,evidence={'symbol':asset})])
    return ({'scope':'read_active_setup','status':'completed','asset':asset,'data':data},),contract


@pytest.mark.parametrize('pair', ['BTC/EUR','ETH/USDT','AAPL/USD','SOL/EUR'])
def test_selected_score_free_setup_retains_known_facts_and_asks_specific_question(pair):
    evidence,contract=selected_plan(pair)
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert contract['targets'][0]['name'] in answer and pair in answer
    assert 'geen benchmarkscorefilter' in answer
    assert 'instapregels bespreken of een eventuele botkoppeling' in answer
    assert '61' not in answer and 'kopen' not in answer
    assert current_source_moments_supported(answer,evidence,question=contract['question'],typed_recovery=True)


@pytest.mark.parametrize('change', ['id','name','asset','pair','conflict','unavailable','multiple'])
def test_recovery_never_selects_another_plan_or_ambiguous_source(change):
    evidence,contract=selected_plan();evidence=deepcopy(evidence);contract=deepcopy(contract)
    if change=='id': evidence[0]['data']['setup_id']=88
    if change=='name': evidence[0]['data']['name']='renamed'
    if change=='asset': evidence[0]['data']['symbol']='ETH'
    if change=='pair': evidence[0]['data']['pair']='ETH/EUR'
    if change=='conflict':
        second=deepcopy(evidence[0]);second['data']['max_benchmark_score']=75;evidence+=(second,)
    if change=='unavailable':evidence[0]['status']='unavailable'
    if change=='multiple':contract['targets'].append(deepcopy(contract['targets'][0]))
    assert render_selected_setup_source_recovery(evidence,contract) is None


def test_invalid_model_source_clock_on_dated_setup_name_recovers_from_exact_read():
    evidence,contract=selected_plan();evidence+=score_evidence(pair='BTC/EUR')
    rejected='De laatst beschikbare BTC/EUR-benchmarkscore is 41,7; oudste indicatorbron 18 december 2026 om 19:10 UTC.'
    assert not current_source_moments_supported(rejected,evidence,question=contract['question'])
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text=rejected,tool_trace=({'name':'get_active_plan_and_strategy','result':{'results':list(evidence)}},),
        turn_contract=contract,uses_previous_response=False))
    result=_minimal_read_answer(message=contract['question'],prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed'
    assert contract['targets'][0]['name'] in result.text
    assert 'bronmomenten onderbouwen' in result.text
    assert '41,7' not in result.text
    assert current_source_moments_supported(result.text,evidence,question=contract['question'],typed_recovery=True)


@pytest.mark.parametrize('band', [(61,75),(0,100),(61,None)])
def test_recovery_reports_saved_band_without_inventing_eligibility(band):
    evidence,contract=selected_plan(band=band)
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert answer
    assert 'geen benchmarkscorefilter' not in answer
    assert 'voldoet' not in answer


def test_scope_choice_reads_pair_inventory_before_selecting_a_setup():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_cfo_read_context import previous
    calls=[]
    async def reads(call):
        calls.append(call)
        return {'status':'completed','results':[{'scope':'read_saved_setup_inventory','status':'completed','data':{
            'asset_filter':'BTC','quote_currency_filter':'EUR','complete':True,'setups':[
                {'setup_id':77,'name':'Daily EUR','symbol':'BTC','quote_currency':'EUR'},
                {'setup_id':78,'name':'EUR band','symbol':'BTC','quote_currency':'EUR'}]}}]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='setup-scope',model_led_coach=True)
    front.reads=reads
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',
        previous_response=previous(status='clarification_required'),locale='nl',
        conversation_context={'responses_clarification':{'reason':'coach_read_scope_choice',
            'choices':['je opgeslagen setup','het botbesluit'],
            'original_message':'Wat betekent mijn BTC/EUR-positie voor mijn plan?'}}))
    assert result.response.answer_kind=='saved_setup_collection'
    assert len(calls)==1 and calls[0].name=='get_saved_setup_inventory'
    assert calls[0].inputs=={'asset':'BTC','quote_currency':'EUR'}


def test_known_facts_do_not_present_default_setup_as_the_only_position_plan():
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    evidence,_=selected_plan()
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{'complete':True,'setups':[
        {'setup_id':77,'name':evidence[0]['data']['name'],'pair':'BTC/EUR'},
        {'setup_id':78,'name':'Andere EUR setup','pair':'BTC/EUR'}]}}
    facts=known_read_facts('Wat betekent mijn BTC/EUR-positie voor mijn plan?',evidence+(inventory,),'nl')
    assert any('2 opgeslagen setups' in fact for fact in facts)
    assert not any(fact.startswith('Opgeslagen BTC/EUR-setup:') for fact in facts)


def test_known_position_parent_uses_inventory_lineage_not_default_active_setup():
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    evidence,_=selected_plan()
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{'complete':True,'setups':[
        {'setup_id':77,'name':'Linked daily plan','pair':'BTC/EUR'},
        {'setup_id':78,'name':'Other plan','pair':'BTC/EUR'}]}}
    decision={'decision_id':9,'bot_id':31,'symbol':'BTC','is_live':False,'bot_pair_bound':True,'pair':'BTC/EUR',
              'action':'hold','decision_reason':SAVED}
    history={'scope':'read_review_history','status':'completed','data':{'latest_bot_decisions':[decision]}}
    portfolio={'scope':'read_portfolio','status':'completed','data':{'bots':[
        {'bot_id':31,'setup_id':77,'symbol':'BTC','is_live':False,'position_qty':0.1}]}}
    facts=known_read_facts('Wat betekent mijn BTC/EUR-positie voor mijn plan en het botbesluit?',
                          evidence+(inventory,history,portfolio),'nl')
    joined=' '.join(facts)
    assert 'Linked daily plan' in joined and SAVED in joined
    assert 'geen uitgevoerde order' in joined
    decision['pair']='BTC/USDT'
    facts=known_read_facts('Wat betekent mijn BTC/EUR-positie voor mijn plan en het botbesluit?',
                          evidence+(inventory,history,portfolio),'nl')
    assert not any('Volgens de opgeslagen koppeling' in fact for fact in facts)


@pytest.mark.parametrize('bad_prior', ['Niet BTC/EUR; bespreek mijn plan.', 'Bespreek mijn plan, niet BTC/EUR.', 'Ik bedoelde BTC/EUR, maar nu niet BTC/EUR.'])
def test_scope_choice_never_restores_a_negated_pair(bad_prior):
    from backend.services.finn_v2_verified_setup_reference import continued_setup_pair
    from backend.tests.test_finn_cfo_read_context import previous
    prior=previous(status='clarification_required');prior['user_message']=bad_prior
    assert continued_setup_pair('je opgeslagen setup',prior,owner_id=7) is None


@pytest.mark.parametrize('mismatch', ['symbol','symbol_pair','pair','market','empty_inventory','missing_parent','filter','count'])
def test_optional_parent_fact_refuses_conflicting_position_and_inventory(mismatch):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    row={'setup_id':77,'name':'Linked daily plan','pair':'BTC/EUR','symbol':'BTC','market_id':22}
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'setups':[row],'asset_filter':'BTC','quote_currency_filter':'EUR','setup_count':1}}
    decision={'decision_id':9,'bot_id':31,'symbol':'BTC','is_live':False,'bot_pair_bound':True,
              'pair':'BTC/EUR','action':'hold','decision_reason':SAVED}
    history={'scope':'read_review_history','status':'completed','data':{'latest_bot_decisions':[decision]}}
    bot={'bot_id':31,'setup_id':77,'symbol':'BTC','is_live':False,'position_qty':0.1}
    portfolio={'scope':'read_portfolio','status':'completed','data':{'bots':[bot]}}
    evidence=(inventory,history,portfolio)
    if mismatch=='symbol':bot['symbol']='ETH'
    if mismatch=='symbol_pair':bot['symbol']='BTC/USDT'
    if mismatch=='pair':bot['pair']='BTC/USDT'
    if mismatch=='market':bot['market_id']=999
    if mismatch=='filter':inventory['data']['quote_currency_filter']='USDT'
    if mismatch=='count':inventory['data']['setup_count']=9
    if mismatch in {'empty_inventory','missing_parent'}:
        second=deepcopy(inventory);second['data']['setups']=[]
        if mismatch=='missing_parent':second['data']['setups']=[dict(row,setup_id=88)]
        evidence+=(second,)
    facts=known_read_facts('Wat betekent mijn BTC/EUR-positie voor mijn plan en het botbesluit?',evidence,'nl')
    assert not any('Volgens de opgeslagen koppeling' in fact for fact in facts)


@pytest.mark.parametrize('message', ['Niet BTC/EUR; bespreek mijn plan.', 'BTC/EUR? Nee, niet BTC/EUR; bespreek mijn plan.'])
def test_known_facts_do_not_anchor_on_negated_pair(message):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    evidence,_=selected_plan()
    assert known_read_facts(message,evidence,'nl')==[]


def profile_plan_sources():
    evidence,contract=selected_plan(pair='SOL/EUR',band=(90,100))
    contract['question']='Waarom past dat bij mijn voorzichtige handelsstijl?'
    row=evidence[0]['data']
    return ({'scope':'read_saved_setup_inventory','status':'completed','data':{
                'complete':True,'setups':[row],'asset_filter':'SOL','quote_currency_filter':'EUR'}},
            {'scope':'read_profile','status':'completed','data':{'has_profile':True,'trader_profile':{
                'trader_types':['swing_trader'],'risk_profiles':['conservative'],'investment_goals':['wealth_building']}}}),contract


def test_style_followup_recovers_fresh_profile_and_selected_plan_without_price_claim():
    from backend.services.finn_v2_guided_read_scope import render_profile_plan_source_recovery
    evidence,contract=profile_plan_sources()
    answer=render_profile_plan_source_recovery(evidence,contract)
    assert contract['targets'][0]['name'] in answer
    assert 'conservatief' in answer and '90–100' in answer
    assert 'opnieuw' in answer and answer.endswith('?')
    assert '€' not in answer and 'stop' not in answer


@pytest.mark.parametrize('bad', ['foreign_target','missing_profile','conflicting_inventory','non_profile_question','bad_profile'])
def test_style_recovery_requires_current_coherent_profile_and_exact_plan(bad):
    from backend.services.finn_v2_guided_read_scope import render_profile_plan_source_recovery
    evidence,contract=profile_plan_sources();evidence=deepcopy(evidence)
    if bad=='foreign_target':contract['targets'][0]['setup_id']=999
    if bad=='missing_profile':evidence[1]['status']='unavailable'
    if bad=='conflicting_inventory':
        other=deepcopy(evidence[0]);other['data']['setups']=[];evidence+=(other,)
    if bad=='non_profile_question':contract['question']='Koop nu SOL'
    if bad=='bad_profile':evidence[1]['data']['trader_profile']=[]
    assert render_profile_plan_source_recovery(evidence,contract) is None


def test_style_followup_with_unconfirmed_price_unit_keeps_known_profile_plan_answer():
    evidence,contract=profile_plan_sources()
    evidence+=({'scope':'read_linked_strategy','status':'completed','data':{
        'setup_id':77,'strategy_id':4,'entry':100,'stop_loss':70,'price_currency_status':'unconfirmed'}},)
    rejected='Dat past bij je stijl. Entry €100 en stop-loss €70 staan in je strategie.'
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
    assert not FinnResponsesAnswerVerifier._price_relation_claim_supported(rejected,evidence)
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(text=rejected,
        tool_trace=({'name':'get_personal_coaching_context','result':{'results':list(evidence)}},),
        turn_contract=contract,uses_previous_response=False))
    answer=_minimal_read_answer(message=contract['question'],prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.status=='completed', (answer.reason,answer.text)
    assert 'conservatief' in answer.text and '90–100' in answer.text
    assert '€100' not in answer.text and '€70' not in answer.text


@pytest.mark.parametrize('question', ['Waarom past dat bij mijn handelsstijl, niet SOL/EUR?', 'Waarom past mijn BTC/EUR-plan bij mijn handelsstijl?'])
def test_style_recovery_does_not_restore_excluded_or_changed_instrument(question):
    from backend.services.finn_v2_guided_read_scope import render_profile_plan_source_recovery
    evidence,contract=profile_plan_sources();contract['question']=question
    assert render_profile_plan_source_recovery(evidence,contract) is None


@pytest.mark.parametrize('field,value', [('asset_filter','BTC'),('quote_currency_filter','USDT'),('setup_count',7)])
def test_style_recovery_rejects_inventory_header_conflict(field,value):
    from backend.services.finn_v2_guided_read_scope import render_profile_plan_source_recovery
    evidence,contract=profile_plan_sources();evidence[0]['data'][field]=value
    assert render_profile_plan_source_recovery(evidence,contract) is None


def test_source_clock_rejection_uses_shared_read_contract_for_a_directed_choice():
    from backend.services.finn_v2_run_service import _guided_read_recovery
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    rows=[{'scope':'read_profile','status':'completed','data':{'has_profile':True}},
          {'scope':'read_portfolio','status':'completed','data':{'paper_asset_positions':[
              {'asset':'BTC','position_qty':0.1,'position_value_eur':8.0,'bot_count':2}]}}]
    contract={'evidence_fields':[{'scope':'read_profile'},{'scope':'read_portfolio'}]}
    prepared=SimpleNamespace(locale='nl',response=SimpleNamespace(answer_kind='free_text',turn_contract=contract,
        tool_trace=({'result':{'results':rows}},)))
    rejected=FinnResponsesVerifiedAnswer('unavailable','Ik kan de bronmomenten niet verifiëren.',
                                       'source_moment_conflicts_with_source',tuple(rows))
    answer=_guided_read_recovery(message='Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?',
                                prepared=prepared,answer=rejected)
    assert answer.status=='clarification_required'
    assert '0,1 BTC' in answer.text and '€8,00' in answer.text
    assert answer.text.endswith('?')
    assert 'koop' not in answer.text.lower()


def test_shared_read_recovery_does_not_convert_execution_or_policy_denial():
    from backend.services.finn_v2_run_service import _guided_read_recovery
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    rows=[{'scope':'read_portfolio','status':'completed','data':{'environment':'paper'}}]
    prepared=SimpleNamespace(locale='nl',response=SimpleNamespace(answer_kind='free_text',
        turn_contract={'evidence_fields':[{'scope':'read_portfolio'}]},tool_trace=({'result':{'results':rows}},)))
    denied=FinnResponsesVerifiedAnswer('unavailable','Denied','owner_mismatch',tuple(rows))
    assert _guided_read_recovery(message='Wat staat in mijn portfolio?',prepared=prepared,answer=denied) is denied
    rejected=FinnResponsesVerifiedAnswer('unavailable','No source','source_moment_conflicts_with_source',tuple(rows))
    assert _guided_read_recovery(message='Koop nu €10 BTC voor mij',prepared=prepared,answer=rejected) is rejected


@pytest.mark.parametrize('word,symbol', [('Bitcoinpositie','BTC'),('Solanapositie','SOL'),('ETH-positie','ETH'),('Apple-positie','AAPL')])
def test_ambiguous_pair_scope_choice_reads_inventory_without_guessing_a_quote(word,symbol):
    from backend.services.finn_v2_guided_read_scope import narrowed_read_question
    original=f'Mijn {word} staat rood en ik heb meerdere plannen. Wat doe ik?'
    assert narrowed_read_question(original,'read_active_setup','nl')==f'Welke opgeslagen setups heb ik voor {symbol}? Lees alleen.'
    assert narrowed_read_question(original,'read_asset_scores','nl') is None


def test_source_recovery_never_reintroduces_a_rejected_score_clock():
    from backend.services.finn_v2_run_service import _guided_read_recovery
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    rows=score_evidence(pair='BTC/EUR',oldest='2099-12-18T19:00:00+00:00')
    prepared=SimpleNamespace(locale='nl',response=SimpleNamespace(answer_kind='free_text',
        turn_contract={'evidence_fields':[{'scope':'read_asset_scores'}]},
        tool_trace=({'result':{'results':list(rows)}},)))
    rejected=FinnResponsesVerifiedAnswer('unavailable','bad source','source_moment_conflicts_with_source',rows)
    answer=_guided_read_recovery(message='Wat zegt mijn BTC/EUR-score voor mijn plan? Lees alleen.',prepared=prepared,answer=rejected)
    assert answer.status=='clarification_required'
    assert '2099' not in answer.text and '41.7' not in answer.text and '41,7' not in answer.text
    assert answer.clarification['choices']==['de score']


def test_asset_only_setup_choice_never_replaces_an_explicit_unsupported_quote():
    from backend.services.finn_v2_guided_read_scope import narrowed_read_question
    assert narrowed_read_question('Wat betekent mijn BTC/USDC-positie voor mijn plannen?', 'read_active_setup', 'nl') is None


@pytest.mark.parametrize("prior_pair", [None, "BTC/EUR", "BTC/USDT"])
def test_offered_asset_only_setup_choice_dispatches_plural_owner_inventory(prior_pair):
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_cfo_read_context import previous
    calls=[]
    async def reads(call):
        calls.append(call)
        return {'status':'completed','results':[{'scope':'read_saved_setup_inventory','status':'completed','data':{
            'asset_filter':'BTC','quote_currency_filter':None,'complete':True,'setups':[
                {'setup_id':77,'name':'EUR plan','symbol':'BTC','quote_currency':'EUR','pair':'BTC/EUR'},
                {'setup_id':78,'name':'USDT plan','symbol':'BTC','quote_currency':'USDT','pair':'BTC/USDT'}]}}]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='asset-inventory',model_led_coach=True)
    front.reads=reads
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',locale='nl',
        previous_response=previous(prior_pair, status='clarification_required') if prior_pair else None,
        conversation_context={'responses_clarification':{'reason':'coach_read_scope_choice',
            'choices':['je opgeslagen setup','je portefeuille'],
            'original_message':'Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat doe ik?'}}))
    assert result.response.answer_kind=='saved_setup_collection'
    assert len(calls)==1 and calls[0].name=='get_saved_setup_inventory'
    assert calls[0].inputs=={'asset':'BTC'}
    assert calls[0].read_tools==('read_saved_setup_inventory',)
    rows=result.response.tool_trace[0]['result']['results'][0]['data']['setups']
    assert {row['pair'] for row in rows}=={'BTC/EUR','BTC/USDT'}
