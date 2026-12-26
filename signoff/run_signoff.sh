#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
# T1-baseline gate for the current-input ADC, run through the repository's pinned klt
# (`layout/toolchain.json`, the pin the layout/ runners check).
#
#   signoff/run_signoff.sh          verify: check analog DRC and LVS freshness, re-attest both item-1
#                                   inventories, re-check the item-2 stream attestation as recorded,
#                                   and re-grade the manifest; exit 0 means no drift
#   signoff/run_signoff.sh --mint --hygiene
#                                   --mint, and also re-attest the two item-10 (repo hygiene)
#                                   envelopes. Re-attesting them is the repository owner's action
#                                   (pinned klt `docs/cli/signoff.md`, "Item 10"). Needs network
#                                   for the cited CI run. A plain --mint verifies the existing
#                                   item-10 envelopes before carrying them forward.
#   signoff/run_signoff.sh --mint   regenerate: re-attest into signoff/evidence/, re-pin the
#                                   manifest's content_hash pins, re-render signoff/tier-report.json.
#                                   Item 2's regeneration hash is the generator's own output, built
#                                   fresh in a scratch directory on this host. The minted envelopes,
#                                   re-pinned manifest and tier report are installed only after
#                                   the stream comparison, attestations and grading succeed and the
#                                   re-pin has skipped no entry.
set -euo pipefail

usage() {
  echo "usage: $0 [verify|--mint [--hygiene]]" >&2
  exit 2
}

MODE="${1-verify}"
HYGIENE="${2-}"
case $# in
  0) ;;
  1) [[ $MODE == verify || $MODE == --mint ]] || usage ;;
  2) [[ $MODE == --mint && $HYGIENE == --hygiene ]] || usage ;;
  *) usage ;;
esac

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# The grader follows the manifest. Verify and both mint modes must use the same
# partition-specific envelopes, including when mint will replace those envelopes.
MANIFEST=signoff/block-manifest.json
HYGIENE_PARTITIONS=(analog digital)
for partition in "${HYGIENE_PARTITIONS[@]}"; do
  row="10.$partition"
  envelope="signoff/evidence/item10-$partition.json"
  if ! jq -e --arg row "$row" --arg file "$envelope" '.evidence[$row].file == $file' "$MANIFEST" >/dev/null; then
    echo "$MANIFEST: $row must cite $envelope" >&2
    exit 1
  fi
done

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
GENERATOR=(uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py)
ANALOG=(--inventory signoff/item1-analog.inventory.json)
DIGITAL=(--inventory signoff/item1-digital.inventory.json)
ITEM2=(--attest 2 --input "$STREAM")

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

