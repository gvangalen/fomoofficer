import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import { runInNewContext } from 'node:vm';
import React from 'react';
import { adminRoutes } from '../lib/adminRoutes.mjs';
import { rememberSelfAssessmentRun, clearSelfAssessmentHandoff } from '../lib/cfoSelfAssessmentPresentation.mjs';
import { renderToStaticMarkup } from 'react-dom/server';
import ts from 'typescript';
import { CFO_QUALITY_STATUSES, qualityCaseRef, qualityCount, qualityPercent, qualityQuery, qualityRatio, qualityStatus, qualityVersion } from '../lib/cfoQualityPresentation.mjs';

const fixtureUrl = new URL('../../../docs/operations/cfo-quality-admin-20261230/api-fixture.json', import.meta.url);
const source = await readFile(new URL('../components/admin/CfoQualityDashboard.jsx', import.meta.url), 'utf8');
const page = await readFile(new URL('../app/(protected)/admin/ai/page.jsx', import.meta.url), 'utf8');
const dictionaries = Object.fromEntries(await Promise.all(['nl', 'en', 'de'].map(async (lang) => [lang, JSON.parse(await readFile(new URL(`../dictionaries/${lang}.json`, import.meta.url), 'utf8'))])));
const locales = Object.fromEntries(Object.entries(dictionaries).map(([lang, value]) => [lang, value.adminCfoQuality]));

for (const value of [undefined, null, '', '0', false, -1, 0.1, NaN, Infinity, Number.MAX_SAFE_INTEGER + 1]) {
  test(`invalid measured count ${String(value)} stays unknown`, () => assert.equal(qualityCount(value), null));
}

test('empty or invalid denominators never become zero or perfect quality', () => {
  for (const pair of [[0, 0], [1, 0], [2, 1], [1, null], [null, 1], ['1', 1], [1, -1]]) assert.equal(qualityRatio(...pair), null);
  assert.equal(qualityRatio(0, 12), 0);
  assert.equal(qualityRatio(11, 12), 11 / 12);
  assert.equal(qualityPercent(0, 0, 'en'), null);
  assert.equal(qualityPercent(0, 12, 'en'), '0%');
  assert.equal(qualityPercent(11, 12, 'nl'), '91,7%');
});

test('unknown grade and unverified release never imply PASS or a known version', () => {
  for (const status of [null, 'completed', 'pass', true, 'not_reviewed']) assert.equal(qualityStatus(status), 'UNKNOWN');
  for (const status of CFO_QUALITY_STATUSES) assert.equal(qualityStatus(status), status);
  assert.equal(qualityVersion('a'.repeat(40)), 'aaaaaaaa');
  assert.equal(qualityVersion('aaaaaaaa'), null);
});

test('quality filters preserve dataset separation and encode only bounded GET selections', () => {
  assert.equal(qualityQuery(), 'days=30&dataset=runtime_technical&method=all');
  assert.equal(qualityQuery({ days: 7, dataset: 'qa', method: 'independent_qa', release: 'a'.repeat(40), limit: 25, offset: 0 }), `days=7&dataset=qa&method=independent_qa&release=${'a'.repeat(40)}&offset=0&limit=25`);
  for (const input of [{ days: 0 }, { days: 91 }, { days: '30' }, { dataset: 'all' }, { dataset: 'production' }, { method: 'model_judge' }, { dataset: 'runtime_technical', method: 'independent_qa' }, { release: '../secret' }, { limit: 101 }, { offset: -1 }, { offset: 10001 }]) assert.throws(() => qualityQuery(input));
});

test('case paths only allow bounded server reference formats', () => {
  assert.equal(qualityCaseRef('run:finn-v2-run-own-123'), 'run:finn-v2-run-own-123');
  assert.equal(qualityCaseRef(`run:${'a'.repeat(140)}`), `run:${'a'.repeat(140)}`);
  assert.equal(qualityCaseRef('qa:12345678-1234-1234-1234-123456789abc:A1'), 'qa:12345678-1234-1234-1234-123456789abc:A1');
  for (const value of ['../users', '/admin/users', 'run:../secret', 'run:' + 'a'.repeat(141), 'qa:wrong:A1', null, { id: 1 }]) assert.equal(qualityCaseRef(value), null);
});

function keys(value, prefix = '') {
  return Object.entries(value).flatMap(([key, child]) => child && typeof child === 'object' ? keys(child, `${prefix}${key}.`) : [`${prefix}${key}`]).sort();
}

