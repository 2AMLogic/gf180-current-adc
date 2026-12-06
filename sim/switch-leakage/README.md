# Switch leakage: device-model run record

Raw output of `spec/decision-records/DR-0002-switch-leakage.spice` (a device-model
calculation, not a block testbench), committed so the figures in
[DR-0002](../../spec/decision-records/DR-0002-range-and-floor.md) §2.2 and §2.3 can
be checked without re-running. Recorded results here are append-only.

| Field | Value |
|---|---|
| Deck | `spec/decision-records/DR-0002-switch-leakage.spice` at the commit that adds this file |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (`~/.ciel/gf180mcuD/SOURCES`) |
| Simulator | ngspice-47 |
| Corner | **typical only**, one local single-unit run (2026-12-06) |
| Command | the `sed` and `ngspice -b` lines in the deck header, `PDKROOT` the path above, `OUTDIR` = `typical/` |
| Exit | 0 |

`typical/core_typical.dat` reads 3.49 fA and 13.49 fA at 27 °C and 2.528 pA and
2.428 pA at 125 °C: the DR-0002 §2.3 analysis D signature.

## Not recorded

The `ff` and `ss` columns of DR-0002 §2.2 are **not** committed here. They are
transcriptions from earlier runs with no raw output behind them. A corner grid goes
to the batch fleet as a `klt sim` request, not a local loop; issue #5 lands those
two runs under this directory. Until then the `ff` and `ss` figures carry that
caveat.

## SHA-256

```
1b3e1b6b6ab539d2967a51e8a403eb319e153ea53cebafa0cf0baf856554c97d  core_typical.dat
7eb853212971ad6f68288d7c2c50bb35c74d6957c96234d4c8561cdcb67ca6e4  ramp_typical.dat
b0503d87d51c8459cae37e3e36f342973763c27adf525fb0fb4dedd32a6456fa  swing_typical.dat
f733e8debf1a5566122de9fd914ccc042d10de53c62115635e265430828089f1  temp_typical.dat
```
