# Local application validation: 5c1353a18

Application source: `5c1353a184cfed467f6277f977b65e68a13fb075`. The source worktree remained clean and fixed for validation. This evidence does not establish a deployed revision.

- Full backend: **9,048 passed, 11 existing skips, zero failures**, exit 0, 384.27 seconds. `/tmp/cfo-selected-name-backend-5c1353a18.log` retains every skip reason and warning.
- Complete canonical worker command: **exit 0; 18/18 contracts; 28 registry tests passed**. All additional Smart DCA migration/runtime/replay and Calendar DCA runtime/replay checks passed. Broker orders, Live bot count, Live trading calls and production connections were all zero. Artifact SHA256: `848d1071a86fc8244e087d6af0a2678fb9f0edf4628ab2674c474ad15fbaa6e6`.
- Independent bounded source QA: **2,596 passed, 332 warnings, no skips**; no blocking source finding. Source Security passed 15 targeted tests. Architecture clears its stated delta scope. See the adjacent reports.
- Actual selected-name provider reproduction: **3/3 raw, CLI 0**, all exported checks true. Independent source QA also read and accepted all three answers for that journey only. Artifact SHA256: `34a0238c2db12ab6067f63cb136a21791fd2522a85955f0cd7c4d3bead07ca07`.
- The complete 39-journey/78-turn provider matrix finished: raw **69/78, CLI 1**, all non-quality checks true. Artifact SHA256 `1ceaec58503fc9d696b8e704e2417bf4c6b8b2412b690b14133223a08da571f3`. Independent ALL78 review is **NOT_ACCEPTED_LOCAL 77/78**: the exact-name defect is closed, but a factual SOL/USDT follow-up incorrectly asks for a plan. Eight raw false failures are individually adjudicated in the adjacent report. There is no new CI, deployment or live acceptance.

The full frontend tree `a86e8589c2f3065269189ed8d0b1acec091742e1`, web tree `0fdac30f2bf6deb94dedcff2e31f347d0dd47c2f` and mobile tree `db69119fcbd3e92eebfa2f1561f2a19dbee96c93` equal upstream `79cdb2fa`. Applicable validation on that unchanged frontend tree passed: typecheck, 152 command tests, 13 proposal tests, 61 i18n tests, `lint:i18n`, complete build and dependency audit (zero vulnerabilities). This backend release does not establish native mobile acceptance.

The previous dd3 complete provider verdict remains **NOT_ACCEPTED_LOCAL 77/78** (raw 73/78, CLI 1). Original failed logs, all earlier reviews and the nonblocking same-currency/conflicting-amount diagnostic-copy P3 remain retained. No thresholds, original assertions, case sets or skips were weakened.
