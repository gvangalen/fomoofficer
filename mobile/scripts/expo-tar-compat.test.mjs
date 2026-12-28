import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { mkdtemp, mkdir, readFile, readdir, rm, symlink, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { Readable } from 'node:stream';
import { createHash } from 'node:crypto';

const require = createRequire(import.meta.url);
const { OLD, PATCHED, patchSource, applyPatch } = require('./patch-expo-tar.cjs');
const expoRequire = createRequire(require.resolve('expo/package.json'));
const cliRequire = createRequire(expoRequire.resolve('@expo/cli/package.json'));
const tar = cliRequire('tar');
applyPatch();
const cliNpm = cliRequire('./build/src/utils/npm.js');

function archive(entries) {
  const blocks = [];
  for (const { file, data = '', type = 'File', linkpath } of entries) {
    const bytes = Buffer.from(data);
    const header = new tar.Header({ path: file, mode: 0o644, size: type === 'File' ? bytes.length : 0, type, linkpath });
    header.encode(); blocks.push(Buffer.from(header.block));
    if (type === 'File') { blocks.push(bytes); blocks.push(Buffer.alloc((512 - bytes.length % 512) % 512)); }
  }
  return Buffer.concat([...blocks, Buffer.alloc(1024)]);
}
async function isolated(run) {
  const root = await mkdtemp(path.join(tmpdir(), 'expo-tar-compat-'));
  try { await run(root); } finally { await rm(root, { recursive: true, force: true }); }
}

test('patch is exact, idempotent and fails closed on unknown versions or source', () => {
  const fixture = readFileSync(applyPatch().sourcePath, 'utf8').replace(PATCHED, OLD);
  const patched = patchSource(fixture, '54.0.28', '8.1.9');
  assert.equal(patched, fixture.replace(OLD, PATCHED));
  assert.equal(patchSource(patched, '54.0.28', '8.1.9'), patched);
  for (const [source, cli, version] of [[fixture, '55.0.0', '8.1.9'], [fixture, '54.0.28', '7.5.0'], ['unknown', '54.0.28', '8.1.9'], [OLD + OLD, '54.0.28', '8.1.9'], [fixture + '\n// unexpected change', '54.0.28', '8.1.9']]) {
    assert.throws(() => patchSource(source, cli, version));
  }
  assert.equal(applyPatch().changed, false);
});

test('actual Expo helper preserves strip, entry renaming, filter and compressed-byte checksum', async () => {
  await isolated(async root => {
    const { gzipSync } = require('node:zlib');
    const input = gzipSync(archive([{ file: 'package/HelloWorld.txt', data: 'native template' }, { file: 'package/gitignore', data: 'node_modules' }, { file: 'package/skip.txt', data: 'excluded' }]));
    const cwd = path.join(root, 'output');
    const hash = await cliNpm.extractNpmTarballAsync(Readable.from([input]), {
      cwd, name: 'Fomo Test', filter: file => !file.endsWith('skip.txt'), checksumAlgorithm: 'sha256',
    });
    assert.equal(hash, createHash('sha256').update(input).digest('hex'));
    assert.equal(await readFile(path.join(cwd, 'FomoTest.txt'), 'utf8'), 'native template');
    assert.equal(await readFile(path.join(cwd, '.gitignore'), 'utf8'), 'node_modules');
    assert.deepEqual((await readdir(cwd)).sort(), ['.gitignore', 'FomoTest.txt']);
  });
});

test('actual Expo local helper preserves explicit strip and fileList selection', async () => {
  await isolated(async root => {
    const file = path.join(root, 'test.tgz');
    await writeFile(file, archive([{ file: 'package/one.txt', data: 'one' }, { file: 'package/two.txt', data: 'two' }]));
    const cwd = path.join(root, 'output');
    await cliNpm.extractLocalNpmTarballAsync(file, { cwd, strip: 0, fileList: ['package/two.txt'] });
    assert.equal(await readFile(path.join(cwd, 'package/two.txt'), 'utf8'), 'two');
    await assert.rejects(readFile(path.join(cwd, 'package/one.txt')));
  });
});

for (const unsafePath of ['package/../../escape.txt', 'package/link/escape.txt']) {
  test(`tar 8 refuses unsafe destination ${unsafePath}`, async () => {
    await isolated(async root => {
      const cwd = path.join(root, 'output');
      const outside = path.join(root, 'outside');
      await mkdir(cwd); await mkdir(outside);
      await symlink(outside, path.join(cwd, 'link'));
      const input = archive([{ file: 'package/safe.txt', data: 'safe' }, { file: unsafePath, data: 'escape' }]);
      try { await cliNpm.extractNpmTarballAsync(Readable.from([input]), { cwd }); }
      catch (error) { assert.match(String(error), /symlink|symbolic|TAR|path/i); }
      assert.equal(await readFile(path.join(cwd, 'safe.txt'), 'utf8'), 'safe');
      assert.deepEqual(await readdir(outside), []);
      await assert.rejects(readFile(path.join(root, 'escape.txt')));
      await assert.rejects(readFile(path.join(cwd, 'escape.txt')));
    });
  });
}

test('source stream failures reject extraction instead of succeeding with a partial archive', async () => {
  await isolated(async root => {
    const failure = new Error('synthetic source failure');
    const source = Readable.from((async function* () { throw failure; })());
    await assert.rejects(cliNpm.extractNpmTarballAsync(source, { cwd: root }), /synthetic source failure/);
  });
});


test('an upstream error after the tar end marker is still propagated', async () => {
  await isolated(async root => {
    const source = Readable.from((async function* () {
      yield archive([{ file: 'package/file.txt', data: 'content' }]);
      await new Promise(resolve => setTimeout(resolve, 5));
      throw new Error('synthetic late source failure');
    })());
    await assert.rejects(cliNpm.extractNpmTarballAsync(source, { cwd: root }), /synthetic late source failure/);
  });
});
