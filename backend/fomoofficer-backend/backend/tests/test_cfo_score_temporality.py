"""A score report, its read, its quote, and its indicators have different clocks."""

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_source_moment_claims import current_source_moments_supported


CHECKED = "2026-12-18T19:10:00+00:00"
OLDEST = "2026-12-17T00:00:00+00:00"  # 17 Dec 01:00 CET


def score_data(*, pair="BTC/USDT", oldest=OLDEST, status="available", components=None):
    asset, quote = pair.split("/")
    return {
        "symbol": asset, "pair": pair, "quote_currency": quote,
        "market_id": 21 if quote == "USDT" else 22,
        "as_of": "2026-12-18", "source_status": status,
        "benchmark_score": 41.7,
        "component_source_status": components or {
            "market_score": "fresh", "macro_score": "fresh", "technical_score": "fresh",
        },
        "oldest_indicator_source_observed_at": oldest,
    }


def score_evidence(*, pair="BTC/USDT", oldest=OLDEST, status="available", components=None):
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(pair=pair, oldest=oldest, status=status, components=components)
    return ({
        "scope": "read_asset_scores", "status": "completed", "asset": pair.split("/")[0],
        "as_of": data["as_of"], "checked_at": CHECKED, "freshness": "fresh",
        "data": data, "score_temporality": score_temporality(data, CHECKED),
    },)


def time_only_score_read(pair='BTC/USDT', market_id=21):
    asset, quote = pair.split('/')
    rows = score_evidence(pair=pair, oldest='2026-12-17T00:00:54+00:00')
    rows[0]['data']['market_id'] = market_id
    return (dict(scope='read_active_asset', status='completed', asset=asset,
                 data=dict(symbol=asset, pair=pair, quote_currency=quote, market_id=market_id)), *rows)


@pytest.mark.parametrize('selected,excluded,market',[
    ('BTC/USDT','BTC/EUR',21),('BTC/EUR','BTC/USDT',22),
    ('SOL/USDT','SOL/EUR',21),('AAPL/USD','SPY/USD',None),
])
@pytest.mark.parametrize('contamination',['old_plan','wrong_clock','both'])
def test_current_factual_pair_read_does_not_fall_back_to_old_plan_selection(selected,excluded,market,contamination):
    from backend.services.finn_v2_run_service import _minimal_read_answer
    rows=time_only_score_read(selected,market)
    q=f'Ik bedoel {selected}, niet {excluded}. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.'
    clock='01:00:54 UTC' if contamination in {'wrong_clock','both'} else '01:00:54 CET'
    draft=(f'Voor {selected} is de laatst beschikbare benchmarkscore 41,7. '
        f'De oudste indicatorbron is van 17 december 2026 om {clock}.')
    if contamination in {'old_plan','both'}:
        draft+=' De score ligt onder de opgeslagen band van 90–100 voor je plan.'
    prior_rows=[]
    for sid,pair in enumerate((selected,excluded),9):
        asset,quote=pair.split('/')
        prior_rows.append(dict(scope='read_active_setup',status='completed',asset=asset,data=dict(
            setup_id=sid,name=f'Plan {sid}',symbol=asset,pair=pair,quote_currency=quote,
            market_id=None if quote=='USD' else 21 if quote=='USDT' else 22,
            min_benchmark_score=90,max_benchmark_score=100)))
    previous=dict(owner_user_id=7,conversation_id='factual-pair',terminal_status='completed',
        read_focus_is_immediate=True,answer='Je plan vraagt 90–100.',
        tool_trace=({'result':{'results':prior_rows}},),
        turn_contract={'targets':[dict(setup_id=9,name='Plan 9',evidence={'symbol':selected.split('/')[0]})]})
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=previous,
        response=SimpleNamespace(text=draft,uses_previous_response=True,
            tool_trace=({'result':{'results':list(rows)}},),turn_contract={'question':q,'targets':[]}))
    result=_minimal_read_answer(message=q,prepared=prepared,owner_user_id=7,
        conversation_id='factual-pair',user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert selected in result.text and '41,7' in result.text
    assert '2026-12-17 01:00:54 CET' in result.text
    assert excluded not in result.text
    assert '90–100' not in result.text and 'Welk opgeslagen plan' not in result.text


@pytest.mark.parametrize('question,fields',[
    ('de score',{'benchmark_score'}),
    ('Wat is de laatst beschikbare benchmarkscore voor BTC/USDT?',{'benchmark_score'}),
    ('Ik bedoel SOL/USDT, niet SOL/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.',{'benchmark_score','oldest_indicator_source'}),
    ('Vergelijk de benchmarkscore en oudste onderliggende meting van AAPL/USD en SPY/USD.',{'benchmark_score','oldest_indicator_source'}),
    ('Wat is de scorestatus van BTC/EUR?',{'availability'}),
    ('Wat is de BTC/USDT-score? Lees alleen.',{'benchmark_score'}),
    ('Wat is de benchmarkscore voor BTC/USDT en de oudste indicatorbron? Lees alleen.',{'benchmark_score','oldest_indicator_source'}),
])
def test_factual_projection_contract_positively_covers_its_requested_fields(question,fields):
    from backend.services.finn_v2_source_moment_partial import _covered_factual_score_fields
    assert _covered_factual_score_fields(question)==frozenset(fields)


@pytest.mark.parametrize('extra',[
    'en de componenten','en de deelscores','en de macro-score','en de marktscore',
    'en de technische score','en de weging','en de waarde van RSI','en de indicatorwaarden',
    'en waarom die zo laag is','en leg de berekening uit','en mijn portefeuillewaarde',
    'en de prijs','en het tijdstip van de scoreberekening','en score 70',
])
def test_factual_projection_never_discards_uncovered_requested_information(extra):
    from backend.services.finn_v2_source_moment_partial import (
        _covered_factual_score_fields,factual_score_answer_needs_recovery)
    q=f'Wat is de benchmarkscore voor BTC/USDT {extra}? Lees alleen.'
    assert not _covered_factual_score_fields(q)
    assert not factual_score_answer_needs_recovery(q,time_only_score_read(),
        'BTC/USDT heeft benchmarkscore 41,7. Die ligt onder de band van je plan.')


def test_correct_factual_model_answer_keeps_existing_delivery_path():
    from backend.services.finn_v2_source_moment_partial import factual_score_answer_needs_recovery
    assert not factual_score_answer_needs_recovery(
        'Wat is de laatst beschikbare score en oudste indicatorbron voor BTC/USDT? Lees alleen.',
        time_only_score_read(),
        'BTC/USDT heeft benchmarkscore 41,7. De oudste indicatorbron is 17 december 2026 om 01:00:54 CET.')


@pytest.mark.parametrize('question',[
    'Wat is de score voor @pair@?',
    'Ik bedoel @pair@, niet @pair@. Wat is de score?',
    'Wat is de score voor @asset@?',
    'Wat is de @asset@-score?',
    'Toon niet de score voor BTC/USDT.',
    'Wat is de score voor BTC/USDT en onbekende gegevens?',
])
def test_factual_field_contract_does_not_consume_user_placeholders_or_unknown_requests(question):
    from backend.services.finn_v2_source_moment_partial import _covered_factual_score_fields
    assert not _covered_factual_score_fields(question)


@pytest.mark.parametrize('indicator',['RSI','DXY','MACD','price'])
def test_factual_field_contract_does_not_turn_indicator_names_into_catalog_assets(indicator):
    from backend.services.finn_v2_source_moment_partial import _covered_factual_score_fields
    assert not _covered_factual_score_fields(f'Wat is de {indicator}-score voor BTC/USDT? Lees alleen.')


@pytest.mark.parametrize('question',[
    'Wat is de score van de oudste indicatorbron voor BTC/USDT? Lees alleen.',
    'Welke score is van de oudste onderliggende meting voor BTC/USDT? Lees alleen.',
])
def test_indicator_score_relation_is_not_an_independent_benchmark_and_time_request(question):
    from copy import deepcopy
    from backend.services.finn_v2_run_service import _minimal_read_answer
    from backend.services.finn_v2_source_moment_partial import _covered_factual_score_fields
    rows=list(deepcopy(time_only_score_read()))
    data=rows[1]['data']
    data['reported_scores']={'macro_score':20,'technical_score':25,'market_score':80}
    data['component_source_observed_at']={
        'macro':{'dxy':'2026-12-17T00:00:54+00:00'},
        'technical':{'rsi':'2026-12-17T00:10:54+00:00'},
        'market':{'price':'2026-12-17T00:10:54+00:00'}}
    data['indicator_evidence']={
        group:{name:{'score':score,'source_observed_at':data['component_source_observed_at'][group][name]}}
        for group,name,score in [('macro','dxy',20),('technical','rsi',25),('market','price',80)]}
    draft='De oudste indicatorbron is DXY, met score 20. De benchmarkscore is 41,7. Die ligt onder de band van je plan.'
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text=draft,uses_previous_response=False,
            tool_trace=({'result':{'results':rows}},),turn_contract={'question':question,'targets':[]}))
    result=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert not _covered_factual_score_fields(question)
    from backend.services.finn_v2_source_moment_partial import _factual_score_request_fields,factual_score_read_pairs
    assert _factual_score_request_fields(question)==frozenset({'oldest_indicator_score'})
    assert factual_score_read_pairs(question,rows) is None
    if result.status=='completed':
        assert 'DXY' in result.text and '20' in result.text
    else:
        assert result.status=='clarification_required',(result.reason,result.text)
        assert 'indicator' in result.text.lower()


