# sim/pex: schematic against extracted netlist, floor and transfer (issue #70)

The analog macro's committed benches run again on the extracted netlist
(`../../layout/pex/`, issue #70) beside the schematic, with the same stimulus, at the solver
tolerances issue #67 set for the floor bench. Feeds Row 6's extracted-simulation gate and
Row 1. No spec row or bound changes here; any restatement under `spec/` needs a decision record.

**Status (2026-12-26): the floor grids are fleet records, 50 of 90 extracted units and 30 of 90 schematic
units in; the halving checks and the transfer grid are still the local typical corner. Row 6's gate is
`incomplete`: 9 of its 15 units have an extracted reading, the worst 0.519 pA, 19 times under the limit.**
Recorded results are append-only.

`comparison.json` holds two records from one tree. The **grid**, at the top level, is each request's fleet
report under `reports/` when there is one and otherwise its local reports under `local/`. The
**typical-corner record** (`typical_record`) is the local reports of 2026-12-25, read whether or not a
fleet report shadows them, so the figures the issue first published stay beside the grid. Where a fleet
shard never launched, its units are in the report with no result, and `comparison.json` names them.

| Field | Value |
|---|---|
| Netlists | `floor-schematic.spice` and `floor-extracted.spice`: `../floor/floor.tol.spice` with the macro include left at `../../design/current_adc_macro.spice` or pointed at `../../layout/pex/current_adc_macro.pex.sim.spice`, and nothing else changed. `floor-check-*.spice`: the same from `../floor/floor.halftol.spice`. `transfer-extracted.spice`: `../transfer/transfer.spice` with the include swapped. All written by `gen_pex_requests.py` |
| Requests | `floor-schematic` / `floor-extracted` (90 units each, `../floor/floor.tol.request.json`); `floor-check-schematic` / `floor-check-extracted` (its typical, 125 °C, 3.3 V units, 2 each); `transfer-extracted` (225 units, `../transfer/transfer.request.json`) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, on the fleet and locally |
| Engine | ngspice 47. Each local report and the fleet reports' `client_engine_build` record the binary `39ca1adb…`; model library `sm141064.ngspice` `f6f4a96e…`, the one `../floor/report.json` and `../transfer/report.json` ran. The reducer refuses sources that differ in engine version, model library or PDK; it does not compare the workers' binary (see Limits) |
| Client | the grid's floor: the fleet's `klt 0.10.13.dev209+g30cb0af6b79c`, `batch` backend, one `--batch-set`, each job run by a worker that verified its upload and matched the client. The grid's checks and transfer, and the whole typical-corner record: this host's `klt 0.10.12.dev16+g9ff9a5764e1a`, `local` backend, one unit per `klt sim`. `comparison.json` names the client per source (`sources`) |
| Date | grid 2026-12-26; typical-corner record 2026-12-25 |
| Netlist level | schematic and extracted, same decks, same tolerances. The grid's schematic is the macro as DR-0007 corrected it (`95f16853…`) |
| Probe | `switch-junction.spice`: `floor-extracted.spice` with its include pointed at `switch-junction.pex.sim.spice`, the bench netlist with only the three switches' junctions set to the schematic's declared values (`probe_switch_junction.py`); one unit, the typical corner with the clocks stopped |
| After DR-0007 | `schematic-dr0007.request.json`: `floor-schematic.spice` itself, run after [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declared junctions to the drawn ones, so its macro include is the corrected netlist (`run_schematic_dr0007.py`); two units, the typical corner with the clocks stopped and running |
| Output | `reports/*.report.json` (2 fleet reports), `local/*.report.json` (16 reports), `comparison.json` (`summarize_pex.py`) |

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
A halving check is read only beside the floor side of its own origin, so a local check is never
taken against a fleet base or the reverse (`comparison.json` `halving_checked`).

## Results

### Floor grid: the DR-0007 schematic against the extracted netlist (`comparison.json` `floor`, `floor_units`)

90 units on each side, both from the fleet, same deck and tolerances. The extracted report holds
50 units with a reading; 40 have none, in the four shards the fleet never launched. The
schematic report holds 30; 60 have none, in six.

| Extracted reading, 90 units | Units | Where |
|---|---|---|
| a value, resolved | 18, all at 125 °C | 0.4265 pA to 0.5188 pA |
| below the 8 fA floor | 32 | every unit that ran at −40 °C (12) and 27 °C (20) |
| no result | 40 | `floor_units.extracted_without_result`, by corner |

At −40 °C and 27 °C the extracted floor is under the bench's resolution wherever it ran: the
readings are within a few hundred aA of zero and are reported "below floor", not as values. The
125 °C floor is the one this bench resolves, and it is 0.43 pA to 0.52 pA across the processes
that ran: `ss` 0.4265 pA, `fs` 0.4674 to 0.4676 pA, typical 0.4680 pA, `ff` 0.5187 pA (2.97 V
only; the `ff` units at 3.3 V and 3.63 V did not run). Each is at least 90 times the solver
band. The supply moves a reading by under 0.01 % across 2.97 V to 3.63 V, and the clocks by
under 0.02 % (`kickback`).

**Schematic against extracted at 125 °C.** Both sides have a reading at four corners, `fs` at
2.97 V and 3.3 V with the clocks stopped and running: extracted over schematic 0.9997 to 0.9999.
The corrected schematic and the layout read the same floor to within 0.03 %, as at the typical
corner on 2026-12-25 (below). The other 14 extracted 125 °C readings have no schematic reading
beside them: the `typical`, `ff` and `ss` schematic units did not run. No ratio is claimed
across the grid from four corners.

**Kickback at 125 °C on the extracted netlist.** Nine corners have both a clocks-stopped and a
clocks-running reading. Running minus stopped is at most 0.072 fA (`fs`, 2.97 V) and under
0.036 fA at the other eight, all inside the 4.65 fA band: no kickback this run can see.

### Row 6 gate (125 °C, clocks and strobe running, `≤ 10 pA`): `incomplete`

| Process | 2.97 V | 3.3 V | 3.63 V |
|---|---|---|---|
| typical | 0.46801 pA | 0.46801 pA | 0.46802 pA |
| ff | **0.51874 pA** | no result | no result |
| fs | 0.46751 pA | 0.46744 pA | no result |
| sf | no result | no result | no result |
| ss | 0.42653 pA | 0.42655 pA | 0.42657 pA |

Nine of the fifteen units have an extracted reading, every one resolved and above the 8 fA
floor, the worst **0.519 pA at `ff`, 2.97 V, 19 times under the limit**; none is over it. Six
units have no result, `ff` at 3.3 V and 3.63 V, `fs` at 3.63 V and `sf` at all three supplies:
their shards were refused for fleet capacity and never launched. The committed schematic
record's worst 125 °C unit is `ss` at 3.3 V, which here reads 0.4266 pA extracted, but that is
one grid; the gate is on the extracted floor alone. **The evidence cannot establish the gate: it
stays `incomplete`** (`comparison.json` `row6_gate`, which names each unit and its outcome).
The `sf` and `fs` schematic units that did run read 0.4687 pA and 0.4676 pA at every supply,
within 0.3 % of typical, so the missing units are not where a 19× margin is likely to close;
that is an expectation, not a reading.

### Tolerance halving on the grid

Not run. The `floor-check-*` requests were still waiting for the fleet when the set was stopped
("Fleet outcome"), so the grid's `floor_convergence` is empty and `halving_checked` is `[]`. The
halving checks on record are the typical corner's, in the typical-corner record below.

### Transfer grid

Not run: `transfer-extracted` was still queued in the set when it was stopped. The grid's
`transfer` block is the typical-corner record's five units, read from the local reports, as
before. The 225-corner comparison has no record.

### The typical-corner record of 2026-12-25 (`comparison.json` `typical_record`)

The local single-unit runs the issue first published, kept as recorded. Their schematic side ran
on the macro before DR-0007 (`97a3fe38…`); `comparison.json` names that version
(`typical_record.earlier_netlists`). Each heading's `comparison.json` keys are under
`typical_record`.

#### Floor, typical, 125 °C, 3.3 V, R1 (`floor`, `floor_convergence`)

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
(`switch_junction_probe`). The layout gives each switch 1.0 µm² of drain
and of source diffusion with 4 µm of perimeter; `design/current_adc_macro.spice` declared
0.75 µm² and 3.5 µm, and LVS did not compare them. Two things follow: the schematic-level
floor understated the 125 °C floor by 23 % at this corner, and the wiring parasitics change
it by under 0.1 %. The probe is one corner and does not say how the ratio runs across the
grid.

**DR-0007 settled it: the declarations changed to the drawn ones.** The schematic column above
and the probe are from before it; they stay as recorded. The schematic as corrected, on the same
deck, at the same corner (`floor_after_dr0007`, `kickback_after_dr0007`):

| Clocks | Schematic after DR-0007 | Extracted | Extracted / schematic | Difference | Band |
|---|---|---|---|---|---|
| stopped | 0.46813 pA | 0.46799 pA | 0.9997 | 0.14 fA | 4.65 fA |
| running | 0.46813 pA | 0.46801 pA | 0.9997 | 0.12 fA | 4.65 fA |

The two sides now differ by 0.03 of the solver band, where before they differed by 19: at this
corner the schematic reads the floor the layout has, and its own 125 °C reading rose by 23 %
(0.37977 pA to 0.46813 pA). Kickback after the change is 0.0004 fA on the schematic and 0.02 fA
on the extracted netlist, both inside the band. One corner, typical process, R1 only. The
tolerance-halving check was not run on the corrected schematic. The grid above now shows how
the before-to-after ratio runs: the extracted netlist is within 0.03 % of the corrected
schematic at the four 125 °C corners where both ran.

**Kickback at this corner.** `../floor/report.json` reads the clocks-running minus
clocks-stopped difference here as 69 fA at ngspice's default tolerances, and labels all of its
27 °C floor as kickback. At the tightened tolerances the difference is −0.0003 fA on the
schematic and 0.02 fA on the extracted netlist, both inside the 4.65 fA band and both
converged under halving: at this one corner the 69 fA did not survive the tightened
tolerances. It was inside the solver's error at the defaults, not a kickback this run can
see. That is an observation for issue #67 at 125 °C; it does not touch the 27 °C cells,
which this run does not cover.

#### Transfer, typical, 27 °C, 3.3 V (`transfer`)

The schematic side is the committed `../transfer/report.json`, run before DR-0007
(`transfer_units.schematic_baseline`).

| Input | Ramp, schematic (V/s) | Ramp, extracted (V/s) | Change | Trip time change |
|---|---|---|---|---|
| 100 pA, R1 | 132.36 | 132.33 | −0.021 % | outside the window (both) |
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

**2026-12-26.** Submitted at 16:32 UTC as one `--batch-set` with `--max-in-flight 2`,
`--capacity-retries 3 --wait-for-capacity 600` (under "Running the grids"). The shared fleet was
over its vCPU budget for the whole run: every `klt sim --list-jobs` reading from 16:31 UTC on
showed a negative remainder, 224 vCPU reserved of 224 at 17:11 UTC, with launch reservations up
to 40 h old (2AMLogic/2am#10366, open). Each floor request was split into 9 shard jobs of 10
units; the fleet ran a unit in about 6 s, and a launched shard finished in 73 to 126 s.
Launches were the bottleneck: each shard waited its 600 s budget and was refused 48 times in
all, every refusal `batch_no_capacity` (`limit shared_vcpu_budget`). Each lost unit's
diagnostic keeps the provisioner's arithmetic, for example "96 vCPU already running + 128 vCPU
in flight (launches admitted but not yet in the inventory, 2am#9936) + 64 vCPU of it under 2
durable request(s) of finished job(s) (2am#10251) + 32 vCPU held by 1 other launch(es) with
unconfirmed admission (2am#10327) … exceeds `BATCH_MAX_VCPU=224`". The two floor members
closed at 18:13 and 18:15 UTC with their unlaunched shards as units without a result.

| Request | Shards launched and collected | Shards refused past their retries, then cancelled |
|---|---|---|
| `floor-extracted` | `klt-sim-e074527e1959`, `klt-sim-98bcfba31d0f`, `klt-sim-37601b66c5c1`, `klt-sim-06d06c7cb20b`, `klt-sim-b4a55a3a9361` | `klt-sim-be3411ce7422`, `klt-sim-1e7dd24710d2`, `klt-sim-de302bc20b2b`, `klt-sim-4d7ecb3f90cf` |
| `floor-schematic` | `klt-sim-eb2834837f97`, `klt-sim-570464c27668`, `klt-sim-f7a934edb6b2` | `klt-sim-e830ffc777b5`, `klt-sim-75f833614a04`, `klt-sim-9a981b4f274d`, `klt-sim-ea344886167a`, `klt-sim-9e2c8bd4aef1`, `klt-sim-1cc5245ce9f1` |
| `transfer-extracted`, `floor-check-extracted`, `floor-check-schematic` | none: still queued behind the two floor members when the set was stopped at 18:25 UTC | nothing submitted |

Every launched job reports `state: done`, `runner_compatibility: match` and
`netlist_closure_verified_by: worker`, and the two reports' recorded netlist hashes are the
files in the tree. The ten refused jobs were cancelled (`klt sim --cancel`) at 18:24 UTC so they
hold no reservation; the report lists each as a `null` in `environment.remote.fleet[]` and its
units as `error`. A later run re-submits the five requests; the reducer reads a complete report
beside these without change.

**2026-12-25.** Submitted 18:27 UTC as one `--batch-set`, `--wait-for-capacity 600`. Every shard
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
were still pending on decks this change has superseded; they were cancelled with them.

## Running the grids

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

A fleet report must show `runner_compatibility: match` on each job that ran and
`netlist_closure_verified_by: worker`; the reducer refuses it otherwise. The five requests
should be re-run as the one set above: a member's shard map cannot be attached to by a single
`klt sim --attach`, which cannot reproduce the set's settings in the map's fingerprint. If the
fleet cannot take the grids, the grids are not run some other way on a shared host
(`CLAUDE.md` host rules).

## Checks

    python3 sim/pex/summarize_pex.py --check       # comparison.json is what the committed reports reduce to
    python3 sim/pex/test_summarize_pex.py          # refusal rules on damaged copies and synthetic fleet reports; CI runs it

The reducer refuses a report whose recorded netlist hashes are not those of the files in the
tree, unless it names a version `SUPERSEDED` records, and then only a local report: a fleet
report must have run the netlists in the tree. It refuses a fleet job that ran without
verifying its upload, matching the client or finishing; a shard that never launched is not a
job, and its units are named as having no result. It refuses a deck that is not the committed
bench deck with its macro include swapped (so the two sides cannot differ in stimulus or
tolerance), a probe netlist that is not the bench netlist with the three switches' junctions
changed, a corner that is on one side only, and sources that differ in engine, model library or
PDK. The client may differ between the fleet and the local runs and is recorded per source.
`comparison.json` states, beside every figure, which reports produced it (`sources`), so a
local single corner is never read as a grid.

## Supersession (DR-0007)

[DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) changed
`design/current_adc_macro.spice` after the typical-corner record's schematic side ran
(`97a3fe38…`; the tree holds `95f16853…`). Those local reports are append-only and are not
re-run: `summarize_pex.py` reads them as the pre-DR-0007 schematic and `comparison.json` names
that version beside their figures (`typical_record.earlier_netlists`); a local report on any
other version is refused. The grid's schematic (`reports/floor-schematic.report.json`) ran on
the corrected macro in the tree, and the reducer refuses a fleet report on any other version.
The transfer comparison's schematic side is the committed `../transfer/report.json`, which ran
before DR-0007 and is named so (`earlier_netlists`, `transfer_units.schematic_baseline`). The
grid's halving checks, when the fleet runs them, will be on the corrected macro; the local
`floor-check-schematic` reports are from before it.

## Limits

- 50 of 90 extracted and 30 of 90 schematic floor units have a reading. The 6 Row 6 units
  without one are named above; Row 6's gate is `incomplete`.
- Schematic against extracted is compared at 4 of the 90 corners, all `fs` at 125 °C; at the
  other 125 °C corners with an extracted reading the schematic unit did not run.
- The halving checks and the 225-corner transfer grid are the local typical corner's; the
  grid's are not run.
- Floor at `vbias` = 1.0 V, R1 only, one 100 µs window. Below 125 °C the extracted floor is
  under the 8 fA bench resolution and is reported "below floor", never as a value.
- Transfer at ngspice's default tolerances, as its schematic record is; no solver band is
  stated for it. The 100 pA point is the window slope only.
- The local runs are single units on a shared host with ngspice 47 and the same model library
  hash as the fleet reports; they are not fleet records and carry no job id. The fleet reports'
  `engine_build` is a `disagreement`: the unlaunched shards reported no banner, so the report
  holds no single worker binary hash. Its `client_engine_build` is the client's own probe, the
  `39ca1adb…` the local reports record, and `runner_compatibility: match` on each launched job
  is the record that its worker's runner matched that client; the workers' ngspice binary is
  not otherwise compared with the local one's.
- Every limit of the extraction (`../../layout/pex/README.md`): lateral coupling for the three
  integrator nets only, substrate hard-tied to ground, one lumped resistance per net, no
  capacitance from the dummy fill.
- No accuracy claim. Accuracy applies only after calibration against the external reference
  current.
