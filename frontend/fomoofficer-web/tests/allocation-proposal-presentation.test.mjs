import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import vm from "node:vm";
import React from "react";
import ts from "typescript";

// Exercise the real component's render and handlers without a DOM or live writes.
const source = readFileSync(new URL("../components/portfolio/AllocationProposal.jsx", import.meta.url), "utf8");
const compiled = ts.transpileModule(source, { compilerOptions: { jsx: ts.JsxEmit.React, module: ts.ModuleKind.CommonJS, esModuleInterop: true } }).outputText;
const dictionary = (lang) => JSON.parse(readFileSync(new URL(`../dictionaries/${lang}.json`, import.meta.url))).portfolioPage.proposal;
const proposal = { cash: 15, stocks: 65, crypto: 20, explanation: "Profile rationale", assumptions: "Known scope" };
function mount(props) {
  const state = [], effects = [], writes = [], saved = [];
  let cursor = 0, tree, reads = 0, effectDeps;
  const hooks = {
    useRef: () => { const i = cursor++; return state[i] ||= { current: null }; },
    useState: (initial) => { const i = cursor++; if (!(i in state)) state[i] = typeof initial === "function" ? initial() : initial;
      return [state[i], (value) => { state[i] = typeof value === "function" ? value(state[i]) : value; }]; },
    useEffect: (fn, deps) => { if (!effectDeps || deps.some((v, i) => v !== effectDeps[i])) { effects.push(fn); effectDeps = deps; } },
  };
  const exports = {};
  vm.runInNewContext(compiled, { exports, React, require: (id) => id === "react" ? hooks : id === "next/link" ? (() => null) : {
    fetchAllocationProposal: async () => { reads++; return { status: "ready", proposal, setup_count: 5 }; },
    updateAssistantPreferences: async (payload) => { writes.push(payload); },
  } });
  const render = () => { cursor = 0; tree = exports.default({ copy: dictionary("nl"), locale: "nl", onSaved: (goal) => saved.push(goal), ...props }); return tree; };
  const nodes = (type) => { const found = []; function visit(node) { if (!node || typeof node !== "object") return; if (node.type === type) found.push(node); React.Children.forEach(node.props?.children, visit); } visit(tree); return found; };
  return { render, nodes, writes, saved, get reads() { return reads; }, async load() { render(); for (const effect of effects.splice(0)) effect(); await Promise.resolve(); await Promise.resolve(); render(); } };
}

test("portfolio shows concrete proposal without inputs and confirmation saves its exact percentages", async () => {
  const ui = mount({ savedGoal: "" }); await ui.load();
  assert.deepEqual(ui.nodes("dd").map((n) => n.props.children.join("")), ["15%", "65%", "20%"]);
  assert.equal(ui.nodes("input").length, 0);
  await ui.nodes("form")[0].props.onSubmit({ preventDefault() {} });
  assert.equal(ui.writes.length, 1);
  assert.equal(ui.writes[0].portfolio_goal, "Gewenste verdeling: 15% cash, 65% aandelen/ETF’s, 20% crypto.");
  assert.equal(ui.saved[0], ui.writes[0].portfolio_goal);
});

test("adjust links to the profile editor, where an edited proposal can be confirmed", async () => {
  const compact = mount({ savedGoal: "" }); await compact.load();
  assert.equal(compact.nodes("form")[0].props.children.find((n) => n?.props?.href)?.props.href, "/profile#portfolio-preferences");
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
    assert.equal(compact.render().props.href, "/profile#portfolio-preferences");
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
