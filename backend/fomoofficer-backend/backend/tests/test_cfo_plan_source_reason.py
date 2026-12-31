"""Public regressions from the owner-visible 830a live QA handoff."""
import asyncio
from copy import deepcopy
from datetime import datetime, timedelta, timezone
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


@pytest.mark.parametrize('status,is_exit,age_hours,expected_state', [
    ('no_proposal',False,0,'no_proposal'),
    ('no_proposal',False,48,'stale'),
    ('skipped',False,0,None),('executed',True,0,None),
])
def test_bot_status_separates_saved_cause_from_guardrail_outcome(status,is_exit,age_hours,expected_state):
    decision_ts = datetime.now(timezone.utc) - timedelta(hours=age_hours)
    class Decisions:
        async def get_latest_bot_decision(self, user_id, bot_id):
            assert (user_id,bot_id)==(17,130)
            return dict(id=901,bot_id=130,setup_id=41,strategy_id=42,market_id=43,
                        saved_environment='paper',action='sell' if is_exit else 'hold',
                        status='planned' if status=='no_proposal' else status,decision_kind='paper_exit' if is_exit else 'assessment',
                        decision_ts=decision_ts,
                        scores_json={'guardrails_result': {'allowed': False, 'original_amount_eur': 0, 'adjusted_amount_eur': 0, 'reason': 'Er is voor deze beslissing geen koopvoorstel.'}} if status=='no_proposal' else {},reason_json=[SAVED])
    adapter=BotToolAdapter();adapter.repository=Decisions();adapter.bot_service=BotService(object())
    latest=asyncio.run(adapter.execute_status(user_id=17,bot={'id':130,'setup_id':41,'strategy_id':42,'market_id':43,'is_live':False}))['data'].latest_decision
    assert latest['decision_reason']==latest['reason']==SAVED
    if status=='no_proposal':
        assert latest['guardrail_reason']=='Er is voor deze beslissing geen koopvoorstel.'
        assert latest['safety_state']==expected_state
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
    assert 'bronmomenten onderbouwen' not in result.text
    assert '41,7' in result.text and '2026-12-17 01:00:00 CET' in result.text
    assert '19:10 UTC' not in result.text
    assert 'geen benchmarkscorefilter' in result.text
    assert current_source_moments_supported(result.text,evidence,question=contract['question'],typed_recovery=True)


@pytest.mark.parametrize('band', [(61,75),(0,100),(61,None)])
def test_recovery_reports_saved_band_without_inventing_eligibility(band):
    evidence,contract=selected_plan(band=band)
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert answer
    assert 'geen benchmarkscorefilter' not in answer
    assert 'voldoet' not in answer


def test_scope_choice_reads_pair_inventory_before_selecting_a_setup():
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_cfo_read_context import previous
    calls=[]
    async def reads(call):
        calls.append(call)
        return {'status':'completed','results':[{'scope':'read_saved_setup_inventory','status':'completed','data':{
            'asset_filter':'BTC','quote_currency_filter':'EUR','complete':True,'setups':[
                {'setup_id':77,'name':'Daily EUR','symbol':'BTC','quote_currency':'EUR'},
                {'setup_id':78,'name':'EUR band','symbol':'BTC','quote_currency':'EUR'}]}}]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='setup-scope',model_led_coach=False)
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
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.tests.test_finn_cfo_read_context import previous
    calls=[]
    async def reads(call):
        calls.append(call)
        return {'status':'completed','results':[{'scope':'read_saved_setup_inventory','status':'completed','data':{
            'asset_filter':'BTC','quote_currency_filter':None,'complete':True,'setups':[
                {'setup_id':77,'name':'EUR plan','symbol':'BTC','quote_currency':'EUR','pair':'BTC/EUR'},
                {'setup_id':78,'name':'USDT plan','symbol':'BTC','quote_currency':'USDT','pair':'BTC/USDT'}]}}]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='asset-inventory',model_led_coach=False)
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


@pytest.mark.parametrize('question,expected', [
    ('Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?',('BTC','EUR')),
    ('Ik bedoel BTC/USDT, niet BTC/EUR. Wat zegt mijn plan?',('BTC','USDT')),
    ('Niet BTC/EUR, bespreek mijn plan.',None),
])
def test_personal_plan_pair_selects_positive_instrument_after_explicit_correction(question,expected):
    from backend.services.finn_v2_responses_front_door import _explicit_personal_plan_pair
    assert _explicit_personal_plan_pair(question)==expected


