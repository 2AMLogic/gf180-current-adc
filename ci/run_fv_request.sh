#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# Run one `klt functional-verification` request through the repository's pinned klt
# (`klt_install` in layout/toolchain.json, with the `[functional-verification]` extra the
# command needs) and require the reported status to be the one named:
#
#   ci/run_fv_request.sh pass tb/current_adc_ctrl.fv_request.json
#   ci/run_fv_request.sh fail sim/mixed-check/mixed_check.control.fv_request.json
#
# This is the CI shape of the two cocotb checks. Unlike `tb/run_functional.py` and
# `sim/mixed-check/run_mixed_check.py`, which run these same requests and append a record
# under `reports/`, it writes no evidence: the run directory is a scratch directory removed
# on exit, and nothing in the working tree is touched.
#
# Every call resolves klt from the pin, never from `PATH`, so it cannot pick up the
# unpinned `klayout-tools[functional-verification]` those runners fall back to. The commit
# the run used is read back from the report's own `provenance.klt_git_commit`, printed,
# and must equal `klt_last_verified_commit`. The verdict is the report's `status` alone:
# `klt functional-verification` exits 3 on a failing testbench, and a request expected to
# fail passes this script only on `status: fail`; one that passes is a failed check.
# A `pass` also needs at least one test to have run. The control check here is weaker than
# the recorded one: `run_mixed_check.py` also requires which tests failed, and why.
set -euo pipefail

usage() {
  echo "usage: $0 pass|fail <request.fv_request.json>" >&2
  exit 2
}

[ "$#" -eq 2 ] || usage
expect="$1"
request="$2"
case "$expect" in
  pass | fail) ;;
  *) usage ;;
esac
[ -f "$request" ] || {
  echo "$0: no request at $request" >&2
  exit 2
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
unset PYTHONPATH
klt_install="$(jq -r .klt_install layout/toolchain.json)"
pinned="$(jq -r .klt_last_verified_commit layout/toolchain.json)"

out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT

set +e
uvx -q --from "klayout-tools[functional-verification] @ $klt_install" klt functional-verification \
  "$request" -o "$out" --format json >"$out/fv_response.json"
rc=$?
set -e

if ! jq -e . "$out/fv_response.json" >/dev/null 2>&1; then
  echo "$request: klt functional-verification exited $rc without a report:" >&2
  cat "$out/fv_response.json" >&2
  exit 1
fi

jq -r --arg request "$request" --arg expect "$expect" --arg pinned "$pinned" --arg rc "$rc" '
  "klt \(.provenance.klt_version) (\(.provenance.klt_git_commit)); pinned \($pinned)",
  "\(.environment.engine) \(.environment.engine_version), cocotb \(.environment.cocotb_version), random_seed \(.environment.random_seed)",
  "\($request): status \(.status), \(.passed_count)/\(.test_count) passed, \(.failed_count) failed, \(.skipped_count) skipped, klt exit \($rc); expected \($expect)",
  (.tests[] | "  \(.status)\t\(.name)\(if .error_message then "\n" + (.error_message | split("\n") | map("          " + .) | join("\n")) else "" end)")
' "$out/fv_response.json"

commit="$(jq -r .provenance.klt_git_commit "$out/fv_response.json")"
status="$(jq -r .status "$out/fv_response.json")"
failed=0
if [ "$commit" != "$pinned" ]; then
  echo "$request: ran under klt commit $commit, not the pinned $pinned" >&2
  failed=1
fi
if [ "$status" != "$expect" ]; then
  echo "$request: status $status, expected $expect" >&2
  failed=1
fi
if [ "$expect" = pass ] && ! jq -e '.test_count > 0' "$out/fv_response.json" >/dev/null; then
  echo "$request: no tests ran" >&2
  failed=1
fi
exit "$failed"
