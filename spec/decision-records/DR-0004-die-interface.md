# DR-0004: Die interface

- **Status**: proposed
- **Date**: 2026-12-07
- **Decided by**: Builder agent, issue #12, under the operator's ruling of
  2026-12-06 on that issue (option a: keep the block's boundary and define
  only its current-input and frequency-output pins as the interface).
- **Related**: [DR-0001](DR-0001-topology.md) (the conversion the output pin
  exposes, and the current direction at the input pin), [DR-0002](DR-0002-range-and-floor.md)
  (every range, floor, count and timing figure quoted here),
  [DR-0003](DR-0003-reuse.md) (the counter and the interface the block
  already fixes), [`spec/target-spec.md`](../target-spec.md) §2 (reading,
  floor, below floor), §3 (calibration), §4 (port list), §5 (the first
  consumer's rows). Die level: `2AMLogic/gf180-ws-run3` #17 (the shared
  instruments) and #7 (the frame format), both closed on 2026-12-07.
- **Read at**: this block's records in PR #10 (partial ratification: Rows 1 and
  2 for R1/R2 and Rows 8–12 RATIFIED; R3 and Rows 3, 4, 4a, 4b, 5, 6, 7 and 13
  DRAFT; §2 and §3 re-issued from the earlier `2f9d50e` read per the re-issue
  clause below). Each user's record at the head named in §3. If PR #10's range,
  floor or counter rows change again, §2 and §3 are re-issued before this record
  is ratified.

## Context

