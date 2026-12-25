# Final independent broker account P&L QA — source6ae

Verdict: **NO_BLOCKER_SOURCE / ACCEPTED_LOCAL_QA**, exact immutable6ae320cdcb2953970b6fe9ae4812481cbb550bd5. No scoped finding remains. This is not deployment/native/live acceptance or a substitute for Build full-suite/CI gates.

## Blocker closure

- Desktop parsed-fetchAuth mismatchP1 closed: the real component uses readBrokerAccountResult, which consumes parsed payloads directly. GET uses forceFresh/signal; optional sync POST uses the same authenticated transport. Retirement is checked before starting POST and after POST completion. Independent test runs the actual transpiled component and actual transpiled repository fetchAuth, with only network/hooks deterministic doubles; it renders €200 from the fixture, proves GET→POST/include credentials/no-store/CSRF header, and proves retired pending GET cannot initiate POST.
- Opening-cursorP2 closed in source: boundary rejection advances cursor to max(previous cursor, rejected captured start, event+guard). Opening query uses captured_at>cursor, so an older source timestamp cannot cause selection of the same rejected capture again. New pure regression and retained real-PG recovery test both pass.
- Earlier rejected332 report remains unchanged: /tmp/broker-account-pnl-qa-final-332.md SHA25644c935d85d0da3a6e600c95c57ddd7b73f1a49e6af63969528cc07daa75a6990. No failed evidence waived.

## Independently executed tests

- Backend pure56/56 PASS,21 deprecation warnings,1.09s.
- Actual isolated PostgreSQL12/12 PASS,25 warnings,2.07s. Started only after explicit Security terminal/free handoff on dedicated reviewcontainer127.0.0.1:55438/brokerpnl_test. Each test created/dropped its own random schema. No connection to Build55437 or production; broker clients are deterministic local test doubles.
- Web4/4 PASS: model plus actual component/auth-transport integration and retired lifecycle case.
- Native model2/2 PASS; native source is byte-identical to reviewed332 and all model gates remain unchanged.
- git diff --check PASS; HEAD remained6ae. No QA edits; only preexisting untracked frontend dependency symlink present.

## Retained source review

Cashflow-adjusted dated broker SPOT equity result uses verified opening/frozen closing, subtracts EUR deposits and adds EUR withdrawals, including manual/bot fills through account equity and avoiding duplicate trading-fee subtraction. Missing transfer valuations/fee basis, unsupported movement/staking scope, invalid histories/duplicates/page totals, uncertain boundaries and mismatched live balances remain unknown rather than partial profit/zero. Bounded durable page scan and separate per-owner cache remain; short lifecycle lock/recheck precedes publication after RPC. Owner/key/fingerprint scope, same-row rotation, owner HTTP selection/private headers, resume, opening creation/recovery and stale GET/POST parity covered by PG tests. No FINN evidence or bot execution writer changed.

Both clients retain dated complete/account-bound/finite/arithmetic display gates, info opening/closing/deposit/withdrawal/fee facts and explicit unknown state; Live result integration does not relabel bot-ledgerP&L as broker profit. Native owner/focus/abort checks and desktop owner/retirement checks source-reviewed. Result is since disclosed first verified opening, not all-time performance. Separate cache migration and deployment inclusion reviewed; canonical full-backend/CI/export completeness remain Build-owned later gates.

## Limits and safety boundary

No production/provider/auth/real owner/holdout/protected runner, GUI interaction, financial account change, order/message/settings operation, native build or mainmerge/deploy. Local test DB fixture writes/schema cleanup are the only intentional writes. Actual-account historical coverage and provider behavior have not been independently live-tested. Existing build8 phone lacks this feature. Hook/network doubles do not prove physical small-screen/keyboard/navigation/backend persistence. Build’s synthetic visual measurement (300px width/info panel) was reported separately and is not recast as independent QA visual evidence. Other root diagnostic/CFO goals stay untouched.

Sanitized proof /tmp/broker-account-pnl-qa-final-6ae-proof.json SHA2565f0da2495e01f921c052b87d5ef78360b42c51fea07e3dce9e1ba8d2bdb60fec. Test logs /tmp/broker-account-pnl-qa-pure-6ae.log and /tmp/broker-account-pnl-qa-pg-6ae.log. Complete reviewed source hashes are in proof. Reviewcontainer is free; no test process remains from QA.
