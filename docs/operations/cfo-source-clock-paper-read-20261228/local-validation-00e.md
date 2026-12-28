# Measured local validation — source00e

Application source `f4693ecff1f1ef0065e0d4c44c0aa0cb75aac6a6`; clean tested successor `00e5341230f206368dc8ae317be41216d239f352` changes only two test expectations. No application, client, ops or workflow delta between them.

## Corrected source contracts

The model may request an asset or an exact pair. The existing bot/portfolio READ canonicalizes base and quote, refuses conflicting selectors, and uses the owner bot's saved market identity for pair matching. It preserves Paper/Live and owner boundaries, exposes linked plan pair verification/conflict separately from relation names, and marks exact-pair coverage incomplete for relevant marketless bots. A config/ledger identity conflict cannot supply valued cash/position under another asset. No missing valuation is treated as proof of bot absence.

Historical report decisions are explicitly model-visible historical snapshot facts. Their legacy Amsterdam display alias was derived using an unattested naive-as-UTC convention; it is not supplied as source-time evidence. The current saved bot decision retains its actual calendar source fields and unknown zone/instant when unattested. Raw owner trace/report storage remain unchanged. Actual ResponsesLoop next SDK input regressions cover both corrected contracts. No phrase/asset/user exception, question rerouting, model decision override or post-answer modification was added.

## Gates

- Focused owning tests1337 passed; final log SHA256 `22ec572692fef9cb59a2730ce479689eb911c83a96b3fb9df32292dbc4918df7`.
- Two legacy assertion migrations preserve owner/Paper/optional-quote and market-bound SQL invariants; targeted76 passed. Independent QA and Security/Architecture found no blocker in that test-only delta.
- Complete canonical backend on00e: **11336 passed, zero failed/skipped**,3358 warnings,436.23s,exit0. All configured PostgreSQL opt-ins executed on a fresh own loopback55440 lab. Log SHA256 `4526aed4d0190e96cdbfc7114968b710f0282555eb34488e494359c57708a035`; resource proof `49dc5178fce510e32b01fc5bdf754c2e82268b351688c57fcebbbe799105c7ea`. Own PG/Redis stopped in finally.
- Fresh complete real-provider HTTP/API/Celery canonical matrix **18/18**,exit0,all contracts one attempt/dispatch, confirmation/execution/replay/owner negatives and poll/SSE checks retained. Live calls0/broker orders0. Matrix SHA256 `59963f4b1977f23166c6c42da572347082745d540854b7fdf3140b4f4f1fb9cc`;55 issued sessions revoked55/reuse401/errors0. Exact own API/worker stopped; queue0/unacked0 and own PG/Redis stopped.
- Frontend source/package/lock/export remain unchanged from67c (tree83b3a6bde896df4f9c85cf616ed1ec448ed21cc2). A separate same-source validation worktree passed all seven canonical commands: typecheck, lint:i18n, test:i18n61, test:commands193, test:proposals14, audit:high0 findings, build. Its regenerated validation export is not shipped; inherited verified client export remains unchanged.
- Scoped source QA report SHA256 `f08d02f1b206eca363961f6d7e1326de32050c3c47a7b5669842a86fb6bf4012`; Security/Architecture report SHA256 `8562ea109385dab7112fe8a0275def7d119343eb2d2b53a003367faf89457364`. Independent full/provider audit pending at preparation of this note.

## Retained negative and unknown evidence

The first full run had11301passes/2obsolete expectation failures/33lab setup errors: Root chose55442 although the multi-broker opt-in explicitly permits only own55440 or55439. No port guard or test skip was weakened; the entire canonical suite was rerun on fresh own55440 and passed as above. The old failed run/log remains preserved.

The extra local READ probe first stopped before questions on a fixture-only nonexistent daily_reports.generated_at column. Its corrected run observed all three real-provider READ answers/source7/parity and unchanged owner/foreign financial hashes, but sent an invalid empty-object logout body. The API correctly returned422; reuse returned200, so that probe remains overall RED. Later exact-owner UserRepository revocation changed active sessions1→0 with other owners unchanged; original-token HTTP reuse is UNKNOWN because the in-memory token was gone. No token was fabricated and no READ question was retried. The fresh whole canonical18 above separately proves55 valid logout/reuse401 checks. The READ observations are scoped evidence, not a fully green probe or exact live SDK/DOM acceptance.

All old LIVE12 negatives remain separate. CI, final deployment identity and the unchanged independent ordinary LIVE12 are still required; local gates do not establish broad coaching quality.