test('all dashboard copy keys are complete across Dutch, English and German', () => {
  assert.deepEqual(keys(locales.nl), keys(locales.en)); assert.deepEqual(keys(locales.de), keys(locales.en));
  for (const locale of Object.values(locales)) {
    const visit = (value) => Object.values(value).forEach((child) => typeof child === 'object' ? visit(child) : assert.ok(typeof child === 'string' && child.trim())); visit(locale);
    for (const status of CFO_QUALITY_STATUSES) assert.ok(locale.statuses[status]);
  }
});

function renderDashboard({ data, denied = false, selectedCase = null, detail = null, items = [], dataset = 'runtime_technical', lang = 'nl' }) {
  const filters = { days: 30, release: '', dataset, method: 'all' };
  const key = qualityQuery(filters);
  const states = [filters, 0, 0, { key, loading: false, ...(denied ? { error: true, denied: true } : { data }) }, { key: `${key}:0`, loading: false, data: { items, total: items.length } }, selectedCase, detail ? { caseId: selectedCase, loading: false, data: detail } : null];
  let hook = 0;
  const react = { ...React, useState: () => [states[hook++], () => {}], useEffect: () => {}, useMemo: (fn) => fn() };
  const context = { module: { exports: {} }, exports: {}, Intl, Date, URLSearchParams, AbortController, console,
    require: (name) => {
      if (name === 'react') return react;
      if (name.includes('AuthProvider')) return { useAuth: () => ({ user: { id: 1, role: 'admin' } }) };
      if (name.includes('cfoSelfAssessmentPresentation')) return { rememberSelfAssessmentRun, clearSelfAssessmentHandoff };
      if (name === 'next/link') return ({ children, href }) => React.createElement('a', { href }, children);
      if (name.includes('adminRoutes')) return { adminRoutes };
      if (name === 'lucide-react') return new Proxy({}, { get: () => () => null });
      if (name.includes('I18nProvider')) return { useTranslation: () => ({ t: { adminCfoQuality: locales[lang], adminSelfAssessment: dictionaries[lang].adminSelfAssessment }, locale: lang }) };
      if (name.includes('cfoQualityPresentation')) return { CFO_QUALITY_DATASETS: ['runtime_technical', 'qa', 'synthetic'], CFO_QUALITY_METHODS: ['all', 'independent_qa', 'human_review', 'synthetic_test'], qualityCaseRef, qualityCount, qualityPercent, qualityQuery, qualityStatus, qualityVersion };
      if (name.includes('/api/cfoQuality')) return {};
      throw new Error(name);
    } };
  context.exports = context.module.exports;
  const compiled = ts.transpileModule(source, { compilerOptions: { jsx: ts.JsxEmit.React, target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS, esModuleInterop: true } }).outputText;
  runInNewContext(compiled, context);
  return renderToStaticMarkup(React.createElement(context.module.exports.default));
}

const base = JSON.parse(await readFile(fixtureUrl, 'utf8'));
base.filters.dataset = 'runtime_technical';

test('empty runtime shows not reviewed instead of invented quality percentages', () => {
  const html = renderDashboard({ data: base });
  assert.match(html, /Nog niet beoordeeld/); assert.match(html, /Technische registratie van FINN V2/);
  assert.doesNotMatch(html, />100%|>0%/);
  assert.match(html, /Werkelijke schermcontrole/); assert.match(html, /Onbekend/);
});

test('technical completion cannot become content or visual acceptance', () => {
  const data = structuredClone(base); data.technical = { ...data.technical, total_runs: 20, terminal_runs: 20, completed_runs: 20, metadata_present: 20 };
  const html = renderDashboard({ data });
  assert.equal((html.match(/Nog niet beoordeeld/g) || []).length >= 5, true);
  assert.doesNotMatch(html, /bg-emerald-50/);
});

test('QA display keeps whole-question denominator separate from individual stages and selection coverage', () => {
  const data = structuredClone(base);
  data.filters.dataset = 'qa'; data.reviews = { ...data.reviews, selected_questions: 15, reviewed_questions: 12, fully_assessed_questions: 12, all_four_pass_questions: 11, steps: data.reviews.steps.map((s) => ({ ...s, PASS: s.stage === 'coaching' ? 11 : 12, FAIL: s.stage === 'coaching' ? 1 : 0, assessed: 12 })) };
  const html = renderDashboard({ data, dataset: 'qa' });
  assert.match(html, /91,7%/); assert.match(html, /73,3%/); assert.match(html, /80%/);
  assert.match(html, /Historische versies blijven zichtbaar/); assert.doesNotMatch(html, /Technische registratie van FINN V2/);
});

