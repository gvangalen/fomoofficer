import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { runInNewContext } from 'node:vm';
import ts from 'typescript';

// Exercise the actual Settings entry/close handlers and effects, without loading
// unrelated account/payment/push forms or writing any preferences.
const source = await readFile(new URL('../src/screens/SettingsScreen.tsx', import.meta.url), 'utf8');
const start = source.indexOf('export function SettingsScreen()');
const end = source.indexOf('  const [pushToken', start);
assert.ok(start >= 0 && end > start);
const prelude = source.slice(start, end).replace('export function', 'function');
const compiled = ts.transpileModule(`${prelude}\nreturn { sheet, portfolioEnvironment, closePreferences, openPreferences, onPreferencesSaving };\n}`, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText;

function harness(initialParams) {
  const states = [], refs = [], effects = [], navigations = [], consumed = [];
  let params = initialParams, stateIndex, refIndex, effectIndex, screen;
  const navigation = {
    navigate: destination => navigations.push(destination),
    setParams(update) { consumed.push(update); params = { ...params, ...update }; },
  };
  const context = {
    useNavigation: () => navigation, useRoute: () => ({ params }),
    useAuth: () => ({ user: { id: 'local-owner' }, loading: false }),
    useAppPreferences: () => ({ appearance: 'light', language: 'nl' }),
    useCallback: callback => callback,
    useState(initial) { const i = stateIndex++; if (!(i in states)) states[i] = initial; return [states[i], next => { states[i] = typeof next === 'function' ? next(states[i]) : next; }]; },
    useRef(initial) { const i = refIndex++; return refs[i] ||= { current: initial }; },
    useEffect(callback, deps) { const i = effectIndex++; const old = effects[i]; if (!old || deps.some((value, j) => !Object.is(value, old.deps?.[j]))) effects[i] = { deps, callback, pending: true }; },
  };
  runInNewContext(`${compiled}\nthis.Screen = SettingsScreen;`, context);
  function render() {
    stateIndex = refIndex = effectIndex = 0;
    screen = context.Screen();
    for (const effect of effects) if (effect.pending) { effect.pending = false; effect.callback(); }
    return screen;
  }
  function settle() { render(); return render(); }
  return { settle, navigations, consumed, route(next) { params = next; return settle(); }, current: () => screen };
}

for (const environment of ['live', 'paper']) test(`${environment} Portfolio entry returns to Portfolio once after closing`, () => {
  const h = harness({ section: 'portfolio', portfolioEnvironment: environment, returnToPortfolio: true });
  const editor = h.settle();
  assert.equal(editor.sheet, 'portfolio'); assert.equal(editor.portfolioEnvironment, environment);
  assert.equal(h.consumed.length, 1); assert.equal(h.consumed[0].returnToPortfolio, undefined);
  editor.closePreferences(); h.settle(); assert.deepEqual(h.navigations, ['Portfolio']);
  h.current().openPreferences('portfolio'); h.settle(); h.current().closePreferences(); h.settle();
  assert.deepEqual(h.navigations, ['Portfolio']); assert.equal(h.current().sheet, null);
});

test('ordinary Settings portfolio entry closes in Settings', () => {
  const h = harness({ section: 'portfolio', portfolioEnvironment: 'live' });
  h.settle().closePreferences(); h.settle();
  assert.equal(h.current().sheet, null); assert.equal(h.navigations.length, 0);
});

test('busy save prevents closing and preserves the return destination until finished', () => {
  const h = harness({ section: 'portfolio', returnToPortfolio: true });
  h.settle().onPreferencesSaving(true); h.settle().closePreferences(); h.settle();
  assert.equal(h.current().sheet, 'portfolio'); assert.equal(h.navigations.length, 0);
  h.current().onPreferencesSaving(false); h.settle().closePreferences(); h.settle();
  assert.deepEqual(h.navigations, ['Portfolio']); assert.equal(h.current().sheet, null);
});

test('manual trader editor does not inherit a previous portfolio return flag', () => {
  const h = harness({ section: 'portfolio', returnToPortfolio: true });
  h.settle().openPreferences('trader'); h.settle().closePreferences(); h.settle();
  assert.equal(h.navigations.length, 0); assert.equal(h.current().sheet, null);
});

test('queued route entry waits for an in-flight save before consuming its source', () => {
  const h = harness(); h.settle().onPreferencesSaving(true); h.settle();
  h.route({ section: 'portfolio', portfolioEnvironment: 'paper', returnToPortfolio: true });
  assert.equal(h.consumed.length, 0); assert.equal(h.current().sheet, null);
  h.current().onPreferencesSaving(false); const editor = h.settle();
  assert.equal(editor.sheet, 'portfolio'); assert.equal(editor.portfolioEnvironment, 'paper');
  editor.closePreferences(); h.settle(); assert.deepEqual(h.navigations, ['Portfolio']);
});

test('a trader route cannot request a Portfolio return through this flag', () => {
  const h = harness({ section: 'trader', returnToPortfolio: true });
  h.settle().closePreferences(); h.settle(); assert.equal(h.navigations.length, 0);
});
