# Switch leakage with junction areas: fleet run record

The DR-0002 §2.2 devices (1 µm wide) re-run with explicit junction areas passed to
the PDK wrapper, which defaults `ad`, `as`, `pd`, `ps` to 0. A single `klt sim`
request on the batch fleet: 3 process corners x 3 temperatures = 9 units, 9 of 9
pass. Evidence for [DR-0002](../../../spec/decision-records/DR-0002-range-and-floor.md)
§2.3, §2.5 and §7. It does not replace `../typical/` or `../ffss/`: those record
the zero-area figures and stay as recorded; this record says why they understate
the model's junction term (the model carries one; the areas were not passed).
Recorded results here are append-only.

| Field | Value |
|---|---|
| Netlist | `leakage-op-areas.spice` (bias 2 for three NMOS at area sets A and B; PMOS divider output at bias 1, set A) |
| Request | `leakage-op-areas.request.json` |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` |
| Engine | ngspice 47, batch backend, job `klt-sim-d0147a09c1b0`, 9 of 9 units pass |
| Client | `klayout-tools==0.9.0` via `uvx` (the fleet runner is 0.9.x), `--wait-for-capacity 600` |
| Date | 2026-12-06 |
| Output | `report.json` (full report), `values.json` (value per corner and measurement) |

Area set A: `ad=as=0.75p`, `pd=ps=3.5u` per device (the record's own share of 3 µm²
over four 1 µm-wide devices). Set B: `ad=as=3p`, `pd=ps=7u` (the EE key's areas).
Measurement names: `b2_<set>_<flavour>_l<length µm>` is bias 2 (drain-terminal
current); `b1_a_p03_l5` is `pfet_03v3` at bias 1.

Drain-terminal current of `nfet_03v3` at bias 2 (all three corners agree to 1 %):

| | 27 °C | 125 °C |
|---|---|---|
| zero areas (`../ffss/`) | 10.0 fA | 10.0 fA |
| set A | 0.97 aA | 0.190 pA |
| set B | 2.7 aA | 0.531 pA |

Same-corner `pfet_03v3` bias 1, set A, at 125 °C: 0.239 pA typical, 0.619 pA ff,
0.205 pA ss. At −40 °C every NMOS reads below 1e-22 A.

## SHA-256

```
c1cba540f48a9046f2a587ab6e81d8b894294b2eb70bca56347db8a74ed0e810  leakage-op-areas.spice
4bb441416649f83c559bfea3cffb961a87d94ba579fa98f2937fb1542feec0dc  leakage-op-areas.request.json
6a20b340ab411a0988ef89bb850d4693e840342e2d39120bb102f09782717356  report.json
eb7427b636c1c3166f30e3c9e5e9be4684cab52755e3a3a82f23bb210915e6b6  values.json
```
