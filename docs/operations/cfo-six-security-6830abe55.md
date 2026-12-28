# Security source review — 6830abe550ba802d1bec0fd9a8fd7b46eba7ef58

**Verdict: NOT CLEARED (P2, owner/identity selection).** Read-only source review of the delta from `6b138fa8320ad3e18d1378c51ee7942236e0982f`. This is not a runtime or release verdict.

The new `simple_reference_question` closes the reported same-clause `waarom heet hij rustr?` bypass. The review found another route through the same page-bot selector: `_page_bot_reference_is_unqualified` takes only the text before the first `.`, `?`, `!`, or `;` after a bot reference. It does not inspect a later pronoun-based name or identity correction. `_has_explicit_bot_name` does not recognize the later `hij heet rustr`. Consequently `_refers_to_open_bot` returns true and a page bot may be selected despite the user's additional unknown bot identity.

Public, read-only pure-function repro against this exact SHA:

| Message | `_page_bot_reference_is_unqualified` | `_refers_to_open_bot` |
| --- | --- | --- |
| `Mijn BTC-bot? Waarom heet hij rustr?` | true | true |
| `Mijn BTC-bot, wat is zijn status? Waarom heet hij rustr?` | true | true |
| `Mijn BTC-bot is actief. Hij heet rustr.` | true | true |
| `Mijn BTC-bot, waarom heet hij rustr?` | false | false |

The first three should require ordinary owner/name resolution or a directed clarification before a page bot is used as the named subject. This is the same security boundary as the earlier unknown-name repair, now crossed at a sentence boundary.

I checked the exact product diff, `git diff --check` (clean), the page-reference call sites, and the 30 existing B18 controller parametrizations; all 30 passed locally. Those tests cover the single-clause variants but do not cover the three reproductions above. I found no action/auth/API change in this delta. The earlier selected-bot valuation and partial-answer controls were unchanged by this patch. Parent-reported six-module 1414 pass is Build evidence, not an independent test I ran. No production, protected fixtures, provider, or shared runtime were accessed.
