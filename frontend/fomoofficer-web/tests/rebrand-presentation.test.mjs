import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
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
  assert.match(read("../../mobile/src/screens/ReportScreen.tsx"), /<DesktopPageHeader page="report"/);
  const mobileReportCopy = JSON.parse(read("../../mobile/src/components/workspace/desktopPageCopy.json"));
  for (const locale of ["nl", "en", "de"]) {
    // Internal report headings stay compact; product branding remains in the eyebrow/shell.
    assert.match(mobileReportCopy[locale].report.eyebrow, /Fomo Officer/);
    assert.equal(mobileReportCopy[locale].report.title, { nl: "Rapporten", en: "Reports", de: "Berichte" }[locale]);
    assert.ok(mobileReportCopy[locale].report.subtitle.trim());
  }
  assert.match(read("../../mobile/src/components/workspace/DesktopPageHeader.tsx"), /content\.subtitle/);
  assert.match(read("../../mobile/src/components/layout/WorkspaceHeader.tsx"), />Fomo Officer<\/Text>/);
  assert.match(read("../../mobile/src/screens/CFOScreen.tsx"), />CFO<\/Text>/);
  assert.match(read("../../mobile/src/components/layout/FloatingFinnComposer.tsx"), /Open CFO-chat/);
  const composer = read("../../mobile/src/components/layout/FloatingFinnComposer.tsx");
  for (const label of ["Stel een vraag aan CFO…", "Ask CFO…", "Frag CFO…"]) {
    assert.ok(composer.includes(label), `Localized full-width chat entry keeps CFO branding: ${label}`);
  }
  assert.match(read("../../mobile/src/screens/WatchlistScreen.tsx"), /label: 'Vraag CFO'/);
  assert.match(read("../../mobile/src/screens/AutomationScreen.tsx"), /Vraag CFO om extra botuitleg/);
  assert.doesNotMatch(read("../../mobile/src/services/finnRunPolling.ts"), /FINN run identity changed/);
  assert.match(read("app/(protected)/report/page.jsx"), /Daily reflection with CFO/);
});

