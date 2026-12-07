# Target specification: current-input integrating ADC (gf180mcu)

- **Status**: RATIFIED
- **Date**: 2026-12-06 (issue #2)
- **PDK**: gf180mcu, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (variant
  `gf180mcuD`) for every device figure quoted here
- **Replaces**: the draft table that stood in `README.md` from the repository's
  first commit (per-row disposition in the last section)

**What ratification means here.** These rows are design-to bounds. No block-level
measurement exists: issue #3 builds the benches, and its split issues #5, #6 and #7
measure against these rows. Ratifying this table commits the design to the bounds;
it does not claim that any bound is met. A row is superseded only by a later
decision record, never by editing this file.

## 1. Target table

Every figure is for the block alone. Pad, ESD, package and board leakage belong to
the system that uses the block and are not in the floor rows.

| # | Parameter | Target | Stretch | Disposition | Basis |
|---|---|---|---|---|---|
| 1 | Input current range | 100 pA to 100 µA. **R1 and R2 (100 pA to 1 µA) rest on the direct integrator; the top decade, R3 (1 µA to 100 µA), is open, not shown:** it needs a 100:1 divider that is not shown to fit the area (row 13) | none | Target kept; both draft stretch bounds dropped | [DR-0002](decision-records/DR-0002-range-and-floor.md) §3: three ranges of 100:1; the top range needs a current divider ([DR-0001](decision-records/DR-0001-topology.md) §4). A 10 pA bottom sits at the floor bound (row 5). Without a divider, 100 µA already needs 0.385 mm², 7.7 times the area budget (DR-0002 §3). A 1 mA top is one decade further: 77 times the area budget undivided, or 0.0385 mm² (77 % of the whole budget) behind the 100:1 divider, which leaves only a 1000:1 divider. The first consumer states no maximum read current, so the top of range rests on that area argument alone |
| 2 | Selectable ranges | 3, each 100:1: R1 100 pA to 10 nA, R2 10 nA to 1 µA, R3 1 µA to 100 µA (R3 open, row 1) | none | Kept ("at most 3", now exactly 3) | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4: 3 ranges x 2 decades = 6 decades = the range in row 1; a 100:1 span keeps the count at the bottom of a range 100x the count at its top |
| 3 | Quantization within a range | 1 LSB, which is 1 % of reading at the top of a range and less below, at nominal `K_r` | none | Draft target (2 %) and stretch (1 %) met by the same setting at nominal `K_r`; the tighter figure is made the target | Calculation, [DR-0002](decision-records/DR-0002-range-and-floor.md) §4: the count is inversely proportional to the current, so 1 LSB is largest at the top; 100 counts at the top give 1 %. **Corner `K_r`:** at the low-`K` corner of DR-0002 §6.1 the same capacitor and clock give about 62 counts at the top (1 LSB = 1.60 %), about 61 on R3 (1.65 %) and about 49 at `vbias` = 1.1 V (2.05 %). Holding 1 % at every corner is open until issue #3 sizes `C` for 100 counts at the corner (DR-0002 §4) |
| 4 | Accuracy after calibration against an externally supplied reference current | ±5 % of reading, worst case (definition: [DR-0002](decision-records/DR-0002-range-and-floor.md) §6.1), all PVT corners. **Not measured on any range; the hand budget supports it only on R1** (4.7 %) at nominal supply and nominal `K_r`; it reaches 5.0 % on R2 (5.1 % if the noise sources add linearly: at the bound, not inside it), is past ±5 % on R3 (5.7 %) and at the low-`K` corner (5.6 % to 6.7 %), items (b) and (c) | ±2 % of reading | Kept, with its conditions written in | [DR-0002](decision-records/DR-0002-range-and-floor.md) §6: error budget and the calibration procedure. Conditions: calibrated at the operating corner; input current **and reference current** each at least 100x the floor at the operating temperature: 1 nA at 27 °C (row 5's bound, 10 pA), and at 125 °C 100x the floor measured there, since row 6 has no bound (its prediction, 12 pA to 41 pA, puts the start of the claim at 1.2 nA to 4.1 nA, so the 1 nA figure holds at 27 °C only); reference current between 1/10 and 1/2 of the top of the selected range. The floor enters `N_ref` as well as `N`, so the reference current carries the same condition: the floor's error in the ratio is under `I_f` / min(`I_u`, `I_ref`) (DR-0002 §6.1), 1 % at 100x, but 3.5 % at 125 °C with a 41 pA floor and a 1 nA reference (1/10 of the top of R1), which the condition excludes. At 125 °C on R1 it needs a reference of 4.1 nA to 5 nA if the floor is 41 pA (the range 1/10 to 1/2 of the top allows 1 nA to 5 nA), and it is open until issue #5 measures the floor there. **Open, not shown:** (a) at the supply extremes (trip point 1.485 V and 1.815 V) the comparator's offset, noise and decision time are unmeasured — those three figures are recorded at 1.65 V only (165 mV from each supply extreme), and the extremes also sit 65 mV outside the sibling's separate 1.55 V to 1.75 V window record (DR-0003 §3); the claim is shown only at nominal supply until that closes. (b) The budget (DR-0002 §6.1) is 4.7 % on R1, 5.0 % on R2 and 5.7 % on R3, including a noise term of 0.4 % (3σ over two readings: amplifier 0.09 % and comparator 0.02 % rms of the swing, DR-0003 §3, §4). The R2 and R3 figures include the loop's velocity error, 0.32 % of reading, which does not cancel in the ratio (it scales with the current, so it differs between the reference and the unknown); R2 (5.0 %) is at the bound and R3's 5.7 % is past ±5 %: both stay open, not shown, until issue #3's Monte Carlo and transient runs (reset-switch injection 0.5 %, amplifier offset drift 3 mV and the divider term 0.7 % are uncomputed allowances). (c) The 1 % quantization of row 3 and the quantization term of the budget are for nominal `K_r`; at the low-`K` corner of DR-0002 §6.1 the count at the top of a range falls to about 62 (about 61 on R3), and the quantization term rises from 1.5 % to about 2.4 % (2.5 % on R3), which takes the budget to about 5.6 % on R1, 5.9 % on R2 and 6.7 % on R3, and further at `vbias` = 1.1 V. The ±5 % claim at that corner is not shown until issue #3 either sizes the capacitor for 100 counts at the top at the low-`K` corner or records a decision on the bound |
| 5 | Zero-input floor (equivalent input current, 27 °C) | 10 pA | 1 pA | Moved from 50 pA target and 10 pA stretch | [DR-0002](decision-records/DR-0002-range-and-floor.md) §2: PDK model gives at most 0.05 pA at 27 °C for the chosen switches (zero-area figures, all corners reproduced from committed fleet output, `sim/switch-leakage/`; DR-0002 §2.2; with junction areas passed the four switches read under 1 fA at 27 °C, `sim/switch-leakage/junction/`, DR-0002 §2.3); the junction term is estimated at 0.0006 pA (1 µs lifetime) to 0.06 pA (10 ns) at 27 °C. All device figures are for 1 µm-wide devices (about 3 µm² of diffusion on the node): a wider divider output device adds leakage in proportion to its width, open until issue #3 sizes it (DR-0002 §3). Adding the amplifier's allowed input current (1 pA at 27 °C, DR-0003 §4) the total is 1.05 pA (1.11 pA with the 10 ns junction estimate), 9.5x (9x) inside the bound, and past the 1 pA stretch, which is therefore not shown reachable. **Those margins are leakage-only:** comparator kickback into the input node is not computed and is not in them. At R1's 2 MHz strobe the 10 pA bound is 5 aC per decision, 0.07 % of the 8 fC the sibling's 10 mV disturbance puts across the 0.77 pF capacitor; row 5 is open on that term until issue #5 measures it with the strobe running (DR-0002 §2.4.1). At the low-`K` corner the counter's overflow level falls from 30.5 pA to 19.1 pA (14.8 pA at `vbias` = 1.1 V), so the bound's margin over it is 1.5x to 1.9x there, not 3x; at the high-`K` corner it rises to 44 pA to 49 pA on R1 (DR-0002 §2.6) |
| 6 | Zero-input floor at 125 °C | Measured and reported, no bound | none | Kept; a prediction and its consequence for the range are added | [DR-0002](decision-records/DR-0002-range-and-floor.md) §2.5: model 1.2 pA (2.2 pA at the larger NMOS junction areas), with junction areas passed (DR-0002 §2.3, `sim/switch-leakage/junction/`); physics estimate 0.3 pA to 30 pA depending on an assumed generation lifetime. The model's junction term is a different mechanism (diffusion, n_i²) from that estimate (depletion generation, n_i) and adds to it (DR-0002 §2.3, §2.5). The 1.2 pA assumes a 1 µm-wide divider output device (about 0.6 pA more per µm of width at the fast corner, open until issue #3 sizes it; DR-0002 §3). Adding the amplifier's allowed input current (10 pA at 125 °C, DR-0003 §4) the predicted floor is 12 pA to 41 pA, past the nominal-`K_r` 30.5 pA overflow guard (the guard is up to 49 pA at the high-`K` corner, DR-0002 §2.6) |
| 7 | Input node voltage during a conversion | Equal to the voltage on the block's `vbias` pin within 50 mV, at every current in the range; nominal 1.0 V, specified for `vbias` from 0.9 V to 1.1 V. **Derived for R1 and R2 steady-state ramp only (17.7 mV, excluding uncomputed transient disturbances); R3 and transient kickback/reset-switch injection are open, not shown** (see Basis) | within 20 mV | Draft row kept, definition made exact | [DR-0001](decision-records/DR-0001-topology.md) §2: the input node is an amplifier's virtual ground. Its deviation at the top of a range is the loop error, 2.7 mV (velocity 2.1 mV plus DC 0.65 mV: ramp rate divided by 2π x amplifier gain-bandwidth, plus swing over gain), plus the amplifier's input offset, allowed 15 mV in DR-0003 §4 and not computed: 17.7 mV in all (DR-0002 §5). That is 35 % of the target and 88 % of the stretch, so the stretch is not shown reachable. **R3 is open, not shown:** the 17.7 mV is the direct integrator's figure (R1 and R2). On R3, 99 % of the input current goes through the 100:1 divider, whose input circuit is not fixed, and nothing here derives what holds the input node within 50 mV of `vbias` there; issue #3 derives it (DR-0002 §5). **Transient disturbances are open, not shown:** the 17.7 mV covers steady-state loop error and the 15 mV offset allowance only; comparator kickback coupled through the feedback network (DR-0001 §3, DR-0002 §2.4.1) and reset-switch charge injection at conversion start (DR-0002 §6.1) also disturb the input node and are not computed here — row 7 stays open on those terms until issue #3/#5 simulates the transient input-node excursion with the strobe and reset switch running |
| 8 | Conversion time (start to done) | 20 ms for any conversion, in range or overflow | 2 ms | Kept and widened to cover overflow | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4: feasibility point converts in 0.5 ms to 5 ms in range and reports overflow in at most 16.4 ms. The stretch is met on paper only on R2 and R3 |
| 9 | Clock | 20 MHz nominal, supplied by the user | none | Kept | The count clock for R2 and R3; R1 uses it divided by 10 ([DR-0002](decision-records/DR-0002-range-and-floor.md) §4) |
| 10 | Counter width | 15 bits, with an overflow flag | none | Moved from 24 bits | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4: the largest in-range count is 10,000; a 15-bit counter overflows in 16.4 ms at the slowest count clock, inside row 8. The draft's 24 bits at 20 MHz would take 0.84 s to overflow, 42x row 8 |
| 11 | Supply | 3.3 V ± 10 % | none | Kept | The rail of the two same-PDK blocks this design compared ([gf180-comparator](https://github.com/2AMLogic/gf180-comparator) and `gf180-opamp`). The PDK's model file has no core flavour below 3.3 V (`nfet_03v3`, `pfet_03v3`, the 5 V and 6 V flavours) |
| 12 | Temperature | −40 °C to 125 °C | none | Kept | The grid the sibling blocks are measured on: five corners, −40 °C, 27 °C and 125 °C, three supplies. The first consumer's temperature points are still open in its bench plan |
| 13 | Area | 0.05 mm² | 0.035 mm² | Moved from 0.03 mm² target and 0.015 mm² stretch | [DR-0003](decision-records/DR-0003-reuse.md) §6: the comparator alone measures 0.0206 mm² at its pin (`gf180mcuC` layout), which is 69 % of the draft target and more than the whole draft stretch. Budget: comparator 0.0206, integration capacitors 0.0043, the rest an allowance of 0.025. **Open, not shown, on two paths:** (1) the 0.0083 mm² divider part of that allowance is not shown to fit (a 100:1 pair meeting DR-0002 §3's effective-area rule needs about 0.4 mm², 8x this row); (2) closing rows 3 and 4 at the low-`K` corner by sizing `C` for 100 counts at that corner (DR-0002 §6.1) grows the capacitor line by 1.6x to 2.1x (0.0069 mm² to 0.0088 mm²) and pushes the DR-0003 §6 total from 0.0499 mm² to 0.0525 mm²–0.0544 mm², past 0.05 mm² even before the divider. Row 13 and rows 3/4 cannot both close on that branch; the 0.05 mm² target stays open until issue #3 resolves both the divider and that coupling (by recording a decision on rows 3 and 4, re-opening row 13, or showing the area inside the uncomputed allowances). The 0.035 mm² stretch is not shown reachable: after the comparator, capacitors and divider allowance 0.0018 mm² is left for the amplifier, switches, bias and 15-bit counter, against 0.0167 mm² budgeted for them (DR-0003 §6) |

Two accuracy rows follow from row 4. Every accuracy figure in this repository is
labelled "after calibration" or "before calibration"; none is unqualified.

| # | Parameter | Value | Basis |
|---|---|---|---|
| 4a | Accuracy after calibration, near the range bottom | Worst case, as row 4. From the bottom of the range up to 100x the floor at the operating temperature (1 nA at 27 °C): reading valid to ± the floor, as an absolute current (± the 10 pA bound at 27 °C; the measured floor at 125 °C) | The floor adds to the reading. [DR-0002](decision-records/DR-0002-range-and-floor.md) §6. The quantization and drift of §6.1 add to this at the corner `K_r` (row 4 (c)) |
| 4b | Accuracy before calibration, at `vbias` = 1.0 V and the nominal 20 MHz clock | Over the full supply range: +62 % / −32 % of reading (R1, R2), +67 % / −34 % (R3). At a fixed nominal 3.3 V supply: +19 % / −15 % (R1, R2), +23 % / −18 % (R3). The positive side is the reading above the true current. **Open, not shown:** rests on uncomputed allowances (15 mV amplifier offset on all ranges; ±1 % ratio of the trip divider, for which no row yet exists; ±3 % divider ratio on R3; comparator offset outside 1.65 V at the supply extremes) | New row. [DR-0002](decision-records/DR-0002-range-and-floor.md) §6.3, computed as the exact worst case of `K_nom / K_actual − 1` (the reading is `K_nom / N`, so it is inverse in the swing and the capacitor, not a linear sum). Dominated by the trip voltage's supply dependence and the integration capacitor's process corners (10 %, the PDK's `mimcap_ss` and `mimcap_ff` sections). At another `vbias` the nominal `K_r` no longer applies: 1.1 V alone adds +18 % at nominal supply (reading high). **Open, not shown:** the swing factor uses the uncomputed 15 mV amplifier offset allowance (DR-0003 §4) and the comparator's 3.8 mV (3σ) offset recorded at 1.65 V only (165 mV from each supply extreme, DR-0003 §3), an uncomputed ±1 % ratio on the trip divider (1 % is 16.5 mV, 2.5 % of the swing; DR-0002 §6.3), and R3 uses an uncomputed ±3 % divider-ratio allowance (DR-0002 §6.3); the bound stays open until issue #3/#5 measures those terms |

## 2. Definitions

**Reading.** With an input current `I`, the block reports a count `N = K_r / I`,
where `K_r` is the charge the range `r` integrates per count. `K_r` is the product
of the integration capacitance, the ramp swing and the count clock, divided by the
current-divider ratio where one is used. The relation is inverse: more current,
fewer counts.

**In range.** An input current between the bottom and the top of the selected
range (row 2).

**Floor.** The equivalent input current of the block with zero input current: the
net parasitic current into the current-input node while a conversion is running,
with every clock running. It is reported as a current through the same calibration
as a reading.

**Below floor.** A reading that cannot be told from a zero-input reading. The
block raises `ovf` when no trip occurs before the counter saturates; that reading
is below floor and no count is reported as a current. The user must also treat a
count at or above the zero-input count for the same range and temperature as
below floor. A below-floor result is recorded as "below floor", never as a value.

**Accuracy after calibration.** The error of the current computed from a
reference reading and the unknown reading, both taken on the same range, at the
same supply, the same `vbias` and the same temperature.

## 3. Calibration

1. Connect an external reference current `I_ref` to `i_in`, with `vbias` at the
   potential the device under test needs. Choose `I_ref` between 1/10 and 1/2 of
   the top of the selected range and at least 100x the floor at the operating
   temperature.
2. Start a conversion and read `N_ref`.
3. Connect the unknown at the same `vbias`, supply and temperature, on the same
   range. Read `N`.
4. The current is `I = I_ref x N_ref / N` where the floor is negligible (at least
   100x below both currents, row 4). Where a zero-input count `N_0` exists (see
   the first bullet below), it is `I = I_ref x (1/N − 1/N_0) / (1/N_ref − 1/N_0)`.

The product of integration capacitance, ramp swing and clock cancels in the ratio,
which is what makes the accuracy in row 4 independent of process spread. Two
things do not cancel and are not removed by this procedure:

- **The floor** adds to every reading. Where the floor is above the counter's
  overflow level `K_r / 2^15` on the selected range (30.5 pA on R1; at 125 °C
  when the floor exceeds it, DR-0002 §2.5), a zero-input conversion trips with a
  finite count `N_0`, and `I = I_ref x (1/N − 1/N_0) / (1/N_ref − 1/N_0)` removes the floor's
  mean from both readings: with `N = K_r / (I + I_f)` and `N_0 = K_r / I_f`, `1/N − 1/N_0 = I / K_r` exactly, so the floor cancels in `N` and in `N_ref`. The earlier form `I_ref x N_ref x (1/N − 1/N_0)` removed it from `N` only and returned `I x I_ref / (I_ref + I_f)`, a scale error of −`I_f` / (`I_ref` + `I_f`) (−3.9 % at a 41 pA floor and a 1 nA reference). At 27 °C the floor bound (10 pA) is below that level on every range, a
  zero-input conversion overflows, no `N_0` exists, and the floor cannot be
  subtracted: it stays in the reading as the ± term of row 4a, and in the reference reading too (the condition on `I_ref` in row 4). What is left is
  the floor's own drift, which issue #5 measures.
- **Drift between the two readings** scales the result directly. A 1 % change of
  supply between the reference and the unknown reading moves the trip voltage by
  1 % (16.5 mV) and the ramp swing by 2.5 % ([DR-0002](decision-records/DR-0002-range-and-floor.md)
  §6.2), so the reference reading must be retaken after any supply, `vbias` or
  temperature change.

The reference current's own traceability is the user's. The block's accuracy
after calibration is stated relative to the reference current supplied to it.

## 4. Interface

The control and data interface is plain digital signals. The block has no serial
interface, no voltage-signal input and no reference generator. Its two analog
pins are the current input and the bias reference that sets its potential.

| Port | Direction | Type | Meaning |
|---|---|---|---|
| `i_in` | in (analog) | current | The measured current. It flows out of this pin into the device under test, at the `vbias` potential |
| `vbias` | in (analog) | voltage, high impedance (1 GΩ or more) | Defines the potential of `i_in` (row 7). It is a bias reference, not a measured signal |
| `vdd`, `vss` | power | 3.3 V ± 10 % | Supply |
| `clk` | in | digital | 20 MHz nominal (row 9) |
| `start` | in | digital | A rising edge begins a conversion; `range` is sampled at that edge |
| `range[1:0]` | in | digital | `00` R1, `01` R2, `10` R3; `11` is treated as R3 |
| `done` | out | digital | High when `count` and `ovf` are valid; they hold until the next `start` |
| `ovf` | out | digital | With `done`: the counter saturated before a trip, which happens when the input is below `K_r / 2^15`: 30.5 pA on R1, 3.05 nA on R2, 305 nA on R3 at nominal `K_r` (19.1 pA on R1 at the low-`K` corner, 14.8 pA at `vbias` = 1.1 V; DR-0002 §2.6). At the high-`K` corner the level rises, to 33.6 pA with `mimcap_ss` alone and to 44 pA to 49 pA over the supply range, so there a 32 pA input also overflows (`ovf` high). `count` must not be read as a current. `ovf` low does **not** mean the input is a value: an input under the bottom of the range but above that level (30.5 pA to 100 pA on R1 at nominal `K_r`; the lower edge moves with `K_r` as above) reports a count above 10,000 with `ovf` low, is out of range, and carries no accuracy claim. At 125 °C the floor can exceed the overflow level (DR-0002 §2.5), so a zero input may also read `ovf` low; the user's zero-input count decides (DR-0002 §2.6) |
| `count[14:0]` | out | digital | 15-bit unsigned count (row 10) |

An input above the top of the selected range gives fewer than 100 counts at
nominal `K_r` (fewer than about 62 at the low-`K` corner, about 49 at `vbias` = 1.1 V; DR-0002 §6.3). The
count is still reported; its accuracy after calibration is not specified.

That is 23 signal-level pads, two of them analog. A chip that integrates the
block needs those pads; the pad table is the integrator's.

## 5. Consumers

The requirement rows the first consumer imposes, read from
[`gf180-antifuse`](https://github.com/2AMLogic/gf180-antifuse) at
`c1c0dc18a73a976d4dd35f50f800a68e8dbc89ae` on 2026-12-06.

| Requirement | Consumer's value | This table | Verdict |
|---|---|---|---|
| Input node voltage | Bit-line read bias 1.0 V ± 10 % (0.9 V to 1.1 V): `spec/candidate3-read-bias-decision.md`, Regions I and II keep the same bias | Row 7: `vbias` 0.9 V to 1.1 V | Meets by construction: tie `vbias` to the read rail |
| Smallest current to resolve | Programmed read current at least 1.25 nA at every one of 45 corners (the chosen read-bias arrangement) | Row 4: ±5 % down to 1 nA at 27 °C (100 x 10 pA) | Meets at 27 °C, nominal supply and nominal `K_r` (row 4's supply-extreme condition (a) and low-`K` corner condition (c) are open: the budget is about 5.6 % on R1 at the low-`K` corner and 5.9 % on R2, against 4.7 % and 5.0 % at nominal `K_r`). At 125 °C it needs a floor under 12.5 pA; row 6 predicts 12 pA to 41 pA with the amplifier allowance, so it is not shown |
| Largest current | The consumer's decision table states minima only (up to 3.99 µA for a fallback arrangement). Its read current is access-device limited and does not depend on the filament resistance, and no maximum is stated there | Row 1: top of range 100 µA | Expected to meet. The maximum is not stated by the consumer |
| Sneak path | Unprogrammed-cell current `I_zero,f` at most 32 pA (3.2e-11 A) under the chosen read-bias arrangement `s3_vb_track`: `spec/candidate3-read-bias-decision.md`. That figure is the consumer's solver resolution floor, so leakage below it is unresolved there. (14 pA, `1.4e-11` in the same file, is the rejected `s0_placeholder` bias; `spec/architecture.md` states no sneak-current value.) | Rows 1 and 5 | Not met, and not attempted: 32 pA is below the 100 pA range bottom and 3.2x the 10 pA floor bound. At nominal `K_r` on R1 it reports a count above 10,000 with `ovf` low (32 pA is above the 30.5 pA overflow level, so it can be told from a zero-input reading, which overflows at 27 °C): out of range, carrying no accuracy claim, and not "below floor" in §2's sense. At the high-`K` corner (overflow level 33.6 pA to 49 pA, DR-0002 §2.6) it overflows: `ovf` goes high, so by §2 the reading is below floor, and it cannot be told from a zero input by `ovf` alone. Neither case reports a value. It still separates a programmed cell (at least 1.25 nA) from an unprogrammed one at every temperature |
| Pads | A site and pad assignments are reserved by the consumer's issue #779 (in progress); its standalone frame has 48 signal slots, all assigned | §4: 23 pads | Open on the consumer's side. This table fixes the count so the pad table can be planned |

No other consumer is named here as of 2026-12-06. The fleet's dependency map
(`repos.yml` in `2AMLogic/2am`, which `REUSE.md` cites) could not be read when
this was written, so the absence of a recorded edge is not claimed.

## 6. Disposition of the draft table

The draft stood in `README.md` from the first commit until this record. Each row
was tested against a calculation, device data or a sibling record.

| Draft row | Draft target | Draft stretch | Disposition | Tested against |
|---|---|---|---|---|
| Input current range | 100 pA to 100 µA | 10 pA to 1 mA | Target kept; stretch dropped | Calculation ([DR-0002](decision-records/DR-0002-range-and-floor.md) §3, §4) and the consumer's currents |
| Selectable ranges | at most 3 | none | Kept | Calculation: 6 decades need three 100:1 ranges |
| Quantization | 2 % | 1 % | Target tightened to 1 % at nominal `K_r` (corner `K_r` open) | Calculation: count is inverse in current ([DR-0002](decision-records/DR-0002-range-and-floor.md) §4) |
| Accuracy after calibration | ±5 %, all PVT | ±2 % | Kept, conditions added (supply extremes, R3 and low-`K` corner open) | Budget in [DR-0002](decision-records/DR-0002-range-and-floor.md) §6 |
| Zero-input floor, 27 °C | 50 pA | 10 pA | Moved to 10 pA / 1 pA | Device data ([DR-0002](decision-records/DR-0002-range-and-floor.md) §2) |
| Floor at 125 °C | reported, no bound | none | Kept, prediction added | Device data and a stated physics estimate |
| Input node voltage change | 50 mV | 20 mV | Kept, definition made exact (R3 open) | Calculation; the draft's own baseline cannot meet it ([DR-0001](decision-records/DR-0001-topology.md) §2, [DR-0002](decision-records/DR-0002-range-and-floor.md) §5) |
| Conversion time | 20 ms | 2 ms | Kept, widened to overflow | Calculation against clock and counter |
| Clock | 20 MHz | none | Kept | Calculation against capacitor area |
| Counter width | 24 bits | none | Moved to 15 bits | Calculation: 20 ms x 20 MHz is 400,000 counts |
| Supply | 3.3 V ± 10 % | none | Kept | Sibling records |
| Temperature | −40 °C to 125 °C | none | Kept | Sibling records |
| Area | 0.03 mm² | 0.015 mm² | Moved to 0.05 mm² / 0.035 mm² | Sibling record: comparator 0.0206 mm² |

The draft's floor bound and range bottom were 2x apart, which left a reading at
the range bottom accurate only to ±50 %. Row 4a now says what a reading near the
bottom is worth.

## 7. Decision records

| Record | Subject |
|---|---|
| [DR-0001 Topology](decision-records/DR-0001-topology.md) | Virtual-ground integrating ADC against a capacitor at the input node and against a current-controlled oscillator |
| [DR-0002 Range and floor](decision-records/DR-0002-range-and-floor.md) | Switch leakage data, floor bounds, ranges, counter, error budgets |
| [DR-0003 Reuse](decision-records/DR-0003-reuse.md) | Comparator by pinned reference, integrating amplifier designed here, what #3 must pin |

## Ratification

This record's PR is ratified when both reviewer keys (EE and market), neither an
author of the PR or of the design, approve its current head and the PR merges
through `.loom/scripts/merge-pr.sh`. The status line at the top of this file is
set to RATIFIED in that PR before reviews are requested. A new push starts the
reviews again.
