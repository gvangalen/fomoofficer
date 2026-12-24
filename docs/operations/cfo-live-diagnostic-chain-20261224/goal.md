# Active goal: ordinary live three-question measurement

Implement the missing live measurement chain and repeat the same three ordinary
UI questions. Do not repair coaching, question interpretation, prompts, models,
tools, answer templates, feedback subjects or action execution in this batch.
The requested result is an evidence-backed location of the first deviation,
not an assumed improvement in coaching quality.

## Questions and test boundary

Use the existing authorized ordinary test USER and its visibly selected AAPL
Paper bot and linked plan. Start one new normal UI conversation. Ask each once:

1. Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.
2. Waarom past dit bij mijn opgeslagen handelsstijl? Lees alleen.
3. Wat is de huidige basisinleg van mijn strategie? Lees alleen.

Do not substitute the protected FINN fixture or a local account for live QA.
No orders, activation, confirmations, preference changes, fixture mutation or
feedback clicks. Read-only own-run checks and the bounded encrypted export are
within scope. Stop consent and revoke the test session after export. There is
no automatic 14+4 run, coaching repair or quality-comparison experiment afterward.

## Measurement

Keep the submitted UI context, effective server context, all actual visible
Responses SDK requests/results, tool inputs/results, original visible model
text, server publication and actual rendered DOM text separate. Browser receipts
are explicitly untrusted observations. Never capture hidden/opaque provider
reasoning, authentication headers, credentials, auth SID or private keys.
Capture failures remain incomplete evidence and never change the normal answer.

SDK kwargs and visible outputs are the measured boundary, not a claim about
unobservable wire bytes or hidden provider reasoning. Previous-response links
and purpose labels are evidence, not an inferred account of the model's thoughts.

Use the user's four-stage meetlat for every question:

| Stage | Check |
| --- | --- |
| 1 Question understanding | Visible interpretation, goal and prior context |
| 2 Data and contracts | Actual selected/read sources, parameters and available capabilities |
| 3 AI answer | Facts, personal relevance and decision help in visible model output |
| 4 End result | Published and rendered answer, plus only explicitly authorized actions |

Each stage is passed, failed or not ascertainable. Identify the first proven
deviation and retain the evidence. Text inequality alone does not establish a
semantic failure; report the actual lost or changed meaning where established.

## Release and QA

The implementation is default-off, owner-self-consented, protected-owner
excluded, bound to the current authenticated SID, conversation, run and pinned
QA recipient, and limited to three new runs and at most twenty minutes. The
Operations activation expires after one hour. Ordinary deploy/rollback disables
it. See [Operations boundary](operations.md).

Build completes local backend/frontend, real-provider and worker action gates,
CI, deployment and public exact-SHA checks. Independent QA owns the ordinary
authenticated live test, recipient private key, ciphertext export/decryption and
verdict. Build does not invoke the QA export workflow or read raw decrypted
traces. Only declassified case evidence is handed back.

After the last default Auto Deploy, Operations may activate only diagnostic
capture on the same exact main SHA with the approved public recipient key;
the READ coach canary remains off. Wait for the last successful deployment,
matching frontend/backend SHA and no pending newer release before live QA.
Freeze main/deploy through its terminal verdict. Technical trace completeness
and coaching/content acceptance must be reported separately.

## Retained local findings

The original ordinary UI baseline and the first instrumented local attempt
remain failures. In the first local attempt, only API and real DOM events were
captured because the single-slot interactive worker held its candidate-run
database session while the observation attempted another session. A real local
pool witness returned binding / timeout / binding before, inside and after the
outer session. The capture-only repair releases that unit before SID/lease read;
it does not increase the pool or change coaching.

The subsequent independent local UI test on source
`322eb6546c0260723813a1287280b7f79a9b93d9` captured all three turns, six SDK calls
and 24 encrypted events. It found retained model answers being replaced between
`responses_exchange.answer` and terminal `response_json.content` in turns 1 and
2; turn 2 lost the requested swing/4H-style comparison. The exact internal
function was not proven. [Declassified local report](local-ui3-qa.md).
This finding is not yet a production result and is deliberately not repaired
in the measurement release.