test("all declared Fomo Officer app icons exist and web recognizes both transition domains", () => {
  const manifest = JSON.parse(read("public/manifest.json"));
  assert.equal(manifest.name, "Fomo Officer");
  const readAsset = path => readFileSync(new URL(path, root));
  const assertPng = (path, width, height) => {
    const bytes = readAsset(path);
    assert.equal(bytes.subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
    assert.equal(bytes.readUInt32BE(16), width);
    assert.equal(bytes.readUInt32BE(20), height);
    return bytes;
  };
  assert.deepEqual(manifest.icons.map(icon => icon.sizes), ["192x192", "512x512"]);
  for (const icon of manifest.icons) {
    const url = new URL(icon.src, "https://fomoofficer.com");
    const size = Number(icon.sizes.split("x")[0]);
    assert.equal(url.searchParams.get("v"), "f-mark");
    assert.match(icon.purpose, /\bmaskable\b/);
    assertPng(`public${url.pathname}`, size, size);
  }
  const layout = read("app/layout.jsx");
  assert.match(layout, /fomoofficer-icon-48\.png\?v=f-mark/);
  assert.match(layout, /fomoofficer-icon\.svg\?v=f-mark/);
  assert.match(layout, /fomoofficer-apple-touch-180\.png/);
  assert.doesNotMatch(layout, /<link rel="apple-touch-icon"/);
  assertPng("public/fomoofficer-icon-48.png", 48, 48);
  assertPng("public/fomoofficer-apple-touch-180.png", 180, 180);
  assert.equal(readAsset("public/favicon.ico").subarray(0, 4).toString("hex"), "00000100");
  assert.doesNotMatch(read("public/fomoofficer-icon.svg"), /<text\b|>CFO</);
  const { expo } = JSON.parse(read("../../mobile/app.json"));
  const appIcon = assertPng(`../../mobile/${expo.icon}`, 1024, 1024);
  assert.equal(appIcon[25], 2, "Native app icon must be opaque RGB");
  const adaptive = assertPng(`../../mobile/${expo.android.adaptiveIcon.foregroundImage}`, 1024, 1024);
  assert.equal(adaptive[25], 6, "Android adaptive foreground must retain transparency");
  assert.equal(expo.android.adaptiveIcon.backgroundColor, "#111B33");
  assertPng(`../../mobile/${expo.splash.image}`, 1024, 1024);
  assertPng(`../../mobile/${expo.web.favicon}`, 48, 48);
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

test("the public pricing page offers one monthly plan and does not advertise a free trial", () => {
  const page = read("app/page.jsx");
  const section = page.slice(page.indexOf('<section id="prijzen"'), page.indexOf("</section>", page.indexOf('<section id="prijzen"')));
  assert.ok(section);
  assert.match(page, /const monthlyPrice = 99;/);
  assert.match(page, /isAuthenticated \? "\/asset" : "\/register"/);
  assert.match(page, /href="\/login"/);
  assert.equal((section.match(/€\{monthlyPrice\}/g) || []).length, 1);
  assert.equal((section.match(/<ActionLink /g) || []).length, 1);
  assert.match(section, /pricing\.signupNote/);
  assert.doesNotMatch(page, /basicFeatures|proFeatures|startTrial|featuredBadge/);
  for (const locale of ["nl", "en", "de"]) {
    const landing = JSON.parse(read(`dictionaries/${locale}.json`)).publicPages.landing;
    assert.ok(landing.createAccount);
    assert.ok(landing.pricing.signupNote);
    assert.match(landing.pricing.coffee, /3[.,]25/);
    assert.equal(landing.pricing.features.length, 4);
    assert.equal(landing.startTrial, undefined);
  }
});

test("the homepage introduces Chief FOMO Officer before using CFO shorthand", () => {
  const page = read("app/page.jsx");
  assert.equal((page.match(/\{c\.heroEyebrow\}/g) || []).length, 1);
  assert.match(page, /\{c\.heroEyebrow\}[\s\S]*?<h1[\s\S]*?\{c\.heroTitle\}/);
  for (const locale of ["nl", "en", "de"]) {
    const { heroEyebrow, heroBody } = JSON.parse(read(`dictionaries/${locale}.json`)).publicPages.landing;
    assert.equal(heroEyebrow, "Chief FOMO Officer (CFO)");
    assert.match(heroBody, /\bCFO\b/);
  }
});

test("the homepage shows a prepared Paper benchmark example and describes the benefit before registration", () => {
  const page = read("app/page.jsx");
  const example = page.slice(page.indexOf("const PAPER_PLAN_EXAMPLE"), page.indexOf("export default function LandingPage"));
  assert.match(example, /maxScore: 40, benchmarkScore: 47/);
  assert.match(example, /const meetsScoreRule = benchmarkScore <= maxScore/);
  assert.match(example, /meetsScoreRule \? copy\.exampleResponseMet : copy\.exampleResponse/);
  assert.match(example, /copy\.exampleDisclaimer/);
  assert.match(page, /<PaperPlanExample copy=\{c\} \/>/);
  assert.match(page, /\{c\.pricingActionValue\}[\s\S]*?<ActionLink href=\{destination\}/);
  for (const locale of ["nl", "en", "de"]) {
    const landing = JSON.parse(read(`dictionaries/${locale}.json`)).publicPages.landing;
    assert.match(landing.exampleLabel, /Paper/);
    for (const key of ["heroFootnote", "exampleRuleLabel", "exampleScoreLabel", "exampleMaxLabel", "exampleResponse", "exampleResponseMet", "exampleDisclaimer", "pricingActionValue"]) {
      assert.ok(landing[key], `${locale}: ${key}`);
    }
  }
});

test("the responsive workspace header and menu show the brand without a slogan badge", () => {
  const nav = read("components/ui/NavBar.jsx");
  const header = nav.slice(nav.indexOf("MOBILE HEADER"), nav.indexOf("DESKTOP BAR"));
  const drawer = nav.slice(nav.indexOf("MOBILE DRAWER"), nav.indexOf("<SidebarInner", nav.indexOf("MOBILE DRAWER")));
  for (const surface of [header, drawer]) {
    assert.match(surface, /<BrandMark/);
    assert.match(surface, /BRANDING\.APP_NAME/);
    assert.doesNotMatch(surface, /appSlogan|APP_SLOGAN|ShieldCheck/);
  }
  assert.match(header, /href=\{analysisHref\}/);
  assert.match(header, /<AvatarMenu/);
  assert.match(drawer, /setMobileOpen\(false\)/);
});

test("the public footer previews the pilot without a new signup or unavailable policy links", () => {
  const page = read("app/page.jsx");
  const box = page.match(/<section aria-labelledby="pilot-preview-title"[\s\S]*?<\/section>/)?.[0];
  const footer = page.match(/<footer[\s\S]*?<\/footer>/)?.[0];
  assert.ok(box);
  assert.match(box, /<ActionLink href="#paper-voorbeeld">/);
  assert.doesNotMatch(box, /register|<form|waitlist/i);
  assert.match(page, /<figure id="paper-voorbeeld"/);
  assert.ok(footer);
  for (const id of ["over-fomo-officer", "hoe-het-werkt"]) {
    assert.ok(footer.includes(`href="#${id}"`));
    assert.ok(page.includes(`id="${id}"`));
  }
  assert.match(footer, /"\/login"/);
  assert.doesNotMatch(footer, /register|mailto|\/privacy|\/terms/);
  for (const locale of ["nl", "en", "de"]) {
    const { footer: copy } = JSON.parse(read(`dictionaries/${locale}.json`)).publicPages.landing;
    for (const key of ["previewEyebrow", "previewTitle", "previewBody", "previewAction", "about", "navigation"]) assert.ok(copy[key], `${locale}: ${key}`);
  }
});

test("the avatar trigger is a responsive, keyboard-accessible disclosure", () => {
  const avatar = read("components/ui/AvatarMenu.jsx");
  const button = avatar.match(/<button\s+ref=\{triggerRef\}[\s\S]*?<\/button>/)?.[0];
  assert.ok(button);
  assert.match(button, /aria-label=\{menuText\.openMenu\}/);
  assert.match(button, /aria-expanded=\{showDropdown\}/);
  assert.match(button, /aria-controls=\{showDropdown \? dropdownId : undefined\}/);
  assert.match(button, /\bh-11\b/);
  assert.match(button, /focus-visible:outline/);
  assert.match(button, /lg:inline/);
  assert.match(button, /<ChevronDown/);
  assert.doesNotMatch(button, /user\?\.email|shadow-lg|hover:scale/);
  assert.match(avatar, /id=\{dropdownId\}/);
  assert.match(avatar, /event\.key === "Escape"[\s\S]*?triggerRef\.current\?\.focus\(\)/);
  assert.match(avatar, /<DropdownItem href="\/profile"/);
  assert.doesNotMatch(read("components/ui/NavBar.jsx"), /scale-90">\s*<AvatarMenu/);
});