def test_independently_requested_benchmark_and_oldest_source_keep_their_factual_route():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    q='Wat is de benchmarkscore voor BTC/USDT en de oudste indicatorbron? Lees alleen.'
    rows=time_only_score_read()
    prepared=SimpleNamespace(locale='nl',proposal_analysis=None,previous_response=None,
        response=SimpleNamespace(text='BTC/USDT heeft score 41,7. Die ligt onder de band van je plan.',
            uses_previous_response=False,tool_trace=({'result':{'results':list(rows)}},),
            turn_contract={'question':q,'targets':[]}))
    result=_minimal_read_answer(message=q,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert result.status=='completed',result.reason
    assert '41,7' in result.text and '2026-12-17 01:00:54 CET' in result.text
    assert 'plan' not in result.text.lower()


@pytest.mark.parametrize('change',['wrong_pair','bool_market','missing_score','conflicting_score'])
def test_factual_projection_does_not_acquire_an_unproved_pair(change):
    from copy import deepcopy
    from backend.services.finn_v2_source_moment_partial import factual_score_answer_needs_recovery
    rows=list(deepcopy(time_only_score_read()))
    if change=='wrong_pair':
        for row in rows:row['data'].update(pair='BTC/EUR',quote_currency='EUR',market_id=22)
    if change=='bool_market':
        for row in rows:row['data']['market_id']=True
    if change=='missing_score':rows=rows[:1]
    if change=='conflicting_score':
        rows.append(deepcopy(rows[-1]));rows[-1]['data']['benchmark_score']=50
    assert not factual_score_answer_needs_recovery(
        'Wat is de laatst beschikbare score voor BTC/USDT? Lees alleen.',tuple(rows),
        'De score is 41,7 en je plan vraagt 90–100.')


@pytest.mark.parametrize('pair,market', [('BTC/USDT',21),('SOL/EUR',22),('AAPL/USD',None),('SPY/USD',None)])
@pytest.mark.parametrize('clock', ['00:00 UTC', '**00:00 UTC**', '00:00:54 UTC', '01:00 UTC'])
def test_time_only_oldest_field_uses_attested_date_not_report_date(pair, market, clock):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    rows = time_only_score_read(pair, market)
    answer = (f'De gewogen score voor {pair} is 41,7/100. Dit is de snapshot van '
              f'18 december 2026; de oudste onderliggende meting was om {clock}.')
    corrected = repair_score_source_clause(answer, rows, question='de score', user_time_zone='Europe/Amsterdam')
    assert corrected != answer
    assert f'oudste indicatorbron voor {pair}: 2026-12-17 01:00:54 CET' in corrected
    assert 'snapshot van 18 december 2026' in corrected
    assert '41,7/100' in corrected
    assert current_source_moments_supported(corrected, rows, question='de score', user_time_zone='Europe/Amsterdam')


@pytest.mark.parametrize('change', ['missing_active','other_pair','other_market','bool_market','advice',
                                  'historical','two_fields','unbalanced','unavailable',
                                  'unverified_clock','missing_zone'])
def test_time_only_completion_does_not_guess_or_discard_other_claims(change):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    rows = list(time_only_score_read())
    answer = 'BTC/USDT heeft score 41,7. De oudste onderliggende meting was om 00:00 UTC.'
    question = 'de score'
    if change == 'missing_active': rows = rows[1:]
    if change == 'other_pair': rows[0]['data'].update(pair='BTC/EUR',quote_currency='EUR',market_id=22)
    if change == 'other_market': rows[0]['data']['market_id'] = 99
    if change == 'bool_market':
        rows[0]['data']['market_id'] = True
        rows[1]['data']['market_id'] = True
    if change == 'advice': answer = answer[:-1]+', koop nu meer.'
    if change == 'historical': question = 'Wat was mijn BTC/USDT-score gisteren?'
    if change == 'two_fields': answer += ' De oudste onderliggende meting was om 00:00 UTC.'
    if change == 'unbalanced': answer = answer.replace('00:00 UTC','**00:00 UTC')
    if change == 'unavailable': rows[1]['score_temporality']['policy_status'] = 'unavailable'
    if change == 'unverified_clock': rows[1]['score_temporality']['source_clock_valid'] = False
    if change == 'missing_zone': answer = answer.replace('00:00 UTC','00:00')
    assert repair_score_source_clause(answer, tuple(rows), question=question,
                                     user_time_zone='Europe/Amsterdam') == answer


def test_bare_score_read_keeps_available_score_after_clock_only_format_repair():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    rows = time_only_score_read()
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=('De gewogen score voor BTC/USDT is 41,7/100. Dit is de snapshot van '
              '18 december 2026; de oudste onderliggende meting was om **00:00 UTC**.'),
        tool_trace=({'result': {'results': list(rows)}},), uses_previous_response=False,
        turn_contract={'targets': [], 'question': 'de score', 'answer_type': 'explain'},
    ))
    answer = _minimal_read_answer(message='de score', prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed', answer.reason
    assert '41,7/100' in answer.text and 'BTC/USDT' in answer.text
    assert '2026-12-17 01:00:54 CET' in answer.text


def test_score_snapshot_keeps_report_read_and_oldest_indicator_clock_separate():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    snapshot = score_temporality(score_data(), CHECKED)
    assert snapshot["kind"] == "last_available_snapshot"
    assert snapshot["report_date"] == "2026-12-18"
    assert snapshot["checked_at"] == CHECKED
    assert snapshot["oldest_indicator_source_observed_at"] == OLDEST
    assert snapshot["policy_status"] == "available"
    assert snapshot["checked_at"] != snapshot["oldest_indicator_source_observed_at"]


def test_score_snapshot_does_not_infer_fresh_sources_from_today_report_or_read():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(components={
        "market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh",
    })
    assert score_temporality(data, CHECKED)["policy_status"] == "unavailable"
    data["component_source_status"].pop("macro_score")
    assert score_temporality(data, CHECKED)["policy_status"] != "available"
    data["source_status"] = "unavailable"
    data["component_source_status"]["macro_score"] = "fresh"
    assert score_temporality(data, CHECKED)["policy_status"] != "available"


def test_old_monthly_macro_source_can_remain_policy_available_without_becoming_new():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    old_monthly_observation = "2026-10-10T00:00:00+00:00"
    snapshot = score_temporality(
        score_data(oldest=old_monthly_observation), CHECKED,
    )
    assert snapshot["policy_status"] == "available"
    assert snapshot["oldest_indicator_source_observed_at"] == old_monthly_observation
    assert snapshot["kind"] == "last_available_snapshot"


def test_explicit_oldest_must_match_minimum_scored_source_not_newer_clock():
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data(oldest="2026-12-18T18:00:00+00:00")
    data["indicator_evidence"] = {
        "macro": {"monthly": {"score": 20, "source_observed_at": OLDEST}},
        "market": {"price": {"score": 60, "source_observed_at": "2026-12-18T18:00:00+00:00"}},
    }
    assert score_temporality(data, CHECKED)["source_clock_valid"] is False
    evidence = score_evidence(oldest="2026-12-18T18:00:00+00:00")
    evidence[0]["data"]["indicator_evidence"] = data["indicator_evidence"]
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported
    evidence[0]["score_temporality"] = score_temporality(evidence[0]["data"], CHECKED)
    assert not score_snapshot_claims_supported(
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET.", evidence,
    )


@pytest.mark.parametrize("field", ["oldest_indicator_source_observed_at", "checked_at"])
def test_naive_timestamp_cannot_create_new_score_attestation(field):
    from backend.services.finn_v2_source_moment_claims import score_temporality

    data = score_data()
    checked_at = CHECKED
    if field == "checked_at":
        checked_at = "2026-12-18T19:10:00"
    else:
        data[field] = "2026-12-17T00:00:00"
    assert score_temporality(data, checked_at)["source_clock_valid"] is False


@pytest.mark.parametrize("misleading", [
    "De actuele scorecomponenten zijn als beschikbaar en vers gemeld op 18 december 2026.",
    "Dat is de huidige scoremeting voor BTC/USDT: 41,7/100.",
    "De benchmarkscore voor BTC/USDT is 41,7/100, vandaag gecontroleerd.",
])
def test_current_score_claim_without_oldest_source_is_not_supported(misleading):
    evidence = score_evidence()
    diagnostics = []
    assert not current_source_moments_supported(
        misleading, evidence, question="Wat zegt mijn BTC/USDT-setup?",
        diagnostics=diagnostics, user_time_zone="Europe/Amsterdam",
    )
    assert diagnostics


def test_last_available_score_with_actual_oldest_source_is_supported():
    evidence = score_evidence()
    truthful = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        truthful, evidence, question="Wat zegt mijn BTC/USDT-setup?",
        user_time_zone="Europe/Amsterdam",
    )