Operator direction (issue #12, original report): on the Run 3 die this
converter is one shared instrument, used by the antifuse (breakdown and
resistance), cryo-char (leakage) and rf-char (CBCM and detector) experiments.
The report asked for an input mux, a range check against every user, and
readout through the shared frequency counter and serial bus. The operator
ruled option (a): the block's boundary stands, and its interface is two pins.
The mux, the counter and the serial readout belong to the die
(`gf180-ws-run3#17`: one instance of this converter, muxed, read through the
shared counter), so what this repo owes the die is a statement of the two
pins and of which user's currents the block can carry.

Nothing here is measured. Every figure for the block is a design-to bound or
DRAFT candidate from PR #10's records; issues #3 and #5 to #7 measure the design
against them.

## 1. Decision

1. The block's interface to the die is two pins: `i_in`, the current input,
   and `f_out`, the frequency output the die's counter reads (§2). The
   control ports of [`target-spec.md`](../target-spec.md) §4 are unchanged
   and are not part of this statement.
2. For every Run 3 user, the expected current is compared with the block's
   range and floor (§3). A current the block cannot carry is recorded as
   **not covered**; a current under its floor as **below floor**; neither is
   given as a reading. No bound is relaxed to cover a user.
3. The input mux onto the guarded measurement bus, the shared counter and
   the serial readout live at die level and are out of this repository (§4).

## 2. The pins

### 2.1 `i_in`: current input

The block's one current input ([`target-spec.md`](../target-spec.md) §4).
**Polarity:** the measured current leaves the pin and flows through the
structure under test to ground. The block supplies that current through its
integrator and holds the pin at the potential of its `vbias` port. A
structure that drives current *into* the pin is not measured: it gives a
falling ramp and is outside this specification ([DR-0001](DR-0001-topology.md)
§3).

Guaranteed at the pin (design-to bounds, [`target-spec.md`](../target-spec.md)
row numbers):

| Property | Guarantee | Row |
|---|---|---|
| Potential | Candidate (DRAFT): within 50 mV of `vbias`, which is 0.9 V to 1.1 V, nominal 1.0 V. Derived for R1 and R2 steady-state only (17.7 mV at the top of a range); transient comparator kickback, reset-switch injection and DRAFT R3 are uncomputed | 7 (DRAFT) |
| Current range | **RATIFIED:** 100 pA to 1 µA in two 100:1 direct-integrator ranges: R1 100 pA to 10 nA, R2 10 nA to 1 µA. **DRAFT:** R3 1 µA to 100 µA (needs a 100:1 divider not shown to fit the area; every guarantee above 1 µA is DRAFT) | 1, 2 (R1/R2 RATIFIED; R3 DRAFT), 13 (DRAFT) |
| Zero-input floor | Candidate (DRAFT): `≤ 10 pA` at 27 °C, with comparator kickback an open term outside its leakage margin; at 125 °C `≤ 50 pA` total (`≤ 10 pA` extracted-sim gate), predicted `2.5 pA to 32 pA` (`3.5–33 pA` at larger NMOS areas) with the tightened `≤ 1 pA` amplifier allowance | 5, 6 (DRAFT) |
| Below floor | `K_r / 2^15` estimates the overflow threshold on the effective integrating current (input plus leakage and offset currents). The sampled decision in §2.2 determines overflow. An overflow is below floor and never a value. The zero-input count is measured separately. A reading at or above the zero-input count for the same range, temperature and ADC clock frequency is below floor too | 5 (DRAFT), 10 (RATIFIED), [DR-0002](DR-0002-range-and-floor.md) §2.6 |
| Accuracy | Candidate (DRAFT): after calibration against the external reference current, ±5 % of reading, worst case, for an input and reference each at least 100x the floor at the operating temperature (1 nA at 27 °C; up to 5 nA at the 50 pA 125 °C candidate), supported by the hand budget on R1 at nominal supply, nominal `K_r` and 27 °C only (`4.7 %` on R1, `5.0 %` on R2, `5.1 %` linear noise). Between the range bottom and 100x the floor, after calibration against the external reference current the reading is valid to ± the floor. Before calibration, at `vbias` = 1.0 V and the nominal clock, `+62 % / −32 %` of reading over the supply range on R1 and R2 | 4, 4a, 4b (DRAFT) |
| Time | Counting time (`N` over the count clock) in range at nominal `K_r` and 20 MHz: 50 µs–5 ms on R1, 5 µs–0.5 ms on R2 (longer at high `K_r`: 16,110 counts is 8.055 ms on R1); the R2 integrator is released three `clk` periods longer (§2.2). **RATIFIED:** `start` to `done` is never more than 20 ms, overflow included (`16.55 ms` max overflow at Row 9's `19.8 MHz` minimum clock) | 8, 9 (RATIFIED) |

Not guaranteed at the pin:

- Anything a pad, ESD structure, package or board adds. The floor is a bound
  on the block alone (row 5, [DR-0002](DR-0002-range-and-floor.md) §2.4).
- Anything the path in front of the pin adds. A mux, switch matrix or
  guarded bus between the structure and `i_in` contributes its own leakage
  and loading to every reading; the floor at the structure is the block's
  floor plus the path's, and no figure here includes the path.
- A potential outside 0.9 V to 1.1 V. A structure that has to be measured
  with one terminal at 3.3 V cannot be measured through this pin.
- A current into the pin, or a current above 1 µA until R3 is shown.
- R3's input-node voltage: on R3, 99 % of the current enters the divider,
  and what holds the pin within 50 mV of `vbias` there is not derived
  ([DR-0002](DR-0002-range-and-floor.md) §5).

### 2.2 `f_out`: frequency output

The pin the die's shared frequency counter reads (`gf180-ws-run3#17`). It
carries **one pulse per count clock of a conversion**: the count clocks the
block's counter counts ([DR-0002](DR-0002-range-and-floor.md) §4), passed to
the pin through the final count clock (**Completion** below). It is a plain
digital signal, like the rest of [`target-spec.md`](../target-spec.md) §4.

Guaranteed at the pin (design-to bounds, [`target-spec.md`](../target-spec.md)
row numbers). This section is the one normative statement of the pin;
[`target-spec.md`](../target-spec.md) §4 summarises it and cites it:

| Property | Guarantee | Row |
|---|---|---|
| Pulses per conversion | On a completed conversion with `ovf` low, pulses equal `count` (on overflow the pin carries 32,768 while `count` holds 32,767). The ideal unsaturated count is `N_ideal = K_r / I_eff`, with effective input current as defined in [target-spec §2](../target-spec.md#2-definitions). At nominal `K_r`, the model gives 100 to 10,000 counts for effective currents in the selected range (floor `61`–`62` at the low-`K` corner at `vbias` = 1.0 V, floor `48` at `vbias` = 1.1 V, `19.8–20 MHz`) | 2 (RATIFIED R1/R2), 3, 4 (DRAFT), 10 (RATIFIED) |
| Pulse rate | **RATIFIED:** the count clock, `20 MHz ± 1 %` (`19.8 MHz` to `20.2 MHz`) supplied by the user and divided by 10 on R1: `2 MHz ± 1 %` on R1, `20 MHz ± 1 %` on R2 (and DRAFT R3). Not a function of `I` | 9 (RATIFIED) |
| Duration | Three different times. **Counting time** is `N` over the count clock: nominally 50 µs to 5 ms on R1, 5 µs to 0.5 ms on R2 in range at nominal `K_r` and 20 MHz (not a maximum: at high `K_r` Row 10's 16,110 counts is 8.055 ms on R1). **Integrator release to `done`** equals the counting time on R1 and is three `clk` periods longer on R2 (`R2_HEADSTART` = 3, `rtl/current_adc_ctrl.sv:46` and `:189`); with `ovf` low the comparator trips before `done` (with `ovf` high it need not trip at all). The last rising edge and the trailing high phase are stated under **Completion** below. An uninterrupted overflow stops at 32,768 pulses: counting time `16.38 ms` nominal / `16.55 ms` at `19.8 MHz` on R1, `1.64 ms` / `1.65 ms` on R2 (32,771 `clk` periods from release to `done`). **`start` to `done`** also includes the reset phase; **RATIFIED:** it is never longer than 20 ms under Row 9's clock tolerance | 8, 9, 10 (RATIFIED) |
| Below floor | The controller samples the synchronized comparator output (`comp_sync_q`) on each count decision. A trip accepted on any of the first 32,767 count clocks latches that count with `ovf` low. If the conversion reaches the 32,768th count clock, saturation takes priority even if the trip is sampled on that clock. The pin emits pulse 32,768, the parallel count holds 32,767 and `ovf` goes high. This is below floor, never a value (`rtl/current_adc_ctrl.sv`, `ST_INTEGRATE`, both ranges). The levels are **ideal estimates on the effective integrating current** (input plus leakage and offset currents), `K_r / 2^15`: `30.5 pA` on R1, `3.05 nA` on R2 (`305 nA` on DRAFT R3) at nominal `K_r`; **`19.1 pA`** on R1 at the low-`K` corner (`vbias` = 1.0 V), **`14.8 pA`** at `vbias` = 1.1 V (high-`K`: `33.6 pA` to `49 pA`). An input under them can still trip with `ovf` low, so the zero-input count is a separate floor test (§2.1). Ideally, an effective current between that level and `K_r / 10^4` (`30.5 pA` to `100 pA` on R1 at nominal `K_r`) gives more than 10,000 pulses with no overflow. The input is lower than the effective current by the leakage and offset, so an input under the range bottom can also give 10,000 pulses or fewer. An input under the range bottom is out of range and carries no claim, whatever its count | 5 (DRAFT), 10 (RATIFIED), [DR-0002](DR-0002-range-and-floor.md) §2.6 |

**R1 overflow timing.** The 16.384 MHz figure in DR-0002 §1 item 4 and §4
accounts for the `32,768 × 10` input clocks spent counting. From the accepted
`start` to `done`, the default controller takes another 16 clocks for reset,
or 327,696 clocks total. Fitting that interval in 20 ms requires at least
16.3848 MHz. At Row 9's 19.8 MHz minimum it takes 16.5503 ms.
[DR-0002 §4](DR-0002-range-and-floor.md#4-ranges-counter-and-timing),
[controller RTL](../../rtl/current_adc_ctrl.sv).

**Completion.** On R1 the final pulse falls on the clock edge that sets `done`.
On R2 the final pulse rises on that edge and falls on the following falling edge
of `clk` (25 ns later at 20 MHz and 50 % duty). The receiver must pass that
whole pulse and allow time for its counter to register it.

The current from a pulse count is stated after calibration against the
external reference current, by the rule of
[`target-spec.md`](../target-spec.md) §3, which governs. `N`, `N_ref` and any
zero-input count `N_0` used with them are taken on the same range, supply,
`vbias`, temperature and ADC clock frequency. `K_r` scales with that frequency,
so two clocks inside Row 9's tolerance are not enough: retake the calibration
when the clock changes. Where the floor is
negligible (at least 100x below both currents) it is `I = I_ref x N_ref / N`.
Where a zero-input count `N_0` exists it is
`I = I_ref x (1/N − 1/N_0) / (1/N_ref − 1/N_0)`. The below-floor decision of
[`target-spec.md`](../target-spec.md) §2 applies first: a count at or above `N_0`
is not a value. The accuracy target for that reading is Row 4's, which is
**DRAFT** and not demonstrated: after calibration against the external reference
current, ±5 % of reading, worst case, under the conditions stated in §2.1.

For a worked example, take three separately framed bursts on R1 at the same
supply, `vbias`, temperature and ADC clock frequency. Suppose zero input gives `N_0 = 32,320` and a
5 nA external reference gives `N_ref = 320`. In the model those counts imply a
50 pA floor, so the reference meets the 100x condition. Applying the zero-input
formula to `N = 10,100` gives 110 pA, within R1's 100 pA to 10 nA range.
At `N = 12,928` the same calculation gives 75 pA, outside R1. Both bursts
exceed 10,000 pulses. A burst of 32,768 or a count at or above this `N_0`
is rejected before calibration. The 110 pA example is in DRAFT Row 4a's
near-floor regime. These are example counts and establish no measured accuracy.

Not guaranteed at the pin:

- **A free-running rate.** A conversion begins at the block's `start` and
  PR #10's records fix nothing about the interval between
  conversions. The pin does not oscillate at a rate set by `I`. A pulse
  count is a reading only over the gate described under **A gate** below; how
  the die's counter is gated is die wiring (`gf180-ws-run3#17`), not this record.
- **Floor bench scope.** The `f_out` driver switches at the count clock
  (`2 MHz` R1, `20 MHz` R2) inside the block, on the rail the integrating node
  shares. Its effect on the floor is **not yet measured**. The floor benches
  (target-spec Rows 5 and 6) cover the internal `2 MHz` count-clock strobe on R1,
  at schematic level (`sim/floor/`) and extracted (`sim/pex/`, `comparison.json`
  `row6_gate`: at most 0.519 pA at 125 °C, 15 units at one `vbias`). Neither has
  an `f_out` driver or load (`current_adc_macro` has no `f_out` port), R2 is off
  so `20 MHz` is not covered, and the supply is an ideal source with no series
  impedance, so they cannot show a shared-rail aggressor. Issue #5 closed with
  the macro benches. DRAFT Rows 5 and 6 still require a zero-input check with
  the output driver switching into a specified load on both ranges, including
  coupling through the shared supply.
- **An exact `N = K_r / I`.** With `ovf = 0`, pulses equal `count` (on overflow the pin
  carries 32,768 and `count` holds 32,767), but `count` carries a
  signed offset against the trip time: in `sim/mixed-check/` (225 units) it
  reads 0.208 to 1.192 counts above `t_trip / T_count` on R1 and 0.007 to 0.996
  below it on R2 (at most 1.7 % of reading, at the top of R1). The comparator's strobe,
  offset and delay are not in that run, and the data are not corrected for the offset.
  The run's record, `sim/mixed-check/reports/20261208-122108-0dd3233b/`, was produced
  by the bench as committed at `48a3910`, not by the bench at the current head.
- **A load or edge rate.** The `20 MHz ± 1 %` and `2 MHz ± 1 %` rates are at
  the block boundary, before any pad, ESD structure, package or board (the
  disclaimer §2.1 gives `i_in`); no load or edge-rate figure is stated, and none is assumed with a source (an allowance is open).
- **Range validity from the burst length alone.** Once the reader has isolated
  one completed conversion, a lossless counter at least 16 bits wide identifies
  saturation from 32,768 pulses alone. A 15-bit pulse accumulator would wrap
  to zero. For 1 to 32,767 pulses, the reader still needs the selected range,
  calibration at the operating point and the zero-input check above. Row 10's
  calculated 16,271 pulses and the 16,479 in `DR-0002-calc.py` (with the
  DRAFT 0.77 pF and 15 mV comparator-offset terms) illustrate why 10,000 is
  only a nominal range-bottom count. The 100 pA corner results are extrapolated
  in all 45 cases.
- **A gate.** A reading needs a gate that includes every pulse of exactly one
  completed conversion and no pulse of any other, completed or abandoned. Four
  R2 conversions of 8,192 counts each, all with `ovf = 0`, sum in one gate to
  32,768, the same as one overflow. A `start` during a conversion abandons it
  while `done` stays low. The reader must control or observe every
  `start`, including restarts, or receive an equivalent conversion gate. On a
  restart it discards the abandoned burst. The restart cuts short an R1 high phase in
  progress; on R2, if the pulse gate is already open (not during reset or the
  head start), one more pulse rises on the `clk` edge that samples that `start`
  (a runt if the restart also selects R1; `rtl/current_adc_ctrl.sv:93-107`). So
  the reader takes its opening baseline after its own priming, after every
  earlier pulse has reached that baseline and before the first count pulse, and
  it stays open until the last pulse has been accumulated, not merely until
  `done`: on R2 the last pulse rises on the `clk` edge that sets `done`, and at
  the pinned die counter (two synchronizer stages, then the adder, on the same
  `clk`) RTL scheduling puts it in the count on the third `CLK` edge after that one.
  That edge number is RTL timing, not a physical bound: the die's integrated SDC
  places the pin's clock in an asynchronous clock group, so the physical gate
  margin is part of the open die-side verification. `start` and
  `done` are not on the two-pin die interface (§1), so no pin of it provides the
  gate. At the pinned die revision, the reader can issue ADC starts and read
  completion through the [ADC control and status registers](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/current_adc_aux_regs.sv#L8-L18).
  The [counter gate](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/freq_counter.sv#L9-L33)
  has its own START and DONE. Both peripherals share the
  [auxiliary SPI bridge](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/spi_reg_bridge.sv#L6-L35).
  A 16-bit frame at `SCLK ≤ CLK/8` takes at least 128 die clocks. The
  [ADC reset phase](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/current_adc_aux_regs.sv#L21-L22)
  lasts only 16. A counter START sent after an ADC restart can miss early
  pulses on R2, and a busy counter ignores START altogether.

  For each reading, wait until both peripherals are idle. Select channel 3
  and program a window long enough for the delay to the ADC START (including
  the SPI frame and any host delay), the longest conversion on the selected
  range and the final pulse to reach the accumulator. Start the counter first.
  Use the next SPI write to start the ADC. By the time it commits, the
  counter has completed its three-clock priming interval.
  Issue no further starts until both have finished. Read the latched counter
  result only after counter DONE and with the whole conversion inside the gate.

  On an unexpected restart, discard the affected window and the unframed
  replacement conversion, even if the total looks valid. Wait for both the ADC
  and the counter to finish, arm a new window with the ADC idle, then start a
  fresh conversion. Retaining the replacement burst requires a demonstrated
  way to isolate it. That capability, physical gate margins and a Row 9 clock
  connection on the die are open.

  **SPI regression example** (pinned die RTL, 25 MHz, digital comparator).
  Set channel 3 and a 38,000-clock window for R2. Use 16-bit frames at
  `CLK/8` with eight idle die clocks between frames. Start the counter, then
  R1. Begin the R2 START frame on the 37th R1 rising pulse and immediately
  follow it with counter START. With no comparator trip, the busy window
  returns 32,817 edges (49 abandoned plus 32,768). Discard it. After both
  DONEs, start the counter and then R2. Read COUNT0 through COUNT3 after
  completion. Expect 32,768 for no trip and, in a separate fresh window,
  300 for a comparator output driven high 1 ns after pulse 297.

  The block-side count and pin have RTL and a bench
  ([controller](../../rtl/current_adc_ctrl.sv), [cocotb tests](../../tb/test_current_adc_ctrl.py)).
  The [controller bench record](../../tb/reports/20261230-030203-df35f09e/record.md)
  reports six passing tests and 36 mutants killed. Only the sampled-overflow
  boundary test caught mutant 36, which gave a coincident R1 trip priority
  over saturation. The bench drives the comparator output digitally. The analog trip path is built and
  simulated: `sim/transfer/` (225 corners, schematic, superseded by DR-0007),
  whose trip times `sim/mixed-check/` feeds into the counter, and an extracted
  run (225 units; trip times compared in 180; all 45 100 pA units outside the
  run window; `sim/pex/README.md`, "Transfer grid";
  trip times −0.006 % to +0.16 % against schematic). There is no silicon run,
  and the 100 pA end of R1 is extrapolated. The record stays proposed because it
  is unratified and the die-side gate, pulse-width and clock-rate items are open.
- **Behaviour on R3.** `range[1:0]` = `10` (and `11`) selects DRAFT R3; the pin's
  behaviour there is not specified.
- **A prescaled pin.** At the block boundary each pulse of an uninterrupted conversion
  is one high phase of the count clock, not one `clk` high phase on both ranges: on R1 five `clk` periods
  high (about 247 ns at `20.2 MHz`; the count clock is `clk` divided by 10), on R2
  one `clk` high phase, so the width is the user's `clk` high phase (24.75 ns at
  `20.2 MHz` only at 50 % `clk` duty; `rtl/current_adc_ctrl.sv:93-107`). No
  minimum high or low time at a receiver load is specified. The clock has no
  duty-cycle bound and the load and edge-rate allowances are open. The widths
  above describe ideal RTL timing. The reader must count
  every pulse, up to `20.2 MHz` on R2. At a pinned commit `gf180-ws-run3` routes
  `f_out` to channel 3 of its shared counter
  ([`chip_core.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/chip_core.sv#L263-L273)),
  where each input edge clocks a Johnson counter whose state crosses into the
  25 MHz `CLK` domain
  ([`freq_counter.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/freq_counter.sv#L117-L129)).
  In STA, `adc_fout` is constrained at 40 ns (25 MHz) by the integrated [`chip_top.sdc`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/librelane/chip_top.sdc#L84-L88); the 4 ns (250 MHz) input clock belongs to the standalone counter run ([`freq_counter.sdc`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/librelane/freq_counter.sdc#L12-L18)). That is RTL,
  not silicon; the physical minimum pulse width and the gate timing still need
  their own evidence. A prescaler divides the count and coarsens the
  step beyond Row 3's 1-count resolution, so it is not permitted.
- **Alignment to the die's `CLK`.** Row 9 specifies the ADC input clock at
  `20 MHz ± 1 %`. In the pinned die, [`chip_core.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/chip_core.sv#L633-L634)
  feeds 25 MHz to both the ADC and the counter. The wrapper passes that clock
  straight to the ADC controller, so the pin runs at 2.5 MHz on R1 and 25 MHz
  on R2. At fixed capacitance, swing and effective current, the faster clock
  multiplies `K_r` and the ideal unsaturated count by 1.25. Quantisation and
  saturation limit the reported count. A die compatibility claim requires a
  Row 9 clock at the ADC and verification on both ranges, including the final
  pulse, gate margins and high and low times at the specified receiver load.
- **`K_r`.** It moves with process, supply and `vbias`. Before calibration a
  count converted with nominal `K_r` reads `+62 % / −32 %` of the true
  current over the supply range on R1 and R2 (Row 4b, DRAFT).
- **Anything on R3.** Every figure above 1 µA is DRAFT / not shown (Rows 1, 4, 7).

## 3. Each Run 3 user's current against this block

Read against this block's PR #10 partial-ratification records. "Covered" means
the block's design-to bounds admit the current; it does not mean a reading has
been taken.

| User, measurement | Source record (head) | Expected current | Against this block | Verdict |
|---|---|---|---|---|
| Antifuse: breakdown | `gf180-antifuse` `spec/run3-bench-plan.md` §2, §3 and the V2, V3 rows of §12 (`d65515c`) | Forced by the bench's ramp source with current readback at the PL pads, 8 V to 16 V tier (OPEN-B1). Detection current `I_det` has no number (OPEN-B5). Post-breakdown filament current: 0.81 mA in the hold (1 Ω filament), 2.06 mA inrush peak, passive ceiling 1.8 mA at 9.85 V over 5,476 Ω | 0.81 mA to 2.06 mA is 8x to 21x the 100 µA top of DRAFT R3 (and 810x to 2,060x the ratified 1 µA top of R2). The pad bias, 9.5 V to 10 V, is outside `vbias` (0.9 V to 1.1 V) and the 3.3 V ± 10 % supply (Row 11) | **Not covered.** The antifuse plan measures breakdown with its own source; it asks no on-die converter to carry it |
| Antifuse: resistance (programmed and unprogrammed read) | [`s3_vb_track` programmed-current sweep](https://github.com/2AMLogic/gf180-antifuse/blob/d65515c67ec777b6f63b739c584cf3a55f5c9ba8/sim/cell-breakdown-model/records/20261014-104105-9220086.md#L51-L100), [read-bias decision](https://github.com/2AMLogic/gf180-antifuse/blob/c1c0dc18a73a976d4dd35f50f800a68e8dbc89ae/spec/candidate3-read-bias-decision.md#L56-L63) | The minimum of the 45 programmed corner minima is 1.25 nA at −40 °C, slow-slow and 0.9 V. The consumer's unprogrammed model gives a 32 pA solver resolution floor (`32 × 1 pA`). | Of the 45 programmed corner minima, two fall in R1, 31 in R2 and 12 above 1 µA. At 27 °C all 15 exceed R1's 10 nA ceiling. At that temperature and 1.0 V, the typical minimum is 406 nA (R2) and the fast-fast minimum is 1.290 µA (above ratified coverage). The 39× ratio compares the modeled 1.25 nA minimum with the 32 pA resolution floor. The physical leakage ceiling and separation across temperature are unverified | **Range coverage varies by corner.** Use R1 or R2 for programmed currents in their respective bands (Row 1). DRAFT accuracy and floor require evidence on the selected range and calibration per §3 of the target spec. The unprogrammed case has no verified current or floor classification |
| Antifuse calibration rungs | [bench plan §13](https://github.com/2AMLogic/gf180-antifuse/blob/d65515c67ec777b6f63b739c584cf3a55f5c9ba8/spec/run3-bench-plan.md#L438-L439) and [extracted rung resistances](https://github.com/2AMLogic/gf180-antifuse/blob/d65515c67ec777b6f63b739c584cf3a55f5c9ba8/sim/run3-test-path/records/20261206-001519-d7fa70c.md#L251-L259) | At the typical corner (27 °C, 3.30 V supply, 1.0 V forced), the extracted total path resistances for rungs 1–3 are 5,363 Ω, 11,503 Ω and 103,287 Ω. The source supplies `I_f = V_f / R_k`, about 186.5 µA, 86.9 µA and 9.68 µA respectively | All three currents exceed the ratified R2 ceiling of 1 µA | **Outside ratified coverage.** |
| Cryo-char: leakage (FET drain, gate and body; isolated FET; area-diode I–V) | `gf180-cryo-char` `spec/selection-readout.md`, `spec/0001-characterization-targets.md` T4, `spec/reference-minima.txt` (`eee9993`) | The smallest nonzero FET and diode DC reading in the reference archive is 10 fA. The aggregate switch loading target is 5 fA. Modeled background examples at FF/125 °C are 42.28 pA from a single switch with a 3.3 V far terminal and 107.45 pA from a pad clamp at 3.6 V | The 10 fA signal is below R1's 100 pA minimum. The 30.5–100 pA band describes nominal `K_r` on R1. For example, if the effective integrating current is 42.28 pA, the nominal model predicts a trip before saturation. At the high-`K_r` corner with an estimated 49 pA threshold, the same effective current gives about 38,000 ideal count periods and the counter saturates first (§2.2). A background above 100 pA can put the combined input in range while the 10 fA signal remains unresolved | **Outside the supported range** at every temperature. For an actual conversion, report **below floor** only when the sampled overflow or the same-condition zero-input count establishes it (§2.1). The 10 pA DRAFT floor candidate is an upper bound and cannot establish that classification |
| rf-char: CBCM | `gf180-rf-char` PR #5 [`spec/structure-map.md`](https://github.com/2AMLogic/gf180-rf-char/blob/822999b2fd7e395d687b2407236dfc6763519d9f/spec/structure-map.md#L36-L41) (proposed) | `ΔI = I_DUT − I_REF = ΔC · V_DD · f_CBCM` at `V_DD` = 3.3 V. The reported difference spans 0.64 µA to 96 µA at 10 MHz, or about 100 nA to 15 µA when scaled to `/16` of the 25 MHz die clock | The ADC converts each branch separately before subtraction. A 100 nA difference, for example, can come from 1.2 µA and 1.1 µA, both above R2. The 3.3 V model does not establish either branch current with `i_in` held at the selected `vbias` (0.9 V to 1.1 V) | **Coverage open.** Recharacterise both branch currents at `vbias`. Each must be within its selected, supported range and pass the floor check. Calibrate each conversion against the ADC's external reference at the same conditions (§3 of the target spec), then subtract the resulting currents |
| rf-char: detector (`RF-SUB` victim) | Same record, `RF-SUB` row (`822999b`) | The victim power detector delivers "a DC voltage/current on the guarded bus". Its transfer curve and sensitivity are that repo's issue #3, marked proposed. No current range is stated | No range to compare | **Not covered:** no expected range in the user's record, so no claim. The same record's plan to screen its gate-oxide and MIM arrays through this block "where the guarded pad bus leaks above the signal" has no stated range either (its selector leakage floor is a #3 item) |

Notes on §3:

- The rf-char record cites this block at `5c56cd0`, the draft table (50 pA
  floor, 0.03 mm² area). That is superseded by PR #10's rows (10 pA DRAFT floor
  candidate, 0.05 mm² DRAFT area candidate); the CBCM row here uses PR #10's
  partial-ratification records.
- The one cryo-char current inside the block's range is the ring-oscillator
  supply current, 1 µA assumed (a design assumption in
  `spec/selection-readout.md`). It is a supply reading on the ring rail, not
  a leakage measurement, and it sits at the R2/R3 boundary with R3 open.
- The antifuse bench plan's extracted model reports a test-path floor of up to
  11 pA at 27 °C and 3.1 nA at 125 °C at 1.0 V (`spec/run3-bench-plan.md` §13).
  The die path in front of `i_in` contributes its own floor (§2.1).

## 4. What lives at die level

The input mux onto the guarded measurement bus, the shared frequency counter
and the serial readout (frame format `gf180-ws-run3#7`: SPI mode 0, a
16-edge frame of a command byte and a data byte) live at die level in
`gf180-ws-run3` (`#17`) and are out of this repository.

Nothing in this record specifies them. A reading taken through them carries
their leakage, their loading and their counter's limits, none of which is in
a figure here.

## 5. What this record does not decide

- **A rate-proportional output.** `f_out` is a count per conversion, not a
  free-running frequency. An output whose rate is set by `I` would need one
  pulse per conversion with a bound on the restart interval and a revised
  [DR-0002](DR-0002-range-and-floor.md) §6.1 budget to cover it: a change to
  rows 4, 8 and 10, to be made by its own record if the die needs it.
- **The port table.** `f_out` is not in [`target-spec.md`](../target-spec.md)
  §4 in PR #10, which lists a parallel count with `done` and `ovf`. This
  record is the pin's definition; the row is added to §4 once PR #10 is on
  `main`. With it the port list is 24 signals, two of them analog, and the
  pad table stays the integrator's. The 24 counts listed signal ports,
  not bond pads: [DR-0005](DR-0005-ctrl-ports.md) (proposed) adds `rst_n`, which
  takes no bond pad, and `busy`, whose bonding is not decided (bonding it adds one
  pad; 25 only if all 24 listed signals are bonded too).
- **The die's gate and clock.** How the shared counter is gated over a
  conversion, and where the block's 20 MHz count clock comes from on a die
  whose `CLK` is 25 MHz, are for `gf180-ws-run3`.

## Spec lines affected

[`target-spec.md`](../target-spec.md) §2 defines the ideal and reported counts.
§3 specifies the common clock frequency for calibration and zero-input checks.
§4 lists the proposed `f_out` port, explains saturation and counts the signal
ports. §5 applies the range and floor rules to the consumer and distinguishes
ports from bond pads. Row 8's basis
and §7 identify the timing endpoints, §7 compares the readouts, and §8 lists
the supporting records. The target values and their ratification status stand.
