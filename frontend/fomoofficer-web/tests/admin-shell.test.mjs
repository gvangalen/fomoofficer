import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import { adminDestination, adminRoutes, adminSection, isAdminPath, qualityFilters, qualityTarget } from "../lib/adminRoutes.mjs";

const read = (file) => readFile(new URL("../" + file, import.meta.url), "utf8");

test("admin return destinations are local pages with bounded public selections", async () => {
  for (const url of Object.values(adminRoutes)) {
    const { pathname, searchParams } = new URL(url, "https://example.test");
    assert.ok(isAdminPath(pathname));
    assert.equal(adminDestination(url), url);
    await read("app/(protected)" + pathname + "/page.jsx");
    assert.equal(adminSection(pathname, searchParams.get("tab")), url === adminRoutes.qa ? "quality" :
      Object.keys(adminRoutes).find((key) => adminRoutes[key] === url));
  }
  assert.equal(adminDestination("/admin/"), "/admin");
  assert.equal(adminDestination("/admin/ai/"), "/admin/ai");
  for (const path of [null, "/administrator", "//example.test/admin", "/admin/../profile", "/admin?next=/users",
    "/admin/ai?tab=quality&case=secret", "/admin%2fusers", "/admin/logs#event", "/admin\\other"]) {
    assert.equal(adminDestination(path), null);
  }
  assert.equal(isAdminPath("/administrator"), false);
  assert.equal(adminSection("/admin/ai", "anything-else"), "ai");
});

test("admin pages mount only within the session gate and do not enter the trading workspace", async () => {
  const providers = await read("app/providers/AppProviders.tsx");
  const layout = await read("app/(protected)/layout.jsx");
  const shell = await read("components/admin/AdminShell.jsx");
  assert.match(providers, /admin \? children : \(\s*<AssetProvider>[\s\S]*<AuthGuard>/);
  assert.match(layout, /isAdminPath[\s\S]*<AdminShell>[\s\S]*return <FinnWorkspaceShell>/);
  assert.match(shell, /!sessionChecked \|\| loading \|\| !user/);
  assert.ok(shell.indexOf('user.role !== "admin"') > 0 && shell.indexOf('user.role !== "admin"') < shell.indexOf('>{children}</main>'));
  assert.doesNotMatch(shell, /useAsset|useActiveBot|useSetup|localStorage|getOnboardingStatus|setActiveAsset/);
});

test("all administration navigation and overview strings exist across the three locales", async () => {
  const sections = Object.keys(adminRoutes).filter((key) => key !== "qa");
  const source = await Promise.all(["components/admin/AdminShell.jsx","app/(protected)/admin/page.jsx",
    "components/admin/Unconnected.jsx"].map(read));
  const labels = source.join(" ").matchAll(/copy\.(\w+)/g);
  const keys = [...sections,...Array.from(labels, (match) => match[1])];
  for (const language of ["nl","de","en"]) {
    const dictionary = JSON.parse(await read("dictionaries/" + language + ".json")).adminShell;
    for (const key of keys) assert.ok(dictionary[key]?.trim(), language + "." + key);
  }
});

test("the QA shortcut reuses the quality dashboard and the existing review filters", async () => {
  const dashboard = await read("components/admin/CfoQualityDashboard.jsx");
  const overview = await read("app/(protected)/admin/page.jsx");
  assert.match(overview, /fetchCfoQualityOverview\(\{ dataset: "qa", days: 90 \}/);
  assert.match(overview, /qualityPercent\(passed, assessed, locale\)/);
  assert.match(dashboard, /useState\(initialFilters/);
  const qa = new URLSearchParams(adminRoutes.qa.split("?")[1]);
  assert.deepEqual(qualityFilters(qa), { days: 90, release: "", dataset: "qa", method: "all" });
  assert.equal(qualityTarget(qa), adminRoutes.qa);
  const selected = { days: 7, dataset: "qa", method: "independent_qa", release: "3".repeat(40) };
  const query = new URLSearchParams(selected);
  const target = qualityTarget(query);
  assert.equal(adminDestination(target), target);
  assert.deepEqual(qualityFilters(new URLSearchParams(target.split("?")[1])), selected);
  query.set("case", "private");
  assert.doesNotMatch(qualityTarget(query), /case|private/);
  query.set("release", "private");
  assert.doesNotMatch(qualityTarget(query), /private/);
  assert.doesNotMatch(overview, /localStorage|fetchAdminLogs|["\x27]\/api\/|\.messages\b|\.conversation\b/);
});