def test_ambiguous_plan_source_recovery_asks_which_real_setup_instead_of_which_abstract_source():
    from backend.services.finn_v2_guided_read_scope import render_setup_inventory_source_question
    a,contract=selected_plan();first=a[0]['data']
    second=dict(first,setup_id=78,name='Quality BTC USDT rustig plan',pair='BTC/USDT',quote_currency='USDT',market_id=23)
    contract['question']='Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat doe ik?'
    contract['targets'].append({'setup_id':78,'name':second['name'],'evidence':{'symbol':'BTC'}})
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'asset_filter':'BTC','quote_currency_filter':None,'setup_count':2,'setups':[first,second]}}
    text=render_setup_inventory_source_question((inventory,),contract)
    assert first['name'] in text and second['name'] in text
    assert '(BTC/EUR)' in text and '(BTC/USDT)' in text
    assert 'Welke setup' in text and 'instap- en risicoregels' in text
    bad=deepcopy(inventory);bad['data']['setups']=[first]
    assert render_setup_inventory_source_question((inventory,bad),contract) is None


def test_ambiguous_inventory_recovery_ignores_default_active_selection_but_not_explicit_other_name():
    from backend.services.finn_v2_guided_read_scope import render_setup_inventory_source_question
    a,contract=selected_plan();first=a[0]['data']
    second=dict(first,setup_id=78,name='Quality BTC USDT rustig plan',pair='BTC/USDT',quote_currency='USDT',market_id=23)
    contract['question']='Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat doe ik?'
    contract['targets'].append({'setup_id':78,'name':second['name'],'evidence':{'symbol':'BTC'}})
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'asset_filter':'BTC','quote_currency_filter':None,'setup_count':2,'setups':[first,second]}}
    assert render_setup_inventory_source_question((a[0],inventory),contract)
    third=dict(first,setup_id=79,name='Mijn derde Bitcoin groeiplan')
    inventory['data']['setups'].append(third);inventory['data']['setup_count']=3
    contract['question']='Bespreek Mijn derde Bitcoin groeiplan voor mijn Bitcoinpositie.'
    assert render_setup_inventory_source_question((a[0],inventory),contract) is None


@pytest.mark.parametrize('other_environment', ['live','paper'])
def test_paper_value_clock_is_not_borrowed_from_another_portfolio_source(other_environment):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    paper={'scope':'read_portfolio','status':'completed','data':{'environment':'paper',
        'read_at':'2026-12-18T10:00:00+00:00','valuation_as_of':'2026-12-18T09:00:00+00:00',
        'paper_asset_positions':[{'asset':'BTC','position_qty':0.1,'position_value_eur':8,'bot_count':1}]}}
    other={'scope':'read_portfolio','status':'completed','data':{'environment':other_environment,
        'read_at':'2026-12-18T19:00:00+00:00','valuation_as_of':'2026-12-18T18:00:00+00:00',
        'paper_asset_positions':[{'asset':'ETH','position_qty':2,'position_value_eur':500,'bot_count':1}]}}
    text=' '.join(known_read_facts('Wat zegt mijn BTC/EUR-positie?',(paper,other),'nl','Europe/Amsterdam'))
    assert '€8,00' in text and '2026-12-18 11:00:00 CET' in text
    assert '2026-12-18 10:00:00 CET' in text
    assert '20:00' not in text and '19:00' not in text


def test_paper_source_times_remain_unknown_when_equivalent_reads_disagree_on_clock():
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    first={'scope':'read_portfolio','status':'completed','data':{'environment':'paper',
        'read_at':'2026-12-18T10:00:00+00:00','valuation_as_of':'2026-12-18T09:00:00+00:00',
        'paper_asset_positions':[{'asset':'BTC','position_qty':0.1,'position_value_eur':8,'bot_count':1}]}}
    second=deepcopy(first);second['data']['read_at']='2026-12-18T19:00:00+00:00'
    text=' '.join(known_read_facts('Wat zegt mijn BTC/EUR-positie?',(first,second),'nl','Europe/Amsterdam'))
    assert '€8,00' in text
    assert 'uitgelezen op' not in text and 'waardering op' not in text


def test_oldest_source_alias_cannot_be_washed_by_appending_a_correct_clock():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    rows=score_evidence(pair='BTC/EUR')
    bad='De BTC/EUR-benchmarkscore is 41,7. De oudste onderliggende meting was 18 december 2026 om 19:10 UTC.'
    assert complete_score_source_moments(bad,rows,'Europe/Amsterdam',question='Wat zegt mijn BTC/EUR-plan?')==bad
    with_correct=bad+' De oudste indicatorbron is van 17 december 2026 om 01:00 CET.'
    assert not current_source_moments_supported(with_correct,rows)