check_hygiene() {
  local partition name status=0
  for partition in "${HYGIENE_PARTITIONS[@]}"; do
    name="item10-$partition"
    gate "$name" --attest 10 --inventory "signoff/$name.inventory.json" --check "signoff/evidence/$name.json" || status=$?
  done
  return "$status"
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

# Both reports bind the stream. Report both findings before refusing verify or mint.
drc_status=0
drc_gate || drc_status=$?

# The manifest pins the GDS. LVS also binds the item-1 SPICE view and extraction deck.
lvs_report="$(jq -er '.evidence["4.analog"].file' "$MANIFEST")"
klt lvs --check "$lvs_report"
if (( drc_status != 0 )); then
  exit "$drc_status"
fi

if [ "$MODE" = verify ]; then
  gate item1-analog --attest 1 "${ANALOG[@]}" --check signoff/evidence/item1-analog.json
  gate item1-digital --attest 1 "${DIGITAL[@]}" --check signoff/evidence/item1-digital.json
  gate item2-analog "${ITEM2[@]}" --check signoff/evidence/item2-analog.json
  check_hygiene
  gate tier-report --manifest "$MANIFEST" --check signoff/tier-report.json
  echo "signoff: analog DRC and LVS inputs match, both item-1 and both item-10 attestations, the item-2 stream attestation and the tier report reproduce"
  echo "signoff: item 10's CI-run check is local_only: its committed outcome was carried (skipped: 1), not re-run"
  echo "signoff: item 2's regeneration claim was re-checked as recorded ($(jq -r '.provenance.regeneration.regenerated_hash' signoff/evidence/item2-analog.json)); the generator itself last ran at --mint"
else
  if [ -z "$HYGIENE" ] && ! check_hygiene; then
    echo "item 10: committed repo hygiene evidence no longer verifies; no signoff record was written. Restore the bound inputs or have the owner re-attest with --mint --hygiene." >&2
    exit 1
  fi
  REGEN="$WRAP/regen"
  "${GENERATOR[@]}" --out "$REGEN"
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
  cp -R signoff "$STAGE/"
  klt signoff --attest 1 "${ANALOG[@]}" -o "$WRAP/item1-analog.json"
  klt signoff --attest 1 "${DIGITAL[@]}" -o "$WRAP/item1-digital.json"
  klt signoff "${ITEM2[@]}" --generator "${GENERATOR[*]}" --regenerated-hash "$REGENERATED" -o "$WRAP/item2-analog.json"
  if [ -n "$HYGIENE" ]; then
    for partition in "${HYGIENE_PARTITIONS[@]}"; do
      name="item10-$partition"
      klt signoff --attest 10 --inventory "signoff/$name.inventory.json" -o "$WRAP/$name.json"
      ENVELOPES+=("$name")
    done
  fi
  for name in "${ENVELOPES[@]}"; do
    if [ ! -s "$WRAP/$name.json" ]; then
      echo "$name: the attestation exited 0 but wrote no envelope; no signoff record was written" >&2
      exit 1
    fi
    mv "$WRAP/$name.json" "$STAGE/signoff/evidence/$name.json"
  done

  # klt opens evidence paths relative to its working directory. Keep their recorded names
  # while reading the new envelopes and manifest from the staged signoff directory.
  (
    cd "$STAGE"
    shopt -s dotglob
    for path in "$ROOT"/*; do
      case "${path##*/}" in signoff|.git) continue ;; esac
      ln -s "$path" .
    done
    klt signoff --repo-root "$ROOT" --manifest "$MANIFEST" --repin --format json >"$WRAP/repin.json" \
      || { echo "re-pin: no result (see the error on stderr); no signoff record was written" >&2; exit 1; }
    python3 - "$WRAP/repin.json" <<'PY'
import json
import sys


def entry(record):
    file = record.get("file")
    return f"{record['item']} ({file})" if file else record["item"]


try:
    with open(sys.argv[1], encoding="utf-8") as handle:
        result = json.load(handle)
    for field in ("changed", "skipped"):
        records = result[field]
        if not isinstance(records, list):
            raise ValueError(f"{field} must be an array")
        count_field = f"{field}_count"
        count = result[count_field]
        if type(count) is not int or count != len(records):
            raise ValueError(f"{count_field} must be an integer equal to the length of {field}")
    re_pinned = [f"re-pinned item {entry(r)}: {r['old_content_hash']} -> {r['new_content_hash']}" for r in result["changed"]]
    skipped = [f"skipped item {entry(r)}: {r['reason']}" for r in result["skipped"]]
    summary = f"{result['manifest']}: {len(re_pinned)} re-pinned, 0 skipped ({'rewritten' if re_pinned else 'not rewritten'})"
except (AttributeError, KeyError, OSError, TypeError, ValueError) as exc:
    sys.exit(f"re-pin: its result could not be read as a repin report ({exc!r}); no signoff record was written")
for line in re_pinned:
    print(line)
if skipped:
    for line in skipped:
        print(f"re-pin {line}", file=sys.stderr)
    sys.exit(
        "re-pin: a skipped entry keeps its stale content_hash pin; no signoff record was written; "
        "resolve each reason (an input the git index does not track needs `git add`) and re-run --mint"
    )
print(summary)
PY
    # Exit 3 with a report is the normal below-T1 verdict.
    klt signoff --repo-root "$ROOT" --manifest "$MANIFEST" -o "$WRAP/tier-report.json" || [ $? -eq 3 ]
  )
  if [ ! -s "$WRAP/tier-report.json" ]; then
    echo "grading produced no tier report; no signoff record was written" >&2
    exit 1
  fi

  for name in "${ENVELOPES[@]}"; do
    cp "$STAGE/signoff/evidence/$name.json" "signoff/evidence/$name.json"
  done
  cp "$STAGE/$MANIFEST" "$WRAP/tier-report.json" signoff/
  git diff --stat -- signoff/ || true
  echo "signoff: records regenerated; commit signoff/ and state any moved content_hash pin in the PR"
fi
