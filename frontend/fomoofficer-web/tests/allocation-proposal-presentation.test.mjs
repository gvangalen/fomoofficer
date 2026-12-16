import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";
import React from "react";
import ts from "typescript";
import { PORTFOLIO_TIME_OPTIONS } from "../lib/portfolioDateTime.mjs";

// Exercise the real component's render and handlers without a DOM or live writes.
const source = readFileSync(new URL("../components/portfolio/AllocationProposal.jsx", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, { compilerOptions: { jsx: ts.JsxEmit.React, module: ts.ModuleKind.CommonJS, esModuleInterop: true } }).outputText;
const formatExports = {};
vm.runInNewContext(ts.transpileModule(readFileSync(new URL("../lib/i18n.ts", import.meta.url), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS } }).outputText, { exports: formatExports, Intl, Date });
const dictionary = (lang) => JSON.parse(readFileSync(new URL(`../dictionaries/${lang}.json`, import.meta.url))).portfolioPage.proposal;
const proposal = { environment: "live", cash: 15, stocks: 65, crypto: 20, explanation: "Profile rationale", assumptions: "Known scope" };
function mount(props) {
  const state = [], effects = [], writes = [], saved = [];
  let cursor = 0, tree, reads = 0, effectDeps;
  const readArgs = [];
  const hooks = {
    useRef: () => { const i = cursor++; return state[i] ||= { current: null }; },
    useState: (initial) => { const i = cursor++; if (!(i in state)) state[i] = typeof initial === "function" ? initial() : initial;
      return [state[i], (value) => { state[i] = typeof value === "function" ? value(state[i]) : value; }]; },
    useEffect: (fn, deps) => { if (!effectDeps || deps.some((v, i) => v !== effectDeps[i])) { effects.push(fn); effectDeps = deps; } },
  };
  const exports = {};
  vm.runInNewContext(compiled, { exports, React, require: (id) => id === "react" ? hooks : id === "@/lib/i18n" ? formatExports : id === "@/lib/portfolioDateTime.mjs" ? { PORTFOLIO_TIME_OPTIONS } : id === "next/link" ? (() => null) : {
    fetchAllocationProposal: async (...args) => { reads++; readArgs.push(args); return props.response || { status: "ready", proposal: { ...proposal, environment: args[1] }, setup_count: 5 }; },
    updateAssistantPreferences: async (payload) => { writes.push(payload); },
  } });
  const render = () => { cursor = 0; tree = exports.default({ copy: dictionary("nl"), locale: "nl", onSaved: (goal) => saved.push(goal), ...props }); return tree; };
  const nodes = (type) => { const found = []; function visit(node) { if (!node || typeof node !== "object") return; if (node.type === type) found.push(node); React.Children.forEach(node.props?.children, visit); } visit(tree); return found; };
  return { render, nodes, writes, saved, readArgs, get reads() { return reads; }, async load() { render(); for (const effect of effects.splice(0)) effect(); await Promise.resolve(); await Promise.resolve(); render(); } };
}

test("portfolio shows concrete proposal without inputs and confirmation saves its exact percentages", async () => {
  const ui = mount({ savedGoal: "" }); await ui.load();
  assert.deepEqual(ui.nodes("dd").map((n) => n.props.children.join("")), ["15%", "65%", "20%"]);
  assert.equal(ui.nodes("input").length, 0);
  assert.deepEqual(ui.readArgs[0], ["nl", "live"]);
  await ui.nodes("form")[0].props.onSubmit({ preventDefault() {} });
  assert.equal(ui.writes.length, 1);
  assert.equal(ui.writes[0].portfolio_goal, "Gewenste verdeling: 15% cash, 65% aandelen/ETF’s, 20% crypto.");
  assert.equal(ui.saved[0], ui.writes[0].portfolio_goal);
});

test("adjust links to the profile editor, where an edited proposal can be confirmed", async () => {
  const compact = mount({ savedGoal: "" }); await compact.load();
  assert.equal(compact.nodes("form")[0].props.children.find((n) => n?.props?.href)?.props.href, "/profile?portfolio=live#portfolio-preferences");
  const editor = mount({ savedGoal: "", editor: true }); await editor.load();
  const inputs = editor.nodes("input");
  inputs[0].props.onChange({ target: { value: "25" } });
  inputs[1].props.onChange({ target: { value: "55" } });
  editor.render();
  await editor.nodes("form")[0].props.onSubmit({ preventDefault() {} });
  assert.equal(editor.writes[0].portfolio_goal, "Gewenste verdeling: 25% cash, 55% aandelen/ETF’s, 20% crypto.");
});

test("NL, EN and DE confirmed goals reload into editable profile fields without generating another proposal", async () => {
  for (const lang of ["nl", "en", "de"]) {
    const copy = dictionary(lang);
    const savedGoal = copy.confirmedGoal.replace("{cash}", "15").replace("{stocks}", "65").replace("{crypto}", "20");
    const editor = mount({ copy, locale: lang, savedGoal, editor: true }); await editor.load();
    assert.deepEqual(editor.nodes("input").map((n) => n.props.value), [15, 65, 20]);
    assert.equal(editor.reads, 0);
    const compact = mount({ copy, locale: lang, savedGoal }); await compact.load();
    assert.equal(compact.render().props.href, "/profile?portfolio=live#portfolio-preferences");
    assert.equal(compact.reads, 0);
  }
});

test("an edited total other than 100 cannot be confirmed", async () => {
  const editor = mount({ savedGoal: "", editor: true }); await editor.load();
  editor.nodes("input")[0].props.onChange({ target: { value: "99" } }); editor.render();
  assert.equal(editor.nodes("button").find((n) => n.props.type === "submit").props.disabled, true);
  await editor.nodes("form")[0].props.onSubmit({ preventDefault() {} });
  assert.equal(editor.writes.length, 0);
});


test("Live context survives the compact-to-profile handoff and model request", async () => {
  const compact = mount({ savedGoal: "", environment: "live" }); await compact.load();
  assert.deepEqual(compact.readArgs[0], ["nl", "live"]);
  assert.equal(compact.nodes("form")[0].props.children.find((n) => n?.props?.href)?.props.href, "/profile?portfolio=live#portfolio-preferences");
  const editor = mount({ savedGoal: "", environment: "live", editor: true }); await editor.load();
  assert.deepEqual(editor.readArgs[0], ["nl", "live"]);
});


test("profile labels the original Live snapshot in Amsterdam time and calls Bitcoin by name", async () => {
  const ui = mount({ savedGoal: "", editor: true, environment: "live", response: {
    status: "ready", proposal, setup_count: 5, crypto_asset: "BTC",
    portfolio_snapshot: { available: true, environment: "live", as_of: "2026-12-15T20:00:00Z" },
  } }); await ui.load();
  const text = ui.nodes("p").map((n) => React.Children.toArray(n.props.children).join("")).join(" ");
  assert.match(text, /Live-portefeuillemomentopname/);
  assert.match(text, /2026/);
  assert.match(text, /21:00/);
  assert.equal(React.Children.toArray(ui.nodes("label")[2].props.children)[0], "Bitcoin");
});


test("a proposal returned for Paper cannot populate a Live card", async () => {
  const ui = mount({ savedGoal: "", environment: "live", response: { status: "ready", proposal: { ...proposal, environment: "paper" } } });
  await ui.load();
  assert.equal(ui.nodes("dd").length, 0);
  assert.equal(ui.nodes("form").length, 0);
  assert.equal(ui.nodes("p").some((node) => node.props.role === "alert"), true);
});
