# Integrating-amplifier input offset under mismatch (issue #71)

**No fleet record yet.** The bench, requests and summary script are here; the Monte Carlo grid
and its mismatch-off control have produced no report. No offset figure from this bench is a
result, and no spec row is affected.

**Mismatch activation is unproven.** No committed report shows that `mismatch_scale: 1` gives a
non-zero spread on this deck, or that `0` collapses it. That is the first thing a run must
confirm (step 1 below). The activation probe was submitted on 2026-12-25 and no unit ran:

| Request | Job | Outcome (2026-12-25, `--wait-for-capacity 600`) |
|---|---|---|
| `amp-offset.probe.request.json` | `klt-sim-dbcc9c1e90db` | `batch_no_capacity`, "shared vCPU budget exceeded" (`BATCH_MAX_VCPU=224`), wait exhausted after 2 launch attempts |
| `amp-offset.probe-control.request.json` | `klt-sim-5ae9b1211a52` | the same |

| Item | Value |
|---|---|
| Netlist | `amp-offset.spice`, which includes `design/current_adc_macro.spice` (bias generator and amplifier; MOS mismatch applies to both; resistor mismatch is not modelled by the PDK) |
| DC condition | output held 100 mV above the inverting input, no input current |
| Grid | `amp-offset.request.json`: typical/ss/ff x 5 (supply, temperature) points x `vbias` 0.9/1.1 V, 210 samples per point (200 good ones required), base seed 20261225, `seed_scope: shared` |
| Control | `amp-offset.control.request.json`: same points, mismatch scale 0, 5 samples each |
| Probe | `amp-offset.probe.request.json` / `.probe-control.request.json`: typical, 3.3 V, 27 C, both `vbias`, 5 samples, mismatch scale 1 / 0 |

## To finish

From the repository root.

1. Run the probe (`<scratch>` is any directory outside the repository):

       for n in probe probe-control; do
         klt sim sim/amp-offset-mc/amp-offset.$n.request.json --backend batch --wait-for-capacity 600 \
           --portable-paths -o <scratch>/$n --report-out <scratch>/$n.report.json.gz
       done

   `vos_mv` must differ between samples at each point in the probe and be identical in the
   control. If not, fix the bench before running the grid.

2. Run the grid and its control:

       for n in amp-offset amp-offset.control; do
         klt sim sim/amp-offset-mc/$n.request.json --backend batch --wait-for-capacity 600 \
           --portable-paths -o <scratch>/$n --report-out <scratch>/$n.report.json.gz
       done

Copy the two reports into `sim/amp-offset-mc/` as `report.json.gz` (grid) and
`control.report.json.gz` (control). Then:

    python3 sim/summarize_amp_offset.py        # per-point table, drift, Row 3/4/7 arithmetic, values.json

The script labels a report only if it holds exactly the PVT points of `amp-offset.request.json`
with at least 200 good samples and a non-zero spread at each, the switch is `sw_stat_mismatch`,
MOS mismatch is reported active and there is no `mc_no_spread` or `mc_frozen_stat_param` warning.
`--check` applies the same rules, so it also refuses the two-point probe; judge the probe by
step 1's criterion.

`python3 sim/test_summarize_amp_offset.py` checks the script's refusal rules on synthesized
reports and needs no fleet artifact.

Do not pass `--max-units-per-job`: one unit takes about 0.07 s, so each request is one job.