def test_source_only_ambiguity_can_use_complete_owner_inventory_without_a_model_target():
    from backend.services.finn_v2_guided_read_scope import render_setup_inventory_source_question
    a,contract=selected_plan();first=a[0]['data']
    second=dict(first,setup_id=78,name='Quality BTC USDT rustig plan',pair='BTC/USDT',quote_currency='USDT',market_id=23)
    contract['targets']=[]
    contract['question']='Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat doe ik?'
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'asset_filter':None,'quote_currency_filter':None,'setup_count':2,'setups':[first,second]}}
    assert render_setup_inventory_source_question((a[0],inventory),contract)
    contract['question']='Maak een nieuw plan voor mijn Bitcoinpositie.'
    assert render_setup_inventory_source_question((a[0],inventory),contract) is None
    contract['question']='Wat betekent mijn BTC-bot voor mijn Bitcoinpositie?'
    assert render_setup_inventory_source_question((a[0],inventory),contract) is None


@pytest.mark.parametrize('target_count', [0,1])
def test_model_target_is_not_user_selection_and_portfolio_only_does_not_redirect(target_count):
    from backend.services.finn_v2_guided_read_scope import render_setup_inventory_source_question
    a,contract=selected_plan();first=a[0]['data']
    second=dict(first,setup_id=78,name='Quality BTC USDT rustig plan',pair='BTC/USDT',quote_currency='USDT',market_id=23)
    contract['targets']=contract['targets'][:target_count]
    contract['question']='Mijn Bitcoinpositie en meerdere plannen: wat controleer ik?'
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'setups':[first,second]}}
    text=render_setup_inventory_source_question((a[0],inventory),contract)
    assert first['name'] in text and second['name'] in text
    contract['question']='Hoe staat mijn Bitcoinpositie ervoor?'
    assert render_setup_inventory_source_question((a[0],inventory),contract) is None


@pytest.mark.parametrize('bad', [None,'other_pair','other_quote','other_market','other_parent','inconsistent','multiple'])
def test_inventory_choice_uses_only_proven_current_position_parent(bad):
    from backend.services.finn_v2_guided_read_scope import render_setup_inventory_source_question
    a,contract=selected_plan(band=(90,100));first=a[0]['data']
    second=dict(first,setup_id=78,name='Quality BTC USDT rustig plan',pair='BTC/USDT',quote_currency='USDT',market_id=23)
    contract['question']='Mijn Bitcoinpositie en meerdere plannen: wat controleer ik?'
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{'complete':True,'setups':[first,second]}}
    bot=dict(bot_id=23,setup_id=77,is_live=False,symbol='BTC',position_qty=0.1,pair='BTC/EUR',quote_currency='EUR',market_id=22)
    if bad=='other_pair':bot['symbol']='BTC/USDT'
    if bad=='other_quote':bot['quote_currency']='USDT'
    if bad=='other_market':bot['market_id']=23
    if bad=='other_parent':bot['setup_id']=79
    portfolio={'scope':'read_portfolio','status':'completed','data':{'environment':'paper','bots':[bot]}}
    rows=(inventory,portfolio)
    if bad=='inconsistent':
        other=deepcopy(portfolio);other['data']['bots'][0]['position_qty']=0.2;rows+=(other,)
    if bad=='multiple':portfolio['data']['bots'].append(dict(bot,bot_id=24))
    text=render_setup_inventory_source_question(rows,contract)
    if bad is None:
        assert 'via bot 23 gekoppeld' in text and 'scoreband 90–100' in text
        assert 'aankoop-paar van een eerdere order niet' in text
    else:assert 'via bot 23 gekoppeld' not in text
    assert 'Welke setup' in text


@pytest.mark.parametrize('clock,expected', [('00:00 UTC',True),('01:00 CET',True),('01:00 UTC',False)])
def test_correct_oldest_tail_cannot_hide_wrong_component_observation_zone(clock,expected):
    rows=score_evidence(pair='BTC/EUR')
    rows[0]['data']['indicator_evidence']={'macro':{'dxy':{'score':20,'source_observed_at':'2026-12-17T00:00:00+00:00'}}}
    text=f'De BTC/EUR-benchmarkscore is 41,7. Macro is gemeten op 17 december 2026 om {clock}. De oudste indicatorbron is van 17 december 2026 om 01:00 CET.'
    assert current_source_moments_supported(text,rows) is expected


