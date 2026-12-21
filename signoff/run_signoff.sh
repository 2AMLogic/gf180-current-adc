#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# T1-baseline gate for the current-input ADC, run through the repository's pinned klt
# (`layout/toolchain.json`, the pin the layout/ runners check).
#
#   signoff/run_signoff.sh          verify: re-hash the stream and deck of the cited analog DRC report,
#                                   check analog LVS freshness, re-attest both item-1 inventories and
#                                   re-grade the block manifest against the committed records; exit 0
#                                   means no drift
#   signoff/run_signoff.sh --mint   regenerate: re-attest into signoff/evidence/, re-pin the
#                                   manifest's content_hash pins, re-render signoff/tier-report.json.
#                                   Refused while the cited DRC report's stream or deck has moved.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
MODE="${1:-verify}"
case "$MODE" in
  verify|--mint) ;;
  *)
    echo "usage: $0 [verify|--mint]" >&2
    exit 2
    ;;
esac

WRAP="$(mktemp -d)"
trap 'rm -rf "$WRAP"' EXIT
KLT_INSTALL="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["klt_install"])' "$ROOT/layout/toolchain.json")"
printf '#!/bin/sh\nexec uvx --from "%s" klt "$@"\n' "$KLT_INSTALL" >"$WRAP/klt"
chmod +x "$WRAP/klt"
export PATH="$WRAP:$PATH"

python3 - <<'PY'
import sys

sys.path.insert(0, "layout")
from toolchain_pin import check_klt_capabilities  # noqa: E402

try:
    tc = check_klt_capabilities()
    ver, pin = tc["version"], tc["pin"]
    have = {cmd["name"] for cmd in ver.get("commands", [])}
    if "signoff" not in have:
        raise RuntimeError(f"pinned klt {ver.get('version')} has no `signoff` command")
    if ver.get("git_commit") != pin["klt_last_verified_commit"]:
        raise RuntimeError(f"klt git_commit {ver.get('git_commit')} is not the pinned {pin['klt_last_verified_commit']}")
except (RuntimeError, OSError, ValueError) as exc:
    sys.exit(f"klt pin check failed: {exc}")
print(f"klt {ver['version']} ({ver['git_commit'][:12]}): pinned build, signoff present")
PY

ANALOG=(--inventory signoff/item1-analog.inventory.json)
DIGITAL=(--inventory signoff/item1-digital.inventory.json)
MANIFEST=signoff/block-manifest.json

gate() {
  local name="$1"
  shift
  local out
  out="$(klt signoff "$@" --format json)" || true
  if [ -z "$out" ]; then
    echo "$name: no result (see the error on stderr)"
    return 1
  fi
  printf '%s\n' "$out" | jq -c --arg n "$name" '{check: $n, status, fresh_status, drift: (.drift | length), skipped: (.skipped_checks // [] | length), doc_drift}'
  printf '%s\n' "$out" | jq -e '.status == "match" and (.fresh_status // "pass") == "pass"' >/dev/null
}

# Item 3 (analog). `klt signoff` re-hashes the stream the cited DRC report names, but a changed
# stream only turns the citation's `input_verified` false beside a row that stays `met`, and the
# deck is never re-read. `klt drc --check` re-hashes both against the report; it runs in both
# modes, so --mint cannot render a tier report over a DRC report that no longer describes the tree.
drc_gate() {
  local report out
  report="$(jq -er '.evidence["3.analog"].file' "$MANIFEST")" || {
    echo "drc-report: signoff/block-manifest.json cites no 3.analog file"
    return 1
  }
  out="$(klt drc --check "$report" --format json)" || true
  if [ -z "$out" ]; then
    echo "drc-report: no result (see the error on stderr)"
    return 1
  fi
  printf '%s\n' "$out" | jq -c --arg r "$report" '{check: "drc-report", report: $r, status, moved: [.checks[] | select(.match | not) | .field]}'
  printf '%s\n' "$out" | jq -e '.status == "match"' >/dev/null
}

drc_gate

# The manifest pins the GDS. LVS also binds the item-1 SPICE view and extraction deck.
lvs_report="$(jq -er '.evidence["4.analog"].file' "$MANIFEST")"
klt lvs --check "$lvs_report"

if [ "$MODE" = verify ]; then
  gate item1-analog --attest 1 "${ANALOG[@]}" --check signoff/evidence/item1-analog.json
  gate item1-digital --attest 1 "${DIGITAL[@]}" --check signoff/evidence/item1-digital.json
  gate tier-report --manifest "$MANIFEST" --check signoff/tier-report.json
  echo "signoff: no drift, the cited DRC report's stream and deck re-hash, analog LVS inputs match, both item-1 attestations and the tier report reproduce"
else
  klt signoff --attest 1 "${ANALOG[@]}" -o signoff/evidence/item1-analog.json
  klt signoff --attest 1 "${DIGITAL[@]}" -o signoff/evidence/item1-digital.json
  klt signoff --manifest "$MANIFEST" --repin
  klt signoff --manifest "$MANIFEST" -o signoff/tier-report.json || [ $? -eq 3 ]
  git diff --stat -- signoff/ || true
  echo "signoff: records regenerated; commit signoff/ and state any moved content_hash pin in the PR"
fi
