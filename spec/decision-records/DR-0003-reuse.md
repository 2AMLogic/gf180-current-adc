# DR-0003: Reuse

- **Status**: RATIFIED (partial — comparator pin at `cc289f9` and integrating
  amplifier in-tree decision RATIFIED; Row 13 area budget remains DRAFT, with
  [`spec/target-spec.md`](../target-spec.md))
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

Its ratified rows (and the unratified operating conditions read at the pin),
against what this block needs:

| Comparator row | At the pin | What this block needs | Verdict |
|---|---|---|---|
| Offset sigma | Target 15 mV (3σ); measured whole-comparator 2.994 mV to 3.795 mV (3σ) over 45 points | The static offset cancels in the ratio. Its *drift* between the reference and the unknown reading is allowed 3 mV, 0.46 % of the 0.65 V swing. The drift is unmeasured; [DR-0002](DR-0002-range-and-floor.md) §6.2 budgets the whole static figure, 0.58 % | Meets on the allowance |
| Input-referred noise | Target 1 mV rms; measured worst 128.8 µV rms | Trip jitter: noise divided by ramp slope is 1 µs at the bottom of R1 (5 ms, 2 MHz clock) and 0.1 µs at the bottom of R2 and R3 (0.5 ms, 20 MHz clock); both are 2 counts rms of 10,000: 0.02 % | Meets |
| Decision time vs overdrive | Target 1.5 ns at 50 mV; post-layout worst 2.034 ns, 3.190 ns at a 0.1 mV overdrive | 0.06 of the 50 ns clock period: a fixed offset, removed by the ratio | Meets |
| Kickback | Target 5 mV into 1 kΩ. **Recorded miss:** 8.49 mV to 14.58 mV post-layout, 4.53 mV to 10.01 mV schematic | The current-input node must not be charged by the comparator. **What the floor row needs is this:** about 10 fC a decision (the recorded disturbance in a bench node of about 1.1 pF), which is 2 % of the lowest range's full-scale charge per decision and 20 nA at its count rate, on the integration capacitor. Off it, not computed | Open until issue #5 measures the floor with the strobe running. The recorded miss is accepted at the comparator's own ratification. Here the kickback lands on the amplifier output, the node the integration capacitor shares with the comparator input; how much of it reaches the current-input node through the feedback loop is not computed ([DR-0001](DR-0001-topology.md) §3) |
| Input common mode *(no ratified row at the pin)* | **No ratified `V_cm` row.** Whole-comparator offset, noise and decision-time benches run at fixed `dut_vcm = 1.65 V` at every supply point. `sim/comparator-offset-cm-index/` (`1.55 / 1.65 / 1.75 V`) is a self-declared unscored, schematic-preamp-DC-only study (`verdict: Unknown`, "no ratified bound exists", re-minted on `open_pdks` `c6d73a35` rather than `f6eeac7`), not a ratified comparator row | The trip point is half the supply: 1.65 V at 3.3 V, 1.485 V to 1.815 V over Row 11's 3.3 V ± 10 % (165 mV from the single characterized `dut_vcm = 1.65 V` point at each supply extreme) | Characterized at nominal 1.65 V only. **Gate on supply extremes:** every row relying on comparator performance away from `1.65 V` (Rows 3, 4, 4a, 4b, 5, 6 and 7) is held **DRAFT** until issue #3 or #5 either (a) characterizes whole-comparator offset, noise and decision time across PVT over the `V_trip` common-mode band used (`1.485 V` to `1.815 V` for `V_trip = vdd / 2`, or any narrower regulated band), or (b) records a follow-on DR clamping `V_trip` at `1.65 V` within §4's `±1 %` divider tolerance (`1.6335 V` to `1.6665 V`), with whole-comparator characterization required across any wider band (which also narrows Row 4b's supply-driven error) |
| Supply and power | 3.3 V ± 10 %; 1 mW or less at a clock rate its record leaves open | Strobe at 2 MHz or 20 MHz | Power at those rates is not stated by the sibling: not computed |
| Area | 20,596 µm² (0.0206 mm²), placed (`gf180mcuC` layout) | Counts in row 13 | Used (§6) |
| Maturity | No rung awarded | Recorded here as it stands | Not inferred |

## 4. Requirement rows on the integrating amplifier and trip-voltage divider

The analog sub-blocks designed here are measured by issues #3 and #5 against
these rows.

| Row | Requirement | Why |
|---|---|---|
| Input common-mode range | 0.9 V to 1.1 V at every corner | Row 7; the first consumer's read rail |
| DC gain | 60 dB or more | 0.65 mV of Row 7 |
| Gain-bandwidth product | 10 MHz or more, with its output loaded by the integration capacitor, up to 7.7 pF, in parallel with the comparator's input, over the conditions of Row 7 | 2.1 mV of Row 7 at 0.13 V/µs ([DR-0002](DR-0002-range-and-floor.md) §5). The sibling's 11.91 MHz is into 2 pF, so this row is open until issue #3 measures it at this load |
| Input offset voltage, absolute | 15 mV or less over every corner | The allowance [DR-0002](DR-0002-range-and-floor.md) §5 and §6.3 already use. It moves the input node off `vbias` and enters Row 7; not computed |
| Slew rate | 1 V/µs or more | Ramp rate 0.13 V/µs |
| Output voltage range | 0.9 V to 1.815 V | The ramp from `vbias` to the trip point, over the `vbias` range and the supply range: the trip point is half the supply, 1.485 V to 1.815 V over Row 11's 3.3 V ± 10 %. An output that stops at 1.8 V never reaches the trip point at 3.63 V, and every conversion would read as below floor |
| Input bias current | `≤ 1 pA` at 27 °C, `≤ 1 pA` at 125 °C, with every clock running | A tenth of the 27 °C floor candidate; matches the 1.2 pA modelled 125 °C switch leakage instead of inflating it 8x. The integrating amplifier input is a pure MOS gate (no input ESD diodes inside the block; 3.3 V ~7 nm gate oxide DC leakage is negligible), so the earlier 10 pA 125 °C allowance was unnecessarily loose and alone broke the first consumer's 12.5 pA 125 °C need ([DR-0002](DR-0002-range-and-floor.md) §2.5). Issue #3/#5 verifies both DC gate leakage and dynamic kickback with clocks running |
| Offset drift between readings | 3 mV or less | [DR-0002](DR-0002-range-and-floor.md) §6.2 |
| Input-referred noise | 200 µV rms or less over the conversion band | 0.09 % rms of the swing at a noise gain of 3 |
| Stability | Settled from the release of the reset before the first count, loaded by the integration capacitor and the comparator's input | The count is a time; an unsettled start is an offset |
| Trip-voltage divider ratio | `V_trip = vdd / 2` within `±1 %` (3σ + PVT), unless a follow-on DR clamps `V_trip` at `1.65 V` within `±1 %` (or characterizes the whole comparator across any wider regulated `V_trip` band per §3) | Bounds the `±1 %` trip-divider ratio allowance used by [DR-0002](DR-0002-range-and-floor.md) §4 (DRAFT Row 3) and §6.3 (DRAFT Row 4b): 1 % is 16.5 mV at 3.3 V (2.5 % of nominal swing). Verified by issue #3/#5 PVT + mismatch Monte Carlo before Rows 3 and 4b can be ratified |

## 5. Counter and control

This repository's instructions name `gf180-sar-adc` at
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` for the shape of the digital half:
RTL, a cocotb bench through `klt functional-verification` with a mutation
record, and synthesis, place-and-route and static-timing drivers. Issue #3
chooses what is taken from it. This record fixes only what the counter must do:
15 bits, saturation at 32,767 (2¹⁵ − 1) on the 32,768th count clock with the overflow flag, the count clock of
[DR-0002](DR-0002-range-and-floor.md) §4, and the interface of
[`spec/target-spec.md`](../target-spec.md) §4.

## 6. Area budget (Row 13 — DRAFT)

Row 13 is held **DRAFT** pending issue #3/#6 layout estimates and R3 resolution.
Because Row 3 keeps nominal capacitor sizing (`0.77 pF / 7.7 pF`, `0.0043 mm²`,
[DR-0002](DR-0002-range-and-floor.md) §4) rather than upsizing `C`, the
capacitor line does not grow into Row 13.

| Part | Area | Basis |
|---|---|---|
| Comparator | 0.0206 mm² | Measured, placed (`gf180mcuC` layout), at `cc289f9` |
| Integration capacitors (R1, R2) | 0.0043 mm² | 8.5 pF at the PDK's 2 fF/µm² ([DR-0002](DR-0002-range-and-floor.md) §4; kept fixed by Row 3's coupling decision) |
| Amplifier, switches, bias | 0.0077 mm² | Allowance; not computed |
| Counter and control | 0.0090 mm² | Allowance; not computed |
| **Subtotal: ratified R1/R2 core (no divider)** | **0.0416 mm²** | **40 % (`0.0167 mm²`) is uncomputed allowances; Row 13 held DRAFT until #3/#6 replaces them** |
| Current divider pair (DRAFT R3 only) | 0.0083 mm² | Placeholder allowance, **not shown to fit**: a 100:1 pair meeting [DR-0002](DR-0002-range-and-floor.md) §3's 4,000 µm² effective-area rule needs about 0.4 mm² (48x this line); removed from ratified scope with R3 |
| **3-range placeholder total** | **0.0499 mm²** | Row 13 DRAFT candidate, 0.05 mm² (carries both the 0.0167 mm² uncomputed allowances and the unsubstantiated 0.0083 mm² divider placeholder) |

The draft target of 0.03 mm² left 0.009 mm² for everything but the comparator.
The draft stretch, 0.015 mm², is below the comparator alone. The stretch of
0.035 mm² is **not shown reachable**: even on the R1/R2 core alone, after the
comparator (`0.0206 mm²`) and capacitors (`0.0043 mm²`) only `0.0101 mm²`
remains against `0.0167 mm²` of allowances (and only `0.0018 mm²` with the R3
placeholder). Row 13 stays **DRAFT** at `0.05 mm²` until issue #3/#6 replaces
the uncomputed `0.0167 mm²` allowances with placed/estimated layout areas and
resolves whether DRAFT R3 fits or is dropped. No public commercial die-area comp
was found: commercial current-input ADC datasheets (such as TI DDC112) state
package footprint rather than die area ([`spec/target-spec.md`](../target-spec.md)
§7).

## 7. What issue #3 must add

This record decides; it does not import. When the first netlist is taken:

- `reuse.lock.json` at the repository root with an `imports` entry for the
  comparator: the full commit above and the SHA-256 of each file taken.
- An `in_tree` entry for the integrating amplifier, `status: kept`, with this
  record as its decision.
- An `imports` entry for the digital sibling once chosen.

## Spec lines affected

Rows 11 (**RATIFIED**) and 13 (**DRAFT**) of
[`spec/target-spec.md`](../target-spec.md). The comparator and amplifier rows of
[DR-0001](DR-0001-topology.md) §1 and the amplifier figures of
[DR-0002](DR-0002-range-and-floor.md) §2.5 and §5.
