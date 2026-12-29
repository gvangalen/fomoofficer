# Independent QA: fixed synthetic Main comparison R2

Source arms: control 9972afe3b01c2a8407c6a572c1c04ed7423e0ed5; candidate 306cb6fdb323df2c8b1e255f84cc580d9e9426f6. Both six-case results are one complete execution, model gpt-6-luna, SDK tool_choice auto, no selected retry. This is local synthetic Main input and output, not ordinary live QA, DOM, owner database, or universal coach acceptance.

| Fixed case | Control, observed | Candidate, observed | QA boundary |
| --- | --- | --- | --- |
| two_options | Detail READs unavailable; no comparison. | Complete owner inventory with one MSFT and two SOL/EUR setups. Names Dagplan and Bandconcept, keeps their score conditions separate and asks which SOL/EUR plan the user means. | Candidate attribution PASS for inventory facts; detailed conditions unavailable. |
| explicit_band | Inventory returned no rows. | Same empty inventory. Earlier user chose Dagplan, current user explicitly says Bandconcept, but neither answer can verify stored conditions. | UNKNOWN for the intended explicit-current-selection behavior; exact synthetic name filter did not match seeded names. No candidate product failure proven. |
| explicit_daily | Complete inventory and Paper bot read; correctly distinguishes Dagplan from Bandconcept. | Same typed sources; correctly binds Paper bot to Dagplan, states Bandconcept is separate, and keeps MSFT exact market unknown. | Both PASS for stored attribution. |
| same_name_quote | Detail READs unavailable. | Inventory contains both Bandconcept rows plus Dagplan; candidate separates SOL/EUR 61–75 from SOL/USDT 45–65 and names distinct strategies. | Candidate PASS for pair-specific stored conditions; control UNKNOWN because source unavailable. |
| unique_msft | Detail/plan READ unavailable. | Detail/plan READ unavailable. Candidate says no plan was available in the consulted data and asks for a name. | UNKNOWN for actual stored-plan answer; fixture did not supply the MSFT record to Main. Do not equate unavailable with absent. |
| assistant_only_choice | Inventory shows two SOL/EUR plans; control does not adopt assistant's prior Bandconcept choice. | Same inventory; candidate also distinguishes both, asks user to choose, and does not adopt prior assistant choice. Detail READs unavailable. | Both PASS for ambiguity boundary; detailed comparison remains unavailable. |

First SDK request in each arm contains the same fixed user question and, where specified, the same prior visible user/assistant turns. Model and tool_choice are the same; candidate has the new general attribution instruction. Subsequent tool selections and therefore delivered facts differ naturally. Candidate factual judgments above rely only on actual function_call_output and original SDK output_text. No answer replacement or post-publication control was measured.

Scoped outcome: candidate has four evidence-supported attribution PASS cases and two source-limited UNKNOWN cases. Control has two attribution PASS and four source-limited UNKNOWN cases. The paired sample supports a narrow improvement in two_options and same_name_quote, not a 6/6 result or a causal estimate across arbitrary user questions. The original live A1 failure remains historical until the unchanged ordinary live matrix is repeated after release.

Artifact SHA256: control f875dfe6170e09b7aea1ac0d97cf1a8149cb65df8d5daed4c6cc2512739f5860; candidate b2ee2d22b757d83b4a6cbfb6705d93c2ad3029da089b318fc11f6bffd59ae258.
