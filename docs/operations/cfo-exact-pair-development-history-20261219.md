# Exact-pair development history before final gates

## Exact-pair score coaching repair (19 December 2026)

Phase: `LOCAL_VALIDATION`.
Only active goal: user explicitly requested fixing the first-turnUSDT/EUR
score mismatch from terminal liveQA8c432, full validation, deployment and
independent re-QA. Branch `codex/cfo-exact-pair-score-20261219`, base
main/live `8c432937b17f4c276c2f0936cefac4e751fbd044`.
Implemented shared exact pair/market read selection in coaching render and
coverage, user-written pair precedence for market-only model calls, explicit
score-pair/value provenance checks, and complete guards before typed recovery
returns. Account profile/portfolio reads remain account-wide. Exact current
pair also filters saved decision facts without inferring an unbound bot pair.
A broad outlook cannot replace the personal plan-advice contract.

Pure source reproduction failed4/4 before repair (BTC both quote directions,
SOL andETH). Baseline provider probe failed0/2accepted: its first answer read
the correctUSDTscore but replaced required advice with an outlook; the second
asked an unnecessary pair question. This is retained as a distinct development
finding, not claimed as reproduction of the exact first live score mismatch.
After repair, targeted real provider8/8 passed across BTC EUR->USDT and reverse,
SOL EUR->USDT, ETH USDT->EUR. Focused runtime1,463 tests passed before the last
parser regressions; latest exact-pair/source-focused103 passed. Frontend
current typecheck,151commands,13proposals, build and high audit0 passed; its
source/export is restored unchanged. Development Security/Architecture source
reviews report no remaining scoped blocker. Final source/backend/provider52,
action18, independent LOCAL content review, CI/deploy/liveQA remain pending.
Old44turns and thresholds are unchanged;8 new turns are added.
Frozen development sourcebef39e9f4 completed full backend7601passed/10existing
skips and canonical action18/18 with zero broker orders/Live/prodconnections.
Full provider52 raw48/52, alltechnicalchecks true; independent QA reviewed
all52 and rejected5 (47/52): two UTC/CET contradictions, two source-eligibility
promotions, one ETH exact-score followup replaced with a redundant choice.
Report `/tmp/cfo-exact-pair-qa-local-bef39e9f4.md` retains individual raw-grade
adjudications and all5 failures; no deployment. These successful technical
runs do not make that source accepted. New local repairs cover source-clock
aliases/ranges and score-source eligibility wording. The ETH root cause is
an inherited non-score match-collection row triggering a prior-score guard;
only actual bounded numeric score observations are now retained there, with
unchanged current-turn validation and existing typed source recovery.
All five captured local drafts recover to completed source-bound answers in
`/tmp/cfo-exact-pair-five-replay-dev.json`; seven new pure regressions and full
focused308pass in `/tmp/cfo-exact-pair-focused17.log`. Full final gates pending.
Development sourcefa9ea374e fullbackend/provider were interrupted after
independent Security found same-sentence wrongUTC+correctCET clock masking;
logs and partialprovider output retained as incomplete, never counted green.
IndependentQA five-replay review also found lostAAPL alternative-band topic.
Local followup segments component/oldest claims independently, preserves the
proven45–60 alternative and currentbot90–100 parent in resumed comparison,
and applies the same comparison requirement to coverage. Generic owner
reference requires question-end or end-of-input (not colon/comma) andrequiresoneownermatchingbot plus
sameIDdecisionread; multiplebots/unknownfollowingliteral are negative cases.
Focused310 passed with bothclockorders and alternative-topic/ambiguity gates;
unknown literal names aftercolon/comma/period/semicolon remain negative cases.
Independent workingdelta Security/Architecture/QA review foundno remaining
scoped blocker; allfive capturedreplays contentaccepted byQA. These are not
fullmatrix or production acceptance.
All five captureddrafts complete in `/tmp/cfo-exact-pair-five-replay-dev2.json`.
Fresh finalsource full gates and independent contentQA remain pending.
Frozen development source1f8493eca completed backend7610pass/10existing skips,
fullaction18/18 plusmigration/confirmedSmart+calendarDCA, and52providerturns
alltechnicalchecks true (raw48/52). IndependentQA readall52 andaccepted51/52:
all8newcross-pairturnsand5previousrepairs pass; soleP2score-freefirstturnomits
available50/oldest09:38:50CET. Report `/tmp/cfo-exact-pair-qa-local-1f8493eca.md`
isretained. Rootpurecounterexample: genericmentions parserreturned50/100
as a tradingpair; repeated50inclclockseconds plusALLmatchcollectionfalsely
made alabelledBTC/EURscore ambiguous. Newscore-onlypairparse drops numeric
ratios, preservinggenuinetickers(including1INCH),unknownquotesforhigherlayer
rejection,andmultipleactualpairs.6baselineunitfailuresretained. Repaired
capturedreplay includes50andoriginalclock, not aredundantnewmeasurementchoice.
No deployment; freshfinalsourcegatesremainrequired.
Frozen4093c225e completed backend7618pass/10existing skips, fullaction18/18
plusallthreeadditionalDCAchecks,52providerturns alltechnicalchecks true
(raw48/52). IndependentQA readall52andaccepted51/52; the integer-score
omission isclosed. SoleP2chosen dailyDCAsetup explanation fallsbackbecause
its ownernamecontains27nov, erroneouslytreatedasahistoricalscorequestion.
CapturedactualdataareexactEURandavailable; diagnosticneutralquestionrepairs
onewrongUTCfieldandcompleteactualquestionchecks pass. Newlocalfix requires
currentserverturncontractselectedID/fullname plusuniqueownerread/matching
instrument proofbeforeclassifyingthewholelabelasanentityselection. All
historicaldates/wordsoutsideitandhistoricalanswerclaimsremainblocked; no
stateoradvicechanges. Focused330passandfaithfulactualreplaycompletedat
`/tmp/cfo-exact-pair-dated-name-replay-dev2.json`. Earlierfailedfocused25/26
andbaselinearedevelopmentartifacts, neverpassinggates. Finalreview/fresh
fullgates remainpending, noCI/PR/deploymentyet.
Complete4093gates: backend7618pass/10existing skips, fullaction18/18+all
additionalDCAchecks; public52technicalchecksalltrue/raw48. IndependentQA
accepted51/52, soleP2selecteddatedsetup label triggeredhistoricalclockguard.
Report `/tmp/cfo-exact-pair-qa-local-4093c225e.md` andallrawartifactsretained.
NewlocalfieldrepairrequiresonecurrentverifiedcontracttargetID/fullname,
uniquecompletedownerreadname/positiveintegerID, nonpure-temporallabel and
existingselectedsource+exactpair/marketproof. It changesonlyoneattested
source-timefield, keepshistoricalquestion/answerguards(includingcompound
benchmarkscore) andpassesallfinalverifiersagain. Sourceclockfromsibling
quote/venueorambiguous/malformedsubjects cannotqualify. Faithfulrawdraft
replay `/tmp/cfo-exact-pair-dated-name-replay-dev2.json` completed; independent
QAcontent11/12 andSecurity/Architectureworkingreviewreportnoscopedblocker.
Focused330passed (`focused29`); baseline/initialredimplementationlogsretained.
Newfrozen-sourceconfirmationandfullfreshgatesstillrequiredbeforecandidate.





