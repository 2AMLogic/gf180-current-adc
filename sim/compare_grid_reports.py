#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare the eight historical grid and control verdicts and measurements."""

from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path

BENCHES = ("floor", "transfer", "input-node", "comparator")
REPORT_NAMES = {"report.json": "", "control.report.json": ".control"}


def comparison_lines(path: Path) -> list[str] | None:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        corners = [
            {key: corner[key] for key in ("corner_id", "status", "measurements")}
            for corner in report["corners"]
        ]
        fields = {
            "status": report["status"],
            "measurements": report["measurements"],
            "corners": sorted(corners, key=lambda corner: corner["corner_id"]),
        }
        return (json.dumps(fields, indent=2, sort_keys=True, allow_nan=False) + "\n").splitlines(keepends=True)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Cannot read grid report {path}: {exc}", file=sys.stderr)
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recorded", type=Path, help="sim directory in the historical checkout")
    parser.add_argument("rerun", type=Path, help="batch-set output directory")
    args = parser.parse_args()

    matches = 0
    total = len(BENCHES) * len(REPORT_NAMES)
    for bench in BENCHES:
        for name, suffix in REPORT_NAMES.items():
            recorded = args.recorded / bench / name
            rerun = args.rerun / f"{bench}{suffix}" / "report.json"
            before = comparison_lines(recorded)
            after = comparison_lines(rerun)
            if before is None or after is None:
                continue
            if before == after:
                matches += 1
            else:
                sys.stdout.writelines(difflib.unified_diff(before, after, str(recorded), str(rerun)))
    print(f"{matches}/{total} grid and control reports matched")
    return 0 if matches == total else 1


if __name__ == "__main__":
    sys.exit(main())
