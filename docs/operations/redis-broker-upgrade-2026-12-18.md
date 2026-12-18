# Redis broker upgrade and rollback proof

Status: production Redis 7.2.17 active; application repair deployment pending.

## Production result

The frozen production procedure completed successfully on 18 December:
Redis 6 -> Redis 7 -> actual Redis 6 rollback -> final Redis 7. All sixteen
databases, persistent queue order/values, absolute expiry and immutable backup
checks passed. The four synthetic production keys were removed exactly.
Initial surviving keys: 102479; final: 102438. The difference consists of
natural cache TTL expiry; no persistent queue/data mismatch was accepted.
The script reported `application_writers: still_stopped` before resumption.

The final private evidence and immutable backup are under
`/var/backups/fomo-redis/cutover-20261218-b` (root-only). The original packaged
Redis 6 binary remains installed. Effective systemd ExecStart points at the
7.2.17 binary, with the redis user, NoNewPrivileges, ProtectHome, ProtectSystem
and PrivateTmp preserved. Listeners remain 127.0.0.1 and ::1 only. Configuration
comparison confirmed authentication, network and all unrelated settings were
unchanged. All ten PM2 apps resumed online and old application backend/frontend
returned HTTP 200 before the new application deployment.

The first frozen live attempt correctly stopped at the version gate because
an existing `fomo-supervision.conf` overrode the new drop-in lexically. Its
failure path restored the Redis 6 baseline with writers still stopped. The
final override is `zz-fomo-redis-version.conf`; effective ExecStart is now
verified explicitly. Four regression cases cover both expected and incorrect
effective binaries. There are 32 focused probe/runtime/fault-injection cases.

The user explicitly authorized a safe broker upgrade preserving queues,
tested rollback, deployment of the existing CFO repair, and independent QA.
Production starts on Redis 6.0.16, loopback-only, protected mode, 16 databases,
AOF enabled, and Redis 6 RDB-preamble AOF. Celery/Kombu 5.7 cannot register
against this broker because it uses `ZRANGE ... BYSCORE REV` (Redis >=6.2).

## Binary and isolation

Redis 7.2.17 is installed alongside the packaged Redis 6 binary, under
`/opt/fomo-redis/7.2.17`. The official source archive SHA-256 is
`07c679c013fd82513299733bddf91999bbbc830351ec9ea985a533b09a595d76`.
The download hash was checked before compilation. The original binary is
retained at `/usr/bin/redis-server`. No system package replacement is needed.

Sources: [official hashes](https://github.com/redis/redis-hashes),
[Redis persistence](https://redis.io/docs/latest/operate/oss_and_stack/management/persistence/),
[Celery Redis transport](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html).

`ops/deploy/redis_upgrade_probe.py` runs on a private copied RDB, not the live
broker. Test servers expose only 0700 Unix sockets in redis-owned private
directories. Production keys, values, secrets and files never enter Git.
Reports contain only aggregate counts, pass/fail fields and file digests.

Measured private snapshot proof on the real server:

- 16 databases checked; string/list/hash/set/zset are the only observed types.
- Redis 6 baseline -> Redis 7 type/value/ordered-list comparison passed.
- Actual locked Celery 5.7 worker readiness and arithmetic task result 42 passed.
- An unacknowledged Kombu message was restored and acknowledged successfully.
- Synthetic post-upgrade list/hash/zset/expiry writes were included in a Redis 7
  plain AOF rewrite, then loaded by an actual isolated Redis 6 server.
- Ordered queue values and absolute expiration timestamps matched.
- Private rollback AOF SHA-256:
  `db9e8c7c3df1dce73bb6dc1bee0d8d19f5bbc97c038603edb0ca9eb14eee272c`.
- Baseline count 102878 and post-upgrade count 102867 reflect natural TTL expiry
  during the proof; comparison excludes keys within 2.5 seconds of expiration.
  Persistent queue keys and their contents must match exactly.

The probe rejects streams/module/unknown types rather than silently ignoring
their state. Redis 7 AOF manifests are parsed in base + incremental sequence
order; history files, path escapes, symlinks and RDB-format bases are rejected.

## Production gates

1. Confirm no deployment is active. Stop beat, API and every Celery writer.
   Wait for active tasks to finish before stopping workers. Verify no cron or
   other external producer remains and no other Redis client is connected.
2. Run `ops/deploy/redis_broker_cutover.py` as root with a unique root-only
   backup directory and the passed private proof report. It checks a stable
   full fingerprint, cleanly stops Redis, then copies all persistence files,
   original configuration and systemd drop-ins and hashes the immutable copy.
3. The script starts Redis 7 using a dedicated systemd ExecStart/Type drop-in;
   all existing user, filesystem, network and capability restrictions remain.
   Loopback, protected mode and authentication settings are unchanged.
4. With all app writers still stopped, it verifies the complete baseline,
   adds four unique synthetic DB15 keys (DB15 must have been empty), rewrites
   plain AOF and cleanly stops Redis. It first loads this exact final state in
   isolated Redis 6 and compares every surviving key and absolute TTL.
5. It then actually rolls the production service back to Redis 6 using a
   clean directory containing that tested plain AOF. It verifies the same
   state, removes exactly the four synthetic keys, and verifies the baseline.
6. It starts Redis 7 again from the tested post-cleanup AOF in a clean
   directory, verifies the full baseline and the immutable backup, and leaves
   writers stopped. On failure it preserves failed Redis 7 files and restores
   the frozen Redis 6 baseline; no application writes have resumed at that point.
7. Verify effective systemd sandbox, loopback listeners and persistence health.
   Resume the previously running applications only after all gates pass.
   Deploy the existing CFO/security candidate, verify main/public SHA parity,
   then hand off to the existing independent QA task.

This proves rollback for the frozen observed data, including synthetic writes
made under Redis 7. It is not a promise that arbitrary future Redis 7 features
can be loaded by Redis 6. A later rollback must freeze writers and repeat the
plain-AOF/actual-Redis-6 proof on the then-current data; if that proof fails,
recover with the retained Redis 7 state instead of restoring an old snapshot.

## Application rollback correction

PM2 `startOrReload` can retain a previous executable across a Python/Celery
runtime transition. `rollback_env.sh` now recreates existing backend/worker
processes from the restored configuration. A failed deletion aborts instead
of accepting the old command merely because a process is online.
