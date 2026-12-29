#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Item-1 freshness check for the digital partition.

`flow/reports/synth.json` is the committed `klt synthesize` record of deriving the gate-level
netlist from `rtl/current_adc_ctrl.sv` through `flow/request-synth.json`. Re-synthesis is not
byte-stable across tool versions, so freshness is read off the record instead of re-running it:
the record must pass on the terms `klt signoff` grades a `synthesize` citation, its
`provenance.input.content_hash` must be the SHA-256 of the one RTL file the request names, and
the request's source and output directory must agree with the record's netlist path.

Exit 0 when every term holds, 1 otherwise (the failing terms go to stderr).
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
FLOW = REPO_ROOT / "flow"
REQUEST = FLOW / "request-synth.json"
RECORD = FLOW / "reports" / "synth.json"


def main() -> int:
    request = json.loads(REQUEST.read_text())
    record = json.loads(RECORD.read_text())
    problems: list[str] = []

    if record.get("status") != "ok":
        problems.append(f"record status {record.get('status')!r} is not 'ok'")
    structural = record.get("structural") or {}
    for key in ("unexpected_latches", "comb_loops", "multi_driven"):
        if structural.get(key) != 0:
            problems.append(f"structural.{key} is {structural.get(key)!r}, expected 0")

    if record.get("hdl_toplevel") != request.get("hdl_toplevel"):
        problems.append(
            f"hdl_toplevel: record {record.get('hdl_toplevel')!r} != request {request.get('hdl_toplevel')!r}"
        )
    expected_netlist = f"{FLOW.relative_to(REPO_ROOT)}/{request['outputs']['dir']}/{request['hdl_toplevel']}_synth.v"
    netlist_path = (record.get("netlist_path") or {}).get("path")
    if netlist_path != expected_netlist:
        problems.append(f"netlist_path {netlist_path!r} != {expected_netlist!r}")

    sources = [Path(p) for p in request["sources"]]
    if len(sources) != 1:
        problems.append(f"request names {len(sources)} sources; a single-source input hash cannot be read off the record")
    else:
        rtl = (FLOW / sources[0]).resolve()
        try:
            rtl_rel = rtl.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            rtl_rel = str(rtl)
            problems.append(f"request source {sources[0]!r} resolves outside the repository")
        if not rtl.is_file():
            problems.append(f"request source {rtl_rel} is missing")
        else:
            actual = "sha256:" + hashlib.sha256(rtl.read_bytes()).hexdigest()
            recorded = ((record.get("provenance") or {}).get("input") or {}).get("content_hash")
            if recorded != actual:
                problems.append(f"record input hash {recorded!r} != {rtl_rel} {actual!r}")

    for problem in problems:
        print(f"check_synth_record: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
