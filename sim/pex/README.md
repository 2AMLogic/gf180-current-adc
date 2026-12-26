# sim/pex: schematic against extracted netlist, floor and transfer (issue #70)

The analog macro's committed benches run again on the extracted netlist
(`../../layout/pex/`, issue #70) beside the schematic, with the same stimulus, at the solver
tolerances issue #67 set for the floor bench. Feeds Row 6's extracted-simulation gate and
Row 1. No spec row or bound changes here; any restatement under `spec/` needs a decision record.

**Status (2026-12-25): one typical corner per bench, run locally. The PVT grids have no
record.** The batch fleet refused every launch of the grid requests for lack of shared vCPU
budget, so what is committed is the issue's "start with one typical corner" step: 2 of 90 floor
units on each side, 5 of 225 transfer units, and one probe unit that explains the floor gap. **Row 6's gate is not decided by this record**:
one of its fifteen units has an extracted reading. Recorded results are append-only.

| Field | Value |
|---|---|
| Netlists | `floor-schematic.spice` and `floor-extracted.spice`: `../floor/floor.tol.spice` with the macro include left at `../../design/current_adc_macro.spice` or pointed at `../../layout/pex/current_adc_macro.pex.sim.spice`, and nothing else changed. `floor-check-*.spice`: the same from `../floor/floor.halftol.spice`. `transfer-extracted.spice`: `../transfer/transfer.spice` with the include swapped. All written by `gen_pex_requests.py` |
| Requests | `floor-schematic` / `floor-extracted` (90 units each, `../floor/floor.tol.request.json`); `floor-check-schematic` / `floor-check-extracted` (its typical, 125 °C, 3.3 V units, 2 each); `transfer-extracted` (225 units, `../transfer/transfer.request.json`) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` |
| Engine | ngspice 47, `sha256` of the binary in each report; model library `sm141064.ngspice` `f6f4a96e…`, the one `../floor/report.json` and `../transfer/report.json` ran |
| Client | this host's own `klt 0.10.12.dev16+g9ff9a5764e1a`, `local` backend, one unit per `klt sim` (`run_typical_local.py`); a single-unit probe, not a fleet run |
| Date | 2026-12-25 |
| Netlist level | schematic and extracted, same decks, same tolerances |
| Probe | `switch-junction.spice`: `floor-extracted.spice` with its include pointed at `switch-junction.pex.sim.spice`, the bench netlist with only the three switches' junctions set to the schematic's declared values (`probe_switch_junction.py`); one unit, the typical corner with the clocks stopped |
| After DR-0007 | `schematic-dr0007.request.json`: `floor-schematic.spice` itself, run after [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declared junctions to the drawn ones, so its macro include is the corrected netlist (`run_schematic_dr0007.py`); two units, the typical corner with the clocks stopped and running |
| Output | `local/*.report.json` (16 reports), `comparison.json` (`summarize_pex.py`) |

## Measurements

As in `../floor/README.md` and `../transfer/README.md`; the requests are the committed ones
with their netlist swapped. On the extracted netlist `xadc.amp_out` and `xadc.v_trip` are the
hub nodes the netlist check named (`../../layout/pex/README.md`, "Node names").

**Solver tolerances.** The floor decks are #67's: `reltol = 5e-7`, `vntol = 1e-7 V`,
`abstol = 1e-15 A`, with `gmin = 1e-18`, identical on the two sides by construction.
ngspice's band on the readout node near 1.0075 V is `5e-7 × 1.0075 + 1e-7 = 0.604 µV`, or
**4.65 fA** over the 100 µs window across `C_R1`. The 8 fA "below floor" rule is unchanged, and
a reading inside the band is marked `unresolved` (`../summarize_benches.py`'s rule). The
transfer bench keeps ngspice's defaults, the ones its committed schematic report ran with.

**Tolerance halving.** The `floor-check-*` units repeat the typical 125 °C corner with all
three tolerances halved. A reading is `converged` when halving moves it by less than its band.

## Results

### Floor, typical, 125 °C, 3.3 V, R1 (`comparison.json` `floor`, `floor_convergence`)

| Clocks | Schematic | Extracted | Extracted / schematic | Band | Moved on halving (schematic; extracted) |
|---|---|---|---|---|---|
| stopped | 0.37977 pA | 0.46799 pA | 1.232 | 4.65 fA | 0.000002 fA; 0.0001 fA |
| running | 0.37977 pA | 0.46801 pA | 1.232 | 4.65 fA | 0.0006 fA; −0.013 fA |

All four readings are above the 8 fA bench resolution and at least 80 times the solver band, and all
four are converged. They are numbers for this corner. The extracted floor is 23 % above the
schematic's.

**The difference is the switches' junctions.** `switch-junction.pex.sim.spice` is the bench
netlist with only the twelve junction tokens of the reset, range and park switches
(`AS`, `AD`, `PS`, `PD`) set to the schematic's declared `0.75p` and `3.5u`. Its reading at
this corner with the clocks stopped is **0.37964 pA**, 0.03 % under the schematic's
0.37977 pA, where the netlist with the drawn junctions reads 0.46799 pA
(`comparison.json` `switch_junction_probe`). The layout gives each switch 1.0 µm² of drain
and of source diffusion with 4 µm of perimeter; `design/current_adc_macro.spice` declares
0.75 µm² and 3.5 µm, and LVS does not compare them. Two things follow: the schematic-level
floor understates the 125 °C floor by 23 % at this corner, and the wiring parasitics change
it by under 0.1 %. The probe is one corner and does not say how the ratio runs across the
grid. The schematic's declared junction sizes and the layout's drawn ones disagree, which is
a defect in the schematic netlist or in the layout for a later change to settle; neither is
changed here.

**DR-0007 settled it: the declarations changed to the drawn ones.** The schematic column above
and the probe are from before it; they stay as recorded. The schematic as corrected, on the same
deck, at the same corner (`comparison.json` `floor_after_dr0007`, `kickback_after_dr0007`):

| Clocks | Schematic after DR-0007 | Extracted | Extracted / schematic | Difference | Band |
|---|---|---|---|---|---|
| stopped | 0.46813 pA | 0.46799 pA | 0.9997 | 0.14 fA | 4.65 fA |
| running | 0.46813 pA | 0.46801 pA | 0.9997 | 0.12 fA | 4.65 fA |

The two sides now differ by 0.03 of the solver band, where before they differed by 19: at this
corner the schematic reads the floor the layout has, and its own 125 °C reading rose by 23 %
(0.37977 pA to 0.46813 pA). Kickback after the change is 0.0004 fA on the schematic and 0.02 fA
on the extracted netlist, both inside the band. One corner, typical process, R1 only. The
tolerance-halving check was not run on the corrected schematic, the other 88 floor units were
not run, and how the before-to-after ratio of 1.23 runs across the grid is not known.

**Row 6 gate (125 °C, clocks and strobe running, `≤ 10 pA`): `incomplete`.** The one extracted
reading of fifteen is 0.468 pA, 21 times under the limit. Fourteen units, the `ss`, `ff`, `fs`,
`sf` processes and the 2.97 V and 3.63 V supplies, have no extracted result; the committed
schematic record's worst 125 °C unit is `ss` at 3.3 V, not the typical one read here. The gate
cannot be called met from this record.

**Kickback at this corner.** `../floor/report.json` reads the clocks-running minus
clocks-stopped difference here as 69 fA at ngspice's default tolerances, and labels all of its
27 °C floor as kickback. At the tightened tolerances the difference is −0.0003 fA on the
schematic and 0.02 fA on the extracted netlist, both inside the 4.65 fA band and both
converged under halving: at this one corner the 69 fA did not survive the tightened
tolerances. It was inside the solver's error at the defaults, not a kickback this run can
see. That is an observation for issue #67 at 125 °C; it does not touch the 27 °C cells,
which this run does not cover.

### Transfer, typical, 27 °C, 3.3 V (`comparison.json` `transfer`)

The schematic side is the committed `../transfer/report.json`.

| Input | Ramp, schematic (V/s) | Ramp, extracted (V/s) | Change | Trip time change |
|---|---|---|---|---|
| 100 pA, R1 | 132.36 | 132.33 | −0.021 % | not reached in 1.2 ms (both) |
| 1 nA, R1 | 1299.35 | 1299.90 | +0.043 % | +0.007 % |
| 10 nA, R1 | 12980.4 | 12982.7 | +0.018 % | +0.009 % |
| 100 nA, R2 | 12972.7 | 12967.6 | −0.040 % | +0.14 % |
| 1 µA, R2 | 129838 | 129504 | −0.26 % | +0.09 % |

The extracted ramp is within 0.05 % of the schematic's on R1 and at 100 nA on R2, and 0.26 %
lower at 1 µA on R2, where the trip is timed in 6.8 µs against a 100 ns maximum step. The
extraction adds 0.16 fF between `amp_out` and `i_in` against the 0.77 pF unit, and nothing
between `amp_out` and `c2_node`, which is the size of change this table shows. The 54 fF at
`i_in` (38 fF of it to substrate) does not appear in it: the loop holds `i_in` still, so that
capacitance carries no current. No accuracy figure: the ratio `C_nom × slope / iin` is against
the nominal capacitance and before calibration, as in `../transfer/README.md`.

## Fleet outcome

Submitted 2026-12-25 18:27 UTC as one `--batch-set`, `--wait-for-capacity 600`. Every shard
was refused with `batch_no_capacity` (`limit: shared_vcpu_budget`, "N vCPU in flight … exceeds
`BATCH_MAX_VCPU=224`"; some also `batch_concurrency_cap`, the fleet's `instance_cap`), the
600 s wait ran out on each, and the client reported each request `not_launched` (exit 4). The
jobs were left pending on the fleet and were cancelled (`klt sim --cancel`) at 18:45 UTC so
they hold no reservation and launch nothing uncollected:

| Request | Shards submitted, never launched |
|---|---|
| `floor-extracted` | `klt-sim-1b1db7f4ae21`, `klt-sim-796528a35a0c`, `klt-sim-963defe2658b` |
| `floor-schematic` | `klt-sim-94920e888727`, `klt-sim-6b7120572ddf`, `klt-sim-4ee47f67ae2a` |
| `transfer-extracted` | `klt-sim-5ffda793df64`, `klt-sim-79e08bf0723b`, `klt-sim-cf762e6847e1` |
| `floor-check-extracted` | `klt-sim-cfa3f13fb1ee` |
| `floor-check-schematic` | `klt-sim-2862caf0c8d6` |

Eighteen shard jobs of earlier attempts at this issue, from 14:37 to 15:55 UTC the same day,
were still pending on decks this change has superseded; they were cancelled with them. The
other 220 transfer units and 88 floor units have no extracted result.

## To finish

From the repository root; `<scratch>` is any directory outside the repository.

    klt sim --batch-set sim/pex/floor-extracted.request.json sim/pex/floor-schematic.request.json \
      sim/pex/transfer-extracted.request.json sim/pex/floor-check-extracted.request.json \
      sim/pex/floor-check-schematic.request.json --backend batch --max-in-flight 2 \
      --capacity-retries 3 --wait-for-capacity 600 --portable-paths -o <scratch> \
      --report-out <scratch>/set.report.json

Each member's report is `<scratch>/<request stem>/report.json`; copy the five into
`reports/` here as `<stem>.report.json`. A request left `not_launched` holds a fleet
reservation until it is cancelled: `klt sim --cancel <job id>` before submitting it again.
Then:

    python3 sim/pex/summarize_pex.py        # reads reports/ in preference to local/, rewrites comparison.json

A fleet report must show `runner_compatibility: match` and each job `netlist_closure_verified_by:
worker`; the reducer refuses it otherwise. If the fleet cannot take the grids, the grids are not
run some other way on a shared host (`CLAUDE.md` host rules).

## Checks

    python3 sim/pex/summarize_pex.py --check       # comparison.json is what the committed reports reduce to
    python3 sim/pex/test_summarize_pex.py          # refusal rules on damaged copies; CI runs it

The reducer refuses a report whose recorded netlist hashes are not those of the files in the
tree, a deck that is not the committed bench deck with its macro include swapped (so the two
sides cannot differ in stimulus or tolerance), a probe netlist that is not the bench netlist
with the three switches' junctions changed, a pair run on different engines, model libraries
or PDK, and a corner that is on one side only. `comparison.json` states, beside every figure,
which reports produced it (`sources`), so a local single corner is never read as a grid.

## Supersession (DR-0007)

[DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) changed
`design/current_adc_macro.spice` after this record's schematic side ran (`97a3fe38…`; the tree
holds `95f16853…`). The `floor-schematic`, `floor-check-schematic` reports and the schematic
side of the transfer comparison (`../transfer/report.json`) are from the earlier netlist. They
are append-only and are not re-run here: the PVT grids are fleet runs, and no capacity was
available. `summarize_pex.py` keeps its refusal of a report that is not on the file in the tree,
with one recorded exception, that one earlier version of the macro (`SUPERSEDED`, the same
device `../verify_analog_ngspice.py` uses for the amplifier bench). `comparison.json` says which
sources ran on it (`earlier_netlists`), and the `floor`, `floor_convergence` and `kickback` blocks
read as the pre-DR-0007 schematic against the extracted netlist. `floor_after_dr0007` is the
corrected schematic and must have run the macro in the tree; a report of it on any other version
is refused. A grid re-run of `floor-schematic.request.json` would now run on the corrected
macro; the transfer schematic side is the committed report, which is not.

## Limits

- One corner per bench. 88 of 90 floor units and 220 of 225 transfer units have no extracted
  result; Row 6's gate is `incomplete`.
- Floor at `vbias` = 1.0 V, R1 only, one 100 µs window; the tolerance-halving check and the
  switch-junction probe at the typical 125 °C corner only; the corrected schematic at the
  typical 125 °C corner only and not at halved tolerances.
- Transfer at ngspice's default tolerances, as its schematic record is; no solver band is
  stated for it. The 100 pA point is the window slope only.
- A local single-unit run on a shared host with ngspice 47 and the same model library hash as
  the fleet reports; it is not a fleet record and carries no job id.
- Every limit of the extraction (`../../layout/pex/README.md`): lateral coupling for the three
  integrator nets only, substrate hard-tied to ground, one lumped resistance per net, no
  capacitance from the dummy fill.
- No accuracy claim. Accuracy applies only after calibration against the external reference
  current.
