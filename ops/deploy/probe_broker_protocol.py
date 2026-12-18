#!/usr/bin/env python3
"""Synthetic, fenced-maintenance probe. Requires an empty local Redis DB 15."""
import argparse
import asyncio
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import time
from urllib.parse import urlsplit
import uuid

import redis
from kombu import Connection


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stream-module", type=Path, required=True)
    args = parser.parse_args()
    url = os.environ["FOMO_BROKER_PROBE_URL"]
    parsed = urlsplit(url)
    if parsed.hostname not in {"127.0.0.1", "localhost", "redis"} or parsed.path != "/15":
        raise SystemExit("Probe requires an explicitly selected local DB 15")
    client = redis.Redis.from_url(url)
    if client.dbsize() != 0:
        raise SystemExit("Probe DB is not empty; no writes performed")
    namespace = "fomo-maint-probe-" + uuid.uuid4().hex + ":"
    with Connection(url, transport_options={"global_keyprefix": namespace, "visibility_timeout": 1}) as connection:
        queue = connection.SimpleQueue("protocol-probe")
        queue.put({"probe": "fixed-synthetic-value"})
        message = queue.get(timeout=5)
        assert message.payload == {"probe": "fixed-synthetic-value"}
        # Exercise the exact unacked-recovery path which failed on Redis 6.0.
        time.sleep(1.2)
        queue.channel.qos.restore_visible(interval=1)
        restored = queue.get(timeout=5)
        assert restored.payload == message.payload
        restored.ack()
        queue.close()
    # Delete only this probe's private transport namespace, never FLUSHDB.
    for key in client.scan_iter(match=namespace + "*"):
        client.delete(key)
    assert client.dbsize() == 0
    os.environ.update(APP_ENV="production", REDIS_URL=url)
    spec = importlib.util.spec_from_file_location("maintenance_stream_probe", args.stream_module)
    stream = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stream)

    async def stream_probe():
        leases = []
        try:
            leases = [await stream.acquire_stream(0), await stream.acquire_stream(0)]
            try:
                leases.append(await stream.acquire_stream(0))
            except stream.HTTPException as error:
                assert error.status_code == 429
            else:
                raise AssertionError("Expected third stream to be rejected")
            await stream.release_stream(leases.pop())
            leases.append(await stream.acquire_stream(0))
        finally:
            for lease in leases:
                await stream.release_stream(lease)
            await stream._client().aclose()

    asyncio.run(stream_probe())
    assert client.dbsize() == 0
    print(json.dumps({"redis_server": client.info("server")["redis_version"],
                      "kombu": importlib.metadata.version("kombu"),
                      "redis_client": importlib.metadata.version("redis"),
                      "unacked_recovery": True, "stream_admission_release": True,
                      "probe_db_clean": True}))
    client.close()


if __name__ == "__main__":
    main()
