# DR-0003: Reuse

- **Status**: RATIFIED (with the target table, by the same PR)
- **Date**: 2026-12-06
- **Decided by**: Builder agent, issue #2. Ratified with the target table by the
  PR that carries both.
- **Related**: [`2AMLogic/2am` `REUSE.md`](https://github.com/2AMLogic/2am/blob/main/REUSE.md)
  ("A block is designed once": adopt the sibling's block by pinned reference, or
  write the decision record that says why not), [DR-0001](DR-0001-topology.md)
  (which blocks the topology needs), [`spec/target-spec.md`](../target-spec.md)
  rows 11 and 13.

## Context

The block needs four things that a same-PDK sibling may already build: a
comparator, an integrating amplifier, a counter with its control, and bias
references. This record says, for each, whether it is taken from a sibling and
at which commit, or designed here and why. Every sibling was read at its
`main` on 2026-12-06.

## 1. Decision

| Sub-block | Sibling that builds one | Decision | Commit |
|---|---|---|---|
| Comparator | `gf180-comparator` | **Adopted** by pinned reference (§3) | `cc289f9b5237be377ef2224008f7a524d99616d4` |
| Integrating amplifier | `gf180-opamp` | **Not adopted; designed here** (§2) | `87676896cc25dbcd3a727985a0dadba9c03ac1e2` |
| Counter and control | `gf180-sar-adc` (digital half) | Chosen in issue #3, not here (§5) | `c7f03db721c45cc8a6f89f9cd6e0922dd361be89` is the commit this repository's instructions name |
| Integration capacitor, switches, current divider, trip divider | none (PDK devices) | Designed here | PDK open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` |
| Reference generator, serial interface, voltage input | `gf180-bandgap` builds a reference | Not in this block: it measures a current and nothing else | none |

## 2. Integrating amplifier: not adopted

What the topology needs of its amplifier, against what `gf180-opamp` offers at
its pin:

| Requirement | This block needs | `gf180-opamp` at `8767689` | Verdict |
|---|---|---|---|
| Input common-mode range | 0.9 V to 1.1 V: the input-node voltage of row 7, which is the first consumer's read bias | 1.20 V to 2.70 V, proposed and not ratified; measured 45-point intersection 1.185 V to 2.705 V. The low edge is the tail current's headroom: the input pair and its tail are NMOS | **Does not reach.** 0.9 V is 0.29 V below the measured low edge |
| DC gain | 60 dB or more | Target 60 dB; measured at 45 of 45 points, worst 93.79 dB | Would serve |
| Gain-bandwidth product | 10 MHz or more | Target 10 MHz into 2 pF; measured worst 11.91 MHz into 2 pF | Would serve into 2 pF only. This block's load is larger (§4); the sibling's figure is not evidence at that load |
| Slew rate | 1 V/µs or more (ramp rate 0.13 V/µs) | Target 10 V/µs; measured worst 14.25 V/µs | Would serve |
| Output range | 0.9 V to 1.815 V | Target 2.3 V peak to peak; measured worst 2.46 V | Would serve |
| Input bias current | 1 pA or less at 27 °C | No row. Its inputs are MOS gates | Open |
| Bias | From the block's supply | An external `ibias` pin, 10 µA | Needs a bias circuit here in any case |
| Maturity | A netlist and a layout to take | Schematic-level; first and output stages routed; area open; target table partially ratified | Not takeable as a layout |

The deciding row is the first. The sibling cannot hold this block's input node
at the first consumer's bit-line potential, and the consumer's read bias is not
this block's to change. Its gain and swing would have served (speed is measured
into 2 pF only). The amplifier is therefore designed here, against the rows of
§4, and enters the `in_tree` ledger of §7 as kept with this record as its
decision.

Two things follow from the same rule:

- **If `gf180-opamp` publishes a variant whose input range includes 0.9 V**, a
  later record should adopt it and retire the block built here.
- **The requirement travels.** `REUSE.md` asks a consumer that finds "a
  requirement the sibling does not meet" to file it on the sibling. This record
  states the requirement; filing it on `gf180-opamp` is outside this issue and
  is left to the operator.

**Fallback, not computed.** If the amplifier designed here misses its rows, the
sibling can be used with a matched pair of PMOS followers lifting both its
inputs by about 0.7 V, into its range. That adds a second analog pair whose
offset and stability would need their own record.

## 3. Comparator: adopted

**Pin: `gf180-comparator` at `cc289f9b5237be377ef2224008f7a524d99616d4`**, its
`main` on 2026-12-06. Ports `vinp vinn clk ibias dout doutb vdd vss`; `clk`
low is reset, high is evaluate; `v(vinp)` above `v(vinn)` gives `dout` high.

**Use.** `vinp` is the integrating amplifier's output ramp and `vinn` the trip
point, 1.65 V. It is strobed at the count clock. Its input is driven from the
amplifier's output node, which is also the integration capacitor's output
terminal (§4 loads the amplifier with the capacitor in parallel with the
comparator's input): one node. The comparator is not connected to the
current-input node ([DR-0001](DR-0001-topology.md) §3, §5.1). `ibias` is generated in this block.

Its ratified rows, read at the pin, against what this block needs:

| Comparator row | At the pin | What this block needs | Verdict |
|---|---|---|---|
| Offset sigma | Target 15 mV (3σ); measured whole-comparator 2.994 mV to 3.795 mV (3σ) over 45 points | The static offset cancels in the ratio. Its *drift* between the reference and the unknown reading is allowed 3 mV, 0.46 % of the 0.65 V swing. The drift is unmeasured; [DR-0002](DR-0002-range-and-floor.md) §6.2 budgets the whole static figure, 0.58 % | Meets on the allowance |
| Input-referred noise | Target 1 mV rms; measured worst 128.8 µV rms | Trip jitter: noise divided by ramp slope is 1 µs at the bottom of R1 (5 ms, 2 MHz clock) and 0.1 µs at the bottom of R2 and R3 (0.5 ms, 20 MHz clock); both are 2 counts rms of 10,000: 0.02 % | Meets |
| Decision time vs overdrive | Target 1.5 ns at 50 mV; post-layout worst 2.034 ns, 3.190 ns at a 0.1 mV overdrive | 0.06 of the 50 ns clock period: a fixed offset, removed by the ratio | Meets |
| Kickback | Target 5 mV into 1 kΩ. **Recorded miss:** 8.49 mV to 14.58 mV post-layout, 4.53 mV to 10.01 mV schematic | The current-input node must not be charged by the comparator. **What the floor row needs is this:** about 10 fC a decision (the recorded disturbance in a bench node of about 1.1 pF), which is 2 % of the lowest range's full-scale charge per decision and 20 nA at its count rate, on the integration capacitor. Off it, not computed | Open until issue #5 measures the floor with the strobe running. The recorded miss is accepted at the comparator's own ratification. Here the kickback lands on the amplifier output, the node the integration capacitor shares with the comparator input; how much of it reaches the current-input node through the feedback loop is not computed ([DR-0001](DR-0001-topology.md) §3) |
| Input common mode | Benches at 1.65 V at every supply point (the sibling's `dut_vcm` is fixed), with a 1.55 V to 1.75 V window record | The trip point is half the supply: 1.65 V at 3.3 V, 1.485 V to 1.815 V over row 11's 3.3 V ± 10 % (165 mV from the 1.65 V bench point, and 65 mV outside the separate 1.55 V to 1.75 V window record at each supply extreme) | Meets at nominal supply only. **Open for the supply extremes** until issue #3 or #5 measures the comparator's rows at those input common modes; the offset, noise and decision-time figures above are recorded at 1.65 V only |
| Supply and power | 3.3 V ± 10 %; 1 mW or less at a clock rate its record leaves open | Strobe at 2 MHz or 20 MHz | Power at those rates is not stated by the sibling: not computed |
| Area | 20,596 µm² (0.0206 mm²), placed (`gf180mcuC` layout) | Counts in row 13 | Used (§6) |
| Maturity | No rung awarded | Recorded here as it stands | Not inferred |

## 4. Requirement rows on the integrating amplifier

The block designed here is measured by issues #3 and #5 against these rows.

| Row | Requirement | Why |
|---|---|---|
| Input common-mode range | 0.9 V to 1.1 V at every corner | Row 7; the first consumer's read rail |
| DC gain | 60 dB or more | 0.65 mV of row 7 |
| Gain-bandwidth product | 10 MHz or more, with its output loaded by the integration capacitor, up to 7.7 pF, in parallel with the comparator's input, over the conditions of row 7 | 2.1 mV of row 7 at 0.13 V/µs ([DR-0002](DR-0002-range-and-floor.md) §5). The sibling's 11.91 MHz is into 2 pF, so this row is open until issue #3 measures it at this load |
| Input offset voltage, absolute | 15 mV or less over every corner | The allowance [DR-0002](DR-0002-range-and-floor.md) §5 and §6.3 already use. It moves the input node off `vbias` and enters row 7; not computed |
| Slew rate | 1 V/µs or more | Ramp rate 0.13 V/µs |
| Output voltage range | 0.9 V to 1.815 V | The ramp from `vbias` to the trip point, over the `vbias` range and the supply range: the trip point is half the supply, 1.485 V to 1.815 V over row 11's 3.3 V ± 10 %. An output that stops at 1.8 V never reaches the trip point at 3.63 V, and every conversion would read as below floor |
| Input bias current | 1 pA or less at 27 °C, 10 pA or less at 125 °C, with every clock running | A tenth of the floor bound at 27 °C; a tenth of the range bottom at 125 °C |
| Offset drift between readings | 3 mV or less | [DR-0002](DR-0002-range-and-floor.md) §6.2 |
| Input-referred noise | 200 µV rms or less over the conversion band | 0.09 % rms of the swing at a noise gain of 3 |
| Stability | Settled from the release of the reset before the first count, loaded by the integration capacitor and the comparator's input | The count is a time; an unsettled start is an offset |

## 5. Counter and control

This repository's instructions name `gf180-sar-adc` at
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` for the shape of the digital half:
RTL, a cocotb bench through `klt functional-verification` with a mutation
record, and synthesis, place-and-route and static-timing drivers. Issue #3
chooses what is taken from it. This record fixes only what the counter must do:
15 bits, saturation at 32,767 (2¹⁵ − 1) on the 32,768th count clock with the overflow flag, the count clock of
[DR-0002](DR-0002-range-and-floor.md) §4, and the interface of
[`spec/target-spec.md`](../target-spec.md) §4.

## 6. Area budget

| Part | Area | Basis |
|---|---|---|
| Comparator | 0.0206 mm² | Measured, placed (`gf180mcuC` layout), at `cc289f9` |
| Integration capacitors | 0.0043 mm² | 8.5 pF at the PDK's 2 fF/µm² ([DR-0002](DR-0002-range-and-floor.md) §4, nominal `K_r` setting). Sizing `C` for 100 counts at the low-`K` corner (DR-0002 §6.1) grows this line by 1.6x to 2.1x (0.0069 mm² to 0.0088 mm²), pushing the Total row below past 0.05 mm² |
| Current divider pair | 0.0083 mm² | Allowance, **not shown to fit**: a 100:1 pair with 4,000 µm² of effective area on its smaller device needs about 0.4 mm² on its larger ([DR-0002](DR-0002-range-and-floor.md) §3); open until issue #3 |
| Amplifier, switches, bias | 0.0077 mm² | Allowance; not computed. Trimmed from 0.008 mm² by the 0.0003 mm² the divider's effective-area rule adds, so the total is unchanged |
| Counter and control | 0.009 mm² | Allowance; not computed |
| **Total** | **0.0499 mm²** | Row 13 target, 0.05 mm² (nominal `K_r` capacitors; 0.0525 mm² to 0.0544 mm² if `C` is upsized for low-`K` counts) |

The draft target of 0.03 mm² left 0.009 mm² for everything but the comparator.
The draft stretch, 0.015 mm², is below the comparator alone. The stretch of
0.035 mm² needs everything but the comparator within 0.014 mm², and is **not
shown reachable**: after the capacitors and the divider allowance, 0.0018 mm² is
left for the amplifier, switches, bias and counter, against the 0.0167 mm²
budgeted for them above. The 0.05 mm² target itself is **open on two paths**:
(1) issue #3 must show a divider that fits the 0.0083 mm² allowance; and (2)
taking [DR-0002](DR-0002-range-and-floor.md) §6.1's first branch for rows 3 and
4 (sizing `C` so `N_top` is at least 100 at the low-`K` corner) grows the
capacitor line to 0.0069 mm²–0.0088 mm² and pushes the total to
0.0525 mm²–0.0544 mm², past 0.05 mm² even before the divider is considered. Row
13 and rows 3/4 cannot both close on that branch; issue #3 must resolve that
coupling by recording a decision on rows 3 and 4, re-opening row 13, or
recovering the area inside the uncomputed allowances.

## 7. What issue #3 must add

This record decides; it does not import. When the first netlist is taken:

- `reuse.lock.json` at the repository root with an `imports` entry for the
  comparator: the full commit above and the SHA-256 of each file taken.
- An `in_tree` entry for the integrating amplifier, `status: kept`, with this
  record as its decision.
- An `imports` entry for the digital sibling once chosen.

## Spec lines affected

Rows 11 and 13 of [`spec/target-spec.md`](../target-spec.md). The comparator
and amplifier rows of [DR-0001](DR-0001-topology.md) §1 and the amplifier figures
of [DR-0002](DR-0002-range-and-floor.md) §5.
