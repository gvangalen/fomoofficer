# One mobile plan help entry

Application source:768b692107fdfd655c5850653a3bc97b854a54e1.

The compact Mijn Plan view now has only Nieuw plan below its header. The former Werkwijze text (intro, setup/strategy/plan explanations and current plan hint) appears in the existing header info region. ScreenContainer passes optional page-specific help to DesktopWorkspaceFrame. Other callers omit it, and wide plan content is unchanged.

Build checks: TypeScript pass; lint zero errors and79 existing warnings; explicit local API18001 web export pass; signed iOS Release and strict codesign verification pass. Installed/launched on physical iPhone, native JS SHA256:f64db820cee3c91a65f559bed36cd4e3d6290827f7a790e2d8e2fbf6cf8d913f. No new tests for this explanation-only move; no backend, context, editor or trading contract changed. Native info interaction has not been separately observed for this source. No main merge/deploy or business action.

Independent targeted QA: ACCEPTED on this source at320/390px with local API18001. Initial state has one info control, no Werkwijze control and one Nieuw plan. Info opens all former compact explanation text and closes cleanly. Nieuw plan opens Nieuwe setup and closes without saving; viewport width remains bounded. Source review confirms other routes omit the optional help and wide plan content is unchanged. All nonGET local requests were blocked; no businesswrites/model message/production access. Screenshots remain local under /tmp/mobileqa-plan-help-{320,390}.png and /tmp/mobileqa-plan-editor-320.png.
