#!/usr/bin/env python3
"""Read-only broker compatibility gate; never log a broker URL or credentials."""
import os
import re

import redis


def check_broker_version(url, client_factory=redis.Redis.from_url):
    client = None
    try:
        client = client_factory(url, socket_connect_timeout=3, socket_timeout=3)
        version = str(client.info("server").get("redis_version", ""))
        match = re.match(r"^(\d+)\.(\d+)\.(\d+)", version)
        if not match or tuple(map(int, match.groups())) < (6, 2, 0):
            raise RuntimeError("Redis >=6.2 is required by the locked Celery/Kombu runtime")
        return ".".join(match.groups())
    except Exception:
        raise RuntimeError("Broker compatibility check failed: Redis >=6.2 required; credentials omitted") from None
    finally:
        if client is not None:
            try:
                client.close()
            except Exception:
                pass


def configured_broker_url():
    # Match backend/celery_task/celery_app.py exactly; REDIS_URL is separate.
    return os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")


if __name__ == "__main__":
    url = configured_broker_url()
    try:
        version = check_broker_version(url)
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    print(f"Broker compatibility PASS: Redis {version}")
