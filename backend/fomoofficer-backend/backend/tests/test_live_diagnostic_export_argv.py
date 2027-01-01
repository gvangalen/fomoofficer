"""Exercise the workflow's shell argv through the real exporter parser, offline."""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = ROOT / ".github/workflows/cfo-live-diagnostic-export.yml"
EXPORTER = ROOT / "ops/qa/export_live_diagnostic.py"
SHA = "a" * 40
RECIPIENT = "b" * 64


def _export_command() -> str:
    workflow = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
    run = next(
        step["run"] for step in workflow["jobs"]["ciphertext-export"]["steps"]
        if step.get("name") == "Read exact encrypted lease through pinned Operations connection"
    )
    lines = run.splitlines()
    start = next(index for index, line in enumerate(lines)
                 if '"$python" ops/qa/export_live_diagnostic.py ' in line)
    command = lines[start].strip()
    while command.endswith("\\"):
        start += 1
        command = command[:-1] + lines[start].strip()
    return command.replace("ops/qa/export_live_diagnostic.py", '"$WRAPPER"')


@pytest.mark.parametrize("lease,accepted", [
    ("-" + "a" * 31, True),
    ("_" + "a" * 31, True),
    ("a" * 32, True),
    ("-" + "a" * 30 + "!", False),
    ("a" * 31, False),
])
def test_workflow_shell_argv_reaches_real_exporter_parser(tmp_path, lease, accepted):
    wrapper = tmp_path / "parser_wrapper.py"
    wrapper.write_text(
        "import os, runpy, sys\n"
        "namespace = runpy.run_path(os.environ['EXPORTER_PATH'], run_name='parser_test')\n"
        "async def snapshot(args):\n"
        "    return {'release_sha': args.release_sha, 'lease_ref': args.lease_ref, "
        "'recipient_fingerprint': args.recipient_fingerprint}\n"
        "namespace['main'].__globals__['snapshot'] = snapshot\n"
        "raise SystemExit(namespace['main']())\n"
    )
    shell = 'set -euo pipefail\npython="$PYTHON_BIN"\n' + _export_command()
    result = subprocess.run(
        ["bash", "-c", shell, "--", SHA, lease, RECIPIENT, "unused-code-hash", "false"],
        env={**os.environ, "PYTHON_BIN": sys.executable,
             "WRAPPER": str(wrapper), "EXPORTER_PATH": str(EXPORTER)},
        capture_output=True, text=True, timeout=10,
    )
    if accepted:
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == {
            "release_sha": SHA, "lease_ref": lease,
            "recipient_fingerprint": RECIPIENT,
        }
    else:
        assert result.returncode == 1
        assert not result.stdout
        assert result.stderr.strip() == "Diagnostic export rejected."
