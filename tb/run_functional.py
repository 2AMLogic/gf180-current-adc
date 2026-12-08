#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run `tb/current_adc_ctrl.fv_request.json` through `klt functional-verification`
(including `--mutations tb/current_adc_ctrl.mutation_proposals.json`) and emit an
append-only evidence directory under `tb/reports/<rid>/`:

  - `fv_response.json`       : `klt functional-verification` baseline report (host paths redacted)
  - `results_icarus.xml`     : cocotb's `results.xml` from which the verdict is derived
  - `mutation_response.json` : `--mutations` report proving 7/7 per-behaviour mutants are killed (`0` survivors)
  - `record.md`              : human-readable append-only evidence summary & provenance

Pattern taken by pinned reference from `2AMLogic/gf180-sar-adc` @
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/run_functional.py`).
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
sys.path.insert(0, str(REPO_ROOT / "layout"))
from toolchain_pin import check_klt_capabilities  # noqa: E402

REQUEST = HERE / "current_adc_ctrl.fv_request.json"
PROPOSALS = HERE / "current_adc_ctrl.mutation_proposals.json"


def _git(*args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    return proc.stdout.strip() if proc.returncode == 0 else "unknown"


def _sanitize_host_paths(text: str) -> str:
    text = text.replace(str(REPO_ROOT) + "/", "").replace(str(REPO_ROOT), ".")
    text = re.sub(r"/(?:Users|home)/[^/\"'\s]+", "$HOME", text)
    return text


def _resolve_fv_cmd() -> list[str]:
    """Use local `klt` if it has `[functional-verification]`, else ephemeral `uvx` extra."""
    klt_bin = shutil.which("klt")
    if klt_bin:
        probe = subprocess.run(
            [klt_bin, "functional-verification", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        # Check if klt's own Python has `cocotb_tools`
        shebang_py = None
        first_line = Path(klt_bin).read_text(errors="ignore").splitlines()[0]
        if first_line.startswith("#!"):
            cand = first_line[2:].strip().split()[0]
            if Path(cand).is_file():
                shebang_py = cand
        if shebang_py and probe.returncode == 0:
            chk = subprocess.run([shebang_py, "-c", "import cocotb_tools"], capture_output=True, check=False)
            if chk.returncode == 0:
                return [klt_bin]
    uvx_bin = shutil.which("uvx")
    if uvx_bin:
        return [uvx_bin, "--from", "klayout-tools[functional-verification]", "klt"]
    return [check_klt_capabilities()["klt"]]


def _run_fv(fv_cmd: list[str], outdir: Path, *extra: str) -> dict:
    env = {k: v for k, v in dict(__import__("os").environ).items() if k != "PYTHONPATH"}
    proc = subprocess.run(
        [*fv_cmd, "functional-verification", str(REQUEST), "-o", str(outdir), "--format", "json", *extra],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if not proc.stdout.strip():
        sys.exit(f"klt functional-verification failed (exit {proc.returncode}):\n{proc.stderr}")
    return json.loads(proc.stdout)


def main() -> int:
    fv_cmd = _resolve_fv_cmd()
    ver_proc = subprocess.run([*fv_cmd, "--version"], capture_output=True, text=True, check=True)
    klt_ver = ver_proc.stdout.strip()

    when = dt.datetime.now(dt.timezone.utc)
    short_sha = _git("rev-parse", "--short=8", "HEAD")
    rid = f"{when.strftime('%Y%m%d-%H%M%S')}-{short_sha}"
    out = HERE / "reports" / rid
    if out.exists():
        sys.exit(f"{out} already exists -- refusing to overwrite append-only evidence")
    out.mkdir(parents=True)

    base = _run_fv(fv_cmd, out / "run")
    (out / "fv_response.json").write_text(_sanitize_host_paths(json.dumps(base, indent=2)) + "\n")
    xml_candidates = list((out / "run").glob("results*.xml"))
    if not xml_candidates:
        sys.exit("Missing cocotb results*.xml in run artifacts")
    (out / "results_icarus.xml").write_text(_sanitize_host_paths(xml_candidates[0].read_text()))

    mut = _run_fv(fv_cmd, out / "mut", "--mutations", str(PROPOSALS))
    (out / "mutation_response.json").write_text(_sanitize_host_paths(json.dumps(mut, indent=2)) + "\n")
    shutil.rmtree(out / "run")
    shutil.rmtree(out / "mut")

    mt = mut.get("mutation_testing") or {}
    survived = mt.get("survived_count", -1)
    killed = mt.get("killed_count", 0)
    valid = mt.get("valid_count", 0)
    ok = base.get("status") == "pass" and survived == 0 and killed == valid and valid > 0

    test_rows = "\n".join(
        f"| `{t['name']}` | {t['status']} | {t.get('sim_time_ns', 0.0):.1f} |"
        for t in base.get("tests", [])
    )
    mut_rows = "\n".join(
        f"| {m['index']} | `rtl/current_adc_ctrl.sv:{m['line']}` | {m['status']} | "
        f"`{', '.join(m.get('killed_by', [])) or '-'}` |"
        for m in mt.get("mutants", mt.get("results", []))
    )
    env = base.get("environment") or {}
    rel = out.relative_to(REPO_ROOT)

    (out / "record.md").write_text(
        f"""# Record {rid} (`current_adc_ctrl` functional verification & mutation testing)

- **Record ID**: `{rid}.current_adc_ctrl.functional_verification`
- **Verdict**: **{"PASS" if ok else "FAIL"}** — `{base.get("passed_count")}/{base.get("test_count")}` cocotb tests passed; mutation testing killed **`{killed}/{valid}`** valid mutants (`survived_count = {survived}`, score `{mt.get("mutation_score")}`).
- **Pattern provenance**: `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/`).

## Per-Test Results (`results_icarus.xml`)

| Test | Status | Sim time (ns) |
|---|---|---|
{test_rows}

## Per-Behaviour Mutation Kill Table (`current_adc_ctrl.mutation_proposals.json`)

| # | Location | Status | Killed by |
|---|---|---|---|
{mut_rows}

- **Survivors**: `{survived}` (`survived_count = {survived}`).
- **Tool versions**: `{klt_ver}`; `{env.get("engine")}` `{env.get("engine_version")}`; cocotb `{env.get("cocotb_version")}`; `random_seed = {env.get("random_seed")}`.
- **Base commit at run start**: `{_git("rev-parse", "HEAD")}`
- **Timestamp (UTC)**: `{when.strftime("%Y-%m-%dT%H:%M:%SZ")}`
- **Reproduce**: `python3 tb/run_functional.py`
"""
    )

    if not ok:
        sys.exit(f"FAIL: functional/mutation gate failed (status={base.get('status')}, killed={killed}/{valid}, survived={survived})")
    print(f"PASS: {base.get('passed_count')}/{base.get('test_count')} tests, {killed}/{valid} mutants killed -> {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
