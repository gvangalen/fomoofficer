"""Production-shaped local matrix references bind to seeded owner data."""
import json
import pytest
from backend.scripts import run_cfo_coach_quality_matrix as matrix


def test_related_references_use_actual_independent_seeded_ids():
    primary=[dict(bot_id=81,setup_name="Primary")]
    related=[dict(bot_id=93,setup_name="Related")]
    assert matrix.expand_journey_question(
        "Vergelijk {bot_id} en {related_bot_id_0}: {related_setup_name_0}",
        primary,related)=="Vergelijk 81 en 93: Related"
    with pytest.raises(ValueError,match="unresolved_related_fixture_reference"):
        matrix.expand_journey_question("bot {related_bot_id_1}",primary,related)


def test_related_seeding_reuses_same_owner_without_modifying_primary(monkeypatch):
    owner={"id":7}; calls=[]
    def seed(spec, *, existing_user=None):
        calls.append((spec,existing_user))
        return existing_user,[dict(bot_id=len(calls))]
    monkeypatch.setattr(matrix,"seed",seed)
    specs=[dict(asset="BTC",fixture="unlinked_fill"),dict(asset="AAPL",fixture="trade")]
    result=matrix.seed_related_instruments(dict(related_instruments=specs),owner)
    assert [row["bot_id"] for row in result]==[1,2]
    assert all(user is owner for _,user in calls)
    assert owner=={"id":7}


def test_shared_owner_cases_keep_full_quality_policy():
    data=json.loads(matrix.MATRIX.read_text())
    assert data["minimum_per_turn"]==10
    assert len(data["axes"])==6 and len(data["hard_failures"])==4
    additions=[j for j in data["journeys"] if j["id"].startswith("shared_owner_")]
    assert len(additions)==9
    assert sum(len(j["questions"]) for j in additions)==16
    assert all(j.get("related_instruments") for j in additions)
    assert any(j.get("workspace_hints",{}).get("quote_currency")=="USDT" and
               j["quote"]=="EUR" for j in additions)
    assert any(j.get("no_saved_stop") for j in additions)
    assert all(not spec.get("position_held",True) for j in additions
               for spec in j["related_instruments"] if spec["fixture"]=="unlinked_fill")


def test_page_bot_is_actual_related_usdt_bot_not_primary_eur_position():
    data=json.loads(matrix.MATRIX.read_text())
    journey=next(j for j in data['journeys'] if j['id']=='shared_owner_compound_asset_page_mismatch')
    hints=matrix.journey_workspace_hints(journey,[dict(bot_id=81)],
        [dict(bot_id=93),dict(bot_id=94)])
    assert hints['page']=='/bot' and hints['bot_id']==93
    assert hints['symbol']=='BTC' and hints['quote_currency']=='USDT'
    assert journey['quote']=='EUR'
    with pytest.raises(ValueError,match='invalid_selected_related_bot'):
        matrix.journey_workspace_hints(journey,[dict(bot_id=81)],[])


def test_risk_question_has_an_actual_planned_buy_fixture():
    data=json.loads(matrix.MATRIX.read_text())
    journey=next(j for j in data['journeys'] if j['id']=='shared_owner_current_risk_incidental_fill')
    assert journey['fixture']=='planned_buy'
    assert journey['no_saved_stop'] is True
