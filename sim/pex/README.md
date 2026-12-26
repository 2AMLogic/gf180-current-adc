# sim/pex: schematic against extracted netlist, floor and transfer (issue #70)

The analog macro's committed benches run again on the extracted netlist
(`../../layout/pex/`, issue #70) beside the schematic, with the same stimulus, at the solver
tolerances issue #67 set for the floor bench. Feeds Row 6's extracted-simulation gate and
Row 1. No spec row or bound changes here; any restatement under `spec/` needs a decision record.

**Status (2026-12-26): every unit of the two 90-unit floor grids, the two halving checks and the 225-unit
transfer grid has a batch result from the fleet, all but one schematic unit a reading. Row 6's gate is
`within limit`: its 15 units read 0.4265 pA to 0.5188 pA, the worst 19 times under the limit, all resolved and
above the 8 fA floor.**
Recorded results are append-only.

**A further run is added, never replaced.** `reports/<request>.report.json` is a request's first fleet run
and `reports/<request>.<n>.report.json` each later one. The reports of a request are read in that order and
a unit's reading is the earliest there is: a later report fills in the units the earlier ones left without a
reading and repeats the rest, and a later failed or unlaunched unit never hides an earlier reading. A repeat
is never put in place of the reading in use. `comparison.json` counts the repeats under the request's
`sources` and, where both runs passed, states how far the later reading sits from the earlier: against the
solver band for a floor request, in per cent of the earlier reading for the transfer's ramp and trip time.
The client may differ from report to report and is named per report.

| Field | Value |
|---|---|
| Netlists | `floor-schematic.spice` and `floor-extracted.spice`: `../floor/floor.tol.spice` with the macro include left at `../../design/current_adc_macro.spice` or pointed at `../../layout/pex/current_adc_macro.pex.sim.spice`, and nothing else changed. `floor-check-*.spice`: the same from `../floor/floor.halftol.spice`. `transfer-extracted.spice`: `../transfer/transfer.spice` with the include swapped. All written by `gen_pex_requests.py` |
| Requests | `floor-schematic` / `floor-extracted` (90 units each, `../floor/floor.tol.request.json`); `floor-check-schematic` / `floor-check-extracted` (its typical, 125 °C, 3.3 V units, 2 each); `transfer-extracted` (225 units, `../transfer/transfer.request.json`) |
| PDK | gf180mcuD, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7`, on the fleet and locally |
| Engine | ngspice 47. Each local report and every fleet report's `client_engine_build` record the client's binary `39ca1adb…`; every fleet job ran the worker's `b53a1e33…` with the same version banner and `runner_compatibility: match`. Model library `sm141064.ngspice` `f6f4a96e…`, the one `../floor/report.json` and `../transfer/report.json` ran, on the client, on each worker (`runner_models_lib_sha256`) and locally. The reducer refuses sources that differ in engine version, model library or PDK; it does not compare the workers' binary with the local one's (see Limits) |
| Client | the grid, all of it from the fleet (`batch` backend): the two floor grids' first runs on the fleet's `klt 0.10.13.dev209+g30cb0af6b79c`; their second runs, the halving checks and the transfer on `klt 0.10.13.dev218+g7cb163f75861`, each job run by a worker that verified its upload and matched the client. The whole typical-corner record: this host's `klt 0.10.12.dev16+g9ff9a5764e1a`, `local` backend, one unit per `klt sim`. `comparison.json` names the client and the job states of each report (`sources`) |
| Date | grid: 2026-12-26, two fleet runs (16:32 and 19:34 UTC); typical-corner record: 2026-12-25 |
| Netlist level | schematic and extracted, same decks, same tolerances. The grid's schematic is the macro as DR-0007 corrected it (`95f16853…`) |
| Probe | `switch-junction.spice`: `floor-extracted.spice` with its include pointed at `switch-junction.pex.sim.spice`, the bench netlist with only the three switches' junctions set to the schematic's declared values (`probe_switch_junction.py`); one unit, the typical corner with the clocks stopped |
| After DR-0007 | `schematic-dr0007.request.json`: `floor-schematic.spice` itself, run after [DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) set the declared junctions to the drawn ones, so its macro include is the corrected netlist (`run_schematic_dr0007.py`); two units, the typical corner with the clocks stopped and running |
| Output | `reports/*.report.json` (7 fleet reports: 5 first runs, 2 second), `local/*.report.json` (16 reports), `comparison.json` (`summarize_pex.py`) |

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

90 units on each side, all from the fleet, same deck and tolerances: the first runs of 2026-12-26 16:32 UTC
(`reports/floor-*.report.json`, 50 extracted and 30 schematic units read) and the second of 19:34 UTC
(`reports/floor-*.1.report.json`, 90 each), read under the rule above. The second run filled in the 40
extracted and 59 schematic units the first left unlaunched and repeated the rest: the 18 extracted and 12
schematic 125 °C units it repeated read the same to the last digit, and the 32 and 18 it repeated below the
floor were below it again (`sources`).

| Extracted reading, 90 units | Units | Where |
|---|---|---|
| a value, resolved | 30, all at 125 °C | 0.4265 pA to 0.5188 pA |
| below the 8 fA floor | 60 | every unit at −40 °C (30) and 27 °C (30) |
| no result | 0 | |

The schematic side reads the same way at 89 units: 30 values at 125 °C, 0.4266 pA to 0.5189 pA, and 59
below the floor. Its one unit without a reading is `fs`, −40 °C, 2.97 V, clocks running: ngspice aborted
the transient there (singular matrix on `xadc.xr_d1.21`, dynamic gmin stepping failed, timestep too small
at 56.5 µs, "trouble with node `bclk#branch`"), so it is named as failed
(`floor_units.schematic_without_result`) and no value is claimed for it. Its shard ran to its verdict on a
verified worker (`klt-sim-a198655a35b3`, state `failed`; the other nine units of it passed) and the first
run never launched it. The extracted netlist at the same corner passed and reads below the floor.

At −40 °C and 27 °C the floor is under the bench's resolution on both sides wherever it ran: the readings
are within a few hundred aA of zero, inside the 4.65 fA solver band (`unresolved`), and are reported
"below floor", not as values. The 125 °C floor is the one this bench resolves, 0.43 pA to 0.52 pA across
the processes. Each 125 °C reading is at least 90 times the solver band. The supply moves a reading by
under 0.03 % across 2.97 V to 3.63 V, and the clocks by under 0.14 fA (kickback, below).

**Schematic against extracted at 125 °C.** Both sides have a reading at all 30 corners, five processes at
three supplies with the clocks stopped and running: extracted over schematic 0.9997 to 1.0000, within
0.03 % at every one.

| Process | typical | ff | fs | sf | ss |
|---|---|---|---|---|---|
| Schematic, pA | 0.46812 to 0.46813 | 0.51887 | 0.46756 to 0.46759 | 0.46871 | 0.42662 |
| Extracted, pA | 0.46799 to 0.46802 | 0.51873 to 0.51885 | 0.46742 to 0.46756 | 0.46856 to 0.46860 | 0.42653 to 0.42657 |

The corrected schematic and the layout read the same floor to within 0.03 % at every corner the bench
resolves, as at the typical corner on 2026-12-25 (below). No ratio is claimed at −40 °C and 27 °C, where
neither side has a value.

**Kickback at 125 °C.** All 15 corners have both a clocks-stopped and a clocks-running reading on each
side. Running minus stopped is at most 0.026 fA on the schematic (`fs`, 3.3 V) and 0.138 fA on the
extracted netlist (`fs`, 3.63 V), inside the 4.65 fA band: no kickback this run can see.

### Row 6 gate (125 °C, clocks and strobe running, `≤ 10 pA`): `within limit`

| Process | 2.97 V | 3.3 V | 3.63 V |
|---|---|---|---|
| typical | 0.46801 pA | 0.46801 pA | 0.46802 pA |
| ff | 0.51874 pA | 0.51874 pA | **0.51885 pA** |
| fs | 0.46751 pA | 0.46744 pA | 0.46756 pA |
| sf | 0.46857 pA | 0.46859 pA | 0.46860 pA |
| ss | 0.42653 pA | 0.42655 pA | 0.42657 pA |

All fifteen units have an extracted reading, every one resolved (none inside the solver band) and above
the 8 fA floor; the worst is **0.5188 pA at `ff`, 3.63 V, 19 times under the limit**, and none is over
it. Six are the second run's (`ff` at 3.3 V and 3.63 V, `fs` at 3.63 V and `sf` at all three supplies);
the other nine are the first run's, which the second run repeated to the same value. `comparison.json`
`row6_gate` names each unit and its outcome: 15 with a value, 0 inside the solver band, 0 below the
floor, 0 without a result. The gate is the extracted floor alone, at one `vbias`, on R1, over one
window (Limits); it is a simulation gate before calibration, not an accuracy claim.

### Tolerance halving on the grid

Run on 2026-12-26 (19:34 UTC, `reports/floor-check-*.report.json`): the typical 125 °C 3.3 V units with
all three tolerances halved, clocks stopped and running, on both sides, each read beside the floor side
of its own origin (`halving_checked`).

| Side | Clocks | At the floor tolerances | Halved | Moved | Band | Converged |
|---|---|---|---|---|---|---|
| schematic | stopped | 0.4681331 pA | 0.4681331 pA | 0.000002 fA | 4.65 fA | yes |
| schematic | running | 0.4681335 pA | 0.4681340 pA | 0.0004 fA | 4.65 fA | yes |
| extracted | stopped | 0.4679943 pA | 0.4679944 pA | 0.0001 fA | 4.65 fA | yes |
| extracted | running | 0.4680130 pA | 0.4680000 pA | −0.013 fA | 4.65 fA | yes |

No reading moved by more than 0.3 % of its band (`floor_convergence`). The schematic check is the first
on the corrected macro. One corner, typical process, R1 only.

### Transfer grid (`comparison.json` `transfer`, `transfer_units`)

Run on 2026-12-26 (19:34 UTC, `reports/transfer-extracted.report.json`): 225 units on the extracted
netlist in nine shards, all passed, against the committed `../transfer/report.json`, which ran before
DR-0007 and is named so (`transfer_units.schematic_baseline`). The ramp is compared at all 225 corners
and the trip time at the 180 where the trip falls inside the simulation window; no result is unavailable
(`trip_unavailable`, `ramp_unavailable` are empty).

| Input | Corners | Ramp change, extracted against schematic | Trip time change | Trip |
|---|---|---|---|---|
| 100 pA, R1 | 45 | −0.02 % to +0.07 % | none | outside the window on both sides: a slope measurement only |
| 1 nA, R1 | 45 | −0.09 % to +0.07 % | −0.006 % to +0.010 % | compared |
| 10 nA, R1 | 45 | −0.16 % to +0.63 % | 0.000 % to +0.016 % | compared |
| 100 nA, R2 | 45 | −0.72 % to +0.04 % | +0.12 % to +0.16 % | compared |
| 1 µA, R2 | 45 | −0.51 % to +0.42 % | +0.05 % to +0.12 % | compared |

At 100 pA neither netlist trips inside the window, so those 45 corners carry the window slope alone. At
or under 1 nA on R1 the ramp moves by under 0.09 % and the trip time by under 0.01 %. The larger moves
are at −40 °C and on R2: +0.63 % is `ff`, 10 nA, R1, 2.97 V, −40 °C, and −0.72 % is `ss`, 100 nA, R2,
2.97 V, −40 °C. The trip time moves least on R1 and most on R2 at 100 nA, +0.16 % (`ff`, 3.63 V,
−40 °C). As at the typical corner (below), R2's 1 µA points are timed in under 7 µs against a 100 ns
maximum step, and no solver band is stated for this bench (Limits).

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
on the extracted netlist, both inside the band. One corner, typical process, R1 only. The local
tolerance-halving check was not run on the corrected schematic; the grid's is (above). The grid
also shows how the before-to-after ratio runs: the extracted netlist is within 0.03 % of the
corrected schematic at all 30 125 °C corners.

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

**2026-12-26, 19:34 UTC.** Submitted as one `--batch-set` with `--max-in-flight 5`,
`--capacity-retries 3 --wait-for-capacity 600` ("Running the grids"); the set closed at 20:34 UTC with
every member collected. The shared fleet was over its vCPU budget for most of the hour: the 29 jobs
waited on 173 refused launches between them, each `batch_no_capacity` (`limit shared_vcpu_budget`),
0 to 1585 s for one job across the capacity-retry passes. No shard was lost and no job was left to
cancel. A floor shard ran 59 s to 186 s, a transfer shard 22 s to 26 s, a halving check 73 s to 79 s.

| Request | Report | Jobs, all collected |
|---|---|---|
| `floor-check-extracted` | `reports/floor-check-extracted.report.json` | `klt-sim-aece2c933540` |
| `floor-check-schematic` | `reports/floor-check-schematic.report.json` | `klt-sim-e18e5811f007` |
| `transfer-extracted` | `reports/transfer-extracted.report.json` | `klt-sim-caf573c6f240`, `klt-sim-f02bc0b80225`, `klt-sim-596f56d1545a`, `klt-sim-c1f554904c6d`, `klt-sim-3ffe2516df1d`, `klt-sim-15957a6949b8`, `klt-sim-7c865c4451d2`, `klt-sim-56e3bac156cc`, `klt-sim-3a229812ab2c` |
| `floor-extracted` | `reports/floor-extracted.1.report.json` | `klt-sim-cd420cac7a98`, `klt-sim-63d9d352632e`, `klt-sim-d299bcd0bb45`, `klt-sim-0d6bc48982f2`, `klt-sim-8dc0f1d486cf`, `klt-sim-0bae876f7c8e`, `klt-sim-02e168291f5c`, `klt-sim-8cafb111ae07`, `klt-sim-eac340f4ea46` |
| `floor-schematic` | `reports/floor-schematic.1.report.json` | `klt-sim-39581d35c1f9`, `klt-sim-8da9306c264f`, `klt-sim-12cdeeb1d8d0`, `klt-sim-ecbb7dccbe85`, `klt-sim-b9b542f39eca`, `klt-sim-a198655a35b3` (failed), `klt-sim-a7f1eec1c632`, `klt-sim-3d92cdfe1eab`, `klt-sim-4eb14672c95d` |

Every job reports `runner_compatibility: match` and `netlist_closure_verified_by: worker` and ran to
its verdict: 28 `done` and one `failed`, `klt-sim-a198655a35b3`, whose tenth unit did not converge
(Results). The five reports' recorded netlist hashes are the files in the tree, and since every shard
launched each `engine_build` is the worker's own probe, `b53a1e33…`.

**2026-12-26, 16:32 UTC.** Submitted at 16:32 UTC as one `--batch-set` with `--max-in-flight 2`,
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

    klt sim --batch-set sim/pex/floor-check-extracted.request.json sim/pex/floor-check-schematic.request.json \
      sim/pex/floor-extracted.request.json sim/pex/transfer-extracted.request.json \
      sim/pex/floor-schematic.request.json --backend batch --max-in-flight 5 \
      --capacity-retries 3 --wait-for-capacity 600 --portable-paths -o <scratch> \
      --report-out <scratch>/set.report.json

Each member's report is `<scratch>/<request stem>/report.json`. **Add it; never replace one.** A
request's first fleet report is `reports/<stem>.report.json` here; every later run is
`reports/<stem>.<n>.report.json`, `n` one more than the highest already there for that request.
Nothing under `reports/` or `local/` is edited or deleted, and the reducer reads every report of a
request (above). Then:

    python3 sim/pex/summarize_pex.py        # reads reports/ in preference to local/, rewrites comparison.json

The set takes the five requests at once (`--max-in-flight 5`), the two 2-unit halving checks
listed first: on 2026-12-26 with `--max-in-flight 2` the three requests queued behind the two floor
grids for nearly two hours and were never submitted. A request re-run whole repeats the units
already read; the reducer counts them beside the readings they repeat and keeps the earlier one. A
request left `not_launched` holds a fleet reservation until it is cancelled: `klt sim --cancel <job
id>` before submitting it again. A fleet report must show `runner_compatibility: match` and
`netlist_closure_verified_by: worker` on each job that ran, the one job of a two-unit check as much
as each shard of a split request; the reducer refuses it otherwise. The five requests
should be re-run as the one set above: a member's shard map cannot be attached to by a single
`klt sim --attach`, which cannot reproduce the set's settings in the map's fingerprint. If the
fleet cannot take the grids, the grids are not run some other way on a shared host
(`CLAUDE.md` host rules).

## Checks

    python3 sim/pex/summarize_pex.py --check       # comparison.json is what the committed reports reduce to
    python3 sim/pex/test_summarize_pex.py          # refusal rules on damaged copies and synthetic fleet reports; CI runs it

The reducer refuses a report whose recorded netlist hashes are not those of the files in the
tree, unless it names a version `SUPERSEDED` records, and then only a local report: a fleet
report must have run the netlists in the tree. It refuses a fleet job that did not verify its
upload, match the client or run to its verdict (`done`, or `failed` when a unit of it errored and is
named), the one job of a two-unit request as much as each shard of a split one, and one that a
ceiling killed (`timeout`) or that had not finished; a shard that never launched is not a job, and
its units are named as having no result. It refuses a file under `reports/` that is not `<request>.report.json` or
`<request>.<n>.report.json`, a deck that is not the committed bench deck with its macro include
swapped (so the two sides cannot differ in stimulus or tolerance), a probe netlist that is not the
bench netlist with the three switches' junctions changed, a corner that is on one side only, and
reports that differ in engine, model library or PDK, within a request or across the grid and the
local record. The client may differ from report to report and is recorded per report.
`comparison.json` states, beside every figure, which reports produced it (`sources`), so a
local single corner is never read as a grid.

## Supersession (DR-0007)

[DR-0007](../../spec/decision-records/DR-0007-switch-junction-declarations.md) changed
`design/current_adc_macro.spice` after the typical-corner record's schematic side ran
(`97a3fe38…`; the tree holds `95f16853…`). Those local reports are append-only and are not
re-run: `summarize_pex.py` reads them as the pre-DR-0007 schematic and `comparison.json` names
that version beside their figures (`typical_record.earlier_netlists`); a local report on any
other version is refused. The grid's schematic (`reports/floor-schematic.report.json` and
`.1.report.json`) and its halving checks ran on the corrected macro in the tree, and the reducer
refuses a fleet report on any other version; the local `floor-check-schematic` reports are from
before it. The transfer comparison's schematic side is the committed `../transfer/report.json`,
which ran before DR-0007 and is named so (`earlier_netlists`, `transfer_units.schematic_baseline`).

## Limits

- 89 of 90 schematic and all 90 extracted floor units have a reading; the schematic `fs`, −40 °C,
  2.97 V, clocks-running unit did not converge and is named. Row 6's gate is `within limit` on the
  extracted floor at its 15 units, one `vbias`, R1 and one window: a simulation gate before
  calibration, not an accuracy claim.
- Schematic against extracted is compared at the 30 125 °C corners where both sides have a value. At
  −40 °C and 27 °C both are below the 8 fA floor, inside the solver band; no ratio is claimed there.
- Tolerance halving at one corner, the typical 125 °C 3.3 V units, on each side.
- Floor at `vbias` = 1.0 V, R1 only, one 100 µs window. Below 125 °C the floor is under the 8 fA
  bench resolution on both sides and is reported "below floor", never as a value.
- Transfer at ngspice's default tolerances, as its schematic record is; no solver band is stated for
  it. The 100 pA point is the window slope only. The ramp moves by up to 0.72 %, at −40 °C and on
  R2.
- The local runs are single units on a shared host with ngspice 47 and the same model library hash as
  the fleet reports; they are not fleet records and carry no job id. The fleet reports' `engine_build`
  is the client's own probe when unlaunched shards left it a `disagreement` (the first runs) and the
  worker's binary when every shard launched (the second runs): `b53a1e33…`, not the local `39ca1adb…`.
  Same version banner and model library hash on both; `runner_compatibility: match` on each job is the
  record that its worker's runner matched the client. The workers' ngspice binary is not otherwise
  compared with the local one's.
- Every limit of the extraction (`../../layout/pex/README.md`): lateral coupling for the three
  integrator nets only, substrate hard-tied to ground, one lumped resistance per net, no
  capacitance from the dummy fill.
- No accuracy claim. Accuracy applies only after calibration against the external reference
  current.