@pytest.mark.parametrize('component', ['macro','markt','technische bronnen'])
def test_component_observation_cannot_borrow_another_components_clock(component):
    rows=score_evidence(pair='BTC/EUR')
    rows[0]['data']['indicator_evidence']={
        'macro':{'monthly':{'score':20,'source_observed_at':'2026-12-17T00:00:00+00:00'}},
        'market':{'price':{'score':30,'source_observed_at':'2026-12-18T18:00:00+00:00'}},
        'technical':{'rsi':{'score':40,'source_observed_at':'2026-12-18T17:00:00+00:00'}}}
    wrong='17:00 UTC' if component=='macro' else '00:00 UTC'
    day='18' if component=='macro' else '17'
    text=f'De BTC/EUR-benchmarkscore is 41,7. De {component} is gemeten op {day} december 2026 om {wrong}. De oudste indicatorbron is van 17 december 2026 om 01:00 CET.'
    assert not current_source_moments_supported(text,rows)


def test_generic_score_observation_is_not_one_components_clock():
    rows=score_evidence(pair='BTC/EUR')
    rows[0]['data']['indicator_evidence']={
        'macro':{'monthly':{'score':20,'source_observed_at':'2026-12-17T00:00:00+00:00'}},
        'market':{'price':{'score':30,'source_observed_at':'2026-12-18T18:00:00+00:00'}}}
    text='De BTC/EUR-benchmarkscore is 41,7. Die score is gemeten op 18 december 2026 om 18:00 UTC. De oudste indicatorbron is van 17 december 2026 om 01:00 CET.'
    assert not current_source_moments_supported(text,rows)


def test_setup_only_fallback_retains_oldest_source_when_comparing_a_read_score():
    from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
    a,contract=selected_plan(band=(90,100));e=a+score_evidence(pair='BTC/EUR')
    text=render_coach_source_fallback(asset='BTC',topics=('setup',),evidence=e,
        question='Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?',user_time_zone='Europe/Amsterdam')
    assert '41,7' in text and '2026-12-17 01:00:00 CET' in text
    assert current_source_moments_supported(text,e)


@pytest.mark.parametrize('pair', ['BTC/EUR','ETH/USDT','SOL/EUR','AAPL/USD','MSFT/USD'])
@pytest.mark.parametrize('explicit_stock_pair', [False,True])
def test_selected_recovery_uses_attested_exact_score_instead_of_denial(pair,explicit_stock_pair):
    evidence,contract=selected_plan(pair); score=deepcopy(score_evidence(pair=pair))
    if pair.split('/')[0] not in {'AAPL','MSFT'}:
        evidence[0]['data']['market_id']=score[0]['data']['market_id']
    if pair.split('/')[0] in {'AAPL','MSFT'}:
        score[0]['data']['market_id']=None
        if not explicit_stock_pair:score[0]['data']['pair']=None
    evidence+=score
    answer=render_selected_setup_source_recovery(evidence,contract,user_time_zone='Europe/Amsterdam')
    assert contract['targets'][0]['name'] in answer and pair in answer
    assert '41,7' in answer and '2026-12-17 01:00:00 CET' in answer
    assert 'bronmomenten onderbouwen' not in answer
    assert 'geen benchmarkscorefilter' in answer
    assert current_source_moments_supported(answer,evidence,question=contract['question'],typed_recovery=True)


@pytest.mark.parametrize('bad', ['absent','unavailable','unattested','clock','quote','market'])
def test_selected_recovery_does_not_invent_a_missing_or_conflicting_score(bad):
    evidence,contract=selected_plan();scores=deepcopy(score_evidence(pair='BTC/EUR'))
    if bad=='unavailable':scores[0]['status']='unavailable'
    if bad=='unattested':scores[0]['score_temporality']['policy_status']='unavailable'
    if bad=='clock':scores[0]['score_temporality']['source_clock_valid']=False
    if bad=='quote':scores[0]['data']['pair']='BTC/USDT';scores[0]['data']['quote_currency']='USDT'
    if bad=='market':scores[0]['data']['market_id']=999
    if bad!='absent':evidence+=scores
    answer=render_selected_setup_source_recovery(evidence,contract,user_time_zone='Europe/Amsterdam')
    assert contract['targets'][0]['name'] in answer
    assert '41,7' not in answer and 'bronmomenten onderbouwen' in answer


def selected_recovery_linked_fixture():
    evidence,contract=selected_plan();evidence[0]['data'].update(setup_type='dca',dca_frequency='daily')
    strategy={'scope':'read_linked_strategy','status':'completed','data':dict(
        setup_id=77,strategy_id=12,name='Linked strategy',symbol='BTC',pair='BTC/EUR',
        quote_currency='EUR',market_id=22,execution_mode='fixed',base_amount=10,
        currency='EUR',price_currency_status='unconfirmed')}
    bot={'scope':'read_linked_bot','status':'completed','data':dict(
        setup_id=77,strategy_id=12,bot_id=31,symbol='BTC',pair='BTC/EUR',quote_currency='EUR',
        market_id=22,is_live=False,is_active=False,operational_status='paused',mode='manual')}
    return evidence+score_evidence(pair='BTC/EUR')+(strategy,bot),contract


