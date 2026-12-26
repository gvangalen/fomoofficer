# Multi-broker release goal

The user explicitly authorized final checks, merge and deployment of the
multi-broker changes after the current CFO QA has finished. The CFO peer has
released its terminal main/deploy and profile/plan/strategy slot on definitive
main `4111ba28a47ed20306bc55e18e3b8435e54453b4`. No evidence-branch or unrelated
login/WIP source is part of this release.

## Release scope

Publish owner-bound Bitvavo EU and Bybit EU account reads, Portfolio/history/
result scope, explicit fixed connection/credential selection in web and mobile,
and exact-account validation/recovery/reconciliation support. Preserve Paper
isolation, all risk and confirmation boundaries, and the finalized CFO Main
logic. Generic CFO bot updates cannot set or clear the owner-only broker fields.

This production profile enables no Live order pilot. The protected shell grant,
existing declared PM2 writers (including configured aliases), and final API/
worker environments must all prove an exactly empty pilot value. A nonempty,
missing/ambiguous effective value is refused; no grant is changed automatically.
No Bybit key is attached and no real broker order, withdrawal, transfer,
conversion or derivative action is authorized by this release.

## Controlled schema change

Before checkout, validate private old writer grants and stop/verify all declared
writers. Before the identity migration, read only aggregate inventory and block
all non-Paper orders without a proven terminal state (including null/unknown
state and environment, approved/open/sending/sent, and fully bound orders).
Missing/incomplete schema or query failures are unknown, never zero.

Legacy active Live bots without a proven account binding are paused rather than
silently mapped. This impact has been communicated to the user before release;
the actual aggregate count must be recorded from the controlled deploy. No
historic order/key identity is guessed. Preserve the existing Bitvavo history
and performance-cache epoch. Prove the final schema/catalog contract before
starting new processes.

`fcbb` lacks the new persisted broker contract and is not an allowed automatic
rollback after cutover. Keep the schema and use a broker-aware forward repair.
Before cutover, only a proven legacy state allows the compatible old writer to
restart. Unknown/partial state or missing probe refuses old-code restart.

## Required local and release gates

- Exact combined-source QA, Security and Architecture, preserving all prior red
  integration checkpoints and corrections.
- Full canonical backend and opt-in own-loopback PostgreSQL cases; complete
  actual HTTP→Redis→worker→SQL account execution/duplicate/uncertain-state matrix
  with explicit broker doubles, and independent reviewed evidence.
- Canonical real-provider18 safe action contracts plus three owned generic
  multi-broker READ turns, using a distinct synthetic database/queue/session;
  real OpenAI only, no real broker or protected QA fixture/capture.
- Web seven canonical gates/production static export and mobile six canonical
  gates; Expo exports are bundles, not native archives/device acceptance.
- One final candidate/PR with all five exact-head CI jobs successful. Merge only
  while holding the release slot; wait for final main CI and the last Auto Deploy.
- Normal verified TLS public backend health200 and frontend build-info200 report
  the same final main SHA, with no newer applicable deployment pending.

Build does not run the protected QA workflow, access sealed material or accept
its own production runtime. After immutable public identity, existing independent
QA alone checks the agreed Portfolio/binding surfaces through the normal
user interface. Normal GETs and the existing bounded technical performance-cache
sync POST are permitted; they are not described as zero database writes. No
profile/plan/strategy/bot/account/key changes, deletes, order submission,
confirmation, activation, real provider account setup or broad CFO matrix.

Real Bybit EU account/instrument/permissions and measured stable outgoing server
IP remain requirements before attaching/using a real key. HTTP stubs and SDK
contracts are not EU provider/sandbox proof. The peer CFO live content verdict
remains NOT_ACCEPTED2/3, with capture/publication3/3; this release does not repair
or relabel that separate content finding.


## Current terminal checkpoint

Definitive4111 was integrated and tested locally on a196. See [combined validation](combined-4111-validation.md): complete provideraction18 is16/18 NOT_ACCEPTED. This goal remains blocked; no release was attempted. Current production4111 is public-verified, and peer LIVE12 BLOCKED remains separate. No silent coach repair or gate waiver.
