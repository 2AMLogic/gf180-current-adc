#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check both writers' Markdown provenance with a competing klt on PYTHONPATH."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
TOOL_VERSIONS = "- **Tool versions**: "


def main() -> int:
    failed = False
    with tempfile.TemporaryDirectory(prefix="fv-record-provenance-") as scratch:
        repo = Path(scratch) / "repo"
        subprocess.run(["git", "clone", "--quiet", "--no-hardlinks", str(ROOT), str(repo)], check=True)

        # Model another klt install without fetching a second distribution.
        shadow = Path(scratch) / "site-packages" / "klayout_tools"
        shadow.mkdir(parents=True)
        (shadow / "__init__.py").touch()
        (shadow / "cli.py").write_text('def main():\n    print("klt shadow-version")\n')
        env = dict(os.environ, PYTHONPATH=str(shadow.parent))

        proposals = json.loads((repo / "tb/current_adc_ctrl.mutation_proposals.json").read_text())
        proposals["proposals"] = proposals["proposals"][:1]
        proposal_file = repo / "tb/provenance_test_proposals.json"
        proposal_file.write_text(json.dumps(proposals))

        for script, extra in (
            ("tb/run_functional.py", ["--proposals", str(proposal_file)]),
            ("sim/mixed-check/run_mixed_check.py", []),
        ):
            reports = (repo / script).parent / "provenance-test-reports"
            subprocess.run(
                [sys.executable, script, "--reports-dir", str(reports), *extra],
                cwd=repo,
                env=env,
                check=True,
            )
            (record,) = reports.iterdir()
            base = json.loads((record / "fv_response.json").read_text())
            expected = f"{TOOL_VERSIONS}`klt {base['provenance']['klt_version']}`;"
            summary = (record / "record.md").read_text().splitlines()
            tools = next((line for line in summary if line.startswith(TOOL_VERSIONS)), "")
            if tools.startswith(expected):
                print(f"PASS {script}: the tool version matches the baseline report", flush=True)
            else:
                print(f"FAIL {script}: expected {expected!r}, got {tools!r}", file=sys.stderr)
                failed = True
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
