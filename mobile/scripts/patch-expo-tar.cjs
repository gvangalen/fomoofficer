'use strict';
// SDK 54's CLI expects tar 7's writable extractor; secure tar 8 consumes input.
const fs = require('node:fs');
const path = require('node:path');
const { createRequire } = require('node:module');
const { createHash } = require('node:crypto');
const EXPECTED_SOURCE_SHA256 = '2d2e70e60b45b7a6f5e5ca8b950a7daa40ca2004632bedf77f1f78323d84ebc7';
const OLD = `    await pipeline(stream, transformStream, (0, _tar().extract)({
        cwd,
        filter,
        onentry: (0, _createFileTransform.createEntryResolver)(name),
        strip: strip ?? 1
    }, fileList));`;
const PATCHED = `    await pipeline(stream, transformStream, async (source)=>{
        await (0, _tar().extract)({
            input: source.iterator({ destroyOnReturn: false }),
            cwd,
            filter,
            onentry: (0, _createFileTransform.createEntryResolver)(name),
            strip: strip ?? 1
        }, fileList);
        // tar may stop at its end marker; finish input without destroying the pipeline.
        for await (const _chunk of source) {}
    });`;
function patchSource(source, cliVersion, tarVersion) {
  if (cliVersion !== '54.0.28' || tarVersion !== '8.1.9') {
    throw new Error(`Unsupported Expo/tar compatibility pair: ${cliVersion}/${tarVersion}; review patch before upgrading.`);
  }
  const oldCount = source.split(OLD).length - 1;
  const patchedCount = source.split(PATCHED).length - 1;
  if (!((oldCount === 0 && patchedCount === 1) || (oldCount === 1 && patchedCount === 0))) throw new Error('Unexpected Expo npm extraction source; refusing partial patch.');
  const original = patchedCount ? source.replace(PATCHED, OLD) : source;
  if (createHash('sha256').update(original).digest('hex') !== EXPECTED_SOURCE_SHA256) throw new Error('Unexpected Expo npm source fingerprint; refusing patch.');
  if (patchedCount) return source;
  return source.replace(OLD, PATCHED);
}
function applyPatch() {
  const mobileRequire = createRequire(path.join(__dirname, '../package.json'));
  const expoRequire = createRequire(mobileRequire.resolve('expo/package.json'));
  const cliPackage = expoRequire.resolve('@expo/cli/package.json');
  const cliRequire = createRequire(cliPackage);
  const sourcePath = path.join(path.dirname(cliPackage), 'build/src/utils/npm.js');
  const source = fs.readFileSync(sourcePath, 'utf8');
  const next = patchSource(source, cliRequire('./package.json').version, cliRequire('tar/package.json').version);
  if (next !== source) fs.writeFileSync(sourcePath, next);
  return { changed: next !== source, sourcePath };
}
module.exports = { OLD, PATCHED, patchSource, applyPatch };
if (require.main === module) {
  try { const result = applyPatch(); console.log(`Expo tar 8 compatibility: ${result.changed ? 'patched' : 'already applied'}`); }
  catch (error) { console.error(error.message); process.exitCode = 1; }
}
