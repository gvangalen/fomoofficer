# Positive bot subject in mixed read requests — local source proof

Status: development evidence for the isolated successor after frozen d283. This is not an independent release verdict.

The public, synthetic mixed request asks for bot 11130's latest decision and account cash while a BTC page/model selector is present. Before the correction, the executor passed `asset=BTC` to ReviewToolAdapter, which removed the owner's SOL decision. A separate adapter test without the latest-only flag returned three owner bots instead of the requested bot. Both failures were reproduced in `/tmp/cfo-positive-bot-mixed-red.log` before the source change.

The executor now derives the positive bot ID set from the current user message for the decision subread, independent of the latest-only flag. ReviewToolAdapter restricts latest and dated decision rows to those owner IDs. Review ID, week reflection and selected historical feed card retain their separate source identities. A mixed week-reflection test reads the exact bot and still requests the week source; a reflection-only control does not gain bot authority.

FrontDoor's mixed portfolio read is owner-wide. The final controller uses the existing current owner-source partial: with a coherent complete Paper portfolio it states the saved bot decision and independently verified Paper cash. Missing cash never yields a completed decision-only answer; contradictory snapshots and an explicit Live-cash question cannot borrow Paper cash. The bot-negation control distinguishes `niet kopen met bot 11130` from `niet bot 11117`.

The 100 public matrix questions, rubric, original 19 acceptance regressions, client frontend/mobile trees, action gates and stored runtime contract were not edited. Local validation: 959 broad targeted tests passed (`/tmp/cfo-positive-bot-mixed-targeted.log`) and 23 existing bot/history/feed runtime tests passed (`/tmp/cfo-positive-bot-mixed-runtime.log`). Full backend, worker, provider, CI, deployment and independent live QA remain pending on a final reviewed SHA.
