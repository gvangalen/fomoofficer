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

test("the login keeps registration and recovery without showing generic verification resend", () => {
  const login = read("app/(public)/login/page.jsx");
  assert.doesNotMatch(login, /resendVerificationLink|href="\/verify-email"/);
  assert.match(login, /href="\/forgot-password"/);
  assert.match(login, /href="\/register"/);
  assert.match(read("app/(public)/register/page.jsx"), /href="\/verify-email"/);
  assert.match(read("app/(public)/verify-email/page.jsx"), /resendVerificationLink/);
});

test("desktop workspace navigation shares one opaque surface and puts the edge on the canvas", () => {
  const desktopSidebar = read("components/ui/NavBar.jsx").match(/<aside className="([^"]+)"/)?.[1];
  assert.ok(desktopSidebar);
  assert.match(desktopSidebar, /\bbg-workspace-frame\b/);
  assert.doesNotMatch(desktopSidebar, /\bborder-r\b|\bbg-card\b/);
  const shell = read("components/finn/FinnWorkspaceShell.jsx");
  const header = shell.match(/<header className=\{[^\n]*? : "([^"]+)"\} /)?.[1];
  assert.ok(header);
  assert.match(header, /\blg:bg-workspace-frame\b/);
  assert.match(header, /\blg:fixed\b/);
  assert.ok(!header.split(/\s+/).some((part) => /^(?:lg:)?(?:border-b|backdrop-blur-xl)$/.test(part)));
  assert.match(shell, /<WorkspaceCanvas className=\{isOnboardingRoute \? "" : "[^"]*lg:border-workspace-edge/);
});

test("docked CFO chat uses the workspace palette and keeps conversation context and memory reachable", () => {
  const assistant = read("components/ui/AIAssistant.jsx");
  const shell = read("components/finn/FinnWorkspaceShell.jsx");
  assert.match(assistant, /dock \? "min-h-\[60px\] bg-workspace-frame/);
  assert.match(assistant, /\{dock \? \(\s*<BrandMark/);
  assert.match(assistant, /\? "bg-workspace-active text-slate-950/);
  assert.match(assistant, /\{contextPicker\}\s*<ChatControlHelp label=\{at\("draftCards.savedMemoryTitle"\)\}>\s*<button type="button" onClick=\{toggleSavedMemory\}\s*aria-label=\{at\("draftCards.savedMemoryTitle"\)\} aria-expanded=\{showMemoryPanel\}[^>]*>\s*<MoreHorizontal aria-hidden="true" size=\{18\} \/>/);
  assert.match(assistant, /editingMemoryId === item\.id \? \([\s\S]*?<textarea/);
  assert.match(assistant, /setEditingMemoryId\(item\.id\)/);
  assert.match(assistant, /setShowMemoryPanel\(\(value\) => !value\)/);
  assert.match(shell, /min-\[1150px\]:border-l min-\[1150px\]:border-workspace-edge/);
  for (const locale of ["nl", "en", "de"]) {
    assert.ok(JSON.parse(read(`dictionaries/${locale}.json`)).assistant.draftCards.savedMemoryStartEdit);
  }
});

test("CFO exposes readable chat controls and can resume the selected conversation after New chat", () => {
  const assistant = read("components/ui/AIAssistant.jsx");
  const restore = assistant.slice(assistant.indexOf("const restoreFinnSession"), assistant.indexOf("const retireProposalCards"));
  assert.match(restore, /await getFinnV2ConversationDetail\(normalized\)/);
  assert.match(restore, /forceNewFinnConversationRef\.current = false/);
  assert.match(restore, /setMessages\(mapBackendSessionMessages\(detail\?\.messages\)\)/);
  assert.match(restore, /persistActiveFinnSessionId\(normalized\)/);
  assert.match(assistant, /<Tooltip.Trigger asChild>\{children\}<\/Tooltip.Trigger>/);
  assert.match(assistant, /<Tooltip.Portal>\s*<Tooltip.Content[^>]*collisionPadding=\{8\}/);
  assert.doesNotMatch(assistant, /group-hover\/control:block/);
  assert.match(assistant, /at\("uiText.resumeConversation"\)/);
  for (const locale of ["nl", "en", "de"]) {
    const copy = JSON.parse(read(`dictionaries/${locale}.json`)).assistant.uiText;
    for (const key of ["historyHint", "newConversationHint", "closeChatHint", "resumeConversation", "restoreConversationError"]) {
      assert.ok(copy[key], `${locale}: ${key}`);
    }
  }
});
