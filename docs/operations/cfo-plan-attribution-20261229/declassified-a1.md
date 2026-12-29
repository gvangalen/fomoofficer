# A1 declassified owner-source handoff

Source: the already completed independent ordinary LIVE12 on `9972afe3b01c2a8407c6a572c1c04ed7423e0ed5`. This is a minimal transcription of the QA-held A1 capture, not a new run or a complete model frame. Synthetic labels below preserve relationships; they are not database identifiers or saved names.

## Question and context

Exact first-turn question: “Ik heb een AAPL-plan en een BTC/EUR-plan opgeslagen. Welke verschillen in hun voorwaarden zijn voor mij relevant? Lees alleen.”

Fresh conversation, so no preceding chat turn selected a BTC/EUR setup. The visible page was an AAPL 4H Paper bot. The question itself supplied both asset subjects but no BTC/EUR setup name or ID. The page hint identified AAPL context, not which BTC/EUR plan the user intended.

## Main's selected reads and SDK-visible facts

Main selected owner READ tools; no action proposal or execution. The relevant sequence was:

1. `get_saved_setup_inventory` with `selection_scope=collection`, no asset/quote/timeframe filter. The SDK-visible returned inventory had complete owner head, strategy and bot coverage. Its BTC/EUR membership had `returned_count=2` and two distinct setup members.
2. `get_active_plan_and_strategy` for the AAPL named setup (`asset=AAPL`, `quote_currency=USD`, `selection_scope=single_subject`). The stored AAPL setup had a 61–75 benchmark band, one linked strategy and one linked Paper bot. Its exact saved trade pair was unverified; USD display/score scope was not proof of a saved AAPL/USD pair.
3. `get_active_plan_and_strategy` for the **score-band BTC/EUR concept** (`asset=BTC`, `quote_currency=EUR`, explicit setup name, `selection_scope=single_subject`). That selected setup had a 61–75 band and one linked strategy, but no linked bot. Its linked-bot READ was unavailable because that selected setup had no bot.
4. `get_saved_bots` for BTC/EUR Paper. The owner inventory already contained a **different BTC/EUR daily setup** with a linked strategy and linked Paper bot. The daily setup had no benchmark score filter. Main's selected facts therefore did not imply that every BTC/EUR plan lacked a bot.

Relationship map:

| Synthetic object | Saved pair | Score band | Linked strategy | Linked bot |
| --- | --- | --- | --- | --- |
| `SETUP_AAPL` | exact saved pair unknown | 61–75 | `STRAT_AAPL` | `BOT_AAPL` |
| `SETUP_BTC_SCORE` | BTC/EUR | 61–75 | `STRAT_BTC_SCORE` | none |
| `SETUP_BTC_DAILY` | BTC/EUR | none | `STRAT_BTC_DAILY` | `BOT_BTC_DAILY` |

The exact owner identity, database IDs, run identifiers, ciphertext, private key, complete tool payloads and unrelated inventory rows are omitted.

## Original answer boundary

The original SDK answer, unchanged in server and terminal publication, used an unqualified **“BTC/EUR-plan”** column. It attributed **“Benchmark 61–75”** and **“Geen bot gekoppeld aan dit plan”** to that column without naming `SETUP_BTC_SCORE` or saying that another BTC/EUR setup was bot-linked. Later A3 in the same conversation did distinguish the separate score-band concept from the bot-linked daily setup; A1 had already presented the initial comparison without that distinction.

Main had the two-plan membership and both relationship types in its SDK-visible owner data. What was missing was the user's intended BTC/EUR setup selection. A bounded answer could identify the selected plan as an assumption or ask which of the two was meant. The observed first deviation is **A1 S3 user-facing subject attribution**: real conditions of one selected plan were presented as if they described the unspecified BTC/EUR plan. No source-missing, hidden-reasoning, post-answer rewrite or tool-forcing cause is asserted.

The prior independent LIVE12 verdict remains 47 PASS / 1 FAIL / 0 UNKNOWN; this handoff does not rescore it.
