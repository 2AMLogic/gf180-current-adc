#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Item-10 check: the cited CI run of this repository's workflow on `main` succeeded.

Reads one run from the GitHub REST API. The repository is public, so no token is needed;
`GH_TOKEN` or `GITHUB_TOKEN` is sent if set. The inventories declare this check `local_only`:
`--attest` runs it, and `--attest --check` carries its committed outcome and lists it as
skipped, so the gate needs neither network nor token.

Exit 0 when the run is a completed, successful `push` run of `.github/workflows/ci.yml` on
`main` at the named commit; 1 otherwise, including when the run cannot be read.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.request

REPOSITORY = "2AMLogic/gf180-current-adc"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", type=int, required=True, help="workflow run id")
    ap.add_argument("--sha", required=True, help="full commit hash the run must be at")
    args = ap.parse_args()

    request = urllib.request.Request(
        f"https://api.github.com/repos/{REPOSITORY}/actions/runs/{args.run}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "check-ci-run"},
    )
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            run = json.load(response)
    except (OSError, ValueError) as exc:
        print(f"check_ci_run: run {args.run} could not be read: {exc}", file=sys.stderr)
        return 1

    expected = {
        "path": ".github/workflows/ci.yml",
        "event": "push",
        "head_branch": "main",
        "head_sha": args.sha,
        "status": "completed",
        "conclusion": "success",
    }
    problems = [f"{k} is {run.get(k)!r}, expected {v!r}" for k, v in expected.items() if run.get(k) != v]
    for problem in problems:
        print(f"check_ci_run: run {args.run}: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
