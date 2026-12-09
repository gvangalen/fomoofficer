import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { test } from "node:test";
const root = new URL("../", import.meta.url);
const read = (path) => readFileSync(new URL(path, root), "utf8");

test("the public web and mobile entry points introduce CFO under the Fomo Officer brand", () => {
  for (const locale of ["nl", "en", "de"]) {
    const copy = JSON.parse(read(`dictionaries/${locale}.json`));
    assert.match(copy.coachFeed.title, /CFO/);
    assert.match(copy.ui.pwaPrompt.title, /Fomo Officer/);
  }
  const shell = read("components/finn/FinnWorkspaceShell.jsx");
  assert.doesNotMatch(shell, />FINN<\/h1>/);
  assert.match(shell, /BRANDING\.APP_NAME/);
  assert.match(shell, /<BrandMark/);
  assert.match(read("components/workflows/MyPlanWorkflow.jsx"), /CFO planadvies/);
  assert.match(read("components/workflows/MarketAnalysisWorkflow.jsx"), /CFO Conclusion/);
  assert.match(read("../../mobile/src/i18n/index.ts"), /Updates van CFO/);
  assert.match(read("../../mobile/src/services/assistantEnvelopeMapper.ts"), /Voorstel van CFO/);
  assert.match(read("../../mobile/src/components/assistant/FinnOverlaySheet.tsx"), /headerTitle[^\n]*>CFO<\/Text>/);
  assert.match(read("../../mobile/src/screens/ReportScreen.tsx"), /CFO REPORTING/);
  assert.match(read("../../mobile/src/components/layout/WorkspaceHeader.tsx"), />CFO<\/Text>/);
  assert.match(read("../../mobile/src/components/layout/FloatingFinnComposer.tsx"), /Vraag CFO over jouw plan/);
  assert.match(read("../../mobile/src/screens/WatchlistScreen.tsx"), /label: 'Vraag CFO'/);
  assert.match(read("../../mobile/src/screens/AutomationScreen.tsx"), /Vraag CFO om extra botuitleg/);
  assert.doesNotMatch(read("../../mobile/src/services/finnRunPolling.ts"), /FINN run identity changed/);
  assert.match(read("app/(protected)/report/page.jsx"), /Daily reflection with CFO/);
});

test("all declared Fomo Officer app icons exist and web recognizes both transition domains", () => {
  const manifest = JSON.parse(read("public/manifest.json"));
  assert.equal(manifest.name, "Fomo Officer");
  for (const icon of manifest.icons) {
    assert.ok(existsSync(new URL(`public${icon.src}`, root)));
  }
  assert.ok(existsSync(new URL("public/fomoofficer-icon-48.png", root)));
  assert.ok(existsSync(new URL("../../mobile/assets/fomoofficer-icon.png", root)));
  const config = read("lib/config.js");
  assert.match(config, /fomoofficer\|tradamind/);
});
