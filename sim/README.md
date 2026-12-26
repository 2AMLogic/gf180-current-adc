# sim

Testbenches and PVT corner results (ngspice).

Each bench is a committed `klt sim` request run on the batch fleet; its `report.json` is the evidence record (append-only), with a README stating the client version and the job ids, and a negative-control request whose process-axis check must fail.

| Directory | Bench | Spec rows |
|---|---|---|
| `floor/` | zero-input floor, clocks stopped and running (comparator kickback) | 5, 6 |
| `transfer/` | input current to ramp rate and trip time | 1 |
| `transfer-vbias/` | the transfer grid again at `vbias` 0.9 V and 1.1 V, with the bottom of R2, and its trip times through the counter model at those `vbias` (no floor there: readings are counts) | 1, 3, 10 |
| `input-node/` | `v(i_in) - vbias` across the input range | 7 |
| `comparator/` | comparator offset and delay across the `V_trip` band | DR-0003 §3 |
| `amp-open-loop/` | integrating amplifier open-loop AC | 4 (amplifier) |
| `amp-offset-mc/` | integrating-amplifier input offset under mismatch, Monte Carlo (`gen_amp_offset_requests.py`, `summarize_amp_offset.py`, `test_summarize_amp_offset.py`); **no fleet record yet** | 3, 4, 7 |
| `switch-leakage/` | switch and junction leakage operating points | DR-0002 §2.2 |
| `mixed-check/` | every transfer unit's trip time through the counter model `rtl/current_adc_ctrl.sv`, `count` against `t_trip / T_count`, and below-floor inputs to saturation (a local `klt functional-verification` cocotb run, not a fleet `klt sim` request) | 1, 10 |
| `pex/` | the floor and transfer benches on the extracted netlist beside the schematic (`gen_pex_requests.py`, `run_typical_local.py`, `probe_switch_junction.py`, `run_schematic_dr0007.py`, `summarize_pex.py`, `test_summarize_pex.py`); **one typical corner per bench, run locally; the PVT grids have no fleet record** | 1, 6 |

`gen_bench_requests.py` writes requests and controls for the floor, transfer, transfer-vbias,
input-node and comparator benches. It also defines the input-node operating points that
`gen_amp_offset_requests.py` uses for the Monte Carlo grid.

`summarize_benches.py` reduces the reports to `values.json`, publishing each bench's file once
its reductions and summary succeed. A report that fails reduction leaves the previous file
in place (`test_summarize_benches.py`).

`mixed-check/run_mixed_check.py` runs its own request and negative control and writes its
record and `values.json`. `transfer-vbias/run_mixed_check_vbias.py` does the same for the
`vbias` ends.
