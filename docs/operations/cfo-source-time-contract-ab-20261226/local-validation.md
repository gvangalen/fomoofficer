# Stored score source dates — final local validation

Tested application: `137a410c4101d6e89cdcb6b1ac3a5da7e9a02ee9`, based on definitive main/live `fcbbd70584418bc24d8f08b3d6d1abad639da8e1`. The next candidate changes only evidence/status. No PR, deployment or new live result is claimed here.

## Implementation and retained failure

Only the B minimal preservation selected by comparison2 is implemented. The original owner indicator row supplies its stored registration date before legacy UTC display conversion. A verified score row may carry that date only through its existing source binding. The model sees date-only provenance and returned-row completeness, while source time, timezone, precision, instant and globally oldest measurement remain unknown. Report date and an independently attested score-check clock remain separate. No compact C2 block, semantic answer replacement, new model, dependency or action-contract change is included.

The first implementation `c224c31af80e5a0695365cad8d9def3d428caea8` passed unit/full tests but failed the actual worker SDK-date assertion. Its producer omitted empty categories in a partial score assessment; the strict model-view shape check then rejected the provenance. That RED capture is retained unchanged. Successor137 preserves empty categories in producer and validator, retains exact shape/source/count checks, and tests both separate SDK serializers. A defensive second projection rejects a model view rather than erasing its date; actual double projection was not established as the worker failure.

Retained failure record SHA256 `1b2ec2ced921e9909594ede6310024d34551dff0aaf6094901731b9578d24316`.

## Measured final-source gates

| Gate | Result |
| --- | --- |
| Complete canonical backend | 10,830 passed / 48 existing skips / 3,055 warnings, 512.56s, exit0. Log SHA256 `431115ad2dd6f8562833edb61f6d08ac91ddf169aa15ec977ca75c5411cac379` |
| Independent local READ3 | 3/3 accepted within own synthetic scope; positive original registration date in actual final SDK input, unknown source clock/zone, benchmark null; original Main text equals exchange/terminal/HTTP. No DOM or per-turn SSE claim. Report SHA256 `3d46c7e087088cea61abfd331ba0cbab40230831a21ad1c127584ade41540fad` |
| Full real-provider/worker action18 | Complete18/18 PASS, first dispatch/attempt, explicit confirmation/execution/replay, foreign rejection and polling/SSE parity; zero broker/Live/production calls. Matrix SHA256 `bce4b167158dfb2c71eb32bc828da53d4e9a353db4fc4d61dbdac4b818320a73`; exit report SHA256 `1748326cc4a2115f60ef08827188bd9e0d577d59957a65cf1fa83c6c1ffebab8` |
| Independent gate review | Local READ3/action18 scoped accepted. Two additional incomplete-follow-up diagnoses are not positive coverage; see report. SHA256 `eaf0135697ca6cbcd820107f73caed908e5521136ccf01763c5328686be07af1` |
| Independent source review | QA766 relevant tests; Security/Architecture owning17 tests and scoped SOURCE CLEAR, SHA256 `b99e968abe5f2f955d456dfb46950ae7ee886a33edaadac07d4f27d2cd4f2a4b` |
| Frontend/mobile/Ops/workflows | Byte-identical to fcbb: frontend724dadab, mobile4bec3e86, Ops5bdb899f, workflowsc3bc199d. Existing exact-byte client gates and successful main CI51968588052 remain applicable; candidate CI must run again. No client/native change in this batch |

Own API/worker stopped after each run; local data/queues preserved. Older negative comparisons and runtime results remain retained. Peer multi-broker WIP and its separate strategy-to-setup READ failure are excluded and are not certified by this run.

## Release and independent live scope

Peer explicitly released and then confirmed the main/deploy slot. Root reserves it for one candidate and the exact ordinary live3. Require exact PR CI, final main CI, last Auto Deploy, public backend/frontend HTTP200 with identical final SHA and no pending newer deployment. Build verifies only public identity; independent QA owns ordinary authenticated live execution and private measurement.

After activation on the same SHA, ask once each in one new conversation:

1. Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.
2. Waarom past dit bij mijn opgeslagen handelsstijl? Lees alleen.
3. Wat is de huidige basisinleg van mijn strategie? Lees alleen.

QA uses the four-step measure, actual final SDK source presentation and original response versus real DOM. No protected workflow/fixtures/14+4, orders, proposals/confirmation, or production profile/plan/strategy/settings/feedback writes. The existing ordinary browser and recipient were passively confirmed ready; this is not a live verdict.
