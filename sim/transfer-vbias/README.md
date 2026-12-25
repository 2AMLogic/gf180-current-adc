# Transfer at the `vbias` ends (issue #69): prepared, not yet run

**There are no results here.** The fleet grid has not run: every submit was refused or never launched
(shared batch vCPU budget exhausted, 2026-12-25). Nothing in this directory is evidence about spec
Rows 1 or 3 yet.

| File | What it is |
|---|---|
| `transfer-vbias.request.json` | `../transfer/transfer.spice` at `vbias` 0.9 V and 1.1 V: the committed grid's corners and currents plus 10 nA on R2, 540 units |
| `transfer-vbias.control.request.json` | negative control (collapsed process axis) |
| `test_mixed_check_vbias.py`, `mixed_check*.fv_request.json`, `run_mixed_check_vbias.py` | counts from the measured ramps through `rtl/current_adc_ctrl.sv`; no floor and no current is recorded at these `vbias` |

To finish, from the repository root:

1. `klt sim sim/transfer-vbias/transfer-vbias.request.json --max-units-per-job 540 --wait-for-capacity 600 --portable-paths -o <dir>`
   and the same for the control request; commit the reports here as `report.json` and `control.report.json`.
2. `python3 sim/summarize_benches.py` (writes `values.json`), then `python3 sim/test_summarize_benches.py`.
   Both fail until `report.json` is here.
3. `python3 sim/transfer-vbias/run_mixed_check_vbias.py`.
4. Replace this README with the results asked for in the issue.
