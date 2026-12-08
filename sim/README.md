# sim

Testbenches and PVT corner results (ngspice). `harness/` carries the generic sim-harness-core scaffold (see `harness/README.md`); it is not the executor for the benches below.

Each bench is a committed `klt sim` request run on the batch fleet; its `report.json` is the evidence record (append-only), with a README stating the client version and the job ids, and a negative-control request whose process-axis check must fail.

| Directory | Bench | Spec rows |
|---|---|---|
| `floor/` | zero-input floor, clocks stopped and running (comparator kickback) | 5, 6 |
| `transfer/` | input current to ramp rate and trip time | 1 |
| `input-node/` | `v(i_in) - vbias` across the input range | 7 |
| `comparator/` | comparator offset and delay across the `V_trip` band | DR-0003 §3 |
| `amp-open-loop/` | integrating amplifier open-loop AC | 4 (amplifier) |
| `switch-leakage/` | switch and junction leakage operating points | DR-0002 §2.2 |

`gen_bench_requests.py` writes the four requests above (and their controls); `summarize_benches.py` reduces the reports to `values.json`.
