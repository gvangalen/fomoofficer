# Local correction after b86 source review

Status: isolated source candidate; independent exact-pin QA and Security review pending. No provider, HTTP, database writes, worker, CI, deployment or live QA ran for this correction.

The immutable b86 review found two P2 families: a USD market quote could license a dollar-denominated claim about an official EUR position value, and current BTC/ETH risk answers omitted the saved proposal status and the known absence of a saved stop.

The monetary boundary now checks each USD token in a portfolio answer against a local, positive source role. A quote must match one completed USD market observation, including its instrument and source moment; a saved USD basis amount must match one completed USD strategy. The separately labelled native USD estimate retains its exact quantity × quote proof. Unknown USD roles fail closed and the ordinary amount, currency, entity, price, time and turn checks still run. This addresses the measured EUR-value/foreign-unit family; it is not a universal natural-language money parser.

The existing current owner-source renderer labels `persistence_status=planned` as a planned proposal. The existing risk finalizer names a missing saved stop only when the matching completed strategy explicitly supplies `stop_loss=None`; otherwise it retains its bounded stop-order uncertainty. It does not infer a fill from a decision or a live stop order from plan data.

Local checks: all `test_cfo_*.py` modules passed **2,280/2,280** after the source-role and risk changes; the original `test_finn_v2_responses_tool_runtime.py` passed **1,229/1,229**; the final focused role/producer checks passed after the last narrow pair and wording assertions. The original 54 journeys/100 questions, rubric, runner, 19 preserved safety assertions and client92c trees were not changed. The 0149 provider result remains 95/100 by independent content review and is not superseded by these local tests.