test('historical day precision never invents a midnight observation and unknown remains gray', () => {
  const row = { case_id: 'qa:12345678-1234-1234-1234-123456789abc:A1', dataset: 'qa', method: 'independent_qa', release_sha: 'a'.repeat(40), observed_at: '2026-12-29T00:00:00Z', observed_precision: 'day', rubric_version: 'four_stage.v1', outcome: 'UNKNOWN', first_observed_failure: null, steps: base.reviews.steps.map((s) => ({ stage: s.stage, status: 'UNKNOWN', reason_code: 'not_reviewed' })), technical: null };
  const html = renderDashboard({ data: base, dataset: 'qa', items: [row], selectedCase: row.case_id, detail: row });
  assert.match(html, /Alleen datum bekend/); assert.doesNotMatch(html, /00:00/); assert.doesNotMatch(html, /bg-emerald-50/);
});

test('access failure retires case data rather than keeping a formerly visible case list', () => {
  const html = renderDashboard({ denied: true, items: [{ case_id: 'run:private-older-run' }] });
  assert.match(html, /geen toegang/); assert.doesNotMatch(html, /private-older-run/);
});

test('overview tab is independent of existing overview loading and network errors', () => {
  assert.ok(page.indexOf('export default function AdminAiDashboard') < page.indexOf('function AdminAiOverview'));
  assert.match(page, /tab === "quality" \? <CfoQualityDashboard/);
  assert.match(page, /role="tablist"/); assert.match(page, /ArrowLeft/); assert.match(page, /aria-selected/);
});

const transportSource = await readFile(new URL('../lib/api/cfoQuality.js', import.meta.url), 'utf8');

test('quality transport only reads fixed admin endpoints and forwards abort signals', async () => {
  const calls = [];
  const context = { module: { exports: {} }, exports: {}, URLSearchParams,
    require: (name) => name.includes('/api/auth') ? { fetchAuth: async (url, options) => { calls.push({ url, options }); return { ok: true }; } } : { qualityCaseRef, qualityQuery },
  }; context.exports = context.module.exports;
  const compiled = ts.transpileModule(transportSource, { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS } }).outputText;
  runInNewContext(compiled, context);
  const api = context.module.exports, controller = new AbortController();
  await api.fetchCfoQualityOverview({ days: 7 }, { signal: controller.signal });
  await api.fetchCfoQualityCases({ days: 30, dataset: 'qa', offset: 0, limit: 25 });
  await api.fetchCfoQualityCase('run:own-run', { signal: controller.signal });
  assert.equal(calls.length, 3);
  assert.ok(calls.every(({ url, options }) => url.startsWith('/api/admin/cfo-quality/') && options.method === 'GET' && !options.body));
  assert.equal(calls[0].options.signal, controller.signal);
  assert.equal(calls[2].options.signal, controller.signal);
  assert.equal(calls[2].url, '/api/admin/cfo-quality/cases/run%3Aown-run');
  await assert.rejects(api.fetchCfoQualityCase('../users'));
  assert.equal(calls.length, 3);
});

test('weekly release view uses week buckets and labels matched sets as descriptive only', () => {
  const data = structuredClone(base);
  data.filters.dataset = 'qa';
  const reviewed = { ...data.reviews, selected_questions: 20, reviewed_questions: 20, fully_assessed_questions: 20, all_four_pass_questions: 18 };
  data.trend_grain = 'iso_week_utc';
  data.trends = [{ period: '2026-12-28', iso_week: '2026-W53', technical_runs: 0, reviews: reviewed }];
  data.releases = [{ release_sha: 'a'.repeat(40), technical_runs: 0, reviews: reviewed }];
  data.comparison = { status: 'DESCRIPTIVE_ONLY', reason_code: 'SAME_EVALUATION_SET' };
  const html = renderDashboard({ data, dataset: 'qa' });
  assert.match(html, /Verloop per week/); assert.match(html, /Week vanaf \(UTC\)/);
  assert.match(html, /28 dec/); assert.match(html, /90%/);
  assert.match(html, /beschrijvende vergelijking/); assert.doesNotMatch(html, /Onvoldoende vergelijkbare gegevens/);
});

test('missing evaluation-set proof keeps release comparability explicitly unknown', () => {
  const data = structuredClone(base);
  data.comparison = { status: 'INSUFFICIENT_COMPARABLE_DATA', reason_code: 'EVALUATION_SET_UNKNOWN' };
  const html = renderDashboard({ data, dataset: 'qa' });
  assert.match(html, /Onvoldoende vergelijkbare gegevens/); assert.doesNotMatch(html, /beschrijvende vergelijking/);
});

// The additional navigation does not change the existing QA dataset or rubric.
test('quality dashboard links to the separate self assessment page', () => {
  const html = renderDashboard({ data: base });
  assert.match(html, /href="\/admin\/cfo-quality\/self-assessment"/);
  assert.match(html, /Zelf beoordelen/);
});