def test_selected_recovery_preserves_dca_amount_and_exact_paused_paper_link():
    evidence,contract=selected_recovery_linked_fixture()
    answer=render_selected_setup_source_recovery(evidence,contract,user_time_zone='Europe/Amsterdam')
    assert 'dagelijks' in answer and '10 EUR' in answer
    assert 'Paper-bot staat gepauzeerd in handmatige modus' in answer
    assert 'valuta van de opgeslagen prijsniveaus is niet bevestigd' in answer
    assert '41,7' in answer and 'geen benchmarkscorefilter' in answer
    assert current_source_moments_supported(answer,evidence,question=contract['question'],typed_recovery=True)


@pytest.mark.parametrize('bad', ['parent','strategy','bool_market','quote','live','state'])
def test_selected_recovery_never_invents_a_bot_parent_or_state(bad):
    evidence,contract=selected_recovery_linked_fixture();bot=evidence[-1]['data']
    if bad=='parent':bot['setup_id']=78
    if bad=='strategy':bot['strategy_id']=True
    if bad=='bool_market':bot['market_id']=True;evidence[0]['data']['market_id']=1;evidence[1]['data']['market_id']=1;evidence[-2]['data']['market_id']=1
    if bad=='quote':bot['quote_currency']='USDT'
    if bad=='live':bot['is_live']=True
    if bad=='state':bot['is_active']=True
    answer=render_selected_setup_source_recovery(evidence,contract,user_time_zone='Europe/Amsterdam')
    assert 'Paper-bot staat gepauzeerd' not in answer


def test_selected_recovery_runs_price_and_turn_contract_checks(monkeypatch):
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
    evidence,contract=selected_recovery_linked_fixture()
    monkeypatch.setattr(FinnResponsesAnswerVerifier,'_price_relation_claim_supported',staticmethod(lambda *_:False))
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '41,7' not in answer


@pytest.mark.parametrize('question', ['Wat was de score gisteren?','Wat was de score op 7 december?', 'Hoe stond de score toen?'])
def test_selected_recovery_never_substitutes_current_read_for_historical_question(question):
    evidence,contract=selected_recovery_linked_fixture();contract['question']=question
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '41,7' not in answer and 'bronmomenten onderbouwen' in answer


@pytest.mark.parametrize('check', ['entity','profile','turn'])
def test_selected_recovery_requires_all_postrender_guards(monkeypatch,check):
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
    import backend.services.finn_v2_turn_contract as tc
    evidence,contract=selected_recovery_linked_fixture()
    if check=='turn':monkeypatch.setattr(tc,'turn_contract_gap',lambda *a,**k:'missing_required_fact')
    else:
        method={'entity':'_saved_entity_type_supported','profile':'_profile_presence_claim_supported'}[check]
        monkeypatch.setattr(FinnResponsesAnswerVerifier,method,staticmethod(lambda *a,**k:False))
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '41,7' not in answer


@pytest.mark.parametrize('bad_quote', [None,'EUR','USDT'])
def test_stock_score_without_pair_still_requires_exact_catalog_quote(bad_quote):
    evidence,contract=selected_plan('AAPL/USD');scores=deepcopy(score_evidence(pair='AAPL/USD'))
    scores[0]['data'].update(pair=None,market_id=None,quote_currency=bad_quote)
    answer=render_selected_setup_source_recovery(evidence+scores,contract)
    assert '41,7' not in answer


def test_selected_recovery_requires_temporal_attestation_not_just_raw_source_status():
    evidence,contract=selected_recovery_linked_fixture();del evidence[1]['score_temporality']
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '41,7' not in answer and '10 EUR' not in answer
    assert 'bronmomenten onderbouwen' in answer


@pytest.mark.parametrize('bad', ['pair','market','quote','symbol'])
def test_selected_recovery_omits_strategy_facts_from_another_instrument(bad):
    evidence,contract=selected_recovery_linked_fixture();strategy=evidence[-2]['data']
    strategy['name']='Conflicting sibling strategy'
    if bad=='pair':strategy['pair']='BTC/USDT'
    if bad=='market':strategy['market_id']=999
    if bad=='quote':strategy['quote_currency']='USDT'
    if bad=='symbol':strategy['symbol']='ETH'
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '10 EUR' not in answer
    assert 'Conflicting sibling strategy' not in answer
    assert 'valuta van de opgeslagen prijsniveaus is niet bevestigd' not in answer
    assert 'Paper-bot staat gepauzeerd' not in answer


