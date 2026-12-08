#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run `tb/current_adc_ctrl.fv_request.json` through `klt functional-verification`
(including `--mutations tb/current_adc_ctrl.mutation_proposals.json`) and emit an
append-only evidence directory under `tb/reports/<rid>/`:

  - `fv_response.json`       : `klt functional-verification` baseline report (host paths redacted)
  - `results_icarus.xml`     : cocotb's `results.xml` from which the verdict is derived
  - `mutation_response.json` : `--mutations` report (every proposal's killed/survived/rejected status)
  - `record.md`              : human-readable append-only evidence summary & provenance: per-test
                               results, the bench's `MEASURE` readings (Row 8), a kill table
                               grouped by the behaviour each proposal is tagged with, and every
                               survivor named

Survivor accounting is derived from the per-proposal statuses in the mutation report and
cross-checked against the tool's own summary counts, so the record cannot contradict itself.

Pattern taken by pinned reference from `2AMLogic/gf180-sar-adc` @
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/run_functional.py`).
"""

from __future__ import annotations

import argparse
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
REPORTS = HERE / "reports"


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


def _where(mutant: dict) -> str:
    path = Path(mutant.get("file", ""))
    try:
        path = (HERE / path).resolve().relative_to(REPO_ROOT)
    except ValueError:
        path = Path(path.name)
    return f"`{path.as_posix()}:{mutant.get('line')}`"


def _killer(mutant: dict) -> str:
    return f"`{mutant['first_killing_test']}`" if mutant.get("first_killing_test") else "-"


def _measures(run_dir: Path) -> list[str]:
    """The bench's `MEASURE` log lines from the baseline run's cocotb test log."""
    logs = sorted(run_dir.glob("test_*.log"))
    found: list[str] = []
    for log in logs:
        for line in log.read_text(errors="replace").splitlines():
            m = re.search(r"(MEASURE:.*)$", line)
            if m:
                found.append(m.group(1).strip())
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--proposals", type=Path, default=PROPOSALS, help="mutation proposals document")
    ap.add_argument("--reports-dir", type=Path, default=REPORTS, help="append-only evidence root")
    ap.add_argument("--supersedes", help="earlier record id this run supersedes (needs --because)")
    ap.add_argument("--because", help="why the earlier record is superseded (needs --supersedes)")
    args = ap.parse_args()
    if bool(args.supersedes) != bool(args.because):
        ap.error("--supersedes and --because go together")
    proposals = args.proposals.resolve()

    fv_cmd = _resolve_fv_cmd()
    ver_proc = subprocess.run([*fv_cmd, "--version"], capture_output=True, text=True, check=True)
    klt_ver = ver_proc.stdout.strip()

    when = dt.datetime.now(dt.timezone.utc)
    short_sha = _git("rev-parse", "--short=8", "HEAD")
    rid = f"{when.strftime('%Y%m%d-%H%M%S')}-{short_sha}"
    out = args.reports_dir / rid
    if out.exists():
        sys.exit(f"{out} already exists -- refusing to overwrite append-only evidence")
    out.mkdir(parents=True)

    base = _run_fv(fv_cmd, out / "run")
    (out / "fv_response.json").write_text(_sanitize_host_paths(json.dumps(base, indent=2)) + "\n")
    xml_candidates = list((out / "run").glob("results*.xml"))
    if not xml_candidates:
        sys.exit("Missing cocotb results*.xml in run artifacts")
    (out / "results_icarus.xml").write_text(_sanitize_host_paths(xml_candidates[0].read_text()))
    measures = _measures(out / "run")

    mut = _run_fv(fv_cmd, out / "mut", "--mutations", str(proposals))
    (out / "mutation_response.json").write_text(_sanitize_host_paths(json.dumps(mut, indent=2)) + "\n")
    shutil.rmtree(out / "run")
    shutil.rmtree(out / "mut")

    mt = mut.get("mutation_testing") or {}
    results = mt.get("results", [])
    killed = [m for m in results if m.get("status") == "killed"]
    survived = [m for m in results if m.get("status") == "survived"]
    rejected = [m for m in results if m.get("status") == "rejected"]
    summary = (mt.get("killed_count"), mt.get("survived_count"), mt.get("valid_count"))
    if summary != (len(killed), len(survived), len(killed) + len(survived)):
        sys.exit(f"mutation summary {summary} disagrees with the per-proposal statuses -- not writing a record")
    ok = base.get("status") == "pass" and bool(killed) and not survived and not rejected

    behaviours: list[str] = []
    for m in results:
        if m.get("category") not in behaviours:
            behaviours.append(m.get("category"))
    by_bh = {b: [m for m in results if m.get("category") == b] for b in behaviours}

    test_rows = "\n".join(
        f"| `{t['name']}` | {t['status']} | {t.get('sim_time_ns', 0.0):.1f} |"
        for t in base.get("tests", [])
    )
    bh_summary_rows = "\n".join(
        f"| `{b}` | {len(ms)} | {sum(m.get('status') == 'killed' for m in ms)} | {sum(m.get('status') == 'survived' for m in ms)} |"
        for b, ms in by_bh.items()
    )
    mut_rows = "\n".join(
        f"| `{m.get('category')}` | {m.get('index')} | {_where(m)} | {m.get('status')} | {_killer(m)} |"
        for b, ms in by_bh.items()
        for m in ms
    )
    survivor_rows = "\n".join(
        f"- #{m.get('index')} {_where(m)} (`{m.get('category')}`): no test fails on it"
        for m in survived
    ) or "None: every valid proposal was killed (derived from the per-proposal statuses above)."
    measure_rows = "\n".join(f"- {line}" for line in measures) or "None logged by the bench."
    supersedes = (
        f"## Supersedes\n\n`{args.supersedes}` -- {args.because}\n"
        if args.supersedes
        else ""
    )
    env = base.get("environment") or {}
    rtl_sha = (env.get("sources") or [{}])[0].get("sha256")
    head_sha = _git("rev-parse", "HEAD")
    stamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
    tools = (
        f"`{klt_ver}`; `{env.get('engine')}` `{env.get('engine_version')}`; "
        f"cocotb `{env.get('cocotb_version')}`; `random_seed = {env.get('random_seed')}`"
    )
    rel = out.resolve().relative_to(REPO_ROOT) if out.resolve().is_relative_to(REPO_ROOT) else out
    proposals_rel = proposals.relative_to(REPO_ROOT) if proposals.is_relative_to(REPO_ROOT) else proposals

    (out / "record.md").write_text(
        f"""# Record {rid} (`current_adc_ctrl` functional verification & mutation testing)

- **Record ID**: `{rid}.current_adc_ctrl.functional_verification`
- **Verdict**: **{"PASS" if ok else "FAIL"}** — `{base.get('passed_count')}/{base.get('test_count')}` cocotb tests passed; mutation testing killed **`{len(killed)}/{len(killed) + len(survived)}`** valid mutants (`survived_count = {len(survived)}`, `rejected_count = {len(rejected)}`, score `{mt.get('mutation_score')}`).
- **Pattern provenance**: `2AMLogic/gf180-sar-adc` @ `c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/`).

{supersedes}
## Per-Test Results (`results_icarus.xml`)

| Test | Status | Sim time (ns) |
|---|---|---|
{test_rows}

## Measurements (`MEASURE` lines from the cocotb test log)

{measure_rows}

## Mutation Kill Table by Behaviour (`{proposals_rel}`)

| Behaviour | # | Location | Status | Killed by |
|---|---|---|---|---|
{mut_rows}

| Behaviour | Proposals | Killed | Survived |
|---|---|---|---|
{bh_summary_rows}

## Survivors

{survivor_rows}

- **Tool versions**: {tools}
- **RTL under test**: `{rtl_sha}`
- **Base commit at run start**: `{head_sha}`
- **Timestamp (UTC)**: `{stamp}`
- **Reproduce**: `python3 tb/run_functional.py`
"""
    )

    if not ok:
        sys.exit(
            f"FAIL: functional/mutation gate failed (status={base.get('status')}, "
            f"killed={len(killed)}/{len(killed) + len(survived)}, survived={len(survived)}, rejected={len(rejected)}) -> {rel}"
        )
    print(f"PASS: {base.get('passed_count')}/{base.get('test_count')} tests, {len(killed)}/{len(results)} mutants killed -> {rel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