Frozen development attempt9f0874331 completed full backend with five failures
and public provider52 with49raw passes; no technical matrix failures, three
content failures retained. SourceQA also found the history-word exemption
could bypass current-score validation. These are development failures, not
release gates passed. Local repairs remove that exemption, keep sparse linked
strategy only through one exact integer setup parent, distinguish saved
between-X-and-Y bands, retain unavailable-report coverage, and prevent an
unknown historical purchase pair from impersonating a closed-exit request.
The old-score unit fixture is enriched with real instrument metadata; its
numeric and reread assertions remain unchanged.
Second development sourceb80475f84 had two independent source blockers:
malformed supplied strategy marketID True/1.0, and a measured numeric range
being mistaken for a saved condition. Its backend/provider runs were
intentionally interrupted (retained logs/partial provider artifact), not
counted as complete gates. Repairs require exact integer supplied marketID
and bind range/threshold exceptions to the same conditional clause. Latest
focused235 passed; broader runtime1215 passed as development evidence.
 Focused226 passed before the
latest added boundary regressions. Final-source gates are still pending.

Artifacts `/tmp/cfo-exact-pair-baseline-unit.log`,
`/tmp/cfo-exact-pair-provider-baseline.json`,
`/tmp/cfo-exact-pair-provider-dev-1.json`,
`/tmp/cfo-exact-pair-runtime-dev.log`, `/tmp/cfo-exact-pair-frontend.log`
retain development evidence; none substitutes for final-source release gates.
No deployment or production acceptance is claimed. Build uses
only the sanitized failing-case handoff in
`docs/operations/cfo-plan-source-live-qa-8c432937b.md`; no protected fixture
or QA-exclusive data access. Reproduce in loopback fixtures, retain exact
pair/market/source binding through selection, verification and typed recovery,
and test other assets and both quote directions. Preserve previous44turns,
original EUR/AAPL repairs, owner and action guards. No new skips, weaker
thresholds or production business writes. Independent QA remains the existing
QA Agent; official live testing begins only after verified final deployment.


## Later complete development runs and retained failures

- 1f2c: provider52 local content accepted52/52, but backend had one selected-plan regression (7629 pass/1fail/10skips); never a release pass.
- 60c: backend7631/10existing skips, provider raw49/52/alltechnicaltrue, independent51/52; action18/extras pass. Selected-name compact-source recovery still withheld known facts; not accepted.
- 341: backend7641/10skips, provider raw49/52/alltechnicaltrue, independent49/52. Two selected-plan source denials plus a scorebronnen UTC/CET contradiction. Reports retained; no action/deploy gate claimed.
- 4b61: development backend/provider deliberately interrupted after discovering the known additional scorebronnen defect; partial artifacts and explicit interruption note retained, not counted green.
- 97f: backend7692/10skips, provider raw47/52/alltechnicaltrue, independent50/52. A sole setup remained a collection so the following source question lost its plan; SOL source availability was promoted to current verification. Both actual failures informed the next batch; no release acceptance.
- 511d: backend7717/10skips, provider raw49/52/alltechnicaltrue, independent51/52. Sole-setup/cursorless continuation and SOL replay repaired. One actual BTC/USDT raw-pass still called component indicator sources currently verified. Action18/18 plus registry/migration/confirmedSmart+calendarDCA completedexit0; zero broker/Live/prodconnections. Local action artifact SHA256 e87215268b2efe027399594ed52696889e36b194ae913b6ab8948f9e6c8351ac. Content remained NOT_ACCEPTED; action success did not override it.

New application source a144 shares one source vocabulary between clock and snapshot-freshness checks. Numeric benchmark attribution is unchanged by that final vocabulary delta; data availability still does not imply a new measurement. Its own complete final gates are separate from all development runs above.