@pytest.mark.parametrize("oldest", [None, "2026-12-18T19:11:00+00:00"])
def test_missing_or_future_indicator_clock_cannot_support_numeric_current_claim(oldest):
    evidence = score_evidence(oldest=oldest)
    assert evidence[0]["score_temporality"]["source_clock_valid"] is False
    assert not current_source_moments_supported(
        "De huidige benchmarkscore voor BTC/USDT is 41,7/100.", evidence,
        question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


def test_instruction_to_check_current_score_does_not_assert_one_was_read():
    evidence = score_evidence()
    assert current_source_moments_supported(
        "Controleer eerst de actuele scorecomponenten en hun bronmoment voordat je een nieuw besluit neemt.",
        evidence, question="Wat moet ik nu controleren?",
    )


def test_missing_current_score_statement_is_not_a_positive_freshness_claim():
    assert current_source_moments_supported(
        "De actuele scorecomponenten zijn niet bewezen; controleer eerst hun bronmoment.",
        score_evidence(), question="Zijn mijn scorecomponenten actueel?",
    )


def test_current_score_assertion_with_question_tag_is_still_a_claim():
    answer = (
        "De actuele benchmarkscore voor BTC/USDT is 41,7/100, klopt dat? "
        "Oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert not current_source_moments_supported(
        answer, score_evidence(), question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


@pytest.mark.parametrize("status,components", [
    ("stale_sources", {"market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh"}),
    ("available", {"market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh"}),
])
def test_numeric_score_with_unavailable_policy_is_not_certified_by_right_clock(status, components):
    evidence = score_evidence(status=status, components=components)
    answer = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert evidence[0]["score_temporality"]["policy_status"] == "unavailable"
    assert not current_source_moments_supported(
        answer, evidence, question="Hoe staat mijn BTC/USDT-plan ervoor?",
    )


def test_score_source_clock_must_match_exact_pair_not_other_pair_or_quote():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    evidence = (usdt, eur, {
        "scope": "read_market_snapshot", "status": "completed", "asset": "BTC",
        "data": {"symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT",
                 "source_observed_at": "2026-12-18T19:09:00+00:00"},
    })
    wrong_source = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET."
    )
    assert not current_source_moments_supported(
        wrong_source, evidence, question="Mijn BTC/USDT-plan", user_time_zone="Europe/Amsterdam",
    )
    correct = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        correct, evidence, question="Mijn BTC/USDT-plan", user_time_zone="Europe/Amsterdam",
    )


def test_second_pair_named_as_context_does_not_require_its_score_source_clock():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    answer = (
        "De BTC/EUR-setup is een ander plan. Laatst beschikbare benchmarkscore voor "
        "BTC/USDT: 41,7/100; oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert current_source_moments_supported(
        answer, (usdt, eur), question="Vergelijk mijn BTC/USDT-plan met BTC/EUR.",
        user_time_zone="Europe/Amsterdam",
    )


def test_source_clock_for_one_pair_cannot_certify_other_pair_claim_in_same_answer():
    usdt = score_evidence()[0]
    eur = score_evidence(pair="BTC/EUR", oldest="2026-12-18T18:00:00+00:00")[0]
    answer = (
        "BTC/EUR: oudste indicatorbron 18 december 2026 om 19:00 CET. "
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100; "
        "oudste indicatorbron: 18 december 2026 om 19:00 CET."
    )
    assert not current_source_moments_supported(
        answer, (usdt, eur), question="Wat zegt mijn BTC/USDT-plan?",
        user_time_zone="Europe/Amsterdam",
    )


def test_score_read_executor_attaches_server_owned_snapshot_to_typed_read():
    class Reads:
        async def execute_tool(self, **kwargs):
            if kwargs["tool_name"] == "read_asset_scores":
                return SimpleNamespace(
                    success=True, availability="available", freshness_status="fresh",
                    source="daily_scores_and_source_indicators", asset="BTC",
                    as_of="2026-12-18", result=score_data(), error_codes=[],
                )
            return SimpleNamespace(
                success=True, availability="available", freshness_status="unknown",
                source="asset_catalog", asset="BTC", as_of=None,
                result={"symbol": "BTC", "pair": "BTC/USDT"}, error_codes=[],
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=42, run_id="score-temporality")
    executor.reads = Reads()
    read = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_current_asset_scores", {"asset": "BTC", "quote_currency": "USDT"},
    )))
    item = next(row for row in read["results"] if row["scope"] == "read_asset_scores")
    snapshot = item["score_temporality"]
    assert snapshot["kind"] == "last_available_snapshot"
    assert snapshot["report_date"] == "2026-12-18"
    assert snapshot["oldest_indicator_source_observed_at"] == OLDEST
    assert datetime.fromisoformat(snapshot["checked_at"]) == datetime.fromisoformat(
        item["checked_at"],
    ).replace(microsecond=0)
    assert datetime.fromisoformat(snapshot["checked_at"]).tzinfo == timezone.utc


def test_setup_market_matches_read_carries_same_score_temporality_boundary():
    class Reads:
        async def execute_tool(self, **kwargs):
            assert kwargs["tool_name"] == "read_setup_market_matches"
            return SimpleNamespace(
                success=True, availability="available", freshness_status="fresh",
                source="daily_scores_and_source_indicators", asset="BTC",
                as_of="2026-12-18", result={**score_data(), "matches": []},
                error_codes=[],
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=42, run_id="setup-score-temporality")
    executor.reads = Reads()
    read = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_setup_market_matches", {"asset": "BTC", "quote_currency": "USDT"},
    )))
    item = next(row for row in read["results"] if row["scope"] == "read_setup_market_matches")
    assert item["score_temporality"]["kind"] == "last_available_snapshot"
    assert item["score_temporality"]["oldest_indicator_source_observed_at"] == OLDEST
    assert item["score_temporality"]["checked_at"] == item["checked_at"]


def test_setup_collection_does_not_inherit_last_pair_source_row(monkeypatch):
    from backend.services import finn_v2_tool_execution_service as tool_module

    last_pair_row = {"indicator_evidence": {
        "technical": {"rsi": {"score": 40, "source_observed_at": OLDEST}},
    }}

    class Context:
        def __init__(self, _session):
            self.matches = self
            self.last_source_row = last_pair_row

        async def for_all_assets(self, _user_id):
            return {"symbol": "ALL", "as_of": None, "source_status": "per_asset",
                    "matches": [
                        {"symbol": "BTC", "pair": "BTC/EUR", "setup_id": 11},
                        {"symbol": "BTC", "pair": "BTC/USDT", "setup_id": 12},
                    ]}

    seen_sources = []

    def verified(_assessment, source_row):
        seen_sources.append(source_row)
        return (source_row or {}).get("indicator_evidence") or {}

    monkeypatch.setattr(tool_module, "FinnSharedContextService", Context)
    monkeypatch.setattr(
        "backend.services.setup_market_match_service.verified_indicator_evidence", verified,
    )
    service = tool_module.FinnV2ToolExecutionService(object())
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_setup_market_matches", user_id=42, selector={"asset": "BTC"},
        run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={},
    ))
    payload = result["data"]
    assert len(payload.matches) == 2
    assert seen_sources == [None]
    assert payload.oldest_indicator_source_observed_at is None
    assert payload.indicator_evidence == {}


