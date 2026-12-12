# DR-0006: Recorded evidence and status

- **Status**: RATIFIED
- **Date**: 2026-12-10
- **Decided by**: Builder agent, issue #36, reading the records that the
  harness issues #3, #5, #6 and #7 (closed 2026-12-08) and the macro build
  (PR #19) committed. It restates evidence and status; it sets no value,
  bound or row.
- **Related**: [`spec/target-spec.md`](../target-spec.md) (every row quoted
  here), [DR-0001](DR-0001-topology.md), [DR-0002](DR-0002-range-and-floor.md),
  [DR-0003](DR-0003-reuse.md) §6 (the area budget Row 13 covers),
  [DR-0004](DR-0004-die-interface.md), [DR-0005](DR-0005-ctrl-ports.md), and
  the status block and prose of the top-level `README.md`.

## Context

The top-level `README.md` opened its status with `Design stage: spec` and
went on: "Nothing is designed yet" and "There is no schematic, no testbench,
no RTL and no layout". It held the DRAFT rows "pending issue #3/#5/#6
simulation and layout verification" and said issue #3 and its split issues
measure the design against the rows. Those issues closed on 2026-12-08, and
each left committed records under `sim/`, `tb/` and `layout/`; the status
prose did not follow. `spec/README.md` carried the same sentence.

The status line is a claim about recorded evidence, so it moves with a record
that says why. This is that record. It derives nothing new: every figure below
is read from a committed record, and §8 pins the files read by hash and names
the two statements that are comparisons rather than readings.

## 1. Decision

1. **`Design stage:` moves from `spec` to `layout-DRC-LVS-clean`.** Every rung
   up to that token has committed evidence: the target specification (PR
   #10), schematic simulation of the analog macro across PVT corners and of
   the controller RTL (§2.1, §2.2), and a layout of the analog macro that
   passes DRC and LVS (§2.3). The token is carried by the analog macro: the
   controller is RTL with a first-run synthesis and place-and-route response
   and no DRC or LVS record (§2.4). The README's status prose scopes both fields
   to the analog macro; the two definition paragraphs of the shared comment are
   left verbatim and this record does not change that contract. Only the
   comment's opening bootstrap sentence ("correct as they stand for a repo where
   nothing is built yet") is dropped, because it is false at this rung. `extracted-verified`
   is not reached (§4).
2. **`Area (measured, post-layout)` stays `not yet measured`.** The field is
   defined against the AREA row, and Row 13's budget covers the counter and
   control as well as the analog parts ([DR-0003](DR-0003-reuse.md) §6). The
   one DRC-clean, LVS-matched layout in the tree is the analog macro, at
   224.0 × 196.0 µm = 0.043904 mm² (§2.3). No DRC-clean, LVS-matched layout of
   the controller exists, so the block's as-built area has no measured figure.
   The macro's figure, and the controller's, are stated under Row 13 in §3.
3. **Every DRAFT row stays DRAFT**: Rows 1 and 2 for R3, and Rows 3, 4, 4a, 4b,
   5, 6, 7 and 13. §3 states for each what the committed records show against
   it and which condition `target-spec.md` names for it is still open. For
   Row 5 the bench ran the condition its own row names (strobe and clocks
   running) at schematic level, but its readings sit below what the recorded
   solver tolerances can resolve (§5, "Floor resolution"), so this record does
   not call the gate met; its ratification is left to a later record.
4. **No row value, bound or status changes.** `spec/target-spec.md` is a
   ratified record and is not edited. Where its preamble names issues #3, #5
   and #6 as the pending gate, this record says what those issues left.

## 2. What the tree holds

### 2.1 Analog macro, schematic simulation

`design/current_adc_macro.spice` with `design/vendor/comparator.spice`
(`comparator_dut` from `2AMLogic/gf180-comparator` at `cc289f9`), on gf180mcuD
(open_pdks `f6eeac7`). Each grid is one `klt sim` request run on the batch
fleet, and its `report.json` carries the job ids under `environment.remote`.
The floor, transfer, input-node and comparator grids each carry a negative
control that collapses the process axis; its cross-process check must fail and
does.

| Record | Units | What it records |
|---|---|---|
| [`sim/amp-open-loop/`](../../sim/amp-open-loop/README.md) | 7 corners, 7 pass | Amplifier open-loop, loaded by the 7.7 pF bank and `comparator_dut`: DC gain 92.06 .. 97.00 dB, unity-gain bandwidth 11.34 .. 33.93 MHz, phase margin 70.71° .. 81.06°. It runs on `layout/build/current_adc_macro.spice`, whose non-comment statements are the same 97 as the schematic with its include expanded |
| [`sim/floor/`](../../sim/floor/README.md) | 90 units, 90 pass | Zero-input floor on R1, 45 corners with the strobe clock stopped and running. 27 °C: stopped, below floor at 15 of 15 points (the bench resolves 8 fA); running, 22 fA .. 189 fA. 125 °C: 0.346 .. 0.421 pA stopped, 0.363 .. 0.550 pA running. −40 °C: stopped, below floor at 15 of 15; running, 1 of 15 below floor (never a value), the other 14 8.7 fA .. 213 fA |
| [`sim/transfer/`](../../sim/transfer/README.md) | 225 units, all pass; request `pass_partial` | Ramp rate and trip time, 100 pA to 1 µA over 45 corners. Trip at 333 .. 686 µs (1 nA, R1), 35.2 .. 70.5 µs (10 nA, R1), 35.4 .. 70.9 µs (100 nA, R2) and 5.13 .. 8.78 µs (1 µA, R2). At 100 pA the run ends first; the trip is extrapolated, 3.24 .. 6.72 ms |
| [`sim/input-node/`](../../sim/input-node/README.md) | 150 units, 150 pass | `v(i_in) − vbias` on the steady-state ramp, 100 pA to 1 µA at `vbias` 0.9 V and 1.1 V, 3 processes at 5 temperature-supply points: within 1.5 mV at every unit (−1.486 .. +0.158 mV) |
| [`sim/comparator/`](../../sim/comparator/README.md) | 75 units, 75 pass | Offset at each of five supply-`V_trip` points over 15 corners, with no device mismatch: every reading is inside one or two 0.04 mV strobe steps of zero, so the systematic offset is below the bench resolution and no offset value is reported here. Delay 0.509 .. 1.266 ns; at a band edge, 1.485 V or 1.815 V, within 0.17 % of its value at the pinned 1.65 V |
| [`sim/reports/analog_verification.json`](../../sim/reports/analog_verification.json) | one operating point | Closed-loop probe at typical, 3.3 V, `vbias` 1.0 V, 27 °C. After calibration against a reference reading of 331 counts: −0.7 % at 10 nA and +0.303 % at 1.25 nA on R1 (3 nA reference), +1.327 % at 1 µA and −0.65 % at 50 nA on R2 (300 nA reference) |

[`sim/switch-leakage/`](../../sim/switch-leakage/README.md) holds the
device-model operating points behind [DR-0002](DR-0002-range-and-floor.md)
§2.2 and §2.3 (2026-12-06). They are device calculations, not block benches.

The floor, transfer, input-node and comparator records each state their
netlist level as "schematic only; no extracted (PEX) run". The amplifier
record has no such field; it runs on a device netlist that carries no
parasitics.

### 2.2 Controller RTL

`rtl/current_adc_ctrl.sv` is the file in both records below.

- `tb/reports/20261208-064001-7c9e6d9e/`: cocotb on Icarus, 5 of 5 tests pass
  and 35 of 35 mutants killed. It records the Row 8 overflow readings at
  19.8 MHz, start to `done`: 16.5506 ms on R1 and 1.6559 ms on R2.
- `sim/mixed-check/reports/20261208-122108-0dd3233b/`: 7 of 7 tests pass. The
  trip time of all 225 transfer units is driven through the RTL. `count` is
  6,480 .. 13,431 at 100 pA and 62 .. 135 at 1 µA, and differs from
  `t_trip / T_count` by +0.208 .. +1.192 on R1 and −0.996 .. −0.007 on R2.
  Four inputs at or under the measured floor are run to saturation: `count`
  32,767, `ovf` high, reading "below floor". The record is uncalibrated and
  makes no accuracy claim.

### 2.3 Layout of the analog macro

`layout/build/current_adc_macro.gds`, with LEF, Liberty, Verilog and SPICE
views.

- **DRC**: `layout/reports/current_adc_macro.drc.json`, `klt drc --deck
  gf180mcu`: `status: clean`, `violation_count: 0`, over 80 rules checked. The
  foundry-deck pass is recorded separately in
  `layout/reports/current_adc_macro.foundry_drc.json` (0 violations, §5). The
  same report records what it does not cover: 210 deck rules unmodeled, and
  the two tap-distance rules approximated, for which it says a count of 0
  "does not establish the DRM DF.13/DF.14 every-point-within-distance form".
- **LVS**: `layout/reports/current_adc_macro.lvs.json`, `klt lvs --deck
  gf180mcu`: `status: match`, `error_count: 0`; 80 of 80 devices, 34 of 34
  nets, 9 of 9 pins. The report also carries `mismatch_count: 6`, all
  warnings, and the match is qualified by them: the 13 MIM capacitors were
  compared on `A` and `P` only, `C` being excluded because the reference
  conversion gives it a placeholder 0, so the two sides were paired on
  topology alone (layout `C` 770.6 fF each, not checked against the
  schematic's); the 9 polysilicon resistors' `A` and `P` were not compared;
  MOS `AS`/`AD`/`PS`/`PD` were not compared; the reference was flattened and
  the 9 top-level pins anchored by name. `C` sets `i·t = C·V_trip`, so
  "LVS-matched" here means topology, device count, W/L and resistor R/L/W,
  not capacitance. The reference is `layout/build/current_adc_macro.spice`,
  whose non-comment statements are the same 97 as the simulated schematic.
- **Area**: `layout/build/manifest.json`: 224.0 × 196.0 µm, `area_mm2`
  0.043904.

Both reports name the GDS by hash, `c7b5199b…`, which is the committed file.

### 2.4 Controller implementation flow

`flow/reports/synth.json` (`klt synthesize`, Yosys): `status: ok`, 221 cells,
cell area 7,357.9968 µm². No gate-level static timing analysis (`sta` is
null). `flow/reports/par.json` (`klt place-and-route`, OpenROAD): `status:
ok`, stage `route`, die 23,407.5 µm² (core 20,389 µm²), utilization 39.63 %,
0 route DRC violations by OpenROAD's own check. At the 50 ns clock the setup
slack at the 3.3 V ± 10 % corners is +21.9 ns or more; the worst of the 15
corners is `ss_125C_1v62` at −3.59 ns. Both ran in
`gf180mcu_fd_sc_mcu9t5v0` on the `tt_025C_1v80` deck.

Two warnings in `flow/reports/par.json` `warnings[]` bear on any layout
claim for the controller. The applied PDN connect, `-split_cuts {Metal3
0.128}`, is recorded as *measured* DRC-dirty under `klt drc --deck gf180mcu`
(on-grid and width rules on the PDN via stacks), and the 100 µm tapcell pitch
exceeds that deck's 15 µm tap-reach rules (`comp.tap_distance.nwell.mv.1` and
`comp.tap_distance.psub.mv.1`), so the placed design may fail them. No `klt
drc` run on the routed controller is recorded.

This is a first run, not a signoff. `flow/README.md` gates a digital power
claim on three reads: the first is recorded (`power.pdn: true`) and the other
two have not been run. No parasitic timing analysis is recorded (`spef_sta` is
null), metal density compliance is not evaluated, and the routed GDS is not
committed.

## 3. Rows against the evidence

### Ratified rows: status unchanged

Rows 1 (R1, R2), 2 (R1, R2), 8, 9, 10, 11 and 12 are **RATIFIED** and stay
so. Ratifying a row commits the design to its bound; it does not claim the
bound is met. What is recorded against them, short of silicon:

- **Row 1, Row 2 (R1, R2)**: the transfer record ramps on both ranges from
  100 pA to 1 µA over 45 corners and reaches the trip at every current but
  100 pA, where the trip is extrapolated (§2.1). The mixed check counts
  6,480 .. 13,431 at 100 pA, inside the 15-bit counter (§2.2).
- **Row 8, Row 10**: the controller record reads 16.5506 ms start to `done`
  for the R1 overflow at 19.8 MHz against the 20 ms bound, exact counts up to
  32,767, and `ovf` on the 32,768th count clock (§2.2).
- **Row 11, Row 12**: the analog grids span 2.97 V to 3.63 V and −40 °C to
  125 °C. That is simulation over the rows' scope, not a verified operating
  range.

### DRAFT rows: status unchanged

| Row | Recorded against it | Still open, as `target-spec.md` names it |
|---|---|---|
| 1, 2 (R3) | Nothing. No divider exists in the schematic, the layout or the controller; `range` `10` selects the R2 capacitor and the undivided count clock | A divider that fits Row 13, or a record that drops R3 |
| 3 | Comparator offset (below the bench's 0.04 mV resolution; no value) and delay across the `V_trip` band (§2.1). At the top of each range the mixed check counts 67 .. 138 on R1 and 62 .. 135 on R2 over 45 corners, all at `vbias` 1.0 V (§5, "`vbias` scope"); the row's binding worst case (`vbias` 1.1 V, `N_top` 48) is not covered | Random offset and noise (no record runs Monte Carlo); the `±1 %` trip-divider ratio (no bench measures it). The mixed check does not grade quantization |
| 4 | After calibration, at one operating point: −0.7 %, +0.303 % (R1), +1.327 %, −0.65 % (R2) (§2.1) | Its gates (a) to (c): comparator noise, Monte Carlo, the reset-injection and offset-drift transients, and the low-`K` budget. Of gate (a), only offset and decision time across the band are recorded |
| 4a, 4b | Nothing as an accuracy figure. The mixed check's uncalibrated `i_from_count / i_in` is not one, and it leaves out the supply tracking of `V_trip` that Row 4b is about | With Rows 4, 5 and 6 |
| 5 | At 27 °C with the strobe clock running, 22 fA .. 189 fA over 15 corners on R1, against the 10 pA candidate (§2.1) | The bench ran the gate's condition, "#5 measures with strobe and clocks running", at schematic level, but all 90 floor readings are below ngspice's default `abstol` (1 pA) and well inside the ~7.7 pA band of §5; `floor.spice` sets only `gmin`, and no tolerance is set in the deck or the recorded init (§5). The gate is therefore not called met. A ratifying record has to resolve that, and weigh that the floor is taken on the schematic only, on R1 only, in one 100 µs window, with a nominal capacitance and an amplifier without mismatch; and that Row 11's comparator gate also lists this row, and its characterization covers systematic offset and delay only |
| 6 | At 125 °C with the strobe clock running, 0.363 .. 0.550 pA, schematic (§2.1); below the ~7.7 pA solver band of §5, so not a resolved value | The gate the row names: the `≤ 10 pA` extracted-simulation reading, and silicon for the depletion-generation lifetime the PDK does not model |
| 7 | Steady-state ramp within 1.5 mV of `vbias` at 150 units (§2.1) | The row's own list: amplifier input offset (no run has mismatch), reset-switch charge injection and the strobe-time transients on `i_in` (the input-node record does not measure them), and the R3 divider input circuit |
| 13 | The analog macro measures 0.043904 mm², DRC-clean and LVS-matched (§2.3), so the analog allowances are now a placed area. The controller has a synthesized cell area of 0.0074 mm² and a first-run place-and-route die of 0.0234 mm², with no signoff (§2.4) | The macro alone is 88 % of the 0.05 mm² candidate and above the 0.0416 mm² R1/R2 core budget. With the controller the block comes to 0.0513 mm² by synthesized cell area or 0.0673 mm² by place-and-route die: as built it is larger than the candidate under either figure. R3 is unresolved. Ratifying Row 13 takes a later record that revises the candidate or the design |

## 4. Why the stage is not `extracted-verified`

No parasitic extraction of the macro is recorded, and nothing is re-simulated
on an extracted netlist (§2.1). `silicon` is not reached either:
`measurements/` is empty.

## 5. Limits of the evidence restated here

- **Nominal devices.** No record runs Monte Carlo. Every offset and floor
  figure is for the device model without mismatch.
- **Floor record warnings.** `sim/floor/report.json` carries simulator
  warnings on 18 units, all at −40 °C: 14 "singular matrix" and 18 "Dynamic
  gmin stepping failed", on the same nine process-supply points with the clock
  stopped and running. The 27 °C and 125 °C units carry no warnings; they carry
  only info-level `dc_homotopy_recovery` notes (74 such diagnostics across the
  report, 88 of its 90 corners with a diagnostic of either severity). The bench
  README does not mention them, and this record does not interpret them.
- **Solver tolerances not set anywhere in the recorded inputs.** In each of the
  five analog benches' reports, `environment.ngspice_init` is `source: runner`
  with `lines` and `sha256` null. The requested init is recorded under
  `environment.remote.fleet[0].worker_environment.ngspice_init`
  (in `sim/amp-open-loop/report.json`, a single-job remote with no `fleet`
  list, the same object is at
  `environment.remote.worker_environment.ngspice_init`; `source: request`): `set num_threads=1` (twice), `set measureprec=12` and
  `set numdgt=12`, at `sha256:88b96d55cb5cc94c15ab7a014023a0039b7717b9128681dca1766f732c0294f8`,
  identical in all five reports and `digest_reported` by every job. None of
  those lines sets `reltol`, `vntol` or `abstol`, and `sim/floor/floor.spice`
  sets only `.options gmin=1e-18`, so no tolerance is set on either side and
  the figures below rest on ngspice's defaults (`reltol` 1e-3, `vntol` 1 µV,
  `abstol` 1 pA). All five reports also carry the `batch_ngspice_init_unverified`
  diagnostic: what it leaves unconfirmed is only whether ngspice applied those
  four lines. All 90 floor readings are below the default `abstol`: the 59
  reported values span 8.7 fA .. 0.550 pA, and the other 31 are below floor.
  Closing this takes tightened, recorded tolerances and a re-run, which this
  record does not do.
- **Tolerance band against the other restated records.** The same default
  band limits two more records quoted in §2.1 and §3. All 75 comparator offset
  readings (4 .. 44 µV) sit below the `reltol`·|V| band (1.49 .. 1.82 mV,
  `V_trip` 1.485 .. 1.815 V, plus 1 µV `vntol`) at the nodes they are taken
  at, and 136 of the 150 input-node readings (`v(i_in) − vbias`, worst
  1.486 mV) sit below their ~1.0 mV band. Those readings are the simulator's
  own difference between two nodes, not a resolution the band guarantees. They
  are quoted against Rows 3, 4 and 7 only as what the bench produced; the
  Row 7 "within 1.5 mV" and the comparator offset are not claims of that
  precision, and the comparator offset is, besides, below its own 0.04 mV
  strobe resolution (§2.1). Setting and recording tighter tolerances and
  re-running would close this; this record does not do that.
- **`vbias` scope.** The floor (90 units) and transfer (225 units) grids run at
  `vbias` = 1.0 V only; the input-node grid alone covers 0.9 V and 1.1 V, and
  at the input node only. No grid covers Row 3's binding worst case (`vbias`
  1.1 V, `N_top` 48) or Row 1's high-`K` overflow at 0.9 V. Counts such as 62
  .. 135 and 6,480 .. 13,431 (§2.2, §3) are read against that 1.0 V scope.
- **Floor resolution.** The 8 fA bench resolution is one `vntol` (1 µV) over the
  100 µs window across `C_R1` (0.7702 pF). ngspice's convergence band on the
  1.005 V readout node is `reltol`·|V| + `vntol`, about 1 mV, which over the
  same window and capacitor is about 7.7 pA. A floor figure below that is the
  simulator's own difference between two nodes at one operating point, not a
  resolution the band guarantees; it is read with that limit, and the "below
  floor" rule is applied at 8 fA only as the bench defines it.
- **Market comparison lines.** The market lines of `target-spec.md` §7 for
  Rows 5, 6 and 7 ("~100x above DDC112's 0.1 pA typ", "~25x above 2 pA typ",
  "looser than DDC112's 2 mV") were written against candidates, not records,
  and are read with the recorded figures (0.022–0.189 pA at 27 °C,
  0.363–0.550 pA at 125 °C, 1.5 mV) from here. The two floor ranges are below
  the ~7.7 pA solver band of "Floor resolution" and are bench outputs, not
  resolved values; the 1.5 mV is the worst of the 150 input-node readings,
  about 1.65× the ~0.9 mV band at `vbias` 0.9 V, with 136 of the 150 below
  their band (see "Tolerance band" above): a bench output read against the
  band, not a figure inside it. Those figures are whole-block
  schematic floors including strobe-running kickback, nominal devices, R1, one
  window, no extraction and no Monte Carlo; the comps are production-tested
  static DC input-bias specifications, so the two are not like-for-like.
- **DRC and LVS provenance.** Both committed reports (DRC and LVS) record
  `pdk: null`, the deck as `released: false`, and
  `klayout_version_mismatch: true` (KLayout 0.30.14, which the tool flags as
  not the version it expects), so neither is tied to a released PDK version.
  DRC coverage is the `klt` deck, with the limits quoted in §2.3, plus the
  foundry-deck record named next. Neither report ties the result to a released
  PDK deck, and the LVS report has no foundry-deck counterpart.
- **Foundry-deck DRC record.** `layout/reports/current_adc_macro.foundry_drc.json`
  records the native `gf180mcu.drc` runset (`variant=gf180mcuD`,
  `decks=all,-cup`, `run_mode=deep`) run on the committed GDS (`c7b5199b…`):
  `DRC RESULT: SUCCESS (0 violations)`, 176 decks completed, 0 items in the
  KLayout report database. It names the deck by SHA-256 and the PDK build
  (ciel `f6eeac7d…`). Limits: it was produced by running the verifier's
  foundry-deck command directly, not `verify_current_adc.py` (which asserts
  the result and then discards it); with `workers=2`, not `max`; and with the
  host's standalone KLayout 0.30.12, not the 0.30.14 the `klt` reports flag.
  It does not cover the `cup` deck, and the passivation `(37, 0)` count is
  asserted by `verify_current_adc.py` rather than recorded in this file.
- **LVS reference hash.** The LVS report names the reference netlist at
  `994b841c…`; the committed file is `fdc9559f…`, changed since by its comment
  header alone, as `sim/amp-open-loop/README.md` records.
- **`klt sim --check`.** On the four macro benches its verdict is
  `indeterminate`, because the PDK include `design.ngspice` is resolved on the
  executing host and its content is not recorded (each bench README).
- **Decks changed after their runs.** The transfer and input-node decks differ
  from the as-run versions by comments and one unused ideal source. Each
  README records the delta and keeps the as-run hash.
- **Controller library.** The flow ran in `gf180mcu_fd_sc_mcu9t5v0` on a 1.8 V
  nominal deck, while the macro's site and row pitch follow
  `gf180mcu_fd_sc_mcu7t5v0`, which [DR-0005](DR-0005-ctrl-ports.md) names as
  the die's family.

## 6. Spec impact

None on any row value or bound, and none on any row's status. The `Design
stage:` token and the README status prose change as §1 states.

## 7. What this record supersedes

- In `README.md`: the `Design stage: spec` token; the "Specification phase"
  paragraph; the clause that held the DRAFT rows "pending issue #3/#5/#6
  simulation and layout verification"; and the sentence that sent the
  measuring of the rows to issue #3 and its split issues; and the opening
  sentence of the status-field comment ("correct as they stand for a repo where
  nothing is built yet").
- In `spec/README.md`: the sentence that issues #3, #5, #6 and #7 measure the
  design against the rows.
- In `spec/target-spec.md`, which is not edited: the preamble's "gated on
  issues #3, #5 and #6" and "issue #3 builds the benches, and its split issues
  #5, #6 and #7 measure against these rows" read with this record from here.

## Ratification

This record is ratified by the PR that carries it. Its `Status` line is set to
`RATIFIED` in that PR before the reviews are requested, as `CLAUDE.md` orders;
the EE review and the market review then both approve that head, and the
operator ratifies it (`2am/ratification`) before it merges. It carries both reviews
although it changes no row value or bound, because it restates the status of
every DRAFT row and moves the `Design stage:` token an integrator reads.
Nothing here takes effect before that PR merges.

## Spec lines affected

None. The status block and the status prose of `README.md`, and the opening
paragraph and the record index of `spec/README.md`.

## 8. Provenance

SHA-256 of the files §2 reads, at the commit that adds this record. Each
analog record carries its own SHA-256 block in its README.

Two statements in §2 are comparisons rather than readings, and both are
repeated from the files above:

- `layout/build/current_adc_macro.spice` against
  `design/current_adc_macro.spice` with its `.include` expanded: the same 97
  non-comment statements, differing only in the order of the `subckt` blocks.
- The GDS named in the two layout reports against the committed GDS: the same
  hash, `c7b5199b…`, which `layout/build/manifest.json` also carries.

```
97a3fe38f9bb3128a9101ed12433516238acbb204c66cbaab115b3b7a2efae69  design/current_adc_macro.spice
0df618e73b1f0736aac33c786eac58e5a7381f55b3a4e41dc4eb56d9a8ad0d8a  design/vendor/comparator.spice
9190a7b34bfea7705658ee678d6682087614399a2950ff5620a65891543197c7  rtl/current_adc_ctrl.sv
66666a9838af0e685dc5f0222487dd4a3b6d4fd5ea095d6cd48ce7bf7bb3a3e2  sim/amp-open-loop/report.json
5b10dd5cbfce0e3e0bf4405a1677b3022aed7641beca5009be9e2e1d0f558c4b  sim/floor/report.json
b3227d11b7b7df43cd6a84b4994dc116480960aa63d53443084fda4ea3e4a2d2  sim/floor/values.json
05c7b1bf88403f826bce1ef52be1e7be49d7d3ee5cc018d5637791cfc65bb64e  sim/transfer/report.json
a150af274f2f805e2620207322d548f97240df411e94dd120bd4289afc302bce  sim/transfer/values.json
2fc88bbd86a25a511c7b2314a01de65a61dcf88dcc6ff640e0dc6d12c842a1c1  sim/input-node/report.json
c70ef28c5e70112e582be759782cd57486dc08b6a49d4d1c0f613ef80917cf32  sim/input-node/values.json
783566be893db43f3f27102c9dda210dd744faa0a4725e072bde809c405b2736  sim/comparator/report.json
ec180394102b7990458fbb7813e098d26bc362b820318671da7c78009c680827  sim/comparator/values.json
5c180dab1dbb88e438f866501926dd40669c49c6aa2f64c0cc1179d75147636e  sim/reports/analog_verification.json
a299064574d4465d14f49ba72793eb1e2e54f0b9dfce57caa982b13ed42f3c7e  tb/reports/20261208-064001-7c9e6d9e/fv_response.json
59b5e160b7a660a569f119a0889f070af6ace2e352b95817d13692d300addf5f  tb/reports/20261208-064001-7c9e6d9e/mutation_response.json
45eaa7424603964451baba3b7e882a41b29b51fde02e20aab5481450c1b60b97  sim/mixed-check/values.json
4bbdd11e9b5f72c0de8c744d64c0c603d9ce25bf56582dd7efa4c6dd90589205  sim/mixed-check/reports/20261208-122108-0dd3233b/record.md
c7b5199bd94098502a81e1a6684e611d9450be94d4396c53261d3cafd529b38a  layout/build/current_adc_macro.gds
fdc9559f45ad50e85e7e65faf22b0f951aa355a96e37a0e6df988623c22a9867  layout/build/current_adc_macro.spice
0f9b3f965b21335683635f07a7a2ade4baf6571727a4aaf48b6f3c11ee18e6c2  layout/build/manifest.json
bbed91751474158ed6556b10bbb9c3dc64e363f478409cd0a2f225eb965def9e  layout/reports/current_adc_macro.drc.json
9695b209180e29fe1dcd303ceac502880fd19ca50f5153d8be69d53275b5cf6b  layout/reports/current_adc_macro.lvs.json
ae866840ceea3d0bec96bec9c7aa0a43d88305514667dd62e8ea32e35dc77b9b  layout/reports/current_adc_macro.foundry_drc.json
a2602a4f90bfb7f0442f3106aa48dc08cae0d25e952c47d98dfa6afcdba00296  flow/reports/synth.json
39dd48d984be6ff0221a599f95aca1aad66c8d5e1eb458b3b58af1e44f4dbdfb  flow/reports/par.json
```