@pytest.mark.parametrize('label', ['27 november','27nov','27-11','2026-12-17','gisteren'])
def test_pure_temporal_setup_label_does_not_make_a_current_score_question(label):
    evidence,contract=selected_recovery_linked_fixture(); evidence[0]['data']['name']=label
    contract['targets'][0]['name']=contract['question']=label
    answer=render_selected_setup_source_recovery(evidence,contract)
    assert '41,7' not in answer


def continued_single_setup_fixture(pair='AAPL/USD'):
    evidence,contract=selected_plan(pair);row=evidence[0]['data'];scores=deepcopy(score_evidence(pair=pair))
    scores[0]['data']['market_id']=row['market_id']
    inventory={'scope':'read_saved_setup_inventory','status':'completed','data':{
        'complete':True,'setup_count':1,'asset_filter':row['symbol'],'quote_currency_filter':row['quote_currency'],
        'timeframe_filter':None,'setups':[deepcopy(row)]}}
    previous={'owner_user_id':7,'read_focus_is_immediate':True,'terminal_status':'completed',
        'user_message':f'Wat betekent mijn {pair}-plan? Lees alleen.',
        'tool_trace':({'result':{'results':[evidence[0]]}},)}
    return inventory,{'status':'completed','results':list(evidence+scores)},previous


@pytest.mark.parametrize('pair', ['BTC/EUR','ETH/USDT','AAPL/USD'])
def test_singular_scope_re_reads_the_only_exact_owner_setup_and_keeps_followup(pair):
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor,_coaching_plan_for_question
    from backend.services.finn_v2_verified_setup_reference import verified_selected_setup
    inventory,detail,previous=continued_single_setup_fixture(pair);calls=[]
    async def reads(call):
        calls.append(call)
        return {'status':'completed','results':[inventory]} if len(calls)==1 else detail
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='single-plan',model_led_coach=False)
    front.reads=reads
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',previous_response=previous,locale='nl',workspace_hints={'time_zone':'Europe/Amsterdam'}))
    assert [c.name for c in calls]==['get_saved_setup_inventory','get_active_plan_and_strategy']
    assert calls[1].inputs=={'setup_id':77,'asset':pair.split('/')[0],'quote_currency':pair.split('/')[1]}
    assert all(c.operation_id is None for c in calls)
    assert result.response.answer_kind=='selected_setup_read' and pair in result.response.text
    verified=_minimal_read_answer(message='je opgeslagen setup',prepared=result,user_time_zone='Europe/Amsterdam')
    assert verified.status=='completed' and '41,7' in verified.text
    assert '41,7' in result.response.text and '2026-12-17 01:00:00 CET' in result.response.text
    view={'owner_user_id':7,'read_focus_is_immediate':True,'terminal_status':'completed',
          'terminal_kind':result.response.answer_kind,'user_message':'je opgeslagen setup',
          'answer':result.response.text,'tool_trace':result.response.tool_trace,'turn_contract':result.response.turn_contract}
    assert verified_selected_setup(view)==(77,inventory['data']['setups'][0]['name'])
    plan=_coaching_plan_for_question('Is die score nu een actuele meting en voldoe ik daarmee aan mijn koopzone?',
                                   view,named_asset_count=0,read_only=True,owner_id=7)
    assert plan and {'setup','score'}<=set(plan.topics)
    assert {'read_active_setup','read_asset_scores'}<=set(plan.read_tools)
    assert plan.personal_plan_advice is True
    assert _coaching_plan_for_question('Is die score nu een actuele meting en voldoe ik daarmee aan mijn koopzone?',
                                   view,named_asset_count=0,read_only=False,owner_id=7) is None


@pytest.mark.parametrize('bad', ['multiple','partial','count','filter','timeframe','symbol','market','bool_id'])
def test_single_scope_never_selects_from_partial_or_conflicting_inventory(bad):
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    inventory,detail,previous=continued_single_setup_fixture();data=inventory['data'];calls=[]
    if bad=='multiple':data['setups'].append(deepcopy(data['setups'][0]));data['setup_count']=2
    if bad=='partial':data['complete']=False
    if bad=='count':data['setup_count']=True
    if bad=='filter':data['quote_currency_filter']='EUR'
    if bad=='timeframe':data['timeframe_filter']='4H'
    if bad=='symbol':data['setups'][0]['symbol']='MSFT'
    if bad=='market':data['setups'][0]['market_id']=999
    if bad=='bool_id':data['setups'][0]['setup_id']=True
    async def reads(call):calls.append(call);return {'status':'completed','results':[inventory]}
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='single-negative',model_led_coach=False);front.reads=reads
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',previous_response=previous,locale='nl'))
    assert len(calls)==1 and result.response.answer_kind=='saved_setup_collection'


