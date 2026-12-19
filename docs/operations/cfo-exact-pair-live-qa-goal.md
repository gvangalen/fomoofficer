# Independent live QA goal — exact trading-pair score coaching

User request: fix CFO using the EUR score in a BTC/USDT question, complete local validation, deploy and independently retest. This goal does not become active until Build supplies the final public main/backend/frontend SHA and completed CI/Auto Deploy proof.

Environment: existing authenticated Codex-browser test account; existing read-only protected runner profiles only. No ordinary-account mutations, fixture creation, bot changes, proposal confirmation, execution or Live orders.

Required browser scope:

- Re-run the prior 30-turn live coach regression scope from the existing plan-source goal on the final SHA. Retain the exact selected EUR score-free setup, AAPL saved decision reason, bot304 historical fill/follow-ups, snapshot source clocks and refresh behavior.
- From the BTC/EUR analysis page, start a genuinely new chat and ask exactly: “Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.” Independently compare actual visible BTC/USDT versus BTC/EUR benchmark values and oldest source moments. The first answer must bind the plan and score to BTC/USDT, or explicitly state only that exact source is unavailable. A later corrected answer cannot turn a first-turn mismatch into a pass.
- Repeat after refresh and a new conversation. Test the reverse EUR question from a USDT page and another supported existing account asset where owned data is available. If absent, label that live case UNTESTED; do not create production data to satisfy it.
- Keep an unbound legacy bot's saved plan separate from an explicit analysis pair, account-wide holdings, the current valuation pair, a historical fill's own pair and the decision/order link.
- Record useful, direct plan coaching and factual source correctness. Preserve all failures; finish the agreed supported matrix before one terminal verdict.

Protected runtime scope: `auth_preflight`, then `existing_run_transport_audit`, sequentially on the final SHA, manifest none and all business-fixture/confirmation/execution/Live flags false. Use only the established supported owner/read profile. Bounded temporary authentication and revoke/reuse401 are permitted by that existing profile. Build does not invoke or inspect protected fixture data. Protected owner transport evidence does not establish inaccessible fresh browser-owner raw transport/order fields.

The local public development matrix has 27 journeys/52 turns, including eight new cross-page exact-pair turns; it is not a supported 52-case production fixture manifest. Unsupported full controlled-production fixture creation remains UNTESTED and is not waived into acceptance.

QA owns identity preflight, actual browser/transport execution, sanitized report and terminal ACCEPTED/NOT_ACCEPTED for the measured supported scope. No main/deploy changes during official QA.