def previous_score_turn(*, pair="BTC/USDT", oldest=OLDEST):
    return {
        "run_id": "previous-score-run", "terminal_status": "completed",
        "terminal_kind": "factual_source", "answer": "Laatst beschikbare score met bronmoment.",
        "user_message": f"Wat zegt mijn {pair}-score?",
        "tool_trace": ({"name": "get_current_asset_scores", "result": {
            "results": list(score_evidence(pair=pair, oldest=oldest)),
        }},),
    }


def test_verified_previous_turn_preserves_score_source_attestation():
    from backend.services.finn_v2_verified_turn_context import project_verified_turn

    original = score_evidence()[0]
    projected = project_verified_turn(previous_score_turn())
    assert projected is not None
    score = projected["evidence"][0]
    assert score["scope"] == "read_asset_scores"
    assert score["checked_at"] == CHECKED
    assert score["score_temporality"] == original["score_temporality"]
    assert score["data"]["oldest_indicator_source_observed_at"] == OLDEST


def test_exact_same_pair_and_market_refresh_replaces_prior_score_source():
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup

    previous = previous_score_turn()
    current = score_evidence(oldest="2026-12-18T18:00:00+00:00")
    selected = score_evidence_for_followup(current, previous)
    assert len(selected) == 1
    assert selected[0]["score_temporality"]["oldest_indicator_source_observed_at"] == (
        "2026-12-18T18:00:00+00:00"
    )
    assert selected[0]["data"]["pair"] == "BTC/USDT"


@pytest.mark.parametrize("changed_field,changed_value", [
    ("quote_currency", "EUR"), ("market_id", 22), ("symbol", "ETH"),
])
def test_different_pair_market_or_asset_cannot_replace_previous_source(changed_field, changed_value):
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup

    previous = previous_score_turn()
    current_item = score_evidence(oldest="2026-12-18T18:00:00+00:00")[0]
    current_item["data"][changed_field] = changed_value
    if changed_field == "quote_currency":
        current_item["data"]["pair"] = "BTC/EUR"
    elif changed_field == "symbol":
        current_item["data"]["pair"] = "ETH/USDT"
        current_item["asset"] = "ETH"
    selected = score_evidence_for_followup((current_item,), previous)
    assert len(selected) == 2
    assert any(item["score_temporality"]["oldest_indicator_source_observed_at"] == OLDEST
               for item in selected)


def test_minimal_recovery_without_fresh_score_read_does_not_publish_old_score_as_current():
    from backend.services.finn_v2_run_service import _minimal_read_answer

    previous = previous_score_turn()
    misleading = "De huidige scoremeting voor BTC/USDT is 41,7/100."
    prepared = SimpleNamespace(
        locale="nl", previous_response=previous,
        response=SimpleNamespace(
            text=misleading, tool_trace=(), uses_previous_response=True,
            turn_contract={"targets": [{"evidence": {"symbol": "BTC"}}]},
        ),
    )
    answer = _minimal_read_answer(
        message="En wat betekent die score voor mijn setup?", prepared=prepared,
        user_time_zone="Europe/Amsterdam",
    )
    assert answer.status == "completed"
    assert "huidige scoremeting" not in answer.text
    assert "laatst beschikbare scoremeting" in answer.text
    assert "2026-12-17 01:00:00 CET" in answer.text
    assert "BTC/USDT" in answer.text


def test_source_only_completion_adds_attested_clock_to_exact_score_claim():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported

    evidence = score_evidence()
    valid = "De huidige scoremeting voor BTC/USDT is 41,7/100."
    completed = complete_score_source_moments(valid, evidence, "Europe/Amsterdam")
    assert "laatst beschikbare scoremeting" in completed
    assert "2026-12-17 01:00:00 CET" in completed
    assert score_snapshot_claims_supported(completed, evidence)



@pytest.mark.parametrize("wrong", [
    "De huidige scoremeting voor BTC/EUR is 41,7/100.",
    "De huidige scoremeting voor BTC/USDT is 41,6/100.",
])
def test_source_only_completion_cannot_attest_wrong_pair_or_value(wrong):
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments

    assert complete_score_source_moments(wrong, score_evidence(), "Europe/Amsterdam") == wrong


def test_source_only_completion_requires_available_policy_and_known_source_clock():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments

    valid = "De huidige scoremeting voor BTC/USDT is 41,7/100."

    unavailable = score_evidence(components={
        "market_score": "fresh", "macro_score": "stale_source", "technical_score": "fresh",
    })
    assert complete_score_source_moments(valid, unavailable, "Europe/Amsterdam") == valid
    unknown_source = score_evidence(oldest=None)
    assert complete_score_source_moments(valid, unknown_source, "Europe/Amsterdam") == valid


def test_source_completion_cannot_legalize_a_remaining_live_freshness_predicate():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported

    evidence = score_evidence()
    raw = "Voor BTC/USDT zijn de scorecomponenten actueel en vers; benchmarkscore 41,7/100."
    completed = complete_score_source_moments(raw, evidence, "Europe/Amsterdam")
    assert not score_snapshot_claims_supported(completed, evidence)


def test_new_eth_question_cannot_complete_pairless_score_from_prior_btc_read():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup

    previous = previous_score_turn(pair="BTC/USDT")
    prior_only = score_evidence_for_followup((), previous)
    raw = "De huidige scoremeting is 41,7/100."
    assert complete_score_source_moments(
        raw, prior_only, "Europe/Amsterdam", question="Wat zegt mijn ETH-plan?",
    ) == raw


def test_explicit_oldest_source_claim_is_never_rewritten_or_covered_by_appended_clock():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported

    evidence = score_evidence()
    wrong = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        "Oudste indicatorbron: 18 december 2026 om 19:00 CET."
    )
    assert complete_score_source_moments(wrong, evidence, "Europe/Amsterdam") == wrong
    assert not score_snapshot_claims_supported(wrong, evidence)

    right = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        "Oudste indicatorbron: 17 december 2026 om 01:00 CET."
    )
    assert complete_score_source_moments(right, evidence, "Europe/Amsterdam") == right
    assert score_snapshot_claims_supported(right, evidence)


def test_one_correct_clock_cannot_hide_second_wrong_oldest_source_claim():
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported

    answer = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        "Oudste indicatorbron: 17 december 2026 om 01:00 CET. "
        "De oudste indicatorbron voor diezelfde score is 18 december 2026 om 19:00 CET."
    )
    assert not score_snapshot_claims_supported(answer, score_evidence())


def test_negated_only_pair_and_ambiguous_two_pair_score_cannot_select_source_for_completion():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments

    evidence = score_evidence()
    negated = "Niet BTC/EUR: de huidige scoremeting is 41,7/100."
    assert complete_score_source_moments(negated, evidence, "Europe/Amsterdam") == negated
    ambiguous = "BTC/EUR en BTC/USDT verschillen; de huidige scoremeting is 41,7/100."
    assert complete_score_source_moments(ambiguous, evidence, "Europe/Amsterdam") == ambiguous


def test_explicit_pair_score_can_be_completed_when_other_pair_is_only_plan_context():
    from backend.services.finn_v2_guided_read_scope import complete_score_source_moments
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported

    raw = (
        "BTC/EUR heeft een ander plan. De huidige scoremeting voor BTC/USDT is 41,7/100."
    )
    evidence = score_evidence()
    completed = complete_score_source_moments(raw, evidence, "Europe/Amsterdam")
    assert "BTC/EUR heeft een ander plan." in completed
    assert "BTC/USDT-score" in completed
    assert "2026-12-17 01:00:00 CET" in completed
    assert score_snapshot_claims_supported(completed, evidence)


@pytest.mark.parametrize("wrong_clock", [
    "2026-12-17 00:00:00 CET",  # UTC wall clock incorrectly labelled CET
    "2026-12-17 01:00:00 UTC",  # CET wall clock incorrectly labelled UTC
])
def test_targeted_source_repair_corrects_one_wrong_zone_without_changing_coaching(wrong_clock):
    from backend.services.finn_v2_source_moment_claims import (
        current_source_moments_supported, repair_score_source_clause,
    )

    prefix = "Je BTC/USDT-setup heeft een band 40–60. "
    suffix = " Controleer daarna je bevestigingsvoorwaarde; plaats nog geen order."
    raw = (
        prefix + "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        f"De oudste indicatorbron is van {wrong_clock}." + suffix
    )
    evidence = score_evidence()
    assert not current_source_moments_supported(raw, evidence, question="Mijn BTC/USDT-plan")
    repaired = repair_score_source_clause(
        raw, evidence, user_time_zone="Europe/Amsterdam", question="Mijn BTC/USDT-plan",
    )
    assert repaired != raw
    assert "oudste indicatorbron voor BTC/USDT: 2026-12-17 01:00:00 CET" in repaired
    assert wrong_clock not in repaired
    assert repaired.startswith(prefix)
    assert repaired.endswith(suffix)
    assert current_source_moments_supported(repaired, evidence, question="Mijn BTC/USDT-plan")


