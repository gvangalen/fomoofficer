# Physical iPhone build2 observations — Build evidence

Exact exported payload installed and launched with devicectl; install/launch JSON and logs are in this directory. The iPhone was connected and unlocked. No uninstall or session reset was performed.

- Portfolio initial screen loads with existing session; heading, value overview and compact navigation fit screen width.
- Existing CFO conversation retains earlier phone and desktop sync markers and answers.
- User opened native keyboard. Composer, plus and send controls remain wholly above keyboard; no second bottom navigation overlapping keyboard. Independently observed by existing QA Agent.
- User opened Analyse chart/benchmark at22:05 local. Chart, right axis and benchmark fit available screen width; no horizontal clipping or nested outer padding found on this view. This is layout evidence only, not score-content verification.

No new chat message, order, bot activation or settings change. Mac coordinate control still returns noWindowsAvailable; user performs taps and root reads Device Hub through CUA. User opened expanded Live bot at22:06 local: title wraps within card, one compact Live/Paper/All filter row; details and manual-review buttons fit width above chat/navigation. No refresh, order review, activation or re-evaluation button was pressed. Observation is layout-only; no decision or execution correctness claim.
