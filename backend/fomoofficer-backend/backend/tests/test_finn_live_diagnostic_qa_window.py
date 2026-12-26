"""Bounded QA policy; consent still captures only three runs per conversation."""
import asyncio
import base64
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from backend.services import finn_live_diagnostic_contract as contract
from backend.services import finn_live_diagnostic_store as store


@pytest.mark.parametrize("raw,expected", [(None,3),("3",3),("12",12),("",None),
    ("0",None),("4",None),("13",None),("03",None),("12 ",None),("12.0",None),("true",None)])
def test_only_explicit_bounded_ops_window_policy(monkeypatch,raw,expected):
    if raw is None:
        monkeypatch.delenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",raising=False)
    else:
        monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",raw)
    assert contract.owner_window_max_runs()==expected
    assert contract.MAX_RUNS==3
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_ENABLED","1")
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_UNTIL_UTC",
        (datetime.now(timezone.utc)+timedelta(minutes=30)).isoformat())
    assert contract.enabled() is (expected is not None)


def test_invalid_window_disables_existing_capture_before_redis(monkeypatch):
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS","13")
    monkeypatch.setattr(store,"_redis",lambda: pytest.fail("invalid policy must not access Redis"))
    assert asyncio.run(store.start_lease(owner_id=7,session_id="own-sid")) is None
    assert asyncio.run(store.claim_run(owner_id=7,session_id="own-sid",conversation_id="own-chat",run_id="own-run")) is None
    assert asyncio.run(store.append_event({},owner_id=7,conversation_id="own-chat",run_id="own-run",lease_id="x")) is False
    with pytest.raises(ValueError,match="diagnostic_export_inactive"):
        asyncio.run(store.export_snapshot(lease_ref="a"*32,expected_source_sha="b"*40,
                                         expected_recipient_fingerprint="c"*64))


@pytest.mark.parametrize("cap",[3,12])
def test_consent_preserves_three_per_lease_and_owner_budget_separately(monkeypatch,cap):
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",str(cap))
    monkeypatch.setattr(store,"enabled",lambda:True)
    monkeypatch.setattr(store,"lease_seconds",lambda:1200)
    monkeypatch.setattr(store,"activation_seconds",lambda:3500)
    monkeypatch.setattr(store,"recipient_fingerprint",lambda:"a"*64)
    monkeypatch.setattr(store,"source_sha",lambda:"b"*40)
    observed=[]
    class Redis:
        async def get(self,key):
            return None
        async def eval(self,script,numkeys,*args):
            observed.append((script,numkeys,args))
            return 1
    monkeypatch.setattr(store,"_redis",lambda:Redis())
    lease=asyncio.run(store.start_lease(owner_id=7,session_id="own-sid"))
    assert len(lease)==32
    script,numkeys,args=observed[0]
    assert numkeys==6
    keys=args[:numkeys]; values=args[numkeys:]
    assert keys==(contract.session_key(7,"own-sid"),store._index_key(lease),
                  store._quota_key(7),store._lease_state_key(lease),store._lease_quota_key(7),store._lease_state_key(lease))
    ttl,window_ttl,owner_cap,raw,index,lease_cap,previous_id=values
    assert previous_id==""
    assert (ttl,window_ttl,owner_cap,lease_cap)==(1200,3500,cap,cap//3)
    row=json.loads(raw)
    assert row["run_ids"]==[] and row["conversation_id"] is None
    assert row["owner_window_max_runs"]==cap and row["stopped"] is False
    assert json.loads(index)["lease_id"]==lease
    assert store.MAX_RUNS==3


def _ops():
    root=Path(__file__).resolve().parents[4]
    spec=importlib.util.spec_from_file_location("qa_window_ops",root/"ops/deploy/live_diagnostic_config.py")
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return root,module


def test_extended_window_requires_explicit_activation_and_fixed_expiry():
    root,ops=_ops()
    now=datetime(2026,12,26,12,tzinfo=timezone.utc)
    env={"LIVE_DIAGNOSTIC_REQUEST":"1","APP_ENV":"production",
         "READ_COACH_QA_CANARY_REQUEST":"0","TRADAMIND_BUILD_COMMIT_SHA":"a"*40,
         "LIVE_DIAGNOSTIC_QA_PUBLIC_KEY":base64.b64encode(bytes(range(32))).decode(),
         "FINN_QA_USER_ID":"123","FINN_BUILD_SMOKE_USER_ID":"456",
         "LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS":"12"}
    active=ops.build_settings(env,now)
    assert active["FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS"]=="12"
    assert active["FINN_LIVE_DIAGNOSTIC_UNTIL_UTC"]=="2026-12-26T13:00:00Z"
    for raw in ("", "03", "13", "12.0", "true"):
        with pytest.raises(ValueError):
            ops.build_settings({**env,"LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS":raw},now)
    with pytest.raises(ValueError):
        ops.build_settings({**env,"LIVE_DIAGNOSTIC_REQUEST":"0"},now)
    assert ops.build_settings({},now)["FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS"]=="3"
    workflow=(root/".github/workflows/deploy.yml").read_text()
    assert 'live_diagnostic_owner_window_max_runs:' in workflow
    assert 'LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS:' in workflow
    assert 'export FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS=3' in (root/"ops/deploy/rollback_env.sh").read_text()