@pytest.mark.parametrize('field,value', [('name','Changed'),('setup_id',78),('market_id',22),('quote_currency','EUR'),('timeframe','1D')])
def test_single_scope_does_not_promote_a_changed_detail_read(field,value):
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    inventory,detail,previous=continued_single_setup_fixture();detail['results'][0]['data'][field]=value;calls=[]
    async def reads(call):calls.append(call);return {'status':'completed','results':[inventory]} if len(calls)==1 else detail
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='changed-single',model_led_coach=False);front.reads=reads
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',previous_response=previous,locale='nl'))
    assert len(calls)==2 and result.response.answer_kind=='saved_setup_collection'


@pytest.mark.parametrize('bad', ['owner','stale'])
def test_sole_setup_read_requires_current_owner_and_immediate_focus(bad):
    # Explicit legacy feature-off controller coverage; native counterparts below.
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    inventory,detail,previous=continued_single_setup_fixture();calls=[];sentinel=object()
    if bad=='owner':previous['owner_user_id']=8
    if bad=='stale':previous['read_focus_is_immediate']=False
    async def reads(call):calls.append(call);return {'status':'completed','results':[inventory]}
    async def normal(**kwargs):return sentinel
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,run_id='foreign-single',model_led_coach=False)
    front.reads=reads;front._run=normal
    result=asyncio.run(front.run(message='je opgeslagen setup',instructions='Read only.',previous_response=previous,locale='nl'))
    assert result is sentinel and not calls


def test_cursorless_selected_read_restores_only_same_owner_conversation_and_active_subject():
    from backend.services.finn_v2_run_service import _trusted_latest_factual_response
    inventory,detail,previous=continued_single_setup_fixture();row=detail['results'][0]['data']
    state={'terminal_status':'completed','verified_setup_subject':{'owner_id':7,'setup_id':77,'name':row['name'],'symbol':'AAPL'},
           'terminal_response':{'content':f"Je setup {row['name']} hoort bij AAPL/USD."},
           'responses_exchange':{'answer_kind':'selected_setup_read','tool_trace':[{'result':detail}]}}
    contract=SimpleNamespace(user_id=7,conversation_id='owned',run_id='stored-selected',state_json=state)
    restored=_trusted_latest_factual_response(contract,user_id=7,conversation_id='owned')
    assert restored and restored['response_id'] is None
    assert restored['terminal_kind']=='selected_setup_read' and restored['verified_setup_subject']['setup_id']==77
    assert _trusted_latest_factual_response(contract,user_id=8,conversation_id='owned') is None
    assert _trusted_latest_factual_response(contract,user_id=7,conversation_id='foreign') is None
    for bad in ('status','subject','name','bool_id','inventory_only'):
        changed=deepcopy(state)
        if bad=='status':changed['terminal_status']='unavailable'
        if bad=='subject':changed['verified_setup_subject']['owner_id']=8
        if bad=='name':changed['responses_exchange']['tool_trace'][0]['result']['results'][0]['data']['name']='Different'
        if bad=='bool_id':changed['responses_exchange']['tool_trace'][0]['result']['results'][0]['data']['setup_id']=True
        if bad=='inventory_only':changed['responses_exchange']['tool_trace']=[{'result':{'results':[inventory]}}]
        contract.state_json=changed
        assert _trusted_latest_factual_response(contract,user_id=7,conversation_id='owned') is None


def filtered_position_parent_reads(pair='BTC/EUR'):
    asset,quote=pair.split('/')
    inventory=dict(scope='read_saved_setup_inventory',status='completed',asset=asset,data=dict(
        complete=True,asset_filter=asset,quote_currency_filter=quote,timeframe_filter='1D',setup_count=0,setups=[]))
    bot=dict(bot_id=31,setup_id=77,strategy_id=12,setup_name='Huidig positieplan',strategy_name='Eigen strategie',
        symbol=asset,is_live=False,position_qty=0.1,position_value_eur=8,price_quote_currency=quote)
    portfolio=dict(scope='read_portfolio',status='completed',data=dict(environment=None,bots=[bot]))
    decision=dict(decision_id=9,bot_id=31,symbol=asset,is_live=False,bot_pair_bound=True,pair=pair,
        action='hold',decision_reason=SAVED,decision_at='2026-12-19T14:27:32+00:00')
    history=dict(scope='read_review_history',status='completed',asset=asset,data=dict(latest_bot_decisions=[decision]))
    return (inventory,portfolio,history)


