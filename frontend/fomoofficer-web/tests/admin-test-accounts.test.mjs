import assert from 'node:assert/strict';
import { test } from 'node:test';
import { readFile } from 'node:fs/promises';
import { runInNewContext } from 'node:vm';
import ts from 'typescript';
import { suppressDiagnosticConsentRawLog } from '../lib/finnDiagnosticStatus.js';
import { isTestAddress, isSelectableTestAccount, snapshotTestAccountSelection, deleteTestAccountSelection } from '../lib/adminTestAccounts.js';

const account = (id, extra = {}) => ({ id, email: `test-${id}@agent.example`, role: 'user', is_active: false, ...extra });

test('only reserved email domains expose the test cleanup control', () => {
  for (const address of ['agent@tradamind.example', 'agent@sub.invalid', 'one@test', 'UPPER@EXAMPLE']) {
    assert.equal(isTestAddress(address), true, address);
  }
  for (const address of ['qa-real@hotmail.com', 'someone@example.com', 'name@invalid.org', 'name@test.com', null, '']) {
    assert.equal(isTestAddress(address), false, String(address));
  }
});

test('selection excludes active, real, privileged and malformed accounts and freezes reviewed identities', () => {
  for (const extra of [{ is_active: true }, { is_active: undefined }, { role: 'admin' }, { email: 'real@example.com' }, { id: '1' }]) {
    assert.equal(isSelectableTestAccount(account(1, extra)), false);
    assert.throws(() => snapshotTestAccountSelection([account(1, extra)]));
  }
  assert.throws(() => snapshotTestAccountSelection([]));
  assert.throws(() => snapshotTestAccountSelection([account(1), account(1)]));
  assert.throws(() => snapshotTestAccountSelection(Array.from({ length: 51 }, (_, i) => account(i + 1))));
  const original = account(1);
  const snapshot = snapshotTestAccountSelection([original]);
  original.email = 'changed@agent.example';
  assert.equal(snapshot[0].email, 'test-1@agent.example');
  assert.ok(Object.isFrozen(snapshot) && Object.isFrozen(snapshot[0]));
});

test('batch sends reviewed identities sequentially and continues after definitive account rejection', async () => {
  const calls = [];
  const selection = snapshotTestAccountSelection([account(1), account(2), account(3)]);
  const result = await deleteTestAccountSelection(selection, async (id, email) => {
    calls.push([id, email]);
    if (id === 2) throw { status: 409, body: JSON.stringify({ detail: { code: 'ACCOUNT_PROTECTED' } }) };
    return { id, deleted: true };
  });
  assert.deepEqual(calls, selection.map(({ id, email }) => [id, email]));
  assert.deepEqual(result.map((x) => x.outcome), ['deleted', 'unconfirmed', 'deleted']);
  assert.equal(result[1].code, 'ACCOUNT_PROTECTED');
});

for (const status of [401, 403, 429, 500, undefined]) {
  test(`batch stops without retry after ${status ?? 'network'} failure`, async () => {
    let calls = 0;
    const result = await deleteTestAccountSelection(snapshotTestAccountSelection([account(1), account(2)]), async () => {
      calls += 1;
      throw { status };
    });
    assert.equal(calls, 1);
    assert.deepEqual(result.map((x) => x.outcome), ['unconfirmed', 'not_attempted']);
  });
}

for (const response of [null, {}, { id: 9, deleted: true }, { id: 1, deleted: false }, { id: '1', deleted: true }]) {
  test(`ambiguous success ${JSON.stringify(response)} stops remaining deletions`, async () => {
    let calls = 0;
    const result = await deleteTestAccountSelection(snapshotTestAccountSelection([account(1), account(2)]), async () => { calls += 1; return response; });
    assert.equal(calls, 1);
    assert.deepEqual(result.map((x) => x.outcome), ['unconfirmed', 'not_attempted']);
  });
}

test('unmount or auth generation change stops scheduling after the in-flight response', async () => {
  let active = true;
  const result = await deleteTestAccountSelection(snapshotTestAccountSelection([account(1), account(2)]), async (id) => {
    active = false;
    return { id, deleted: true };
  }, () => {}, () => active);
  assert.deepEqual(result.map((x) => x.outcome), ['deleted', 'not_attempted']);
});

const authSource = await readFile(new URL('../lib/api/auth.ts', import.meta.url), 'utf8');
const authFunction = authSource.slice(authSource.indexOf('async function fetchAuthInternal('), authSource.indexOf('export const fetchAuth ='));
const transportSource = await readFile(new URL('../lib/api/admin.js', import.meta.url), 'utf8');
const deleteFunction = transportSource.slice(transportSource.indexOf('export const deleteAdminTestUser'));

const roleFunction = transportSource.slice(transportSource.indexOf('export async function changeAdminUserRole'),
  transportSource.indexOf('export const updateAdminUser'));

