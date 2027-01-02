"""Bounded QA policy; a consent can narrow the deployment ceiling."""
import asyncio
import base64
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from backend.services import finn_live_diagnostic_contract as contract
from backend.services import finn_live_diagnostic_store as store


@pytest.mark.parametrize("raw,expected", [(None,3),("3",3),("12",12),("40",40),("41",None),("040",None),("",None),
    ("0",None),("4",None),("13",None),("03",None),("12 ",None),("12.0",None),("true",None)])
def test_only_explicit_bounded_ops_window_policy(monkeypatch,raw,expected):
    if raw is None:
        monkeypatch.delenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",raising=False)
    else:
        monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",raw)
    assert contract.owner_window_max_runs()==expected
    assert contract.MAX_RUNS==4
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


@pytest.mark.parametrize("cap",[3,12,40])
def test_owner_budget_is_only_a_ceiling_for_the_frozen_series(monkeypatch,cap):
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",str(cap))
    monkeypatch.setattr(store,"enabled",lambda:True)
    monkeypatch.setattr(store,"bound_owner_id",lambda:7)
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
    if cap != 40:
        # A legacy budget may not open a four-turn series.
        assert asyncio.run(store.start_lease(owner_id=7,session_id="own-sid")) is None
        assert not observed
        monkeypatch.setattr(contract, "CONSENT_SERIES", (("a","b"),("c","d")))
    lease=asyncio.run(store.start_lease(owner_id=7,session_id="own-sid"))
    assert len(lease)==32
    script,numkeys,args=observed[0]
    assert numkeys==6
    keys=args[:numkeys]; values=args[numkeys:]
    assert keys==(contract.session_key(7,"own-sid"),store._index_key(lease),
                  store._quota_key(7),store._lease_state_key(lease),store._lease_quota_key(7),store._lease_state_key(lease))
    ttl,window_ttl,owner_cap,raw,index,lease_cap,previous_id,prefix=values
    assert previous_id==""
    assert (ttl,window_ttl,owner_cap,lease_cap)==(1200,3500,cap,{3:1,12:2,40:10}[cap])
    assert json.loads(prefix) == {3:[0],12:[0,2],40:list(range(0,40,4))}[cap]
    row=json.loads(raw)
    assert row["run_ids"]==[] and row["conversation_id"] is None
    assert row["owner_window_max_runs"]==cap and row["stopped"] is False
    assert json.loads(index)["lease_id"]==lease
    assert contract.MAX_RUNS==4


def _ops():
    root=Path(__file__).resolve().parents[4]
    spec=importlib.util.spec_from_file_location("qa_window_ops",root/"ops/deploy/live_diagnostic_config.py")
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return root,module


