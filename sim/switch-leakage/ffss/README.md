# Switch leakage at ff, ss and typical: fleet run record

Operating points of the DR-0002 §2.2 devices (bias 1 and bias 2, 1 µm wide), run
as a single `klt sim` request on the batch fleet: 3 process corners (`typical`,
`ff`, `ss`) x 3 temperatures (−40 °C, 27 °C, 125 °C) = 9 units. Evidence for
[DR-0002](../../../spec/decision-records/DR-0002-range-and-floor.md) §2.2.
Recorded results here are append-only.

| Field | Value |
|---|---|
| Netlist | `leakage-op.spice` (same devices and biases as `spec/decision-records/DR-0002-switch-leakage.spice`; op analysis, no `.control`) |
| Request | `leakage-op.request.json` |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (report `environment`) |
| Engine | ngspice 47, batch backend, job `klt-sim-43be37cb6c6a`, 9 of 9 units pass |
| Client | `klayout-tools==0.9.0` via `uvx`, because the fleet runner is 0.9.x and this host's `klt` is 0.10 (the runner refused it, exit 87) |
| Date | 2026-12-06 |
| Output | `report.json` (full report), `values.json` (value per corner and measurement) |

Measurement names: `b1_*` bias 1 (`n03` = `nfet_03v3`, `n06` = `nfet_06v0`, `p03` =
`pfet_03v3`, `p06` = `pfet_06v0`, `l2`/`l5` the channel length in µm); `b2_*` bias 2.
Every value reproduces the corresponding figure in DR-0002 §2.2, and the
`typical` units reproduce `../typical/`.

Not covered: the drain sweep (analysis C), the swing fit (B) and analysis D at
`ff` and `ss`; those are committed for `typical` only.

## SHA-256

```
25cdc69512b53e77fef783785c192c384d87d2f64b082769a830bfb3b8ac455b  leakage-op.spice
3d1027952d7d65d969311134777d362a9842292294416b4d9dcbee86e68f87b1  leakage-op.request.json
e8b025873e134b28c84a335b996170ad369ce08d9e8926b4fc762d5675c6177f  report.json
bb582f605c97820f1e0a2a525cebad3e25edf833c2a76aa1528e88d46fee622f  values.json
```
