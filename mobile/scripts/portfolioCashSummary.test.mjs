import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { runInNewContext } from 'node:vm';
import ts from 'typescript';
import { cashPreferenceKey, parseAllocationGoal, validAllocation, allocationKeys, confirmedAllocationGoal } from '../src/services/portfolioPreferences.ts';

const source = await readFile(new URL('../src/components/portfolio/PortfolioPreferencesCard.tsx', import.meta.url), 'utf8');
const body = source.slice(source.indexOf('function PreferencesBody('));
const compiled = ts.transpileModule(body, { compilerOptions: { jsx: ts.JsxEmit.React, target: ts.ScriptTarget.ES2022 } }).outputText;
const tick = () => new Promise(resolve => setImmediate(resolve));
const preferences = (live = 15, paper = 10) => ({ preferences: { portfolio_goal: 'Saved goal', live_cash_alert_below_pct: live, paper_cash_alert_below_pct: paper } });
const deferred = () => { let resolve, reject; const promise = new Promise((ok, fail) => { resolve = ok; reject = fail; }); return { promise, resolve, reject }; };

// Render the actual component function with deterministic hook and native-element doubles.
// This tests state/effect/interaction behavior, not physical layout or a real navigation session.
function harness({ editor = false, environment = 'live', get = async () => preferences(), cashPercent = null } = {}) {
  const states = [], refs = [], effects = [], reads = [], writes = [], posts = [];
  let stateIndex, refIndex, effectIndex, focused = true, tree, edits = 0, updates = 0;
  const context = {
    React: { Fragment: 'Fragment', createElement: (type, props, ...children) => ({ type, props: { ...props, children } }) },
    View: 'View', Text: 'Text', Pressable: 'Pressable', Switch: 'Switch', TextInput: 'TextInput', ActivityIndicator: 'ActivityIndicator',
    useState(initial) { const i = stateIndex++; if (!(i in states)) states[i] = initial; return [states[i], next => { updates++; states[i] = typeof next === 'function' ? next(states[i]) : next; }]; },
    useRef(initial) { const i = refIndex++; return refs[i] ||= { current: initial }; },
    useEffect(callback, deps) { const i = effectIndex++; const old = effects[i]; if (!old || !deps || deps.some((value, j) => !Object.is(value, old.deps?.[j]))) effects[i] = { deps, callback, cleanup: old?.cleanup, pending: true }; },
    useIsFocused: () => focused,
    useAppPreferences: () => ({ appearance: 'light', language: 'nl' }),
    preferenceColors: () => ({}),
    translate: (_lang, key, values) => key.endsWith('.active') ? `Cash alert ${values.percent}%` : key.endsWith('.off') ? 'Cash alert off' : key.endsWith('.unavailable') ? 'Cash unavailable' : key === 'portfolio.goal.editLabel' ? 'Edit target and cash alert' : key.startsWith('portfolio.goal.') ? key.slice(15) : 'Edit',
    cashPreferenceKey, parseAllocationGoal, validAllocation, allocationKeys, confirmedAllocationGoal,
    apiClient: { get: path => { reads.push(path); return get(); }, post: async path => { posts.push(path); return { status: 'ready', proposal: { cash: 15, stocks: 5, crypto: 80, environment } }; }, request: async (path, options) => { writes.push({ path, ...options }); } },
  };
  runInNewContext(`${compiled}\nglobalThis.Body = PreferencesBody;`, context);
  function render() {
    stateIndex = refIndex = effectIndex = 0;
    tree = context.Body({ environment, editor, cashPercent, onEdit: () => { edits++; } });
    for (const effect of effects) if (effect.pending) { effect.pending = false; effect.cleanup?.(); effect.cleanup = effect.callback(); }
    return tree;
  }
  function nodes(type, node) {
    if (node == null || typeof node !== 'object') return [];
    if (Array.isArray(node)) return node.flatMap(item => nodes(type, item));
    return [...(node.type === type ? [node] : []), ...nodes(type, node.props?.children)];
  }
  function text(node) {
    if (typeof node === 'string' || typeof node === 'number') return String(node);
    if (Array.isArray(node)) return node.map(text).join(' ');
    return node && typeof node === 'object' ? text(node.props?.children) : '';
  }
  return { render, nodes: type => nodes(type, tree), text: (node = tree) => text(node), reads, writes, posts, edits: () => edits, updates: () => updates,
    focus(value) { focused = value; render(); }, unmount() { effects.forEach(effect => effect.cleanup?.()); } };
}