def test_extended_window_requires_explicit_activation_and_fixed_expiry(monkeypatch):
    root,ops=_ops()
    now=datetime(2026,12,26,12,tzinfo=timezone.utc)
    env={"LIVE_DIAGNOSTIC_REQUEST":"1","APP_ENV":"production",
         "READ_COACH_QA_CANARY_REQUEST":"0","TRADAMIND_BUILD_COMMIT_SHA":"a"*40,
         "LIVE_DIAGNOSTIC_QA_PUBLIC_KEY":base64.b64encode(bytes(range(32))).decode(),
         "FINN_QA_USER_ID":"123","FINN_BUILD_SMOKE_USER_ID":"456",
         "LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS":"12"}
    import hashlib
    monkeypatch.setattr(ops, "RECIPIENT_SHA256", hashlib.sha256(bytes(range(32))).hexdigest())
    monkeypatch.setattr(ops, "resolve_verified_target", lambda env: "789")
    active=ops.build_settings(env,now)
    assert active["FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS"]=="12"
    assert active["FINN_LIVE_DIAGNOSTIC_UNTIL_UTC"]=="2026-12-26T13:00:00Z"
    extended = {**env, "LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS": "40",
                "LIVE_DIAGNOSTIC_REQUEST_EPOCH": str(int(now.timestamp()))}
    assert ops.build_settings(extended,now)["FINN_LIVE_DIAGNOSTIC_UNTIL_UTC"]=="2026-12-26T13:50:00Z"
    with pytest.raises(ValueError):
        ops.build_settings({**extended,"LIVE_DIAGNOSTIC_REQUEST":"0"},now)
    again = ops.build_settings(extended, now + timedelta(minutes=45))
    assert again["FINN_LIVE_DIAGNOSTIC_UNTIL_UTC"] == "2026-12-26T13:50:00Z"
    for value in ("", "1.0", "1;invalid", str(int(now.timestamp())+1), str(int(now.timestamp())-6600)):
        with pytest.raises(ValueError, match="diagnostic_request_clock"):
            ops.build_settings({**extended, "LIVE_DIAGNOSTIC_REQUEST_EPOCH":value}, now)
    for raw in ("", "03", "13", "12.0", "true", "41", "40.0", " 40"):
        with pytest.raises(ValueError):
            ops.build_settings({**env,"LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS":raw},now)
    with pytest.raises(ValueError):
        ops.build_settings({**env,"LIVE_DIAGNOSTIC_REQUEST":"0"},now)
    assert ops.build_settings({},now)["FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS"]=="3"
    workflow=(root/".github/workflows/deploy.yml").read_text()
    assert "actions/runs/$GITHUB_RUN_ID" in workflow
    assert ".created_at | fromdateiso8601" in workflow
    assert workflow.index("export LIVE_DIAGNOSTIC_REQUEST_EPOCH") < workflow.index("for attempt in 1 2")
    assert 'live_diagnostic_owner_window_max_runs:' in workflow
    assert 'LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS:' in workflow
    assert 'export FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS=3' in (root/"ops/deploy/rollback_env.sh").read_text()


def test_exact_budget_required_for_the_blind_manifest(monkeypatch):
    assert contract.consent_slots(40) == 10
    assert contract.consent_slots(12) == contract.consent_slots(3) == 0
    sealed = contract.CONSENT_SERIES
    for invalid in (sealed[:-1], sealed + sealed[:1], (sealed[0],)*10,
                    (sealed[0][:-1], *sealed[1:]), (sealed[0]+sealed[0][:1], *sealed[1:])):
        monkeypatch.setattr(contract, "CONSENT_SERIES", invalid)
        assert contract.consent_slots(40) == 0
    assert contract.consent_slots(41) == 0


def test_only_the_frozen_fresh_turns_and_immediate_chain(monkeypatch):
    from hashlib import sha256
    assert tuple(map(len, contract.CONSENT_SERIES)) == (4,) * 10
    assert [contract.series_limit(n) for n in range(10)] == [4] * 10
    assert all(contract.series_limit(n) == 0 for n in (False, True, 10, 11, 12, -1, 13, "0", None))
    frozen = [digest for row in contract.CONSENT_SERIES for digest in row]
    assert len(set(frozen)) == 40
    assert sha256("".join(frozen).encode()).hexdigest() == (
        "2ef31cce7e012176e11be29110caa73d55b6e35b795be2cd68624e522567080c"
    )
    # Exercise all ten series with ordinary synthetic messages only.
    groups = [["synthetic %s %s" % (i, j) for j in range(len(row))]
              for i, row in enumerate(contract.CONSENT_SERIES)]
    monkeypatch.setattr(contract, "CONSENT_SERIES", tuple(
        tuple(sha256(text.encode()).hexdigest() for text in row) for row in groups))
    for index, messages in enumerate(groups):
        history, runs = [], []
        for pos, message in enumerate(messages):
            history.append({"role": "user", "text": message})
            submitted = {"query": message,
                         "session_id": "new" if not pos else "own"}
            args = dict(series_index=index, run_ids=list(runs),
                        previous_run=runs[-1] if runs else None,
                        submitted=submitted, message=message, fresh=not pos)
            assert contract.authorized_step(**args)
            if pos:
                assert not contract.authorized_step(**{**args, "submitted":{**submitted,"session_id":"new"}})
            for change in ({"previous_run": "gap"}, {"fresh": bool(pos)},
                           {"message": message+"."}, {"series_index": True},
                           {"series_index": -1}, {"series_index": 10},
                           {"run_ids": runs + ["stale"]}):
                assert not contract.authorized_step(**{**args, **change})
            for extra in ({"feed_item_id": "another"}, {"query": "unrelated"},
                          {"context":{"arbitrary":"excluded"}}, {"history": history[:-1]}, {"history": history + history},
                          {"history": [{"role":"user","text":"old"}] + history[1:]},
                          {"history": [{**history[0],"extra":True}] + history[1:]}):
                assert not contract.authorized_step(**{**args, "submitted":{**submitted, **extra}})
            if not pos:
                assert not contract.authorized_step(**{**args, "submitted":{**submitted, "session_id":"old"}})
            history.append({"role": "assistant", "text": "synthetic reply"})
            runs.append("run-%s" % pos)
        assert not contract.authorized_step(**{**args, "run_ids": runs, "previous_run": runs[-1]})