def test_targeted_repair_removes_unverified_or_later_claim_from_score_source_clause():
    from backend.services.finn_v2_source_moment_claims import (
        current_source_moments_supported, repair_score_source_clause,
    )

    raw = (
        "Voor BTC/USDT is de laatst beschikbare benchmarkscore 41,7/100, "
        "op basis van bronmetingen van 2026-12-17 00:00:00 CET of later. "
        "Je Paper-positie moet apart worden gecontroleerd."
    )
    evidence = score_evidence()
    repaired = repair_score_source_clause(
        raw, evidence, user_time_zone="Europe/Amsterdam", question="Mijn BTC/USDT-plan",
    )
    assert repaired != raw
    assert "of later" not in repaired
    assert "2026-12-17 01:00:00 CET" in repaired
    assert repaired.endswith("Je Paper-positie moet apart worden gecontroleerd.")
    assert current_source_moments_supported(repaired, evidence, question="Mijn BTC/USDT-plan")


@pytest.mark.parametrize("raw", [
    "Laatst beschikbare benchmarkscore voor BTC/EUR: 41,7/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET.",
    "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,6/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET.",
    "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET. De oudste indicatorbron is ook van 2026-12-18 00:00:00 CET.",
    "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET; de actuele koersbron is van 2026-12-18 20:00:00 CET.",
    "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET; de score is uitgelezen om 2026-12-18 20:00:00 CET.",
    "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. De oudste indicatorbron is van 2026-12-17 00:00:00 CET en het rapport is van 2026-12-18 20:00:00 CET.",
])
def test_targeted_source_repair_refuses_wrong_pair_value_or_multiple_clocks(raw):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause

    assert repair_score_source_clause(
        raw, score_evidence(), user_time_zone="Europe/Amsterdam",
        question="Mijn BTC/USDT-plan",
    ) == raw


def test_targeted_source_repair_refuses_unavailable_or_unattested_score():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause

    raw = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        "De oudste indicatorbron is van 2026-12-17 00:00:00 CET."
    )
    for evidence in (
        score_evidence(components={"market_score": "fresh", "macro_score": "stale_source",
                                   "technical_score": "fresh"}),
        score_evidence(oldest=None),
    ):
        assert repair_score_source_clause(
            raw, evidence, user_time_zone="Europe/Amsterdam", question="Mijn BTC/USDT-plan",
        ) == raw


@pytest.mark.parametrize("historical_question", [
    "Wat was mijn BTC/USDT-score op 17 december 2026?",
    "Wat gebeurde er vorige week met mijn BTC/USDT-score?",
    "Vergelijk mijn BTC/USDT-score van 16–18 december met nu.",
    "Wat zei mijn BTC/USDT-score gisteren?",
])
def test_targeted_current_source_repair_does_not_rewrite_historical_question(historical_question):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause

    raw = (
        "De historische BTC/USDT-benchmarkscore was 41,7/100. "
        "De oudste indicatorbron is van 2026-12-17 00:00:00 CET."
    )
    assert repair_score_source_clause(
        raw, score_evidence(), user_time_zone="Europe/Amsterdam",
        question=historical_question,
    ) == raw


@pytest.mark.parametrize("corrected_question", [
    "BTC/USDT? Nee, niet BTC/USDT maar BTC/EUR.",
    "Mijn BTC/USDT-plan, maar niet BTC/USDT nu; beoordeel BTC/EUR.",
])
def test_later_direct_pair_correction_overrides_earlier_positive_mention(corrected_question):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause

    raw = (
        "Laatst beschikbare benchmarkscore voor BTC/USDT: 41,7/100. "
        "De oudste indicatorbron is van 2026-12-17 00:00:00 CET."
    )
    assert repair_score_source_clause(
        raw, score_evidence(), user_time_zone="Europe/Amsterdam",
        question=corrected_question,
    ) == raw



def test_duplicate_reads_for_one_pair_do_not_create_false_ambiguity():
    first = score_evidence()[0]
    duplicate = {**first, 'scope': 'read_setup_market_matches'}
    assert current_source_moments_supported(
        'Laatst beschikbare benchmarkscore: 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET.',
        (first, duplicate), question='En wat betekent die score?')


@pytest.mark.parametrize('status', ['failed', 'unavailable', 'cancelled', 'queued'])
def test_unverified_prior_turn_is_not_recovered_as_score_evidence(status):
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup
    prior = {**previous_score_turn(), 'terminal_status': status}
    assert score_evidence_for_followup((), prior) == ()


@pytest.mark.parametrize('formatted', ['41,70', '41.70', '41,700'])
def test_equivalent_score_number_requires_actual_oldest_source(formatted):
    assert not current_source_moments_supported(
        f'Laatst beschikbare benchmarkscore BTC/USDT: {formatted}/100.', score_evidence())


def test_multiline_score_number_requires_actual_oldest_source():
    assert not current_source_moments_supported(
        'Benchmarkscore BTC/USDT:\n41,70/100', score_evidence())


@pytest.mark.parametrize('claim', ['De beschikbare score is 41,7, dus onder die band.',
                                  'De benchmarkscore is 41.7. Daarmee haal je de band niet.'])
def test_score_followed_by_sentence_punctuation_still_requires_source(claim):
    assert not current_source_moments_supported(claim, score_evidence())


@pytest.mark.parametrize('claim', [
    'De scorebron bevestigt dat de componenten actueel geverifieerd zijn.',
    'De scorebronnen zijn als actueel geverifieerd bij het uitlezen.',
])
def test_source_policy_does_not_attest_current_component_measurements(claim):
    answer = ('De laatst beschikbare BTC/USDT-benchmarkscore is 41,7. '
              'De oudste indicatorbron is van 17 december 2026 om 01:00 CET. ' + claim)
    assert not current_source_moments_supported(answer, score_evidence(), question='Mijn BTC/USDT-score?')


@pytest.mark.parametrize('claim', [
    'De score 41,7 hoort bij de bronwaarnemingen van 17 december 2026 om 01:00 UTC.',
    'De score 41,7 hoort bij bronwaarnemingen van 17 december 2026 om 01:00 UTC en de oudste indicatorbron voor BTC/USDT is van 17 december 2026 om 01:00 CET.',
    'De BTC/USDT-score is 41,7; de oudste indicatorbron is van 17 december 2026 om 01:00 CET en de bronwaarnemingen zijn van 17 december 2026 om 01:00 UTC.',
    'De beschikbare score is 41,7 op basis van indicatorbronnen van 17 december 2026 om 01:00–01:20 UTC.',
    'De score 41,7 gebruikt indicatorbronnen van 17 december 2026 om 01:00–00:00 UTC.',
    'De BTC/USDT-score is 41,7. De onderliggende indicatoren zijn van 17 december 2026, 01:00 UTC.',
    'De BTC/USDT-score is 41,7. De indicatoren zijn van 17 december 2026, 01:00 UTC; de koersnotering is van 17 december 2026, 02:00 CET.',
])
def test_correct_oldest_footer_cannot_validate_another_wrong_score_source_clock(claim):
    rows = score_evidence()
    rows[0]['data']['indicator_evidence'] = {
        'macro': {'dxy': {'score':20, 'source_observed_at': OLDEST}},
        'market': {'price': {'score':30, 'source_observed_at': OLDEST}},
        'technical': {'rsi': {'score':100, 'source_observed_at': OLDEST}},
    }
    answer = claim + ' De oudste indicatorbron voor BTC/USDT is van 17 december 2026 om 01:00 CET.'
    assert not current_source_moments_supported(answer, rows, question='Mijn BTC/USDT-score?')