test('role PATCH binds the reviewed identity and rejects ambiguous success without replay', async () => {
  const account = { id: 21, email: 'target@local.org', role: 'user' };
  const accepted = { id: 21, role: 'admin', email_verified: true };
  for (const receipt of [accepted, null, {}, { ...accepted, id: 2 },
                         { ...accepted, email_verified: false }, { ...accepted, role: 'user' }]) {
    const calls = [];
    const scope = {
      AbortSignal, encodeURIComponent,
      fetchAuth: async (path, options) => { calls.push({ path, options }); return receipt; },
    };
    runInNewContext(roleFunction.replace('export async function', 'async function') +
      '\nglobalThis.writeRole = changeAdminUserRole;', scope);
    const result = scope.writeRole(account, 8, 'admin', account.email);
    if (receipt === accepted) assert.equal(await result, accepted);
    else await assert.rejects(result);
    assert.equal(calls.length, 1);
    const [{ path, options }] = calls;
    assert.equal(path, '/api/admin/users/21/role');
    assert.equal(options.method, 'PATCH');
    assert.equal(options._retry, true);
    assert.equal(options._csrfRetry, true);
    assert.ok(options.signal instanceof AbortSignal);
    assert.deepEqual(JSON.parse(options.body), {
      actor_id: 8, expected_role: 'user', role: 'admin', confirm_email: account.email,
    });
  }
});

function transportHarness(status, hasCookie = true, hang = false) {
  const calls = [];
  let refreshes = 0;
  let bootstraps = 0;
  let timer;
  const context = {
    AbortController, AbortSignal, Headers, Promise, Error, JSON, Object, String,
    suppressDiagnosticConsentRawLog,
    IS_NATIVE_APP: false, API_BASE_URL: 'https://local-fixture.invalid',
    console: { warn() {}, log() {}, error() {} },
    getCsrfToken: () => hasCookie,
    ensureCsrfCookie: async () => { bootstraps += 1; hasCookie = true; },
    buildAuthHeaders: () => new Headers({ 'X-CSRF-Token': 'fake-csrf' }),
    apiRefresh: async () => { refreshes += 1; return { success: true }; },
    setTimeout: (callback) => { timer = callback; return 1; }, clearTimeout() {},
    fetch: async (url, options) => {
      calls.push({ url, options });
      if (hang) return new Promise(() => {});
      return { status, ok: status === 200, text: async () => status === 403 ? 'CSRF validation failed' : 'denied',
        headers: new Headers({ 'content-type': 'application/json' }), json: async () => ({ id: 1, deleted: true }) };
    },
  };
  const compiled = ts.transpileModule(authFunction, { compilerOptions: { target: ts.ScriptTarget.ES2022 } }).outputText;
  runInNewContext(`${compiled}\nconst fetchAuth = fetchAuthInternal;\n${deleteFunction.replace('export const', 'const')}\nglobalThis.deleteUser = deleteAdminTestUser;
${roleFunction.replace('export async function', 'async function')}
globalThis.changeRole = changeAdminUserRole;`, context);
  return { calls, changeRole: context.changeRole, deleteUser: context.deleteUser, expire: () => timer(), counts: () => ({ refreshes, bootstraps }) };
}

test('real bulk DELETE transport preserves CSRF/credentials but never refreshes and replays a 401', async () => {
  const h = transportHarness(401);
  await assert.rejects(h.deleteUser(1, 'test-1@agent.example', { preventReplay: true }), (error) => error.status === 401);
  assert.equal(h.calls.length, 1);
  assert.deepEqual(h.counts(), { refreshes: 0, bootstraps: 0 });
  assert.equal(h.calls[0].options.credentials, 'include');
  assert.equal(h.calls[0].options.headers['x-csrf-token'], 'fake-csrf');
  assert.deepEqual(JSON.parse(h.calls[0].options.body), { confirm_email: 'test-1@agent.example', acknowledge_permanent: true });
});

test('bulk bootstraps missing CSRF normally but does not replay a rejected CSRF mutation', async () => {
  const h = transportHarness(403, false);
  await assert.rejects(h.deleteUser(1, 'test-1@agent.example', { preventReplay: true }), (error) => error.status === 403);
  assert.equal(h.calls.length, 1);
  assert.deepEqual(h.counts(), { refreshes: 0, bootstraps: 1 });
});

test('existing single-account auth retry behavior is preserved', async () => {
  const h = transportHarness(401);
  await assert.rejects(h.deleteUser(1, 'test-1@agent.example'), (error) => error.status === 401);
  assert.equal(h.calls.length, 2);
  assert.equal(h.counts().refreshes, 1);
});

test('bulk request has a bounded timeout and abort does not report deletion success', async () => {
  const h = transportHarness(200, true, true);
  const request = h.deleteUser(1, 'test-1@agent.example', { preventReplay: true });
  h.expire();
  await assert.rejects(request, /outcome unknown/);
  assert.equal(h.calls.length, 1);
  assert.equal(h.calls[0].options.signal.aborted, true);
});

for (const status of [401, 403, 409, 500]) {
  test(`dedicated role change on HTTP ${status} never replays or loses CSRF`, async () => {
    const h = transportHarness(status, false);
    await assert.rejects(h.changeRole(account(4), 12, 'admin', account(4).email), e => e.status === status);
    assert.equal(h.calls.length, 1);
    assert.equal(h.calls[0].options.credentials, 'include');
    assert.equal(h.calls[0].options.headers['x-csrf-token'], 'fake-csrf');
    assert.deepEqual(h.counts(), { refreshes: 0, bootstraps: 1 });
  });
}