def test_pinned_public_recipient_and_subject_match_deploy_contract():
    _, ops = _ops()
    assert ops.TARGET_SHA256 == contract.OWNER_EMAIL_SHA256
    assert ops.RECIPIENT_SHA256 == contract.QA_RECIPIENT_SHA256


@pytest.mark.parametrize("sizes,window,early_stop", [
    ((4,) * 10, "40", False), ((4,) * 10, "40", True), ((4,) * 10, "40", "expired"),
    ((2,), "3", False), ((2,), "12", False), ((2, 3, 2, 2), "12", False),
    ((2, 2), "12", False), ((2, 2), "12", "expired"),
    ((2, 2, 2, 2), "12", False), ((2, 2, 2, 2), "12", True),
    ((2, 2, 2, 2), "12", "expired"),
])
def test_sequenced_consent_real_redis(tmp_path, monkeypatch, sizes, window, early_stop):
    """Use only a private ephemeral UNIX socket. No default Redis connection."""
    import hashlib
    import shutil
    import subprocess
    import tempfile
    import time
    import redis.asyncio as redis
    binary = shutil.which("redis-server")
    if not binary:
        pytest.skip("Optional private redis-server not installed")
    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
        path = Path(directory) / "test.sock"
        server = subprocess.Popen([binary, "--port", "0", "--unixsocket", str(path),
                                   "--unixsocketperm", "700", "--dir", directory,
                                   "--save", "", "--appendonly", "no"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                if path.exists() or server.poll() is not None:
                    break
                time.sleep(.02)
            assert path.exists() and server.poll() is None
            asyncio.run(_exercise_window(redis.Redis(unix_socket_path=str(path)), monkeypatch, hashlib, sizes, window, early_stop=early_stop))
        finally:
            server.terminate()
            server.wait(timeout=5)


async def _exercise_window(client, monkeypatch, hashlib, sizes, window, *, early_stop):
    async def active(*, owner_id, session_id):
        return owner_id == 7 and session_id == "test"
    async def denied(**_):
        return False

    monkeypatch.setattr(store, "recipient_public_key", lambda: bytes(range(32)))
    monkeypatch.setattr(store, "_redis", lambda:client)
    monkeypatch.setattr(store, "session_active", active)
    monkeypatch.setattr(store, "enabled", lambda:True)
    monkeypatch.setattr(store, "bound_owner_id", lambda:7)
    monkeypatch.setattr(store, "activation_seconds", lambda:3400)
    monkeypatch.setattr(store, "lease_seconds", lambda:1200)
    monkeypatch.setattr(store, "source_sha", lambda:"a"*40)
    fingerprint = hashlib.sha256(bytes(range(32))).hexdigest()
    monkeypatch.setenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS",window)
    chats = [["synthetic %s %s" % (i, j) for j in range(size)]
             for i, size in enumerate(sizes)]
    monkeypatch.setattr(contract, "CONSENT_SERIES", tuple(
        tuple(hashlib.sha256(text.encode()).hexdigest() for text in row) for row in chats))
    sid = dict(owner_id=7, session_id="test")
    try:
        assert await store.start_lease(owner_id=8, session_id="test") is None
        # Aim for 94% of the lease budget after encryption including Base64.
        # Each run still has enough room for a fourth record by itself.
        large_block = "x" * (362 * 1024)
        for index, messages in enumerate(chats):
            lease = await store.start_lease(**sid)
            assert lease and (await store.start_lease(**sid)) == lease
            identity = dict(lease_ref=lease, expected_source_sha="a"*40,
                            expected_recipient_fingerprint=fingerprint)
            before = await store.export_snapshot(**identity)
            assert before["run_count"] == before["event_count"] == 0
            assert before["runs"] == [] and before["capture_status"] == "incomplete"
            prior = None
            for turn, message in enumerate(messages):
                key = "finn-v2-run-" + ("%032x" % (index * contract.MAX_RUNS + turn + 1))
                args = dict(**sid, conversation_id=f"chat-{index}", run_id=key, previous_run=prior,
                            submitted=dict(query=message, session_id="new" if not turn else f"chat-{index}"), message=message, fresh=not turn)
                assert await store.claim_run(**{**args, "message":"wrong"}) is None
                if prior:
                    assert await store.claim_run(**{**args, "conversation_id":"wrong"}) is None
                async def rejected(owner, selected):
                    return False
                monkeypatch.setattr(store, "_saved_setup_matches", rejected)
                assert await store.claim_run(**args, workspace_setup=(10,"untrusted text")) is None
                assert await store.claim_run(**args) == lease
                assert await store.claim_run(**args) is None
                prior = key
                if early_stop is True and index == 1 and turn == 0:
                    assert await store.stop_lease(**sid)
                    assert await store.start_lease(**sid) is None
                    assert await store.start_lease(owner_id=7, session_id="alternate") is None
                    assert int(await client.get(store._quota_key(7))) == sizes[0] + 1
                    assert int(await client.get(store._lease_quota_key(7))) == 2
                    return
                binding = dict(owner_id=7, conversation_id=f"chat-{index}", run_id=key, lease_id=lease)
                if window == "40":
                    assert await client.ttl(store.session_key(7, "test")) <= 1200
                    assert await client.ttl(store._quota_key(7)) <= 3400
                    assert await store.start_lease(owner_id=7, session_id="alternate") is None
                for kind in ("api_entry", "capture_summary", "client_receipt"):
                    event = {"kind": kind}
                    if window == "40" and index == 0:
                        event["data"] = large_block
                    assert await store.append_event(event, **binding)
                if window == "40" and index == 0 and turn == 3:
                    # The fourth turn must not enlarge the encrypted aggregate ceiling.
                    assert not await store.append_event(
                        {"kind": "observation", "data": large_block}, **binding
                    )
                assert await store.finalize_run(**binding, complete=True)
            if len(messages) in (2, 4):
                # Even an otherwise valid continuation cannot exceed the series.
                extra = dict(query=messages[-1], session_id=f"chat-{index}")
                assert await store.claim_run(**{**args, "submitted": extra, "fresh": False,
                    "run_id": key[:-1] + "f", "previous_run": prior}) is None
            after = await store.export_snapshot(**identity)
            assert after["run_count"] == len(messages)
            assert after["event_count"] == 3 * len(messages)
            assert after["capture_status"] == "complete"
            assert all(len(run["ciphertext_records"]) == 3 for run in after["runs"])
            if window == "40":
                # No silent grant of the next conversation before affirmative STOP.
                if index == 0:
                    total = sum(len(item) for run in after["runs"] for item in run["ciphertext_records"])
                    assert 5 * 1024 * 1024 < total <= store.MAX_LEASE_BYTES == 6 * 1024 * 1024
                    assert store.MAX_RUN_BYTES == 2 * 1024 * 1024
                    assert store.MAX_EVENT_BYTES == 512 * 1024
                assert after["run_count"] == 4
                assert await store.start_lease(**sid) == lease
            monkeypatch.setattr(store, "session_active", denied)
            with pytest.raises(ValueError, match="diagnostic_export_owner_unavailable"):
                await store.export_snapshot(**identity)
            monkeypatch.setattr(store, "session_active", active)
            if early_stop == "expired":
                # All turns were counted. Neither expiry nor a change of SID
                # proves that this session explicitly stopped its capture.
                assert await store.start_lease(owner_id=7, session_id="alternate") is None
                for item in (store.session_key(7, "test"), store._lease_state_key(lease)):
                    assert await client.expire(item, 0)
                assert not await store.stop_lease(**sid)
                assert await store.start_lease(**sid) is None
                assert await store.start_lease(owner_id=7, session_id="alternate") is None
                assert int(await client.get(store._lease_quota_key(7))) == 1
                assert int(await client.get(store._quota_key(7))) == sizes[0]
                return
            assert await store.stop_lease(**sid)
            if index < len(chats) - 1:
                assert await store.start_lease(owner_id=7, session_id="alternate") is None
            assert await store.lease_for_session(**sid) is None
        assert await store.start_lease(**sid) is None
        assert int(await client.get(store._quota_key(7))) == sum(sizes)
        if sizes == (2,):
            assert await store.start_lease(owner_id=7, session_id="alternate") is None
            assert int(await client.get(store._lease_quota_key(7))) == 1
        elif sizes in ((2, 2), (2, 2, 2, 2), (4,) * 10):
            assert await store.start_lease(owner_id=7, session_id="alternate") is None
            assert int(await client.get(store._quota_key(7))) == sum(sizes)
            assert int(await client.get(store._lease_quota_key(7))) == len(sizes)
        else:
            assert int(await client.get(store._quota_key(7))) == 9
    finally:
        await client.aclose()


def test_browser_request_binding_discards_every_history_and_limits_context(monkeypatch):
    from types import SimpleNamespace
    from backend.api import ai_assistant_api as api, finn_live_diagnostic_api as consent
    from backend.schemas.assistant_schema import AssistantChatRequest
    monkeypatch.setattr(contract, "enabled", lambda: True)
    monkeypatch.setattr(consent, "_ordinary_sid", lambda raw, owner: "own")
    raw = SimpleNamespace(headers={"x-finn-diagnostic-observe":"1"})
    workspace = dict(page="/asset", page_type="Analyse", locale="nl", symbol="AAA",
                     time_zone="Europe/Amsterdam", timeframe="Day", quote_currency="USD",
                     setup_name="synthetic", setup_id=81, asset_resolution_status="confirmed")
    history = [{"role":"assistant", "text":"unrelated"}, {"role":"user","text":"synthetic"}]
    def invoke(context):
        request = AssistantChatRequest(query="synthetic", context=context, history=history, session_id="new")
        with api._live_diagnostic_request_scope(raw, 7, request, {}, None):
            return contract.current_binding()
    binding = invoke(workspace)
    assert binding.client_request == {"query":"synthetic", "session_id":"new", "feed_item_id":None}
    assert "unrelated" not in repr(binding)
    assert binding.workspace_setup == (81, "synthetic")
    assert invoke({**workspace, "setup_id":None}) is None
    # resolveFinnSubmissionContext spreads the last visible V2 state on
    # every follow-up. Neither a clarification nor a suggested choice is a
    # history authority. Free-form extras are never kept in the binding.
    state = dict(surface="assistant",current_flow="finn_v2_visible", run_id="previous", run_status="completed",
                 clarification={"question":"synthetic"}, setup_draft=None,
                 action_draft=None, setup_options=[])
    assert invoke({**workspace, **state}).client_request == binding.client_request
    for extra in ({"surface":"other"}, {"clarification":{"question":"raw"}}, {"history":history}, {"finn_draft":{"query":"old"}},
                  {"conversation_id":"old"}, {"session_id":"other"},
                  {"memory_candidate_id":"other"}, {"other_text":"unrelated"}, {"messages":history}):
        assert invoke({**workspace, **extra}) is None
    assert contract.current_binding() is None


def test_read_result_is_passive_bounded_and_independent_of_sdk_view():
    from backend.services import finn_live_diagnostic_sdk as sdk
    record = {"results":[{"scope":"read_status","data":{"a":1, "b":2}}]}
    buf = sdk.DiagnosticCallBuffer(1,"conversation","run","lease")
    def record_read():
        sdk.record_read(call_id="call", tool="read", result=record)
    record_read()
    assert not buf.events
    with sdk.capture_calls(buf):
        record_read()
        record["results"][0]["data"].pop("b")
        buf.request({"model":"synthetic","input":[{"type":"function_call_output",
                    "call_id":"call","output":json.dumps(record)}]})
        assert buf.events[0]["result"]["results"][0]["data"] == {"a":1, "b":2}
        assert json.loads(buf.events[1]["request"]["input"][0]["output"]) == record
        assert buf.events[0]["call_id"] == "call"
        assert not buf.incomplete
        record["secret"] = "denied"
        record_read()
        assert buf.incomplete and len(buf.events) == 2 and record["secret"] == "denied"
    record_read()
    assert len(buf.events) == 2


def test_read_observations_never_extend_the_existing_limits():
    from backend.services import finn_live_diagnostic_sdk as sdk
    buf = sdk.DiagnosticCallBuffer(1, "conversation", "run", "lease")
    with sdk.capture_calls(buf):
        for i in range(sdk.MAX_CALLS * 2 + 1):
            sdk.record_read(call_id=str(i), tool="read", result={"status":"completed"})
    assert len(buf.events) == sdk.MAX_CALLS * 2 and buf.incomplete
    assert buf.incomplete_stage == "observation"


def test_pending_then_poll_completion_keeps_web_surface_during_all_followups(monkeypatch):
    from backend.services.finn_v2_visible_delivery_service import FinnV2VisibleDeliveryService
    from backend.schemas.assistant_schema import AssistantChatRequest
    from backend.api import ai_assistant_api as api, finn_live_diagnostic_api as consent
    from types import SimpleNamespace
    monkeypatch.setattr(contract, "enabled", lambda:True)
    monkeypatch.setattr(consent, "_ordinary_sid", lambda raw, owner:"own")
    raw = SimpleNamespace(headers={"x-finn-diagnostic-observe":"1"})
    service = object.__new__(FinnV2VisibleDeliveryService)
    for i, series in enumerate(contract.CONSENT_SERIES):
        for j in range(1, len(series)):
            run = "previous-%s-%s" % (i, j)
            pending = service._pending_contract(trace_id="trace", run_id=run,
                                                status="running", conversation_id="own")
            # Visible terminal update retains pending fields before the next
            # submission merges the latest assistant state over the page.
            state = {**pending["state"], "current_flow":"finn_v2_visible", "run_id":run,
                     "run_status":"completed", "clarification":{"reason":"choose"} if j == 1 else None,
                     "setup_draft":None, "action_draft":None, "setup_options":[]}
            assert state["surface"] == "assistant"
            req = AssistantChatRequest(query="synthetic", session_id=pending["session_id"],
                context={"page":"/setup","locale":"nl","time_zone":"Europe/Amsterdam",**state})
            with api._live_diagnostic_request_scope(raw,7,req,{},None):
                binding = contract.current_binding()
                assert binding and binding.client_request["session_id"] == "own"
                assert "clarification" not in repr(binding)


@pytest.mark.parametrize("confirmed", [True, False])
def test_stop_requires_store_confirmation(monkeypatch, confirmed):
    from fastapi import HTTPException
    from backend.api import finn_live_diagnostic_api as api

    async def owner(*args):
        return 7, "test"

    async def stop(**kwargs):
        assert kwargs == {"owner_id": 7, "session_id": "test"}
        return confirmed

    monkeypatch.setattr(api, "_csrf", lambda *_: None)
    monkeypatch.setattr(api, "_owner", owner)
    monkeypatch.setattr(api, "stop_lease", stop)
    if confirmed:
        assert asyncio.run(api.stop(object())) == {"status": "stopped"}
    else:
        with pytest.raises(HTTPException) as error:
            asyncio.run(api.stop(object()))
        assert error.value.status_code == 409