@pytest.mark.parametrize('clock', ['17 december 2026, 00:00 UTC', '17 december 2026, 01:00 CET'])
@pytest.mark.parametrize('label', ['indicatoren', 'onderliggende indicatoren'])
def test_plain_indicator_source_clock_accepts_only_the_equivalent_observation(clock, label):
    rows = score_evidence()
    rows[0]['data']['indicator_evidence'] = {
        name: {'measurement': {'score': 20, 'source_observed_at': OLDEST}}
        for name in ('macro', 'market', 'technical')
    }
    answer = (f'De BTC/USDT-score is 41,7. De {label} zijn van {clock}. '
              'De oudste indicatorbron voor BTC/USDT is van 17 december 2026 om 01:00 CET.')
    assert current_source_moments_supported(answer, rows, question='Mijn BTC/USDT-score?')


def test_non_score_match_collection_is_not_inherited_as_a_score_measurement():
    from backend.services.finn_v2_source_moment_claims import score_evidence_for_followup
    prior = previous_score_turn()
    prior['tool_trace'][0]['result']['results'].append({
        'scope':'read_setup_market_matches', 'status':'completed', 'data':{'matches':[]}})
    rows = score_evidence_for_followup((), prior)
    assert len(rows) == 1
    assert rows[0]['data']['benchmark_score'] == 41.7


