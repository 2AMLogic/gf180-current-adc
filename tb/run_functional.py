#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run `tb/current_adc_ctrl.fv_request.json` through `klt functional-verification`
(including `--mutations tb/current_adc_ctrl.mutation_proposals.json`) and emit an
append-only evidence directory under `tb/reports/<rid>/`:

  - `fv_response.json`       : `klt functional-verification` baseline report (host paths redacted)
  - `results_icarus.xml`     : cocotb's `results.xml` from which the verdict is derived (host paths redacted)
  - `mutation_response.json` : `--mutations` report (every proposal's killed/survived/rejected status)
  - `run/`, `mut/`           : the artifacts those two reports name -- the results XML, the build and
                                test transcripts, and each built mutant's own `mutants/mutant_<#>.log` --
                                kept byte-exact as `klt` wrote them, so every `environment.*.sha256`
                                verifies and every `log_path` resolves inside the record; klt's build
                                products are dropped
  - `record.md`              : human-readable append-only evidence summary & provenance: per-test
                               results, the bench's `MEASURE` readings (Row 8), a kill table
                               grouped by the behaviour each proposal is tagged with, and every
                               survivor named

Survivor accounting is derived from the per-proposal statuses in the mutation report and
cross-checked against the tool's own summary counts, so the record cannot contradict itself.
The record is likewise refused if a committed report names an artifact it does not carry, or one
that no longer hashes to the digest the report recorded.

Pattern taken by pinned reference from `2AMLogic/gf180-sar-adc` @
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` (`design/sar-logic/tb/run_functional.py`).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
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


def _mutants(report: dict) -> list[dict]:
    return (report.get("mutation_testing") or {}).get("results") or []


def _artifact_refs(report: dict) -> list[dict]:
    """Every `{path, scope, sha256?}` envelope in a report that names a run artifact."""
    env = report.get("environment") or {}
    refs = [env.get(k) for k in ("results_xml", "test_log", "build_log")]
    refs += [m.get("log_path") for m in _mutants(report)]
    return [r for r in refs if isinstance(r, dict)]


def _artifact_names(report: dict) -> list[str]:
    """The artifacts a report is derived from, at the names klt's documented layout gives them: the
    results XML, the build and test transcripts, and every built mutant's own transcript."""
    eng = report.get("engine")
    names = [f"results_{eng}.xml", f"test_{eng}.log", f"build_{eng}.log"]
    built = [m for m in _mutants(report) if (m.get("log_path") or {}).get("scope") != "absent"]
    names += [f"mutants/mutant_{m['index']}.log" for m in built]
    return names


def _keep_artifacts(run_dir: Path, report: dict) -> list[Path]:
    """Keep what `report` names under klt's output directory, byte-exact as klt wrote it, and drop the
    rest (the build products, and the per-mutant copies each transcript already holds), so the record
    carries the evidence its reports point at and nothing else. Returns the kept files."""
    keep = {p for p in (run_dir / n for n in _artifact_names(report)) if p.is_file()}
    for path in sorted(run_dir.rglob("*"), reverse=True):
        if path.is_file() and path not in keep:
            path.unlink()
        elif path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    return sorted(keep)


def _verify_record(out: Path, name: str) -> None:
    """Refuse a record whose committed report names an artifact the record does not carry, or one that
    no longer hashes to the digest the report recorded."""
    out = out.resolve()
    for ref in _artifact_refs(json.loads((out / name).read_text())):
        rel = ref.get("path")
        if not rel:
            continue
        target = (REPO_ROOT / rel).resolve()
        if not target.is_relative_to(out) or not target.is_file():
            sys.exit(f"{name} names {rel}, which the record does not carry -- not writing a record")
        alg, _, recorded = (ref.get("sha256") or "").partition(":")
        if alg and hashlib.new(alg, target.read_bytes()).hexdigest() != recorded:
            sys.exit(f"{name}: {rel} does not hash to its recorded {ref['sha256']} -- not writing a record")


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
    out = args.reports_dir.resolve() / rid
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
    run_kept = _keep_artifacts(out / "run", base)
    mut_kept = _keep_artifacts(out / "mut", mut)
    _verify_record(out, "fv_response.json")
    _verify_record(out, "mutation_response.json")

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

## Artifacts (`run/`, `mut/`)

Every artifact the two reports name is kept byte-exact as `klt` wrote it, so each recorded `sha256` verifies against the file it names: {len(run_kept)} under `run/` (the baseline behind `fv_response.json`) and {len(mut_kept)} under `mut/` (the mutation run behind `mutation_response.json`). Each built mutant's own transcript is the `log_path` it names, `mut/mutants/mutant_<#>.log`. The top-level `results_icarus.xml` is the host-path-redacted reading copy of `run/results_icarus.xml`; build products are not kept.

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
