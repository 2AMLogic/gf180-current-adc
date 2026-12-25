# Integrating-amplifier input offset under mismatch (issue #71)

**No fleet record yet.** The bench, requests and summary script are here; the Monte Carlo grid
and its mismatch-off control were never run (`batch_no_capacity` / `batch_concurrency_cap`,
2026-12-25). No offset figure from this bench is a result, and no spec row is affected.

| Item | Value |
|---|---|
| Netlist | `amp-offset.spice`, which includes `design/current_adc_macro.spice` (bias generator and amplifier; MOS mismatch applies to both; resistor mismatch is not modelled by the PDK) |
| DC condition | output held 100 mV above the inverting input, no input current |
| Grid | `amp-offset.request.json`: typical/ss/ff x 5 (supply, temperature) points x `vbias` 0.9/1.1 V, 200 samples per point, base seed 20261225, `seed_scope: shared` |
| Control | `amp-offset.control.request.json`: same points, mismatch scale 0, 5 samples each |

## To finish

From the repository root:

    for n in amp-offset amp-offset.control; do
      klt sim sim/amp-offset-mc/$n.request.json --backend batch --wait-for-capacity 600 \
        --portable-paths -o <scratch>/$n --report-out <scratch>/$n.report.json.gz
    done

Copy the two reports into `sim/amp-offset-mc/` as `report.json.gz` (grid) and
`control.report.json.gz` (control). Then:

    python3 sim/summarize_amp_offset.py        # per-point table, drift, Row 3/4/7 arithmetic, values.json
    python3 sim/test_summarize_amp_offset.py   # needs both reports

Do not pass `--max-units-per-job`: one unit takes about 0.07 s, so each request is one job.