@pytest.mark.parametrize('pair',['BTC/EUR','SOL/USDT','AAPL/USD','MSFT/USD'])
def test_filtered_inventory_retains_current_parent_and_separate_known_decision(pair):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    reads=filtered_position_parent_reads(pair)
    facts=known_read_facts(f'Wat betekent mijn {pair}-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.',
        reads,'nl','Europe/Amsterdam')
    text=' '.join(facts)
    assert 'Huidig positieplan' in text and 'hold' in text and SAVED in text and '15:27:32 CET' in text
    assert 'beperkt tot één tijdsframe' in text and 'tegenstrijdige bronnen' not in text
    assert 'geen uitgevoerde order of historische koppeling' in text
    assert current_source_moments_supported(text,reads,question=f'Mijn {pair}-positie',typed_recovery=True,user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('change',['wrong_pair','unbound','live','bool_bot','other_symbol','empty_name','missing_strategy',
    'zero_position','control_name','other_environment','conflicting_portfolio','quote_filter','count','market','multiple_decisions',
    'missing_later_portfolio','missing_earlier_portfolio','duplicate_bot_row','later_live_bot','same_snapshot_live_conflict'])
def test_filtered_inventory_does_not_invent_parent_or_decision_links(change):
    from backend.services.finn_v2_guided_read_scope import known_read_facts
    reads=list(deepcopy(filtered_position_parent_reads()))
    inventory,portfolio,history=reads;bot=portfolio['data']['bots'][0];decision=history['data']['latest_bot_decisions'][0]
    if change=='wrong_pair':decision['pair']='BTC/USDT'
    if change=='unbound':decision['bot_pair_bound']=False
    if change=='live':bot['is_live']=True
    if change=='bool_bot':bot['bot_id']=True;decision['bot_id']=True
    if change=='other_symbol':bot['symbol']='ETH'
    if change=='empty_name':bot['setup_name']=''
    if change=='missing_strategy':bot['strategy_id']=None
    if change=='zero_position':bot['position_qty']=0
    if change=='control_name':bot['setup_name']='bad\nname'
    if change=='other_environment':portfolio['data']['environment']='live'
    if change=='conflicting_portfolio':
        other=deepcopy(portfolio);other['data']['bots'][0]['setup_name']='Ander plan';reads.append(other)
    if change=='quote_filter':inventory['data']['quote_currency_filter']='USDT'
    if change=='count':inventory['data']['setup_count']=9
    if change=='market':bot['market_id']=999
    if change=='multiple_decisions':
        other=deepcopy(decision);other['decision_id']=10;history['data']['latest_bot_decisions'].append(other)
    if change in {'missing_later_portfolio','missing_earlier_portfolio'}:
        empty=dict(scope='read_portfolio',status='completed',data=dict(environment='paper',bots=[]))
        if change=='missing_later_portfolio':reads.append(empty)
        else:reads.insert(0,empty)
    if change=='duplicate_bot_row':portfolio['data']['bots'].append(deepcopy(bot))
    if change in {'later_live_bot','same_snapshot_live_conflict'}:
        live=deepcopy(bot);live['is_live']=True
        if change=='later_live_bot':
            other=deepcopy(portfolio);other['data']['bots']=[live];reads.append(other)
        else:portfolio['data']['bots'].append(live)
    text=' '.join(known_read_facts('Wat betekent mijn BTC/EUR-positie voor mijn plan en het botbesluit?',reads,'nl'))
    assert 'In je huidige Paper-portefeuille staat' not in text
    assert 'Een afzonderlijk opgeslagen Paper-besluit' not in text


@pytest.mark.parametrize('later',['empty','live'])
def test_guided_partial_does_not_restore_parent_absent_or_conflicted_in_later_snapshot(later):
    from backend.services.finn_v2_run_service import _guided_read_recovery
    from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
    rows=list(deepcopy(filtered_position_parent_reads()))
    second=deepcopy(rows[1]);second['data']['bots']=[]
    if later=='live':
        bot=deepcopy(rows[1]['data']['bots'][0]);bot['is_live']=True;second['data']['bots']=[bot]
    rows.append(second)
    contract={'coach_evidence_plan':{'read_tools':['read_active_setup','read_review_history','read_portfolio']}}
    prepared=SimpleNamespace(locale='nl',response=SimpleNamespace(answer_kind='free_text',turn_contract=contract,
        tool_trace=({'result':{'results':rows}},)))
    answer=_guided_read_recovery(message='Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.',
        prepared=prepared,answer=FinnResponsesVerifiedAnswer('unavailable','','coach_source_incomplete',tuple(rows)),
        user_time_zone='Europe/Amsterdam')
    assert 'In je huidige Paper-portefeuille staat' not in answer.text
