# DR-0001: Topology

- **Status**: RATIFIED (partial — direct-integrator virtual-ground topology for
  R1 and R2 RATIFIED; R3 100:1 divider and Rows 3, 5 and 7 remain DRAFT, with
  [`spec/target-spec.md`](../target-spec.md))
- **Date**: 2026-12-06
- **Decided by**: Builder agent, issue #2. Ratified with the target table by the
  PR that carries both.
- **Related**: [DR-0002](DR-0002-range-and-floor.md) (floor, ranges, budgets),
  [DR-0003](DR-0003-reuse.md) (which blocks are taken from siblings),
  [`spec/target-spec.md`](../target-spec.md) rows 1, 5 and 7.

## Context

The issue names a baseline: a current charging a capacitor, with a counter
stopped by a comparator. It asks for the choice to be recorded against at least
one alternative. Two rows decide the question before any preference is weighed:

- **Row 7, the input condition.** The input node must stay within 50 mV of a
  fixed potential across the whole current range, because the device under test
  is biased through it. The first consumer's cell is a subthreshold-class
  conductor read at 1.0 V; a reading taken while its bit line moves is not a
  current at a bias.
- **Row 5, the floor.** The floor is the leakage of whatever sits on the
  current-input node, so the topology decides which devices that is.

## 1. Decision

The baseline is kept, with one refinement: **the current charges the capacitor
through an amplifier's virtual ground.** The amplifier holds the input node at
`vbias`; its output ramps; the comparator watches the ramp and stops the count.

  `N = f x C x V_sw / I`

`N` is the count, `f` the count clock, `C` the integration capacitance, `V_sw`
the ramp swing (§3), `I` the input current. The count is inversely
proportional to the current, which is why one count is worth least at the top
of a range ([DR-0002](DR-0002-range-and-floor.md) §4).

Blocks:

