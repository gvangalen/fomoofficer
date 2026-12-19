import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { test } from 'node:test';
import ts from 'typescript';
const source = readFileSync(new URL('../src/services/apiClient.ts', import.meta.url), 'utf8');
const compiled = ts.transpileModule(source, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText;
function client(fetcher) {
  const exports = {}; let access = 'synthetic-old'; let invalidations = 0;
  const dependencies = {
    'react-native': { NativeModules: {}, Platform: { OS: 'ios' } },
    '../preferences/appLocale': { getStoredAppLanguage: async () => 'nl' },
    './tokenStorage': { getAccessToken: async () => access, getRefreshToken: async () => 'synthetic-refresh', saveAccessToken: async value => { access = value; }, clearTokens: async () => { access = null; } },
    './requestDeadline': { withRequestDeadline: promise => promise },
    './authSessionEvents': { notifyAuthSessionInvalidated: () => { invalidations++; } },
  };
  vm.runInNewContext(compiled, { exports, require: name => { assert.ok(dependencies[name],name); return dependencies[name]; }, __DEV__: false, process: { env: {} }, URL, Uint8Array, AbortController, setTimeout, clearTimeout, fetch: fetcher });
  return { api: exports.apiClient, invalidations: () => invalidations };
}
const response = ({ status = 200, json = {}, bytes = new TextEncoder().encode('%PDF-1.7\n'), length = String(bytes.length), onRead = () => {} } = {}) => ({
  ok: status < 400, status, headers: { get: key => key === 'content-length' ? length : null },
  text: async () => JSON.stringify(json), arrayBuffer: async () => { onRead(); return bytes.buffer; },
});
test('protected PDF uses normal bearer refresh and keeps tokens out of URLs', async () => {
  const calls = [];
  const { api } = client(async (url, options) => {
    calls.push({ url, options });
    if (url.endsWith('/api/auth/refresh')) return response({ json: { access_token: 'synthetic-new' } });
    return options.headers.Authorization === 'Bearer synthetic-old' ? response({ status: 401, json: { detail: 'expired' } }) : response();
  });
  const bytes = await api.bytes('/api/report/daily/export/pdf', { date: '2026-12-19' });
  assert.equal(String.fromCharCode(...bytes.slice(0,5)), '%PDF-');
  assert.equal(calls.length, 3);
  assert.equal(calls[0].options.headers.Accept, 'application/pdf');
  assert.equal(calls[2].options.headers.Authorization, 'Bearer synthetic-new');
  assert.equal(calls[2].options.credentials, 'omit');
  assert.ok(calls.every(call => !call.url.includes('synthetic-')));
});
test('an oversized declared PDF is rejected before buffering', async () => {
  let buffered = false;
  const { api } = client(async () => response({ length: String(21 * 1024 * 1024), onRead: () => { buffered = true; } }));
  await assert.rejects(api.bytes('/api/report/daily/export/pdf'), error => error.status === 413);
  assert.equal(buffered, false);
});
test('PDF failures preserve API error messages instead of parsing them as a file', async () => {
  const { api } = client(async () => response({ status: 404, json: { detail: 'Report not available' } }));
  await assert.rejects(api.bytes('/api/report/daily/export/pdf'), /Report not available/);
});
test('PNG upload sends unchanged raw bytes with normal auth refresh, not JSON',async()=>{
 const bytes=new Uint8Array([137,80,78,71,13,10,26,10]);const calls=[];
 const {api}=client(async(url,options)=>{calls.push({url,options});if(url.endsWith('/api/auth/refresh'))return response({json:{access_token:'synthetic-new'}});return response({status:options.headers.Authorization==='Bearer synthetic-old'?401:200});});
 await api.request('/api/bot/trade-reviews/91/screenshot',{method:'PUT',rawBody:bytes,contentType:'image/png'});
 assert.equal(calls.length,3);for(const call of [calls[0],calls[2]]){assert.equal(call.options.headers['Content-Type'],'image/png');assert.deepEqual([...new Uint8Array(call.options.body)],[...bytes]);assert.ok(!call.url.includes('synthetic-'));}
});
test('PNG download enforces its own 3MB limit even when length is missing',async()=>{
 const {api}=client(async()=>response({bytes:new Uint8Array(3*1024*1024+1),length:null}));
 await assert.rejects(api.request('/api/bot/trade-reviews/91/screenshot',{responseType:'bytes',accept:'image/png',maxResponseBytes:3*1024*1024}),e=>e.status===413);
});
