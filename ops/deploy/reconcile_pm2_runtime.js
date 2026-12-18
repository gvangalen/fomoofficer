// PM2 startOrReload can retain pm_exec_path while applying new args. Recreate
// only configured apps whose executable, interpreter or working directory moved.
const fs = require('fs');
const path = require('path');
const cp = require('child_process');

function executable(value, cwd, environmentPath) {
  if (value === 'none') return 'none';
  if (path.isAbsolute(value)) return path.normalize(value);
  if (value.includes('/')) return path.resolve(cwd, value);
  for (const dir of (environmentPath || '').split(path.delimiter)) {
    if (!dir) continue;
    const candidate = path.resolve(dir, value);
    try { fs.accessSync(candidate, fs.constants.X_OK); return candidate; } catch (_) {}
  }
  return path.resolve(cwd, value);
}

function planRecreations(apps, running, only = [], environmentPath = process.env.PATH) {
  const selected = new Set(only);
  const seen = new Set();
  const changed = [];
  for (const app of apps) {
    if (!/^[A-Za-z0-9_-]+$/.test(app.name) || seen.has(app.name)) throw new Error('Invalid/duplicate PM2 application name');
    seen.add(app.name);
    if (selected.size && !selected.has(app.name)) continue;
    const current = running.find(item => item.name === app.name);
    if (!current) continue;
    const old = current.pm2_env || {};
    const cwd = path.resolve(app.cwd || process.cwd());
    // Do not realpath venv binaries: two venv symlinks can resolve to the same
    // base Python while selecting different site-packages and sys.prefix.
    const script = executable(app.script, cwd, environmentPath);
    const interpreter = executable(app.interpreter || (path.extname(script) === '.js' ? 'node' : 'none'), cwd, environmentPath);
    const oldCwd = path.resolve(old.pm_cwd || cwd);
    const oldInterpreter = executable(old.exec_interpreter || 'none', oldCwd, environmentPath);
    if (script !== old.pm_exec_path || interpreter !== oldInterpreter || cwd !== oldCwd) changed.push(app.name);
  }
  for (const name of selected) if (!seen.has(name)) throw new Error('Requested PM2 application missing from configuration');
  return changed;
}

if (require.main === module) {
  try {
  const config = require(path.resolve(process.argv[2]));
  const only = (process.argv[3] || '').split(',').filter(Boolean);
  const running = JSON.parse(cp.execFileSync('pm2', ['jlist'], {encoding: 'utf8', stdio: 'pipe'}));
  for (const name of planRecreations(config.apps, running, only)) {
    console.log(`Recreating PM2 app ${name}: executable/interpreter/cwd changed`);
    cp.execFileSync('pm2', ['delete', name], {stdio: 'pipe'});
  }
  } catch (_) {
    // PM2's process snapshot contains credentials; never include command output
    // or parse-error snippets in deployment logs.
    console.error('PM2 runtime reconciliation failed; refusing to reload');
    process.exitCode = 1;
  }
}
module.exports = {planRecreations};