| Block | Source |
|---|---|
| Integrating amplifier | Designed in this block; the sibling op-amp is not adopted ([DR-0003](DR-0003-reuse.md) §2) |
| Comparator | [`gf180-comparator`](https://github.com/2AMLogic/gf180-comparator) by pinned reference ([DR-0003](DR-0003-reuse.md) §3) |
| Integration capacitor, reset and range switches | PDK devices (`cap_mim_2f0ff`, `nfet_03v3`); the switch off-state bias is set in [DR-0002](DR-0002-range-and-floor.md) §2.1 |
| Current divider for the top range (R3, DRAFT) | Designed in this block (§4; held DRAFT until issue #3 resolves area and Row 7) |
| Counter and control | The digital sibling is chosen in issue #3, not here |

## 2. Input node voltage

With the current forced into a virtual ground, the input node's deviation from
`vbias` has two parts. The loop holds the node against a ramp with a residual
equal to the ramp rate divided by 2π times the amplifier's gain-bandwidth
product, and against a DC difference with a residual equal to the swing divided
by the amplifier's DC gain. On the setting of [DR-0002](DR-0002-range-and-floor.md)
§5 that is 2.7 mV at the top of a range, where it is largest, and 100x less at
the bottom. Row 7 also counts the amplifier's own input offset, allowed 15 mV in
[DR-0003](DR-0003-reuse.md) §4 and not computed, so the deviation is 17.7 mV in
all on the direct-integrator path (R1 and R2): 35 % of the 50 mV row, and 88 %
of the 20 mV stretch, which is not shown reachable. **R3 and transient
disturbances are not covered by this derivation:** on R3, 99 % of the input
current enters the 100:1 divider of §4, whose input circuit is not fixed here,
and comparator kickback (§3) and reset-switch charge injection
([DR-0002](DR-0002-range-and-floor.md) §5) into the input node are not computed,
so Row 7 is held **DRAFT** until issue #3/#5 derives and simulates them.

The `vbias` source's error is outside row 7 and moves the node as a constant.
It is the same for the reference reading and the unknown reading and cancels in
the ratio; it still sets the device under test's operating point, which is why
row 7 is written against the `vbias` pin. The amplifier's offset is likewise a
constant for the ratio, but it is inside row 7's 50 mV.

A fixed-gate alternative cannot do this. A transistor whose gate is held at a
fixed voltage moves its source by one subthreshold swing per decade of current.
The measured swing in this PDK is 84 mV/decade at 27 °C ([DR-0002](DR-0002-range-and-floor.md)
§2.2), so the input node of such a circuit moves 169 mV across a 100:1 range at
27 °C and 222 mV at 125 °C: 3.4x and 4.4x the row.

## 3. The ramp and its swing

The reset switch short-circuits the integration capacitor, so after a reset the
amplifier output sits at `vbias`, plus the amplifier's offset. The output then
ramps to the comparator's trip point. Three things follow:

- **The swing is the trip point less the input-node voltage**: 1.65 V − 1.0 V =
  0.65 V at nominal `vbias`, 0.55 V to 0.75 V over its 0.9 V to 1.1 V range.
  Because `vbias` comes from outside and the trip point comes from the supply,
  the swing follows the supply; [DR-0002](DR-0002-range-and-floor.md) §6.2
  turns that into a condition on the calibration procedure.
- **The trip point is half the supply: 1.65 V at 3.3 V**, where the sibling
  comparator's whole-comparator offset, noise and decision-time benches are
  characterized (`gf180-comparator` has no ratified input-common-mode row at
  `cc289f9`; its `comparator-offset-cm-index/` study at 1.55 / 1.65 / 1.75 V is
  unscored schematic-preamp DC only, verdict `Unknown`). Over the supply range
  of Row 11 `V_trip` spans 1.485 V to 1.815 V, 165 mV from the fixed 1.65 V
  bench point at each extreme; all comparator-dependent rows (Rows 3, 4, 4a,
  4b, 5, 6 and 7) are therefore held **DRAFT** until issue #3/#5 either
  characterizes the whole comparator across PVT over the `V_trip` common-mode
  band used (1.485 V to 1.815 V for `vdd / 2`), or records a follow-on DR
  clamping `V_trip` at 1.65 V within [DR-0003](DR-0003-reuse.md) §4's `±1 %`
  tolerance (with whole-comparator characterization required across any wider
  band; [DR-0003](DR-0003-reuse.md) §3). The comparator sees the amplifier's
  output, a driven node, not the high-impedance integration capacitor.
- **The current direction is out of `i_in`.** The measured current leaves the
  block's input pin, through the device under test to ground, so the ramp
  rises. A device that sources current into the pin gives a falling ramp and is
  outside this specification.

The comparator is strobed at the count clock. Its kickback lands on the
amplifier's output. What reaches the input node through the feedback network is
not computed; issue #5's floor bench must run with the strobe running, or it
will not see it.

## 4. The top range and the divider

A count is one clock period of ramp, so at the top of a range the capacitor
takes `I_top x N_top / f` per count: 500 pC for 100 µA at 100 counts and 20 MHz.
In a 0.65 V swing that is 770 pF, 0.385 mm² of the PDK's capacitor metal. The
top range therefore takes its current through a 100:1 divider and shares the
1 µA range's capacitor and clock. Because [DR-0002](DR-0002-range-and-floor.md)
§3's effective-area mismatch rule puts a naive 100:1 pair near 0.4 mm² (8x the
0.05 mm² area candidate) and the divider's input circuit is not fixed here, **R3
(1 µA to 100 µA) is held DRAFT** alongside Row 7 and Row 13 until issue #3
either demonstrates a divider that fits or records a decision dropping R3 /
re-opening Row 13 (§2; [DR-0002](DR-0002-range-and-floor.md) §3, §5). Only the
direct-integrator core (R1 and R2, 100 pA to 1 µA) is ratified by this PR.

## 5. Alternatives considered

### 5.1 Capacitor directly at the input node

The baseline read literally: the input current charges a capacitor that is the
input node, and a comparator trips on its voltage. No amplifier, no divider for
the low ranges, the smallest possible block. Rejected on three rows:

- **Input condition.** The node ramps by the whole swing in every conversion:
  0.65 V, 13x the 50 mV row. Shrinking the swing to 50 mV meets the row and
  loses the measurement: the consumer's access device is a thick-oxide MOS of
  the class whose measured swing here is 91 mV/decade, so the cell's current
  changes by about 3.5x across a 50 mV ramp and the count is an average over
  that change. (The access device is a PMOS; its own swing was not measured.)
  At a 50 mV swing the comparator's whole-comparator offset, 3.8 mV (3σ) at its
  pin, is 7.6 % of the swing; it cancels in the ratio, but its drift does not.
- **Floor.** The reset switch goes to ground and is off at 0 V with the node
  near ground. That is the 0 V bias of [DR-0002](DR-0002-range-and-floor.md)
  §2.2: 71 fA at the fast corner and 27 °C, 21.7 pA at 125 °C, for one
  1 µm-wide device. It is twice the 10 pA floor candidate at 125 °C by itself.
- **Kickback.** The comparator's input is the integration node. The sibling
  comparator disturbs its input by 8.49 mV to 14.58 mV post-layout, into a 1 kΩ
  source, in a bench whose input node holds about 1.1 pF: about 10 fC per
  decision. That is an order-of-magnitude conversion of a recorded voltage, not
  a recorded charge. Against the 0.5 pC full-scale charge of the lowest range it
  is 2 % per decision, and strobed at that range's count clock it is 20 nA,
  twice the top of the range.

### 5.2 Current-controlled oscillator with a gated counter

The input current drives an oscillator whose frequency is proportional to the
current; a counter counts its cycles for a fixed gate time. `N = T_gate x I /
(C x V)`: linear in the current, with the same conversion time at every
current. Rejected on two rows and on an unremoved gain term:

- **Input condition.** The oscillator's input is a current mirror, a fixed-gate
  circuit: 169 mV to 222 mV across a range (§2). Holding the input node would
  need a servo, which is the amplifier of the chosen topology again.
- **Capacitor area at the top of the range.** One count is one cycle of the
  oscillator, so the charge per cycle is set by the top current exactly as in
  §4. Quantization is worst at the *bottom* of a range, where the count is
  smallest: 1 % at the bottom of a 100:1 range is 10,000 counts at its top,
  which for 100 µA in a 20 ms gate is 200 pC a cycle, 0.15 mm² of capacitor at
  a 0.65 V swing. The same order as the integrator without a divider.
- **Gain term that a single reference does not remove.** A mirror's ratio in
  weak inversion depends on the threshold difference of its pair: 1 mV (1σ) is
  `e^(1 mV / 36.6 mV) − 1`, 2.8 % (1σ) of current at 27 °C. A reference taken
  at another current does not remove it.
- **Not computed:** the linearity of frequency against current over 100:1, the
  jitter of the gated count, and the oscillator's own floor at zero input. The
  fleet holds oscillator canaries (`gf180-rcosc`, `gf180-mcml-vco`); they were
  not evaluated, because the topology fails on the rows above first.

## 6. Consequences

- The block needs an integrating amplifier, which is designed here because the
  sibling op-amp's input common-mode range does not reach the first consumer's
  read bias ([DR-0003](DR-0003-reuse.md) §2).
- The block needs a 100:1 divider on its top range (R3, held **DRAFT**), with
  the mismatch burden of [DR-0002](DR-0002-range-and-floor.md) §3; the ratified
  R1/R2 core needs no divider.
- The charge the reset switch injects at the start of each conversion is common
  to the reference and the unknown reading. Its variation between readings is
  allowed 0.5 % ([DR-0002](DR-0002-range-and-floor.md) §6.1) and is to be shown
  by issue #3.
- The swing follows the supply and `vbias`. That is the price of having no
  reference generator in the block, and it is why the calibration procedure
  requires both readings under the same conditions.

## Spec lines affected

Rows 1 (R1/R2 RATIFIED; R3 DRAFT), 5 (DRAFT) and 7 (DRAFT) of
[`spec/target-spec.md`](../target-spec.md); the current direction and the
`vbias` pin in its §4.
