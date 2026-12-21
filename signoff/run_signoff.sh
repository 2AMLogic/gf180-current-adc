#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# T1-baseline gate for the current-input ADC, run through the repository's pinned klt
# (`layout/toolchain.json`, the pin the layout/ runners check).
#
#   signoff/run_signoff.sh          verify: check analog LVS freshness, re-attest both item-1
#                                   inventories, re-check the item-2 stream attestation as recorded,
#                                   and re-grade the manifest; exit 0 means no drift
#   signoff/run_signoff.sh --mint   regenerate: re-attest into signoff/evidence/, re-pin the
#                                   manifest's content_hash pins, re-render signoff/tier-report.json.
#                                   Item 2's regeneration hash is the generator's own output, built
#                                   fresh in a scratch directory on this host. The mint writes no
#                                   record at all unless that build reproduces the committed stream
#                                   and all three attestations pass: a refused mint leaves every
#                                   file under signoff/ at its original bytes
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

sha256_of() {
  python3 -c 'import hashlib,sys; print("sha256:" + hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1"
}

STREAM=layout/build/current_adc_macro.gds
GENERATOR="uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py"
ANALOG=(--inventory signoff/item1-analog.inventory.json)
DIGITAL=(--inventory signoff/item1-digital.inventory.json)
ITEM2=(--attest 2 --input "$STREAM")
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

# The manifest pins the GDS. LVS also binds the item-1 SPICE view and extraction deck.
lvs_report="$(jq -er '.evidence["4.analog"].file' "$MANIFEST")"
klt lvs --check "$lvs_report"

if [ "$MODE" = verify ]; then
  gate item1-analog --attest 1 "${ANALOG[@]}" --check signoff/evidence/item1-analog.json
  gate item1-digital --attest 1 "${DIGITAL[@]}" --check signoff/evidence/item1-digital.json
  gate item2-analog "${ITEM2[@]}" --check signoff/evidence/item2-analog.json
  gate tier-report --manifest "$MANIFEST" --check signoff/tier-report.json
  echo "signoff: analog LVS inputs match, both item-1 attestations, the item-2 stream attestation and the tier report reproduce"
  echo "signoff: item 2's regeneration claim was re-checked as recorded ($(jq -r '.provenance.regeneration.regenerated_hash' signoff/evidence/item2-analog.json)); the generator itself last ran at --mint"
else
  # Nothing under signoff/ is written until every step that can refuse the mint has passed. The
  # fresh build is compared first; the three envelopes are then minted into the scratch directory
  # and installed together. An envelope written ahead of a refusal would carry a digest the
  # manifest does not pin, and the verify gate would then fail on a tree whose inputs were restored.
  REGEN="$WRAP/regen"
  uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py --out "$REGEN"
  REGENERATED="$(sha256_of "$REGEN/current_adc_macro.gds")"
  COMMITTED="$(sha256_of "$STREAM")"
  if [ "$REGENERATED" != "$COMMITTED" ]; then
    echo "item2-analog: a fresh build ($REGENERATED) does not reproduce the committed stream ($COMMITTED); no signoff record was written; regenerate layout/build/, commit it, and re-run --mint" >&2
    exit 1
  fi
  echo "item2-analog: a fresh build reproduces the committed stream ($COMMITTED)"
  STAGE="$WRAP/stage"
  ENVELOPES=(item1-analog item1-digital item2-analog)
  mkdir "$STAGE"
  klt signoff --attest 1 "${ANALOG[@]}" -o "$STAGE/item1-analog.json"
  klt signoff --attest 1 "${DIGITAL[@]}" -o "$STAGE/item1-digital.json"
  klt signoff "${ITEM2[@]}" --generator "$GENERATOR" --regenerated-hash "$REGENERATED" -o "$STAGE/item2-analog.json"
  for name in "${ENVELOPES[@]}"; do
    if [ ! -s "$STAGE/$name.json" ]; then
      echo "$name: the attestation exited 0 but wrote no envelope; no signoff record was written" >&2
      exit 1
    fi
  done
  for name in "${ENVELOPES[@]}"; do
    cp "$STAGE/$name.json" "signoff/evidence/$name.json"
  done
  klt signoff --manifest "$MANIFEST" --repin
  klt signoff --manifest "$MANIFEST" -o signoff/tier-report.json || [ $? -eq 3 ]
  git diff --stat -- signoff/ || true
  echo "signoff: records regenerated; commit signoff/ and state any moved content_hash pin in the PR"
fi