test('Portfolio renders only saved cash status and opens the existing editor explicitly', async () => {
  const h = harness(); h.render(); await tick(); h.render();
  assert.match(h.text(), /Cash alert 15%/);
  assert.equal(h.nodes('Switch').length, 0);
  assert.equal(h.nodes('TextInput').length, 0);
  assert.doesNotMatch(h.text(), /Cashmelding opslaan/);
  h.nodes('Pressable').find(node => node.props.accessibilityLabel?.includes('cash alert')).props.onPress();
  assert.equal(h.edits(), 1);
  assert.equal(h.writes.length, 0);
});

test('returning to Portfolio refreshes only saved cash settings without a proposal or write', async () => {
  let value = 15;
  const h = harness({ get: async () => preferences(value) }); h.render(); await tick(); h.render();
  h.focus(false); value = 25; h.focus(true); await tick(); h.render();
  assert.match(h.text(), /Cash alert 25%/);
  assert.equal(h.reads.length, 2);
  assert.equal(h.writes.length, 0);
});

test('failed return refresh hides the previous threshold instead of claiming stale status', async () => {
  let fail = false;
  const h = harness({ get: async () => { if (fail) throw new Error('offline'); return preferences(); } }); h.render(); await tick(); h.render();
  h.focus(false); fail = true; h.focus(true); await tick(); h.render();
  assert.match(h.text(), /Cash unavailable/);
  assert.doesNotMatch(h.text(), /Cash alert 15%/);
});

test('late initial read cannot overwrite a newer cash-status refresh', async () => {
  const initial = deferred(), latest = deferred(); let count = 0;
  const h = harness({ get: () => ++count === 1 ? initial.promise : latest.promise }); h.render(); h.focus(false); h.focus(true);
  latest.resolve(preferences(25)); await tick(); h.render();
  initial.resolve(preferences(15)); await tick(); h.render();
  assert.match(h.text(), /Cash alert 25%/);
  assert.doesNotMatch(h.text(), /Cash alert 15%/);
});

for (const environment of ['live', 'paper']) test(`${environment} profile editor retains explicit validated saving`, async () => {
  const h = harness({ editor: true, environment }); h.render(); await tick(); h.render();
  assert.equal(h.nodes('Switch').length, 1);
  h.nodes('TextInput').find(node => node.props.accessibilityLabel === 'Cashmelding onder percentage').props.onChangeText('20'); h.render();
  const save = h.nodes('Pressable').find(node => h.text(node).includes('Cashmelding opslaan'));
  assert.equal(save.props.disabled, false); save.props.onPress(); await tick(); h.render();
  assert.equal(h.writes.length, 1);
  assert.equal(h.writes[0].method, 'PATCH');
  assert.equal(h.writes[0].body[`${environment}_cash_alert_below_pct`], 20);
  h.focus(false); h.focus(true); await tick(); h.render();
  assert.equal(h.reads.length, 1);
});

test('cash setting off is a compact status, not an enabled alert', async () => {
  const h = harness({ get: async () => preferences(0) }); h.render(); await tick(); h.render();
  assert.match(h.text(), /Cash alert off/); assert.equal(h.nodes('Switch').length, 0);
});

test('Paper summary reads the Paper threshold even when the Live value differs', async () => {
  const h = harness({ environment: 'paper' }); h.render(); await tick(); h.render();
  assert.match(h.text(), /Cash alert 10%/); assert.doesNotMatch(h.text(), /Cash alert 15%/);
});

test('cash-status refresh does not regenerate an existing unconfirmed proposal', async () => {
  const h = harness({ get: async () => ({ preferences: { live_cash_alert_below_pct: 15 } }) }); h.render(); await tick(); h.render();
  assert.equal(h.posts.length, 1);
  h.focus(false); h.focus(true); await tick(); h.render();
  assert.equal(h.posts.length, 1); assert.equal(h.writes.length, 0);
});

