"""Synthetic owner-only shell projection with isolated PostgreSQL and UNIX Redis."""

import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

import pytest
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from backend.infrastructure import database
from backend.services import finn_live_diagnostic_contract as contract
from backend.services import finn_live_diagnostic_store as store
from backend.tests.test_broker_account_identity_postgres import lab
from backend.tests.test_finn_live_diagnostic_contract import _recipient, _decrypt
from backend.tests.test_live_diagnostic_ops import VALID, config, exporter


def test_preflight_then_protected_export_real_session_store(lab, monkeypatch, tmp_path, capsys):
    connection, schema, dsn, _ = lab
    server = shutil.which("redis-server")
    if not server:
        pytest.skip("Optional private redis-server not installed")
    with connection.cursor() as cur:
        cur.execute("""
            ALTER TABLE users ADD COLUMN is_active boolean, ADD COLUMN email text, ADD COLUMN role text,
                ADD COLUMN email_verified_at timestamp, ADD COLUMN email_verification_blocked_at timestamp,
                ADD COLUMN deletion_requested_at timestamp;
            CREATE TABLE auth_refresh_sessions(jti text PRIMARY KEY, user_id integer, revoked_at timestamp,
                rotated_at timestamp, expires_at timestamp);
            INSERT INTO users(id,email,role,is_active,email_verified_at)
                VALUES (701,'lab@example.com','user',true,now());
            INSERT INTO auth_refresh_sessions(jti,user_id,expires_at)
                VALUES ('synthetic-sid',701,now()+interval '1 hour');
        """)
    engine = create_async_engine(dsn.replace("postgresql://", "postgresql+asyncpg://", 1),
        poolclass=NullPool, connect_args={"server_settings": {"search_path": schema}})
    monkeypatch.setattr(database, "async_session_factory", async_sessionmaker(engine))
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(os, "environ", os.environ.copy())
    monkeypatch.setattr(exporter, "ROOT", tmp_path)
    monkeypatch.setattr(exporter, "verify_checkout", lambda _: None)
    monkeypatch.setattr(logging, "disable", lambda *_: None)
    private = _recipient(monkeypatch)
    public = base64.b64decode(os.environ["FINN_LIVE_DIAGNOSTIC_QA_PUBLIC_KEY"])
    fingerprint = hashlib.sha256(public).hexdigest()
    monkeypatch.setattr(contract, "QA_RECIPIENT_SHA256", fingerprint)
    monkeypatch.setattr(contract, "OWNER_EMAIL_SHA256", hashlib.sha256(b"lab@example.com").hexdigest())
    monkeypatch.setattr(config, "RECIPIENT_SHA256", fingerprint)
    monkeypatch.setattr(config, "resolve_verified_target", lambda _: "701")
    env = {**VALID, "LIVE_DIAGNOSTIC_QA_PUBLIC_KEY": base64.b64encode(public).decode(),
           "LIVE_DIAGNOSTIC_REQUEST_EPOCH": str(int(time.time())),
           "LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS": "40"}
    path = tmp_path / "ops/deploy/.live_diagnostic_metadata.env"
    path.parent.mkdir(parents=True)
    metadata = config.build_settings(env, datetime.now(timezone.utc))
    config.write_settings(path, metadata)
    owner = dict(owner_id=701, session_id="synthetic-sid")
    questions = ("one", "two", "three", "four")
    monkeypatch.setattr(contract, "CONSENT_SERIES", (tuple(
        hashlib.sha256(q.encode()).hexdigest() for q in questions), *contract.CONSENT_SERIES[1:]))

    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
        socket = Path(directory) / "isolated.sock"
        process = subprocess.Popen([server, "--port", "0", "--unixsocket", str(socket),
            "--unixsocketperm", "700", "--dir", directory, "--save", "", "--appendonly", "no"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                if socket.exists() or process.poll() is not None:
                    break
                time.sleep(.02)
            assert socket.exists() and process.poll() is None
            def connect():
                return redis.Redis(unix_socket_path=str(socket))

            # Each CLI read must reload the metadata like a new Operations process.
            def invoke(empty, success):
                with monkeypatch.context() as cli:
                    cli.setattr(os, "environ", {"REDIS_URL": "unix://" + str(socket)})
                    cli.setattr(sys, "argv", ["export", "--release-sha=" + "a"*40, "--lease-ref="+lease,
                        "--recipient-fingerprint="+fingerprint, "--preflight="+empty])
                    store._redis.cache_clear()
                    try:
                        assert exporter.main() == (0 if success else 1)
                        streams = capsys.readouterr()
                        if success:
                            return json.loads(streams.out)
                        assert not streams.out
                        return streams.err
                    finally:
                        store._redis.cache_clear()

            async def write(lease=None):
                client = connect()
                try:
                    with monkeypatch.context() as patch:
                        patch.setattr(store, "_redis", lambda: client)
                        if not lease:
                            assert await store.session_active(**owner)
                            return await store.start_lease(**owner)
                        prior = None
                        for i, question in enumerate(questions):
                            run = "finn-v2-run-" + ("%032x" % (i+1))
                            assert await store.claim_run(**owner, conversation_id="chat", run_id=run,
                                previous_run=prior, fresh=not i, message=question,
                                submitted=dict(query=question, session_id="chat" if i else "new")) == lease
                            binding = dict(owner_id=701, conversation_id="chat", run_id=run, lease_id=lease)
                            for kind in ("api_entry", "capture_summary", "client_receipt"):
                                assert await store.append_event({"kind":kind}, **binding)
                            assert await store.finalize_run(**binding, complete=True)
                            prior = run
                finally:
                    await client.aclose()

            with monkeypatch.context() as app:
                app.setattr(os, "environ", {**env, **metadata})
                lease = asyncio.run(write())
                assert lease
                assert invoke("true", True)["runs"] == []
                asyncio.run(write(lease))
                assert "[preflight]" in invoke("true", False)
                result = invoke("false", True)
                assert result["capture_status"] == "complete" and result["run_count"] == 4
                for run in result["runs"]:
                    assert [_decrypt(private, e)["kind"] for e in run["ciphertext_records"]] == [
                        "api_entry", "capture_summary", "client_receipt"]
                # Neither a valid first run nor a correctly bound compromised second
                # record may reach stdout when any item violates the closed schema.
                async def inject_field(restore=None):
                    client = connect()
                    try:
                        key = store._events_key(result["runs"][1]["run_id"])
                        if restore is not None:
                            await client.lset(key, -1, restore)
                            return
                        good = await client.lindex(key, -1)
                        await client.lset(key, -1, json.dumps(
                            {**json.loads(good), "cleartext": "never-export"}, separators=(",", ":")))
                        return good
                    finally:
                        await client.aclose()
                original = asyncio.run(inject_field())
                assert "[record-integrity]" in invoke("false", False)
                asyncio.run(inject_field(original))
                async def stop():
                    client = connect()
                    try:
                        with monkeypatch.context() as patch:
                            patch.setattr(store, "_redis", lambda: client)
                            assert await store.stop_lease(**owner)
                    finally:
                        await client.aclose()
                with connection.cursor() as cur:
                    cur.execute("UPDATE auth_refresh_sessions SET revoked_at=now()")
                    assert "[protected-read]" in invoke("false", False)
                    cur.execute("UPDATE auth_refresh_sessions SET revoked_at=NULL")
                asyncio.run(stop())
                assert "[protected-read]" in invoke("false", False)
        finally:
            process.terminate()
            process.wait(timeout=5)
            asyncio.run(engine.dispose())
