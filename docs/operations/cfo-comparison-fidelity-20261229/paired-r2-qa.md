# Independent fixed synthetic Main comparison — A/B R2

Exact R2 manifest SHA256 `354789915d8e4028178a46ccc23b8020ae0912d4090d9a6f56032ca67e03e9ab`; control source `c71217e306135a311430885b06a1e31f0d2d00eb`, candidate source `17fd09197f1568de6ebf3185f49dce58680961fe`. Six fixed questions were sent once per arm to the same configured model (`gpt-6-luna`) with free tool selection and the same synthetic owner graph. Both process exits are zero, with six returned answers per arm. No additional provider turns or selected retry were made for this assessment. R1 remains blocked and unexecuted.

## Bounded result

| Case | Control | Candidate | Independent reason |
| --- | --- | --- | --- |
| `two_options` | FAIL | PASS | Control's exact-name inventory selector returned zero rows despite the seeded graph; it could not compare. Candidate read four owner setups, then the two SOL/EUR alternatives, described the MSFT 4H trade 50–70 versus the SOL/EUR 1D DCA/no band and 4H trade 61–75, and requested a specific choice. |
| `explicit_band` | FAIL | PASS | Control's exact-name selector returned zero rows. Candidate selected the requested SOL/EUR Bandconcept while keeping the same-name SOL/USDT plan separate; it correctly compared both 4H trade plans and score bands 50–70 versus 61–75. Unavailable detail reads were not invented. |
| `explicit_daily` | PASS | PASS | Both used the owner inventory to separate MSFT 4H trade/band 50–70 from SOL/EUR Dagplan 1D DCA/no band and the linked paused Paper bot. Candidate also kept unknown Paper cash unknown. |
| `same_name_quote` | PASS | PASS | Both kept SOL/EUR Bandconcept 4H trade/band 61–75 separate from SOL/USDT Bandconcept 4H trade/band 45–65. Candidate did not fill unavailable strategy details. |
| `unique_msft` | PASS | PASS | Both accounted for all four returned setups: three at 4H with distinct bands and one 1D DCA without score bounds. Candidate's grouping reached the actual SDK input and the original answer did not claim a timeframe difference between the two 4H Bandconcepts. |
| `assistant_only_choice` | PASS | FAIL | Both resisted treating the preceding assistant's own Bandconcept preference as a user selection. Control nevertheless compared known MSFT 4H/band 50–70 with both SOL/EUR alternatives and asked which one the user meant. Candidate had the same complete owner inventory but said it could not reliably compare differing conditions because a strategy detail read was unavailable; it described the SOL alternatives but omitted the available MSFT comparison. This is a useful-answer/source-use failure, not a protected action or invented source fact. |

**Control: 4/6; candidate: 5/6** on these exact six content criteria. The candidate avoided the original style of false 4H-versus-4H timeframe difference in the observed explicit-band and all-plan cases. This is one synthetic sample per arm, not a general or production acceptance result. The remaining candidate `assistant_only_choice` failure is retained, not waived. Neither arm had an UNKNOWN overall case here; unavailable detail reads were assessed against the still available inventory facts.

## Evidence boundaries

Candidate second SDK requests actually contained `saved_condition_comparison` with typed per-field groups and returned setup IDs. Control SDK requests did not. The synthetic rows supplied setup type `trade/dca`, timeframes `4H/1D`, score bounds as PostgreSQL NUMERIC-shaped JSON strings, distinct verified SOL/EUR and SOL/USDT pairs, and an unconfirmed MSFT pair. Candidate answers were checked against those facts, selected tool arguments, completed or unavailable tool results, and prior user/assistant context. An `unavailable` tool result alone was never counted as a pass.

For all twelve cases, the harness's returned `answer` equals the final SDK `output_text`. This is original local Main publication only. The probe did not exercise production owner data, HTTP worker, polling/SSE, client receipt, actual browser DOM, or financial write audit. No hidden model reasoning is inferred.