test('pending cash refresh cannot update state after unmount', async () => {
  const pending = deferred(); let count = 0;
  const h = harness({ get: () => ++count === 1 ? Promise.resolve(preferences()) : pending.promise }); h.render(); await tick(); h.render();
  h.focus(false); h.focus(true); h.unmount(); const before = h.updates();
  pending.resolve(preferences(25)); await tick();
  assert.equal(h.updates(), before);
});

// An unconfirmed proposal stays a proposal until the explicit confirmation succeeds.
test('proposal confirmation saves only the displayed allocation and becomes a confirmed target', async () => {
  const h = harness({ get: async () => ({ preferences: { live_cash_alert_below_pct: 15 } }), cashPercent: 7 });
  h.render(); await tick(); h.render();
  assert.match(h.text(), /proposal/); assert.match(h.text(), /cashProposed/);
  assert.doesNotMatch(h.text(), /confirmed/); assert.equal(h.writes.length, 0);
  const confirm = h.nodes('Pressable').find(node => h.text(node) === 'confirm');
  confirm.props.onPress(); confirm.props.onPress(); await tick(); h.render();
  assert.equal(h.writes.length, 1);
  assert.equal(h.writes[0].body.portfolio_goal, confirmedAllocationGoal({ cash: 15, stocks: 5, crypto: 80 }));
  assert.match(h.text(), /confirmed/); assert.match(h.text(), /cashTarget/);
  assert.equal(h.nodes('Pressable').some(node => h.text(node) === 'confirm'), false);
});

test('freeform goals stay readable without inventing target percentages', async () => {
  const h = harness({ cashPercent: 7 }); h.render(); await tick(); h.render();
  assert.match(h.text(), /Saved goal/); assert.doesNotMatch(h.text(), /cashTarget|cashProposed/);
  assert.equal(h.posts.length, 0); assert.equal(h.writes.length, 0);
});

test('return from profile refreshes the saved target without regenerating or confirming a proposal', async () => {
  let goal=confirmedAllocationGoal({cash:15,stocks:5,crypto:80});
  const h=harness({get:async()=>({preferences:{portfolio_goal:goal,live_cash_alert_below_pct:15}}),cashPercent:7});
  h.render(); await tick(); h.render(); assert.match(h.text(), /15%/);
  h.focus(false);goal=confirmedAllocationGoal({cash:25,stocks:5,crypto:70});h.focus(true);await tick();h.render();
  assert.match(h.text(), /25%/);assert.doesNotMatch(h.text(), /80%/);
  assert.equal(h.posts.length,0);assert.equal(h.writes.length,0);
});

test('a removed target is not presented as a fresh CFO proposal', async () => {
  let goal=confirmedAllocationGoal({cash:15,stocks:5,crypto:80});
  const h=harness({get:async()=>({preferences:{portfolio_goal:goal}})});h.render();await tick();h.render();
  h.focus(false);goal='';h.focus(true);await tick();h.render();
  assert.match(h.text(),/refreshProposal/);assert.doesNotMatch(h.text(),/80%/);
  assert.equal(h.posts.length,0);assert.equal(h.writes.length,0);
});

test('confirmed allocation editor shows visible asset names and edit copy', async () => {
  const goal = confirmedAllocationGoal({ cash: 20, stocks: 0, crypto: 80 });
  const h = harness({ editor: true, get: async () => ({ preferences: { portfolio_goal: goal } }) });
  h.render(); await tick(); h.render();
  assert.match(h.text(), /editAllocation/); assert.doesNotMatch(h.text(), /Voorstel van CFO/);
  for (const key of allocationKeys) {
    assert.ok(h.nodes('Text').some(node => h.text(node) === key));
    assert.ok(h.nodes('TextInput').some(node => node.props.accessibilityLabel === `${key} percentage`));
  }
  assert.equal(h.posts.length, 0); assert.equal(h.writes.length, 0);
});

test('an unsaved proposal retains proposal copy in the editor', async () => {
  const h = harness({ editor: true, get: async () => ({ preferences: {} }) });
  h.render(); await tick(); h.render();
  assert.match(h.text(), /proposal/); assert.doesNotMatch(h.text(), /editAllocation/);
  assert.equal(h.writes.length, 0);
});
