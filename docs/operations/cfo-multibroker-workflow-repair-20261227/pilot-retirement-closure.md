# Separately authorized exact Live-pilot retirement

The user explicitly authorized retiring only the existing exact pilot grant and finishing deployment plus independent QA. There was no product, coach or deploy-guard patch.

One-off Ops script SHA256 `645aae9ca00fc86d20de0ca6f4ecec0604c2a16d58b21aed75d13cfb04da0a73` passed twelve local tests: dry-run; effective-empty apply; idempotence; unrelated bytes; missing/duplicate assignment rejection; same-line extra assignment/command/comment rejection; unsafe mode/symlink/multiline-syntax rejection. Independent Security/Architecture reviewed this exact script as scoped PREEXEC NO_BLOCKER. The earlier insufficient whole-line parser and its review finding were corrected before any production write.

Pinned normal SSH preflight proved exact clean4111, diagnostics/canary off and QA identity not forwarded. Remote dry-run verified candidate empty and original nonempty without printing the grant or owner binding. Apply replaced only the simple pilot assignment atomically under original private ownership/mode; no old-grant backup was written. Same-version existing rollback/reload route targeted exact4111, not a new code revision. It exited0 and passed runtime policy, deep health and required queue-consumer checks.

Postchecks proved protected value empty, all ten effective PM2 environments/metadata empty, all processes online, and both0600private PM2 dumps empty. Independent Security reviewed the sanitized proof as SCOPED OPS-CLOSURE NO BLOCKER, explicitly based on supplied proof rather than an independent remote run. No grant was restored. The unchanged AutoDeploy then succeeded; see final-deploy-proof.json.

The account-identity migration is now current. Do not execute this one-off4111 refresh after cutover, or restore a legacy grant/schema; subsequent repair must be broker-aware.

Independent FINN Production QA workflow52077613228 is active on exact6ced; its result is not yet known. Build reads metadata only, never protected logs/artifacts/fixtures.
