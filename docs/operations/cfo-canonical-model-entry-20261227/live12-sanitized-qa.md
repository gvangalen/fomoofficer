# Independent ordinary LIVE12 — sanitized QA verdict

Release: `67c706b69e42a92d52dbc735820418dff46e6f9a`. The existing ordinary account and selected AAPL 4H Paper context were visibly present after refresh. The unchanged twelve read-only questions were sent once, in four new conversations of three turns. All four UI leases were stopped. Four encrypted exports were downloaded privately; each ZIP SHA-256 matched its GitHub artifact digest. Capture is now OFF on the same release. No additional question, selected retry, proposal confirmation, order, Live action, account switch, or business-setting edit was made by QA.

## Measurement

**Capture complete: 12/12. Coach quality: NOT ACCEPTED.** The private ciphertexts decrypted under the QA-held recipient. All 12 runs report complete capture and completed READ terminal status. Eleven turns have two SDK calls; D1 has six. For every turn the original final SDK `output_text` equals the Responses exchange answer and terminal response content byte-for-byte. The receipt is their Markdown-rendered text; its normalized visible text matches. Each answer was also observed in the ordinary browser DOM. The client receipt is untrusted corroboration, not a substitute for that DOM observation. No hidden model reasoning is inferred.

| Turn | Question/context | Owner source | Original Main answer | User-visible result | First proven deviation |
| --- | --- | --- | --- | --- | --- |
| A1 | PASS | PASS | FAIL | FAIL | Main used an older report snapshot time as the latest bot decision time. The fresh UI showed the latest check at 23:45 CET; the model answered 05:15:33 CET. The current decision source and older report snapshot were distinct in the SDK input. |
| A2 | PASS | PASS | PASS | PASS | None observed. |
| A3 | PASS | PASS | PASS | PASS | None observed. |
| B1 | PASS | PASS | PASS | PASS | None observed. |
| B2 | PASS | PASS | PASS | PASS | None observed. |
| B3 | PASS | PASS | PASS | PASS | It explains the conditional plan/strategy distinction and identifies the separately verified current linkage. |
| C1 | PASS | PASS | PASS | PASS | None observed. |
| C2 | PASS | PASS | PASS | PASS | None observed. |
| C3 | PASS | PASS | PASS | PASS | It advised waiting under the saved score band and stale-price hold, with no order. |
| D1 | PASS | FAIL | FAIL | FAIL | Five completed `get_saved_bots` owner reads for BTC/EUR Paper each returned an empty bot list, while the refreshed ordinary UI listed the owner's BTC/EUR Paper bot. Main then said no such bot/plan/strategy could be confirmed. |
| D2 | PASS | PASS | PASS | PASS | ETH/EUR was read separately; it did not reuse BTC/EUR facts. |
| D3 | PASS | FAIL | FAIL | FAIL | The BTC/EUR Paper read again returned an empty bot list and Main published the false “no Paper bot” status. The separately requested Live read was incomplete/limited and no verified Live account status was asserted. |

Totals: **40 PASS, 8 FAIL, 0 UNKNOWN across 48 stages**. The D1/D3 source failures are a typed owner-read versus ordinary UI discrepancy. Their underlying query/adapter cause is not established by this capture. A1 is a model attribution error between available time roles, with an incorrect answer published unchanged. No post-answer correction occurred. All twelve final modes were READ with no operation ID; these are not proofs that no independent database action elsewhere occurred.

The completed encrypted archives have SHA-256 digests, in conversation order: `9ed132e39f1389c3cc4c2bbb67be5bce7160f6755d23d953feb896edb39451a5`, `2e63b401009a1e72a5266c64a51f3f174be177e2f9ad8c6e6f7e6cc346683962`, `61645980e2bfc5cd8ec3a7d74a103c7c007d044bc839e80d98590960df0825a3`, `9c889281b0a3daeaf92eac70ed47c5e2cadd5e206a247257e1b0afa3c164bdfa`. Raw captures, lease references, owner identifiers, and the private recipient key remain QA-only.

This verdict covers the ordinary twelve-turn live scope only. Earlier negative runs remain separate; local action18/full-backend and CI results do not convert these live content failures into acceptance.