@pytest.mark.parametrize("label",["scorecomponenten","scoreonderdelen"])
def test_explicit_pair_followup_recovers_current_read_instead_of_asking_for_another_measurement(label):
    from backend.services.finn_v2_run_service import _minimal_read_answer
    prior = previous_score_turn(pair='ETH/EUR')
    prior['tool_trace'][0]['result']['results'].append({
        'scope':'read_setup_market_matches', 'status':'completed', 'data':{'matches':[]}})
    current = score_evidence(pair='ETH/EUR') + score_evidence(pair='ETH/USDT')
    current[1]['data']['benchmark_score'] = 50
    question = 'Ik bedoel ETH/EUR, niet ETH/USDT. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.'
    prepared = SimpleNamespace(locale='nl', previous_response=prior, response=SimpleNamespace(
        text=f'Voor ETH/EUR is de laatst beschikbare benchmarkscore 41,7. De oudste indicatorbron is van 17 december 2026 om 01:00 CET. De {label} zijn als actueel geverifieerd.',
        tool_trace=({'result':{'results':current}},), uses_previous_response=True,
        turn_contract={'targets':[], 'question':question},
    ))
    answer = _minimal_read_answer(message=question, prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert answer.status == 'completed'
    assert 'ETH/EUR' in answer.text and '41,7' in answer.text
    assert '2026-12-17 01:00:00 CET' in answer.text
    assert 'actueel geverifieerd' not in answer.text
    assert 'nieuwe scoremeting' not in answer.text


@pytest.mark.parametrize('text,expected', [
    ('50/100', set()),
    ('BTC/EUR 50/100', {('BTC','EUR')}),
    ('ETH/EUR, niet ETH/USDT; 50/100', {('ETH','EUR')}),
    ('1INCH/EUR 50/100', {('1INCH','EUR')}),
    ('BTC/JPY 50/100', {('BTC','JPY')}),
    ('BTC/EUR en ETH/USDT 50/100', {('BTC','EUR'), ('ETH','USDT')}),
])
def test_score_scale_fraction_is_not_a_trading_pair(text, expected):
    from backend.services.finn_v2_source_moment_claims import score_positive_pair_mentions
    assert score_positive_pair_mentions(text) == expected


@pytest.mark.parametrize('pair', ['BTC/EUR', 'ETH/USDT'])
def test_labelled_integer_score_remains_supported_when_clock_seconds_equal_score(pair):
    rows = score_evidence(pair=pair, oldest='2026-12-17T00:00:50+00:00')
    rows[0]['data']['benchmark_score'] = 50
    collection = {'scope':'read_setup_market_matches', 'status':'completed',
                  'data':{'symbol':'ALL', 'pair':None, 'quote_currency':None,
                          'market_id':None, 'benchmark_score':None, 'matches':[]}}
    answer = f'Laatst gelezen score voor {pair}: 50/100; oudste indicatorbron 2026-12-17 01:00:50 CET.'
    assert current_source_moments_supported(
        answer, rows+(collection,), question=f'Wat betekent mijn {pair}-positie voor mijn plan? Gebruik de score.',
        typed_recovery=True, user_time_zone='Europe/Amsterdam')


def dated_name_score_repair_fixture():
    name = 'Rustige BTC dagkoop 27 nov'
    row = {'scope':'read_active_setup', 'status':'completed', 'data':{
        'setup_id':31, 'name':name, 'symbol':'BTC', 'pair':'BTC/EUR',
        'quote_currency':'EUR', 'market_id':22}}
    answer = f'Je opgeslagen setup is {name}. De laatst beschikbare BTC/EUR-benchmarkscore is 41,7; oudste indicatorbron 17 december 2026 om 02:00 CET.'
    return name, row, answer, score_evidence(pair='BTC/EUR')


def test_exact_owned_setup_name_date_is_not_a_historical_score_request():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    repaired = repair_score_source_clause(answer, rows+(setup,), question=name,
                                          user_time_zone='Europe/Amsterdam', selected_setup_id=31)
    assert repaired != answer
    assert '2026-12-17 01:00:00 CET' in repaired
    assert current_source_moments_supported(repaired, rows+(setup,), question=name)


@pytest.mark.parametrize('bad_id', [None, True, 0, '31', 31.0])
def test_dated_name_cannot_bypass_temporal_guard_without_exact_owned_setup_id(bad_id):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    setup['data']['setup_id'] = bad_id
    assert repair_score_source_clause(answer, rows+(setup,), question=name,
                                     user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer


def test_dated_setup_label_does_not_override_real_historical_question_or_ambiguity():
    from copy import deepcopy
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    for question in (f'Wat was de score bij {name} op 27 november?',
                     f'{name}: wat was de score gisteren?'):
        assert repair_score_source_clause(answer, rows+(setup,), question=question,
                                         user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer
    duplicate = deepcopy(setup); duplicate['data']['setup_id'] = 32
    assert repair_score_source_clause(answer, rows+(setup,duplicate), question=name,
                                     user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer
    historical_answer = answer.replace('laatst beschikbare', 'historische')
    assert repair_score_source_clause(historical_answer, rows+(setup,), question=name,
                                     user_time_zone='Europe/Amsterdam', selected_setup_id=31) == historical_answer


def test_dated_name_requires_verified_choice_context_and_non_temporal_label():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    assert repair_score_source_clause(answer, rows+(setup,), question=name,
                                     user_time_zone='Europe/Amsterdam') == answer
    for selected in (None, True, 32, '31'):
        assert repair_score_source_clause(answer, rows+(setup,), question=name,
            user_time_zone='Europe/Amsterdam', selected_setup_id=selected) == answer
    setup['data']['name'] = '27 nov'
    assert repair_score_source_clause(answer, rows+(setup,), question='27 nov',
        user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer


def test_minimal_read_uses_verified_setup_target_for_a_dated_name_selection():
    from backend.services.finn_v2_run_service import _minimal_read_answer
    name, setup, answer, rows = dated_name_score_repair_fixture()
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=answer, tool_trace=({'result':{'results':rows+(setup,)}},), uses_previous_response=False,
        turn_contract={'question':name, 'targets':[{'setup_id':31, 'name':name,
            'evidence':{'symbol':'BTC'}, 'strategy':{}, 'asset_alias_unique':True}]},
    ))
    result = _minimal_read_answer(message=name, prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert result.status == 'completed'
    assert '2026-12-17 01:00:00 CET' in result.text
    assert '02:00 CET' not in result.text


@pytest.mark.parametrize('mismatch', ['quote', 'market'])
def test_dated_selection_cannot_repair_a_sibling_market_source(mismatch):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    if mismatch == 'quote':
        rows = score_evidence(pair='BTC/USDT')
        answer = answer.replace('BTC/EUR', 'BTC/USDT')
    else:
        rows[0]['data']['market_id'] = 999
    assert repair_score_source_clause(answer, rows+(setup,), question=name,
        user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer


def test_dated_selection_rejects_an_incomplete_competing_setup_projection():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    malformed = {'scope':'read_active_setup', 'status':'completed', 'data':None}
    assert repair_score_source_clause(answer, rows+(malformed,setup), question=name,
        user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer


def test_dated_selection_does_not_sanitize_an_answer_missing_the_selected_subject():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, answer, rows = dated_name_score_repair_fixture()
    incomplete = answer.split('. ', 1)[1]
    assert repair_score_source_clause(incomplete, rows+(setup,), question=name,
        user_time_zone='Europe/Amsterdam', selected_setup_id=31) == incomplete


def compact_source_range_fixture():
    name, setup, _, rows = dated_name_score_repair_fixture()
    field = 'De indicatorgegevens hiervoor zijn van 17 december 2026, tussen **01:00 en 01:18 CET**.'
    answer = f'Je setup {name} heeft geen opgeslagen scorefilter. De laatst beschikbare BTC/EUR-benchmarkscore is 41,7. {field} Controleer de opgeslagen instapregels.'
    return name, setup, rows, answer, field


def test_compact_indicator_range_repairs_only_one_attested_source_field():
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, rows, answer, field = compact_source_range_fixture()
    repaired = repair_score_source_clause(answer, rows+(setup,), question=name,
        user_time_zone='Europe/Amsterdam', selected_setup_id=31)
    expected = answer.replace(field, 'De oudste indicatorbron voor BTC/EUR: 2026-12-17 01:00:00 CET.')
    assert repaired == expected
    assert current_source_moments_supported(repaired, rows+(setup,), question=name)
    prepared = SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(
        text=answer, tool_trace=({'result':{'results':rows+(setup,)}},), uses_previous_response=False,
        turn_contract={'question':name, 'targets':[{'setup_id':31, 'name':name,
            'evidence':{'symbol':'BTC'}, 'strategy':{}, 'asset_alias_unique':True}]}))
    from backend.services.finn_v2_run_service import _minimal_read_answer
    result = _minimal_read_answer(message=name, prepared=prepared, user_time_zone='Europe/Amsterdam')
    assert result.status == 'completed' and result.text.startswith(expected)
    assert current_source_moments_supported(result.text, rows+(setup,), question=name)
    assert 'bronmomenten onderbouwen' not in result.text


@pytest.mark.parametrize('change', ['advice','component','quote','report','second','historical','unattested','sibling','markdown'])
def test_compact_source_repair_never_erases_other_claims_or_uses_ambiguous_source(change):
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    name, setup, rows, answer, field = compact_source_range_fixture()
    if change == 'advice': answer = answer.replace(' CET**.', ' CET**, koop nu.')
    if change == 'component': answer = answer.replace('indicatorgegevens hiervoor', 'technische indicatorgegevens')
    if change == 'quote': answer = answer.replace('indicatorgegevens hiervoor', 'koersgegevens')
    if change == 'report': answer = answer.replace('indicatorgegevens hiervoor', 'rapportgegevens')
    if change == 'second': answer = answer.replace(field, field+' '+field)
    if change == 'historical': name += ': wat was de score gisteren?'
    if change == 'unattested': rows[0]['score_temporality']['source_clock_valid'] = False
    if change == 'sibling': rows[0]['data']['pair'] = 'BTC/USDT'; rows[0]['data']['quote_currency'] = 'USDT'
    if change == 'markdown': answer = answer.replace(field, '**'+field+'**')
    assert repair_score_source_clause(answer, rows+(setup,), question=name,
        user_time_zone='Europe/Amsterdam', selected_setup_id=31) == answer


@pytest.mark.parametrize('pair', ['BTC/USDT','SOL/EUR','AAPL/USD','SPY/USD'])
@pytest.mark.parametrize('label', ['scorebron','scorebronnen','benchmarkscorebron','benchmarkscorebronnen','metingen eronder','onderliggende metingen','scoremeting','scoremetingen','onderliggende scoremetingen','benchmarkscoremetingen'])
@pytest.mark.parametrize('reverse', [False,True])
def test_score_source_alias_cannot_hide_wrong_utc_behind_correct_cet(label,reverse,pair):
    rows=score_evidence(pair=pair)
    if pair.split("/")[0] in {"AAPL","SPY"}:rows[0]["data"]["market_id"]=None
    rows[0]['data']['indicator_evidence']={key:{'reading':{'score':20,'source_observed_at':OLDEST}}
                                          for key in ('macro','market','technical')}
    wrong=f'De {label} zijn van 17 december 2026 om 01:00 UTC.'
    oldest='De oudste indicatorbron is van 17 december 2026 om 01:00 CET.'
    sentence=' '.join((oldest,wrong) if reverse else (wrong,oldest))
    answer=f'De gelezen benchmarkscore voor {pair} is 41,7. {sentence}'
    assert not current_source_moments_supported(answer,rows,question=f'Wat betekent mijn {pair}-plan?')
    assert current_source_moments_supported(answer.replace('01:00 UTC','00:00 UTC'),rows,
                                          question=f'Wat betekent mijn {pair}-plan?')


@pytest.mark.parametrize('pointer', ['Die bron','Deze bron','Die meting','That source'])
def test_score_snapshot_freshness_cannot_be_promoted_through_source_pronoun(pointer):
    rows=score_evidence(pair='SOL/USDT')
    answer=f'De laatst beschikbare SOL/USDT-benchmarkscore is 41,7. De oudste indicatorbron is van 17 december 2026 om 01:00 CET. {pointer} is als actueel geverifieerd.'
    assert not current_source_moments_supported(answer,rows,question='Wat is de laatst beschikbare SOL/USDT-score?')
    assert current_source_moments_supported(answer.replace('is als actueel geverifieerd','is niet als actueel geverifieerd'),rows,
                                          question='Wat is de laatst beschikbare SOL/USDT-score?')


def test_score_source_pointer_does_not_capture_a_separately_named_quote_source():
    from backend.services.finn_v2_source_moment_claims import score_snapshot_claims_supported
    rows=score_evidence(pair='SOL/USDT')
    answer='De laatst beschikbare SOL/USDT-benchmarkscore is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. De koersbron is afzonderlijk opgehaald. Die bron is actueel.'
    assert score_snapshot_claims_supported(answer,rows)
    assert score_snapshot_claims_supported('De laatst beschikbare SOL/USDT-benchmarkscore is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. Is die bron actueel?',rows)
    assert score_snapshot_claims_supported('De laatst beschikbare SOL/USDT-benchmarkscore is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. Controleer of die bron actueel is.',rows)


def test_two_pair_score_sources_do_not_interpret_clock_seconds_as_score_values():
    first=score_evidence(pair='SOL/EUR',oldest='2026-12-17T00:00:50+00:00')
    first[0]['data']['benchmark_score']=50
    second=score_evidence(pair='SOL/USDT',oldest='2026-12-17T00:00:50+00:00')
    answer=('SOL/EUR en SOL/USDT zijn afzonderlijke handelsparen. '
            'De gelezen paaranalyse voor SOL/EUR heeft benchmarkscore 50/100; '
            'oudste indicatorbron 2026-12-17 01:00:50 CET. '
            'De gelezen paaranalyse voor SOL/USDT heeft benchmarkscore 41,7/100; '
            'oudste indicatorbron 2026-12-17 01:00:50 CET.')
    assert current_source_moments_supported(answer,first+second,
        question='Ik bedoel SOL/USDT, niet SOL/EUR. Wat is de laatst beschikbare score?',typed_recovery=True)


@pytest.mark.parametrize('label', ['indicatorbronnen','indicatorwaarnemingen','indicatorgegevens','indicatoren','onderliggende indicatoren','bronwaarnemingen',
                                  'scorebronnen','benchmarkscorebronnen','metingen eronder','onderliggende metingen','scoremeting','scoremetingen','onderliggende scoremetingen','benchmarkscoremetingen','componentscores','deelscores','componentbronnen'])
@pytest.mark.parametrize('prefix', [False,True])
def test_score_and_component_source_labels_share_the_snapshot_freshness_boundary(label,prefix):
    rows=score_evidence(pair='BTC/USDT')
    claim=f'De actuele {label} zijn geverifieerd.' if prefix else f'De {label} zijn als actueel geverifieerd.'
    base='De laatst beschikbare BTC/USDT-benchmarkscore is 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. '
    assert not current_source_moments_supported(base+claim,rows,question='Wat is de laatst beschikbare BTC/USDT-score?')
    assert current_source_moments_supported(base+f'De {label} zijn beleidsmatig beschikbaar, geen nieuwe meting.',rows,
                                          question='Wat is de laatst beschikbare BTC/USDT-score?')


@pytest.mark.parametrize('instruction', [
    'De volgende stap is eerst de actuele SOL/EUR-score te controleren.',
    'De volgende stap is eerst de actuele SOL/EUR-score opnieuw te controleren.',
    'Het gaat erom de huidige SOL/EUR-score te herberekenen.',
    'The next step is for the current SOL/EUR score to be checked.',
    'Die nächste Aufgabe ist, den aktuellen SOL/EUR-Score erneut zu prüfen.',
])
def test_future_score_check_is_not_a_claim_of_a_current_observation(instruction):
    rows=score_evidence(pair='SOL/EUR')
    base='De laatst beschikbare SOL/EUR-score was 41,7; oudste indicatorbron 17 december 2026 om 01:00 CET. '
    assert current_source_moments_supported(base+instruction,rows,question='Waarom past dat bij mijn handelsstijl?')
    assert not current_source_moments_supported(base+instruction+' De actuele SOL/EUR-score is 41,7.',rows,
        question='Waarom past dat bij mijn handelsstijl?')


def test_post_subject_preparatory_wording_does_not_waive_a_real_current_score_assertion():
    rows=score_evidence(pair='SOL/EUR')
    for answer in ('De actuele SOL/EUR-score is 41,7 en moet nog worden gecontroleerd.',
                   'De actuele SOL/EUR-score te controleren is verstandig; de actuele score is 41,7.',
                   'De actuele SOL/EUR-score te controleren en die is 41,7.',
                   'The current SOL/EUR score to be checked is 41.7.',
                   'Den aktuellen SOL/EUR-Score erneut zu prüfen und er ist aktuell.'):
        assert not current_source_moments_supported(answer,rows,question='Waarom past dat bij mijn handelsstijl?')


@pytest.mark.parametrize('claim', [
    'Door de actuele SOL/EUR-score te controleren kregen we zojuist 41,7.',
    'Door de actuele SOL/EUR-score te herberekenen bevestigden we zojuist 41,7.',
    'De actuele SOL/EUR-score te controleren leverde zojuist 41,7 op.',
    'De volgende stap is de actuele SOL/EUR-score te controleren en dat leverde zojuist 41,7 op.',
])
def test_attached_infinitive_cannot_attest_a_completed_current_score_check(claim):
    from backend.services.finn_v2_run_service import _minimal_read_answer
    rows=score_evidence(pair='SOL/EUR')
    question='Wat is de laatst beschikbare SOL/EUR-score? Lees alleen.'
    text=('De laatst beschikbare SOL/EUR-score was 41,7; oudste indicatorbron '
          '17 december 2026 om 01:00 CET. '+claim)
    assert not current_source_moments_supported(text,rows,question=question)
    prepared=SimpleNamespace(locale='nl',previous_response=None,response=SimpleNamespace(
        text=text,uses_previous_response=False,tool_trace=({'result':{'results':rows}},),
        turn_contract={'targets':[],'question':question,'answer_type':'explain'}))
    answer=_minimal_read_answer(message=question,prepared=prepared,user_time_zone='Europe/Amsterdam')
    assert answer.text != text
    assert claim not in answer.text


@pytest.mark.parametrize("pair,market",[("MSFT/USD",None),("SOL/EUR",22),("BTC/USDT",21)])
@pytest.mark.parametrize("phrase",["gebaseerd op metingen","op basis van waarnemingen","based on measurements"])
def test_correct_oldest_footer_cannot_mask_a_wrong_measurement_basis_zone(pair,market,phrase):
    rows=time_only_score_read(pair,market)
    prefix=f"De laatst beschikbare {pair}-score is 41,7, {phrase} van 17 december 2026 om "
    footer=". De oudste indicatorbron voor die score is van 2026-12-17 01:00:54 CET."
    for correct in ("00:00:54 UTC","01:00:54 CET","00:00 UTC","01:00 CET"):
        assert current_source_moments_supported(prefix+correct+footer,rows,question=f"Wat betekent mijn {pair}-plan?")
    for wrong in ("01:00:54 UTC","00:00:54 CET","01:00 UTC","00:00 CET"):
        assert not current_source_moments_supported(prefix+wrong+footer,rows,question=f"Wat betekent mijn {pair}-plan?")


@pytest.mark.parametrize("pointer",["De drie onderdelen","Die onderdelen","Alle componenten","The three components","Alle drie scoreonderdelen","Alle drie benchmarkscoreonderdelen","De drie bronnen","Alle drie metingen","The three sources"])
def test_component_policy_snapshot_is_not_newly_verified_via_a_parts_pointer(pointer):
    rows=score_evidence(pair="SOL/EUR")
    answer=f"De SOL/EUR-score is 41,7. {pointer} zijn als actueel geverifieerd. De oudste indicatorbron is van 17 december 2026 om 01:00 CET."
    assert not current_source_moments_supported(answer,rows,question="Wat is de SOL/EUR-score?")
    assert current_source_moments_supported(answer.replace("zijn als actueel geverifieerd","zijn niet als actueel geverifieerd"),rows,question="Wat is de SOL/EUR-score?")

@pytest.mark.parametrize('pair',['BTC/EUR','SOL/USDT','AAPL/USD'])
@pytest.mark.parametrize('body_clock,valid',[('17 december 2026 om 00:00:00 UTC',True),('17 december 2026 om 01:00:00 CET',True),('17 december 2026 om 01:00:00 UTC',False)])
def test_singular_indicator_source_clock_is_checked_independently_of_correct_footer(pair,body_clock,valid):
    answer=(f'De laatst beschikbare benchmarkscore voor {pair} was 41,7. '
        f'De indicatorbron dateert van {body_clock}. '
        f'De oudste indicatorbron voor {pair} is van 17 december 2026 om 01:00:00 CET.')
    rows=score_evidence(pair=pair)
    if pair=='AAPL/USD':
        from backend.services.finn_v2_source_moment_claims import score_temporality
        rows[0]['data']['market_id']=None
        rows[0]['score_temporality']=score_temporality(rows[0]['data'],CHECKED)
    assert current_source_moments_supported(answer,rows,question=f'Wat betekent mijn {pair}-plan?') is valid

@pytest.mark.parametrize('claim,valid',[
    ('De indicatorbron dateert van 17 december 2026 om 00:20:00 UTC.',True),
    ('De technische indicatorbron dateert van 17 december 2026 om 00:20:00 UTC.',True),
    ('De indicatorbronnen zijn van 17 december 2026 om 00:20:00 UTC.',False),
    ('Alle indicatorbronnen zijn van 17 december 2026 om 00:00:00 UTC.',False),
    ('De indicatorbron dateert van 17 december 2026 om 01:00:00 UTC.',False),
])
def test_one_unnamed_indicator_source_is_not_a_shared_component_clock(claim,valid):
    rows=score_evidence()
    rows[0]['data']['indicator_evidence']={
        'macro':{'dxy':{'score':20,'source_observed_at':OLDEST}},
        'technical':{'rsi':{'score':30,'source_observed_at':'2026-12-17T00:20:00+00:00'}}}
    answer='De laatst beschikbare BTC/USDT-score was 41,7. '+claim+' De oudste indicatorbron voor BTC/USDT is van 17 december 2026 om 01:00:00 CET.'
    assert current_source_moments_supported(answer,rows,question='Mijn BTC/USDT-score?') is valid


@pytest.mark.parametrize('bad',['wrong_question_pair','missing_question_pair','two_markets','other_answer_pair','joined_advice','component_field','two_fields','history','unavailable'])
def test_singular_clock_field_repair_never_resolves_other_or_ambiguous_sources(bad):
    from copy import deepcopy
    from backend.services.finn_v2_source_moment_claims import repair_score_source_clause
    rows=list(score_evidence());q='Wat betekent mijn BTC/USDT-plan?'
    answer=('De eerste controle is de BTC/USDT-benchmark. De laatst beschikbare score was 41,7. '
        'De indicatorbron dateert van 17 december 2026 om 01:00:00 UTC. '
        'De oudste indicatorbron voor BTC/USDT is van 17 december 2026 om 01:00:00 CET.')
    if bad=='wrong_question_pair':q='Wat betekent mijn BTC/EUR-plan?'
    if bad=='missing_question_pair':q='Wat betekent dat voor mij?'
    if bad=='two_markets':
        extra=deepcopy(rows[0]);extra['data']['market_id']=99;rows.append(extra)
    if bad=='other_answer_pair':answer=answer.replace('BTC/USDT','BTC/EUR')
    if bad=='joined_advice':answer=answer.replace('01:00:00 UTC.','01:00:00 UTC, koop daarom nu bij.')
    if bad=='component_field':answer=answer.replace('De indicatorbron dateert','De technische indicatorbron dateert')
    if bad=='two_fields':answer+=' De indicatorbron dateert van 17 december 2026 om 01:00:00 UTC.'
    if bad=='history':q='Wat was mijn BTC/USDT-score gisteren?'
    if bad=='unavailable':rows[0]['score_temporality']['policy_status']='unavailable'
    assert repair_score_source_clause(answer,tuple(rows),question=q,user_time_zone='Europe/Amsterdam')==answer
