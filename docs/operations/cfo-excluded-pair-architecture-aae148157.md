# Architecture review — `aae1481571b6e2d79fabc3c2909a7566c41de259`

Read-only review of the incremental `d8e426582..aae148157` source and tests in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No product edits or provider, protected QA, or production checks. The 641 focused tests are Build evidence.

## Scoped blocker: quoted name punctuation can be lost

The new name guard in `finn_v2_guided_read_scope.py` parses a strategy mention by splitting the rest of the question on `[.!?;]`, then normalizes by stripping `,.:;!?` and quote marks from the edges. This correctly blocks the tested distinct names (“Andere strategie” vs source “Huidige strategie”), but it can collapse a quoted, punctuation-distinct saved name. For example, a source named `Huidige strategie` and an explicit request for `strategie “Huidige strategie!”` can compare equal after the split at `!`; a source name with terminal punctuation can likewise be normalized to a different source name. A quoted character is part of the name, so the fallback could still answer from the wrong same-setup strategy when names differ only by punctuation.

Minimal correction: parse a quoted strategy name as a delimited literal **before** splitting sentence punctuation and compare its content with the source name using the repository's name normalization (case/spacing only). For unquoted trailing prose, retain the conservative fail-closed behavior; punctuation at the end of an unquoted question is ambiguous. Add a negative for a quoted punctuation-distinct name and a positive for the exact quoted name containing punctuation.

The rest of the new boundary is directionally sound: it checks optional server name constraints and refuses an unknown trailing name/composite request. It does not change action execution, source reads or storage. Prior `d8e` review remains valid, subject to this name edge. Full release gates have not run on this source.
