# Uncertain live bot order recovery

The exact BTC/EUR manual Live-order pilot is fail-closed unless the backend
environment contains `FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT` with precisely one
`USER_ID:BOT_ID` binding. The same binding is checked when issuing a five-minute
preflight checkpoint and again before a confirmation can consume it. Removing
the binding stops new submissions even if a checkpoint already exists. The
pilot reserves Bitvavo integer `operatorId` values `1000000 + BOT_ID` for this
integration; do not reuse that range for another integration on the same
Bitvavo account. Confirm that the API key has no Withdraw permission before
any real pilot submission.

New legacy manual and automatic Live submissions are disabled. Paper
execution and read access to existing Live orders remain available.
The exact pilot reserves the maximum accepted settlement fee (10% of
gross buy value, rounded upward in EUR; or 10% of base quantity on sale)
inside existing limits and balances. This is a conservative safety reserve,
not the actual exchange fee. Only confirmed exchange fill fees are booked.

`sending` and `unknown_exchange_state` block new live orders for the account.
They mean the exchange may have accepted an order even if its ID was not
saved locally, or its returned identity was incomplete. Never retry the
original submission with a new idempotency key.

Use this procedure only from the backend runtime with its configured database
and exchange connection. Record the local user ID, order ID, bot, asset, side,
quantity, exchange, submission time, operator and incident ticket. Inspect the
account's exchange orders and fills around that time. Keep the account blocked
if the outcome is still uncertain.

After the `2026_10_15_bot_order_recovery_audit.py` migration is applied, run
the following from `backend/fomoofficer-backend`:

```bash
python3 backend/scripts/recover_uncertain_bot_order.py \
  --user-id 123 --order-id 456 --action attach_exchange_order \
  --exchange-order-id EXCHANGE_ID --operator-id OPERATOR \
  --evidence-reference INCIDENT_TICKET \
  --confirmation 'I VERIFIED THIS EXCHANGE ORDER'
```

The script fetches that order using the original account-bound exchange connection
and durable Bitvavo client ID, checks ID, full EUR pair, side, quantity and limit price against the local order,
rejects an ID already linked to another order, saves the exchange
ID and an audit event atomically, then invokes fill reconciliation. When the
local order already has an exchange ID, pass that exact ID: the script cannot
replace it or mark the order absent. Exact Bitvavo orders also require the
original API key and a matching `clientOrderId` read from Bitvavo. If the
exchange cannot return or verify it, leave the order blocked and escalate.

The former `verified_no_order` action is disabled. A negative exchange
snapshot cannot prove that a paused worker or delayed request will not
submit afterwards. The order and account stay blocked; escalate the incident
if positive exact order evidence is unavailable. Legacy uncertain intents
without a durable client ID also require manual incident investigation and
must not be attached by approximate price/quantity matching. Do not edit
database order states to bypass this restriction. Late acknowledgements may
not overwrite recovered or settled states. Bitvavo only guarantees client
ID uniqueness among open orders; it is not a permanent resend token.

See the [Bitvavo Create order API](https://docs.bitvavo.com/docs/rest-api/create-order/)
and [fee schedule](https://bitvavo.com/en/fees). Do not put API keys, personal
data or raw exchange exports in the evidence reference. Recheck the bot and
portfolio after verified recovery.
