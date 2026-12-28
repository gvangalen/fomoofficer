# Security + structural source review — 18ff785681cfa005b5747eadaa6ec8d2918daff4

**Verdict: scoped source CLEAR.** Read-only review of the clean `cfo-provider100-three-contracts` commit against cleared `7f531c62772508372f1e3a044506dce213e8e7c7`. This is not provider, full-release, or live QA acceptance.

## Own checks

- Inspected all four changed application modules and the three new public tests/fixtures, plus the owner/conversation-bound previous-response loader, existing owner bot selector, market certificate, and final answer guards. No auth, action executor, API/tool, storage, or client change in this commit.
- Ran the new public source-contract, real two-bot FrontDoor, legacy parent-band, and historical price tests: **45 passed**.
- Ran public in-memory probes: owner/bot marker with wrong owner, boolean/zero ID; two-bot history status `unavailable`; legacy parent inventory child with wrong strategy ID, symbol, or pair; and an action-mixed stock question against both this commit and the 7f base. No DB, HTTP, provider, protected fixture, production, or product write.

## Security and structural boundaries

1. **USD rejection recovery:** An invalid free USD level is discarded, then a coach answer is rendered from current owner evidence and rechecked by `_checked_minimal_read_answer` plus the ordinary outer USD price gate. The new test preserves MSFT/USD plan 90–100, score 50, saved hold reason, and separate EUR position/cost without assigning USD to unconfirmed entry/stop. A missing parent prevents completion. The action-mixed stock probe produced the same bounded “do not buy while market closed” response on 18ff and the frozen 7f base; I measured no new action authority.
2. **Deictic selected bot:** FrontDoor's page bot ID passes through the existing owner lookup before dependent reads; model/page quote selectors are removed. The marker is generated after the read and identifies only owner and bot. The final path independently requires matching completed active setup, linked strategy and linked bot IDs before rendering the current source answer, then applies source, score, price, coverage and turn checks. Wrong-owner, boolean and zero marker IDs do not form a render subject; missing linked strategy does not complete in the public controller test. Portfolio focus uses the verified bot ID and does not change action tools.
3. **Two owner bots:** The real FrontDoor contract requests both positive bot IDs without applying one page/asset pair to both. The source partial labels each bot, environment, decision moment, bound/unbound pair, and stored reason separately; no order is inferred from a decision. A directed pair question is asked for the unbound actor. An unavailable history row could create an intermediate factual-source draft, but my full-controller probe yielded clarification without either bot as a completed fact; the terminal source gate remains decisive.
4. **Explicit new pair and legacy saved parent:** The short ETH/EUR follow-up may inherit only the prior *question type* from an immediate completed response loaded for the same owner and conversation. It reads the new exact pair and does not inherit the BTC page subject or band. A legacy bot's saved parent band is shown separately from an unbound decision market; the named pair score is not attributed to the bot's decision. I mutated that inventory child to a wrong strategy, asset, or pair: the internal renderer attempted the saved band, but the full FrontDoor/final controller returned `current_owner_sources_conflict` without the band. The final conflict gate is essential to this safety property.

## Limit

These are source and public in-memory checks. I did not assess the full backend/provider/worker/CI gates, deployment, production, or independent live QA. The server bot marker is an actor hint; successful parent, score and market reads remain separate proof obligations in the final answer path.
