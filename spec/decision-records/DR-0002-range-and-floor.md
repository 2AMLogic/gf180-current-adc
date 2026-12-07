# DR-0002: Range and floor

- **Status**: RATIFIED (with the target table, by the same PR)
- **Date**: 2026-12-06
- **Decided by**: Builder agent, issue #2. Ratified with the target table by the
  PR that carries both.
- **Related**: [DR-0001](DR-0001-topology.md) (the switch arrangement whose
  leakage is measured here), [DR-0003](DR-0003-reuse.md) (the amplifier and
  comparator rows this record assumes),
  [`DR-0002-switch-leakage.spice`](DR-0002-switch-leakage.spice) (the device-model
  calculation the zero-area figures below come from; the junction-area figures
  come from [`sim/switch-leakage/junction/`](../../sim/switch-leakage/junction/README.md)),
  [`spec/target-spec.md`](../target-spec.md) rows 1 to 10 and the two accuracy
  rows.

## Context

The draft table put the floor at 50 pA and the bottom of the range at 100 pA,
2x apart, so a reading at the range bottom was worth ±50 % before anything else
went wrong. Neither number came from device data. The draft also asked for 24
counts bits, a 20 MHz clock and a 20 ms conversion; those three do not fit
together.

This record derives the floor from the PDK model for the switches the chosen
topology needs, sets the floor bound from that data, sizes the ranges, counter
and timing so that they agree, and writes the error budgets behind the accuracy
rows. Everything here is a prediction. Issue #3 builds the benches and issues #5
to #7 measure; a measured result supersedes a figure here by a later record that
says why.

## 1. Decision

1. The 27 °C floor bound moves from 50 pA to **10 pA**, with a 1 pA stretch.
2. The 125 °C floor stays "measured and reported, no bound", with a stated
   prediction and its consequence for the range.
3. Three ranges of 100:1 each cover 100 pA to 100 µA. The top range takes its
   current through a 100:1 divider.
4. The counter is 15 bits. Any conversion, overflow included, finishes in 20 ms.
5. Accuracy after calibration is ±5 % of reading for inputs at least 100x the
   floor at the operating temperature (the bound at 27 °C), subject to the open
   items of §6.1; below that to the range bottom a reading is valid to ± the floor
   bound. Accuracy before calibration, at `vbias` = 1.0 V and the nominal clock, is +67 % / −34 % of reading over the supply range on R3 (open on the uncomputed offset, trip-divider and divider allowances of §6.3).

## 2. Floor

### 2.1 What is on the current-input node

In the topology of [DR-0001](DR-0001-topology.md) the current-input node is the
amplifier's virtual ground. Five things can move charge into it while a
conversion runs:

| Source | State while a conversion runs | Modelled? |
|---|---|---|
| Reset switch across the integration capacitor | Off. NMOS, gate at 0 V; both terminals between `vbias` and the trip point | Channel: yes. Junction: no (§2.3) |
| Range switch that adds the larger integration capacitor on R2 and R3 | Off on R1. NMOS, gate at 0 V; both terminals at or above `vbias` | Channel: yes. Junction: no |
| Output device of the R3 current divider and its series switch | Off on R1 and R2. PMOS with gate at `vdd`; NMOS series switch with gate at 0 V | Channel: yes. Junction: no |
| Amplifier input | A MOS gate | No direct current in the model. Gate tunneling: not computed |
| Integration capacitor | Charged | Yes: the PDK's `cap_mim_2f0ff` carries `r_leak` |

The rule behind the first three rows is the design content of this record:
**every NMOS switch on the current-input node is turned off with its gate at
ground while both its terminals sit near `vbias`, so its gate-source voltage is
−1 V or beyond, not 0 V.** A switch off at 0 V leaks its plain subthreshold
current. A switch off at −1 V or more leaks orders less, because the current
falls by one decade per 84 mV to 91 mV at 27 °C (typical, §2.2, analysis B). The divider's
output device cannot be biased that way: its source is at the supply rail, so it
is off at 0 V and is the largest modelled term at 125 °C.

### 2.2 Device data

`DR-0002-switch-leakage.spice` sweeps single devices from the installed PDK
model (gf180mcuD, open_pdks `f6eeac7`) in ngspice-47: three runs, one per corner,
each with `gmin` lowered to 1e-25 S so that fA currents are visible. It is a
device-model calculation, not a testbench. All devices are 1 µm wide. The raw
output of the **typical** corner (all four analyses A–D) is committed in
[`sim/switch-leakage/`](../../sim/switch-leakage/README.md). The bias-1 and
bias-2 operating points at −40 °C, 27 °C and 125 °C across `typical`, `ff` and
`ss` were re-run as one `klt sim` request on the batch fleet (9 units), and
every bias-1 and bias-2 operating-point figure below is reproduced from the
committed report in [`sim/switch-leakage/ffss/`](../../sim/switch-leakage/ffss/README.md).
The drain sweep (analysis C), temperature sweep, subthreshold-swing fit
(analysis B) and analysis D exist as committed output for the typical corner
only; the eight `ff`/`ss` figures in analysis B below are uncommitted
transcriptions from an earlier local run and no bound rests on them.

**Corner coverage declared by the reports.** Both committed reports
(`sim/switch-leakage/ffss/report.json` and `junction/report.json`) declare, for
the `ff` and `ss` sections, `unmoved_devices: 06v0, 06v0_nvt, fets_mm,
noise_corner`: the fleet client states that its corner switch did not move those
device groups. The PDK moves the 06v0 flavours by a `.param` in its model file at
those corners, so the `nfet_06v0` and `pfet_06v0` ff and ss columns above are
read as corner-moved, but the declaration is the client's, not a check made here.
No figure this record bounds on uses a 06v0 device: the chosen switches are
`nfet_03v3` and `pfet_03v3` (3.3 V core, row 11).

**Bias 1: gate at the same rail as the source (gate-source voltage 0), drain
1 V from the source.** Magnitude of the drain current.

| Device | Length | 27 °C typical | 27 °C ff | 27 °C ss | 125 °C typical | 125 °C ff | 125 °C ss |
|---|---|---|---|---|---|---|---|
| `nfet_03v3` | 2 µm | 13.5 fA | 71.1 fA | 10.2 fA | 2.43 pA | 21.7 pA | 0.29 pA |
| `nfet_03v3` | 5 µm | 12.0 fA | 45.0 fA | 10.1 fA | 1.17 pA | 10.5 pA | 0.15 pA |
| `nfet_06v0` | 2 µm | 12.9 fA | 74.2 fA | 10.2 fA | 1.97 pA | 21.3 pA | 0.25 pA |
| `nfet_06v0` | 5 µm | 11.7 fA | 48.2 fA | 10.1 fA | 1.10 pA | 12.0 pA | 0.14 pA |
| `pfet_03v3` | 5 µm | 10.0 fA | 10.5 fA | 10.0 fA | 48 fA | 429 fA | 13.7 fA |
| `pfet_06v0` | 5 µm | 16.1 fA | 18.2 fA | 14.4 fA | 31.9 fA | 151 fA | 16.5 fA |

This is the leakage of a switch turned off at 0 V. One NMOS at the fast corner
and 125 °C is 21.7 pA, twice the new floor bound on its own. A longer channel
buys 2x; the thick-oxide flavour buys nothing. The PMOS is 50x lower because its
threshold is higher.

**Bias 2: the arrangement this record chooses.** NMOS with gate at 0 V, source
at the input-node voltage 1.0 V, drain swept from 1.0 V to 1.65 V. The result is
**10.0 fA for every device tested** (`nfet_03v3` and `nfet_06v0`, 2 µm and 5 µm),
at the typical corner from −40 °C to 125 °C at every drain voltage in the sweep,
and at the `ff` and `ss` corners at −40 °C, 27 °C and 125 °C at the 1.65 V
drain (operating points; the drain sweep is typical only).
The channel current is gone; what is left is the term described next.

**Analysis B: subthreshold swing** of `nfet_03v3` (2 µm) at 1 V drain bias,
fitted between 1 pA and 1 nA: **typical (committed in `sim/switch-leakage/typical/swing_typical.dat`)**:
84.3 mV/decade at 27 °C and 111.2 mV/decade at 125 °C; `nfet_06v0`: 91.3 and
120.5 mV/decade. **Uncommitted transcriptions (`ff` and `ss`, not in
`sim/switch-leakage/ffss/report.json`; no bound rests on them)**: `nfet_03v3`
83.1 (ff) and 85.6 (ss) at 27 °C, 109.7 (ff) and 113.1 (ss) at 125 °C;
`nfet_06v0` 89.1 (ff) and 93.1 (ss) at 27 °C, 117.7 (ff) and 123.2 (ss) at
125 °C. [DR-0001](DR-0001-topology.md) uses only the committed typical figures
(84.3, 91.3 and 111.2 mV/decade) for the fixed-gate and oscillator alternatives.

### 2.3 What the model does and does not say

- **The 10 fA is not a prediction of junction leakage.** It appears because the
  deck never passes junction areas, and the PDK wrapper (`nfet_03v3` and the
  other flavours) declares `as`, `ad`, `ps`, `pd` with a default of 0 and hands
  them to the BSIM4 core. Analysis D of the same file calls that core both ways
  at a 0 V gate and 1 V drain: without the areas it reads 3.5 fA at 27 °C, where
  the wrapper with explicit zero areas reads 13.5 fA. With zero areas the term
  at bias 1 follows bias and temperature, not device width: +10 fA at 27 °C and
  −0.1 pA at 125 °C, at the typical corner (analysis D is committed for
  that corner only). The flat 1.0000e-14 A at bias 2, the same from −40 °C to 125 °C at every
  corner (operating points at −40 °C, 27 °C and 125 °C), does not follow bias or temperature at all: it is ngspice's default saturation current for a
  zero-area junction, constant in bias, temperature, length, width and corner. It is a simulator default, not a model term. Both are a zero-area
  artifact and not the model's junction leakage; the figures in §2.2 are what
  the model gives with no diffusion, and no more.
- **The core model does carry a junction term, and it scales with the areas
  passed.** `jss = 2.30e-7 A/m²` and `jsws = 2.12e-13 A/m` are set, and BSIM4
  takes the drain-side `jsd` and `jswd` from them when they are unset. The
  term is evaluated only when areas are given. The fleet record
  [`sim/switch-leakage/junction/`](../../sim/switch-leakage/junction/README.md)
  passes them (3 corners x 3 temperatures, 9 of 9 units, bias 2, drain-terminal
  current of `nfet_03v3`, the same at all three corners to 1 %): at 27 °C
  1 aA to 3 aA, and at 125 °C **0.190 pA** for 0.75 µm² and 3.5 µm perimeter (this
  record's own share of the input node, below) and **0.531 pA** for 3 µm² and
  7 µm. The ratio, 2.8x for 4x the area and 2x the perimeter, is the two terms
  acting together. The 0.190 pA is 2.5e-13 A/µm². It is **not** the physics estimate
  below under another name, and the two add (§2.5): `jss` and `jsws` under `njs`
  and `xtis` are a diffusion saturation current, which scales with n_i² (the
  committed values rise 2.0e5 from 27 °C to 125 °C), and the estimate below is
  generation in the depletion region, which scales with n_i (about 500x over the
  same span). It supersedes the earlier reading of this section,
  which said the model carried no usable junction leakage: that was true of the
  zero-area deck, not of the model.
- **Junction leakage, physics estimate, not device data.** The reverse current of
  a junction at these temperatures is carried by generation in its depletion
  region, which is set by the intrinsic carrier concentration. With a 0.11 µm
  depletion width at 1 V and a 1e17 cm⁻³ doping, that is about 2e-16 A/µm² at
  27 °C and about 1e-13 A/µm² at 125 °C for a 1 µs effective generation lifetime,
  and 100x more for a 10 ns lifetime. For the 3 µm² or so of diffusion that the
  four minimum-width (1 µm) devices put on the input node (wider devices scale it up in proportion): 0.0006 pA at 27 °C
  for the 1 µs lifetime and **about 0.06 pA for 10 ns** (2e-14 A/µm² x 3 µm²);
  0.3 pA to 30 pA at 125 °C for the same two lifetimes. The 100x band applies at
  both temperatures. The lifetime is an assumption; the PDK publishes none.

### 2.4 Floor at 27 °C

| Term | Value | Source |
|---|---|---|
| Four off switches (reset, range, divider output, divider series) | 40 fA | Model, §2.2: bias 2 for the three NMOS (the 10 fA each is ngspice's zero-area saturation-current default, §2.3, not a model term), bias 1 for the PMOS; all corners. These are the zero-area figures; with areas passed (§2.3) the same four read under 1 fA at 27 °C, so 40 fA is an overestimate and the total below stays an upper bound for the model |
| Integration capacitor leakage (`r_leak` of `cap_mim_2f0ff`, 8.5 pF at 0.65 V) | 5 fA | Model |
| Junction leakage | 0.0006 pA (1 µs lifetime) to 0.06 pA (10 ns) | Physics estimate, §2.3 |
| Amplifier input current | none in the model; [DR-0003](DR-0003-reuse.md) §4 allows up to 1 pA at 27 °C | Allowance, not computed |
| Comparator kickback reaching the input node | **none computed; not in the margins below** | §2.4.1 and §7: issue #5 measures it with the clocks running |
| **Model total** | **0.05 pA**; 1.05 pA with the amplifier allowance (1.11 pA with the 10 ns junction estimate) | All four switches taken 1 µm wide; a wider divider output device adds in proportion (§3), open until issue #3 |
| **Bound** | **10 pA** (stretch 1 pA) | 200x the model total, 9.5x the total with the amplifier allowance (9x with the 10 ns junction estimate). **Leakage-only margins:** they exclude kickback, §2.4.1 |

#### 2.4.1 Kickback is not in the margin

The margins above count leakage and the amplifier's allowance. Comparator
kickback is a term of the same row and has no number. The bound's size in that
unit: at R1's 2 MHz strobe, 10 pA is 5 aC per decision (10 pA / 2 MHz). The
sibling comparator's recorded input disturbance, 10 mV, across the 0.77 pF
integration capacitor of §4 is about 8 fC, so the bound is met only if the
net charge reaching the current-input node is under 0.07 % of that disturbance
(5 aC / 8 fC) on every decision. The kickback lands on the amplifier output
([DR-0001](DR-0001-topology.md) §3) and is attenuated by the loop before it
reaches the input node, by an amount that is not computed. Row 5 is therefore a
bound with an **open, unbounded term**: the 10 pA holds on the leakage terms, and
holds in total only if issue #5, running the strobe at each range's clock, shows
the residual under about 5 aC per decision on R1 (the same figure scales with the
strobe rate on R2 and R3). Until then the margin is not claimed as 9.5x, only as
the margin of the leakage terms.

The 1 pA stretch is **not shown reachable**: the amplifier allowance alone is
1 pA, so the total with it, 1.05 pA, is already past the stretch.

The draft's 50 pA was reachable with 1000x to spare, so the bound is tightened
rather than kept. The bound is a claim about the block, not about a die: pad,
ESD and routing leakage are outside it.

### 2.5 Floor at 125 °C

| Term | Prediction |
|---|---|
| Model with junction areas passed (§2.3): three NMOS off switches at 0.19 pA each (0.75 µm², 3.5 µm; 0.53 pA each at 3 µm², 7 µm), the PMOS divider output at 0.62 pA (ff, 1 µm wide, areas as the first set; about 0.6 pA per µm of width, open until issue #3 sizes it, §3), the capacitor at 5 fA | **1.2 pA** (2.2 pA at the larger NMOS areas) |
| Junction leakage, physics estimate (depletion-region generation: a different mechanism from the model's diffusion term above, so it **adds** to it, §2.3) | 0.3 pA to 30 pA (lifetime 1 µs to 10 ns) |
| Amplifier input bias current, as allowed by [DR-0003](DR-0003-reuse.md) §4 | up to 10 pA (allowance, not computed) |
| **Predicted floor** | **about 1.5 pA to 31 pA from the terms above (model 1.2 pA plus generation 0.3 pA to 30 pA; 2.5 pA to 32 pA at the larger NMOS areas); 12 pA to 41 pA with the amplifier allowance (42 pA at the larger areas)** |

The model-only terms rise from under 0.01 pA at 27 °C (junction areas passed) to
1.2 pA to 2.2 pA at 125 °C, more than 100x, and the generation estimate (0.3 pA to
30 pA) is about 500x its 27 °C value at the same lifetime (0.0006 pA to 0.06 pA). Including the amplifier allowance, the floor goes from 1.05 pA to
12 pA to 41 pA, 11x to 39x. What that means for the range:

- **The whole range stays in its ±5 % claim if the floor is under 1 pA**, which
  is 100x below the 100 pA range bottom.
- **If the floor is 10 pA** (at 125 °C), the claim holds from 1 nA up, and the bottom decade
  of R1 is reported to ±10 pA.
- **If the floor is 30 pA**, the claim holds from 3 nA up. The first consumer's
  programmed read current, at least 1.25 nA at every corner, is then reported to
  ±30 pA (2.4 %). Its unprogrammed cells read "below floor" only if their
current, up to 32 pA through the sneak path, is under the zero-input reading:
a 32 pA input is above both 30 pA and the nominal-`K_r` 30.5 pA overflow guard on R1
(not the high-`K` guard, 33.6 pA to 49 pA, §2.6), so at nominal `K_r` it
reports a count above 10,000 with `ovf` low, out of range and carrying no claim
(`target-spec.md` §5). With the predicted floor up to 41 pA that case is not
shown.
- **Above about 30 pA the block no longer reports zero input as below floor by
  itself** (§2.6). The user's zero-input reading then decides. With the amplifier
  allowance the predicted floor is 12 pA to 41 pA, so its upper end is past the
  nominal-`K_r` 30.5 pA overflow guard (at the high-`K` corner the guard is 44 pA to
  49 pA, §2.6, and a zero input may then overflow) and past the 12.5 pA the first consumer needs at 125 °C:
  that consumer's 125 °C case is **not shown**, and the amplifier's 125 °C input
  current row is the term to tighten in issue #3.

There is no bound at 125 °C because the junction term is set by diffusion area
and an assumed generation lifetime, and the PDK publishes neither a lifetime nor
the areas of a layout. The model's own junction term, 0.19 pA to 0.53 pA per NMOS
switch at the areas of §2.3, sits at the low end of the physics estimate; the
model does not bound the high end. A simulation in issue #5 on an extracted
netlist carries real areas and will see this term, about 1 pA to 2 pA for a 1
µm-wide divider output device; the lifetime-dependent part above it is known in
silicon or not at all.

### 2.6 Below floor, and the counter

A below-floor result is recorded as "below floor", never as a value. Two rules
make that mechanical:

1. **The block raises `ovf` when the counter saturates before a trip.** On R1
   the counter saturates at an equivalent current of `K_1 / 2^15`, which is
   30.5 pA (section 4). The 27 °C floor bound, 10 pA, is below that, so at 27 °C
   a zero input overflows on every range and the block itself reports below
   floor. The bound and the counter width are tied: widening the counter past 15
   bits would need the floor bound to fall below `K_1 / 2^N` as well. **At
   worst-case `K`:** 30.5 pA is the nominal-`K_r` figure. At the low-`K` corner
   of §6.3 (`K_actual / K_nom` of 0.6249 at `vbias` = 1.0 V, 0.4865 at 1.1 V) the
   overflow level falls to 19.1 pA and 14.8 pA, so the margin of the 10 pA bound
   over it is 1.9x and 1.5x at those corners, not the 3x of nominal `K_r`. The
   guarantee still holds there; it holds by 1.5x at worst.
   **At high `K`:** the overflow level is `K_actual / 2^15`, so it rises where
   `K_actual` does. `mimcap_ss` alone (1.10) puts R1's level at 33.6 pA; at a fixed 3.3 V
   with the offsets and a +1 % trip ratio adding swing (§6.3) it is 35 pA; over the supply
   range, at 3.63 V, `K_actual / K_nom` is 1.442 and the level 44 pA at `vbias` = 1.0 V,
   and 1.611 and 49 pA at 0.9 V (the low end of the consumer's read rail). On R2 and R3
   the levels scale by 100x and 10,000x. An input of 32 pA, the first consumer's sneak
   path, is **under** the level at those corners, so there it reports `ovf` high (a
   below-floor result, no value), not a count above 10,000 with `ovf` low; it is a
   count above 10,000 with `ovf` low only at corners where the level is under 32 pA.
   The 10 pA bound's guarantee only improves at high `K`.
   This holds at 27 °C only: at 125 °C the floor can exceed 30.5 pA (§2.5), and
   a zero input then trips the comparator with `ovf` low.
2. **The user treats any count at or above the zero-input count for the same
   range and temperature as below floor.** The zero-input count is taken with
   the input pad open. At 125 °C, where there is no bound, this rule is the one
   that applies.

An input under the floor is never reported as a current, with either rule.

## 3. Range

**Bottom: 100 pA.** The first consumer needs 1.25 nA and cannot use a reading
of its 32 pA sneak path ([target-spec](../target-spec.md) §5). A 10 pA bottom,
the draft's stretch, equals the floor bound and is dropped.

**Top: 100 µA, through a divider.** A count is one clock period of ramp. At the
top of a range the integration capacitor must take

  `Q_top = I_top x N_top / f_clk`

between one count and the next. With 100 counts at the top (1 % quantization)
and a 20 MHz clock:

| Top of range | `Q_top` | Capacitor for a 0.65 V swing | Area at 2 fF/µm² |
|---|---|---|---|
| 10 nA | 50 fC | 77 fF | 39 µm² |
| 1 µA | 5 pC | 7.7 pF | 3,900 µm² |
| 100 µA | 500 pC | 770 pF | 385,000 µm² = 0.385 mm² |

The swing is the trip point less the input-node voltage, 1.65 V − 1.0 V = 0.65 V
([DR-0001](DR-0001-topology.md) §3). The capacitor density is `c_cox` of the
PDK's `cap_mim_2f0ff`, 1.99e-3 F/m². A 100 µA range without a divider is 7.7x the
whole area budget of the target table, and a faster clock is not available (the
clock is an input, 20 MHz). A 100:1 current divider puts the top range on the
same capacitor and clock as the 1 µA range. The draft's 1 mA stretch is dropped
for the same reason, one decade further.

**What the divider costs.** Its ratio is the one gain term in the signal path
that is not a time ratio. The PDK's mismatch coefficient is 7.15 mV·µm
(`par_vth` in the `nfet_03v3` wrapper; 6.66 in the `pfet_03v3` card). It is a
**pair** coefficient, σ(ΔV_th) = A_Vt / √(W_eff · L_eff), on the **effective**
geometry `L_eff = L − 0.15 µm`, `W_eff = W + 0.1 µm`. `gf180-sar-adc` at
`c7f03db721c45cc8a6f89f9cd6e0922dd361be89` measured that law
(`sim/device-characterization-report.md`, §3.3): back-extracted A_Vt of 7.208
(NMOS, the largest) and 6.949 mV·µm (PMOS) against the cards, and a drawn area
understates mismatch by up to 45 % at short L. This record uses the larger
measured figure, 7.208 mV·µm, for both device types. For a pair of 400 µm²
effective-area devices that is 0.36 mV (1σ) of threshold difference, which is
0.24 % of current in strong inversion at 0.3 V overdrive and 1.0 % at 10 nA in
weak inversion. A reference reading at the range top removes whatever the error
is there and leaves the *change* across the range: 2.2 % (3σ) at 400 µm², 0.7 %
at 4,000 µm² per device at 27 °C. The divider is therefore required to have at
least 4,000 µm² of **effective** area per device and to hold its ratio change
within 0.7 % (3σ) over 1 µA to 100 µA at every corner.

**That rule and the area budget do not agree for a 100:1 ratio, and this record
does not resolve it.** The pair is not two equal devices: the input side carries
100x the width of the output side at the same length. The pair formula is
σ(ΔV_th) = (A_Vt / √2) · √(1/A_in + 1/A_out), dominated by the smaller device.
Holding the 1x output device at 4,000 µm² effective makes the 100x input side
about 400,000 µm² (0.4 mm², 8x the whole 0.05 mm² budget). Holding the 100x side
to 4,000 µm² leaves the 1x device at 40 µm², where σ is about 0.80 mV (1σ), more
than twice the 0.36 mV used above. An equal-device pair, such as two
830 µm / 5 µm devices, is a 1:1 mirror and is not an example of this divider. So
the 0.7 % (3σ) requirement is **open**, not shown reachable inside the area
allowance; the 0.0083 mm² divider row in [DR-0003](DR-0003-reuse.md) §6 is an
allowance with no sizing behind it, and issue #3 either shows a divider (a
cascade, a different ratio split, or unit-element averaging) that fits, or
records a decision to change the requirement or the area. No bound is changed
here.

The divider's output device is the PMOS of §2.1, turned off at `vdd`. The 429 fA
at the fast corner and 125 °C in §2.2 is the zero-area figure for a **1 µm-wide**
device; with junction areas passed (§2.3) the same device reads 0.62 pA. Leakage
scales with width, so the 1.2 pA model total of §2.5 holds only for an output
device about 1 µm wide. A wider output device adds about 0.6 pA per µm of width at
that corner; the divider's output width is not fixed here, so that term is open
until issue #3 sizes it.

## 4. Ranges, counter and timing

One setting that satisfies every row at once at nominal `K_r`. It is an existence proof that the
rows agree, not a design: issue #3 may choose other capacitors and divisors.

`N = f x C x V_sw / I`, with `V_sw` = 0.65 V and the 20 MHz clock divided where
shown.

| Range | Input current | Into the integrator | Capacitor | Count clock | Counts at top | Counts at bottom | Time at top | Time at bottom |
|---|---|---|---|---|---|---|---|---|
| R1 | 100 pA to 10 nA | direct | 0.77 pF | 2 MHz | 100 | 10,000 | 50 µs | 5 ms |
| R2 | 10 nA to 1 µA | direct | 7.7 pF | 20 MHz | 100 | 10,000 | 5 µs | 0.5 ms |
| R3 | 1 µA to 100 µA | through 100:1 | 7.7 pF | 20 MHz | 100 | 10,000 | 5 µs | 0.5 ms |

**Counter width against clock against conversion time against range.** The
largest in-range count is 10,000, which needs 14 bits. A 15-bit counter gives
3.3x of headroom over it at nominal `K_r` (2.3x at the high-`K` corner of §2.6 with
`vbias` = 1.0 V, where the count at 100 pA is 14,420; 2.0x at `vbias` = 0.9 V, 16,110)
and saturates at 32,767 (2¹⁵ − 1) on the 32,768th count clock, where the overflow flag asserts: after 16.4 ms on the
2 MHz clock, 1.6 ms on the 20 MHz clock. Both are inside the 20 ms row, so the
row covers overflow as well as readings. The draft's 24 bits at 20 MHz saturate
after 0.84 s, 42x the row; no conversion can last that long, so 9 bits of the
draft counter could never be used. The stretch, 2 ms, is met on paper by R2 and
R3 and not by R1 (5 ms); R1 would need a 77 fF capacitor on the undivided clock.

**Quantization against counter width.** One count is 1 % of the reading at 100
counts (top of a range, nominal `K_r`; about 1.6 % to 2 % at the low-`K` corner,
§6.1) and 0.01 % at 10,000 (bottom). It is largest where the
count is smallest, which is why the row is written at the top of a range. The
count is never small enough in range for the counter width to matter: the
smallest in-range count is 100, the largest 10,000, and 15 bits span 0 to
32,767.

**Selectable ranges against span.** Three ranges of 100:1 make six decades:
100 pA x 100³ = 100 µA.

**Comparator strobing.** The comparator is strobed at the count clock. Its
decision time, 3.19 ns worst case at a 0.1 mV overdrive at its pin, is 0.06 of
the 50 ns clock period, a fixed offset that the ratio in the calibration
procedure removes.

## 5. Input node voltage

The input node is the amplifier's inverting input. With a current `I` charging a
capacitor `C`, the amplifier output ramps at `I / C` and the loop holds the
input node with a residual

  `V_error = (I / C) / (2π x GBW) + V_sw / A_0`

The first term is the loop's velocity error; the second is its DC error. With
the amplifier rows of [DR-0003](DR-0003-reuse.md) §4 (gain-bandwidth 10 MHz or
more, gain 60 dB or more) and the setting of section 4:

| Range | Ramp rate at the top | Velocity error | DC error | Sum |
|---|---|---|---|---|
| R1 | 13 mV/µs | 0.21 mV | 0.65 mV | 0.9 mV |
| R2, R3 | 0.13 V/µs | 2.1 mV | 0.65 mV | 2.7 mV |

The sum is the loop's deviation from `vbias`, at the top of a range, where it
is largest. The error is proportional to the current, so a reading at the
bottom of a range sees 100x less. The input node also carries the amplifier's
own input offset, a fixed shift, allowed 15 mV in [DR-0003](DR-0003-reuse.md)
§4 (not computed). It cancels in the calibration ratio but it moves the device
under test's operating point, and row 7 is written against the `vbias` pin, so
it counts. The deviation at the top of a range is then 2.7 mV + 15 mV = 17.7 mV:
35 % of the 50 mV row, and 88 % of the 20 mV stretch, which leaves 2.3 mV for
the allowance's error. The stretch is therefore not shown reachable. The
`vbias` source's own error is the user's and is outside the row.

**R3 and transient disturbances are not covered by this derivation.** The formula
is for the steady-state ramp of the direct integrator, R1 and R2. On R3 99 % of
the input current goes through the 100:1 divider of §3, whose input circuit is
not fixed; what holds the input node within 50 mV of `vbias` there is not derived
(a fixed-gate mirror moves it 169 mV to 222 mV per 100:1,
[DR-0001](DR-0001-topology.md) §2). In addition, comparator kickback coupled
through the feedback network ([DR-0001](DR-0001-topology.md) §3, §2.4.1) and
reset-switch charge injection at conversion start (§6.1) disturb the input node
and are not computed here. Row 7 stays open on R3 and on those transient
disturbances until issue #3/#5 derives and simulates them with the strobe and
reset switch running.

## 6. Accuracy before and after calibration

### 6.1 After calibration, single reference

Error of `I_ref x N_ref / N`, as a worst-case linear sum.

**What "±5 %" means.** It is a worst-case bound, not a yield. Each term is
taken at its deterministic worst case where one exists, and at its 3σ figure
where only a statistical one does (comparator drift, 3.8 mV 3σ, §6.2; divider
ratio change, 0.7 % 3σ, §3); the terms are then summed linearly. No Monte
Carlo has been run: the linear sum of 3σ terms is an upper bound on their
combination, not a yield figure. The pass condition for issue #3's campaign is
therefore: with every deterministic term at its worst case and every
mismatch term at 3σ, the sum holds at every PVT corner. A Monte Carlo yield
at 3σ is the evidence for the statistical terms; it does not relax the bound.
Terms listed as "not computed" are allowances, not evidence. Rows 4 and 4a use
this definition. Conditions: reference
and unknown on the same range, supply, `vbias` and temperature; `N_ref` between
200 and 1,000; **nominal `K_r`** (the corner spread of `K_r` is in the note after
the table); `I_ref` at least 100x the floor, as the unknown is.

**The floor is in `N_ref` as well as `N`.** With `N = K_r / (I + I_f)`, the plain
ratio gives `I_ref x N_ref / N = I_ref (I_u + I_f) / (I_ref + I_f)`, and its
relative error is `I_f (I_ref − I_u) / (I_u (I_ref + I_f))`, of magnitude under
`I_f` / min(`I_u`, `I_ref`). At 27 °C with the 10 pA bound and both currents at 1 nA or
more that is under 1 %, inside the term below. At 125 °C with a 41 pA floor, `I_ref` at 1/10 of the
top of R1 (1 nA) and the unknown at the top (10 nA) it is −3.5 %, taking the R1 budget to about 7 %
at nominal supply and `K_r`; the condition on `I_ref` above excludes it, and the
125 °C claim stays open until issue #5 measures the floor.

| Term | R1, R2 | R3 | Basis |
|---|---|---|---|
| Floor added to the reading | 1.0 % | 1.0 % | For an input and a reference at least 100x the floor bound: 1 nA at 27 °C. At 125 °C the predicted floor, 12 pA to 41 pA (§2.5), is 1.2 % to 4.1 % of 1 nA; there the claim starts at 100x the measured floor |
| Quantization: 1 LSB of `N` at 100 counts, 1 LSB of `N_ref` at 200 counts (1 % + 0.5 %) | 1.5 % | 1.5 % | Nominal `K_r`; see the note after the table |
| Drift between the two readings: supply within 0.1 % (0.25 %), comparator offset (0.58 %), amplifier offset drift of 3 mV (0.46 %) | 1.3 % | 1.3 % | §6.2 |
| Divider ratio change across the range | none | 0.7 % | §3 |
| Charge injected by the reset switch, variation between readings | 0.5 % | 0.5 % | Not computed; issue #3 |
| Loop velocity error, not cancelled: it is proportional to the current (2.1 mV at the top of R2 and R3, 0.21 mV on R1, §5), so it differs between the reference and the unknown and shifts the effective swing by up to 2.1 mV / 0.65 V | 0.03 % (R1), 0.32 % (R2) | 0.32 % | §5. Bound: unknown at the top of the range |
| Noise, not cancelled between the two readings: amplifier 0.09 % rms of the swing (noise gain 3) and comparator 0.02 % rms, combined in quadrature, two independent readings, 3σ: 3 x √2 x √(0.09² + 0.02²) | 0.4 % | 0.4 % | [DR-0003](DR-0003-reuse.md) §3, §4. 0.47 % if the two sources are added linearly. Taken at nominal swing, so a lower bound at the low-`K` corner |
| **Total** | **4.7 % (R1), 5.0 % (R2)** | **5.7 %** | R2 reaches ±5 % (5.1 % with the linear noise sum) and R3 is over it: neither is shown inside it. An earlier revision of this table carried no noise term and read 4.3 %, 4.6 % and 5.3 % |

A zero-input reading cannot be used to remove the floor at 27 °C: the floor
bound, 10 pA, is under the counter's overflow level on every range (§2.6), so
the zero-input conversion overflows and has no count `N_0`. The floor stays in
the reading as the ± term of row 4a. Where the floor is above the overflow
level (125 °C, §2.5) a finite `N_0` exists and the subtraction of
`target-spec.md` §3, `I = I_ref (1/N − 1/N_0) / (1/N_ref − 1/N_0)`, removes the floor's mean
from both readings.

**Corner `K_r` quantization.** The table is at nominal `K_r`, where `N_top` is
100. By §6.3's factors `K_actual / K_nom` falls to 0.6249 (R1, R2) and 0.6062
(R3) at `vbias` = 1.0 V, and to 0.4865 at `vbias` = 1.1 V (swing 0.3514 V), so on
the §4 setting `N_top` is about 62, 61 and 49, and 1 LSB at the top is 1.60 %,
1.65 % and 2.05 %. The quantization term (1 LSB of `N` plus 1 LSB of `N_ref` at
twice the count) becomes 2.4 % (R1, R2), 2.5 % (R3) and 3.1 % (`vbias` = 1.1 V),
and the totals about 5.6 % (R1), 5.9 % (R2), 6.7 % (R3) at `vbias` = 1.0 V
(with the 0.4 % noise term at nominal swing, so lower bounds).
The ±5 % claim at the low-`K` corner is therefore **not shown**. Issue #3
either sizes the capacitor so `N_top` is at least 100 at that corner (the §4
counts, times and capacitor area then grow by 1.6x to 2.1x — taking
[DR-0003](DR-0003-reuse.md) §6's 0.0043 mm² capacitor line to
0.0069 mm²–0.0088 mm² and its 0.0499 mm² total to 0.0525 mm²–0.0544 mm², past
row 13's 0.05 mm² even before the divider — and the overflow level of §2.6 rises
with them), or records a decision on rows 3 and 4. No bound is changed here.

**The ±2 % stretch is not shown reachable by this budget.** Drift (1.3 %) and
quantization (0.7 % with `N` of 200 or more and `N_ref` of 500 or more) already
exceed it. It stays as a stretch with the condition under which it could be met:
a measured comparator offset drift under 1 mV between readings.

### 6.2 The drift terms

- **Supply.** The trip voltage comes from a divider on the supply, and the
  input-node voltage from `vbias`, so the swing is `V_trip − V_IN` and a 1 %
  supply change moves it 2.5 % (16.5 mV / 0.65 V). The reference reading must be
  retaken after any supply change.
- **Comparator offset.** The static offset is the same for both readings and
  cancels exactly. Its drift is bounded here by the sibling's whole-comparator
  figure, 3.8 mV (3σ), which is 0.58 % of the 0.65 V swing.
- **Amplifier offset.** Its drift moves the ramp's start point. 3 mV is an
  allowance for a block not yet designed.

### 6.3 Before calibration

`I = K_r / N` with nominal `K_r`. Nothing cancels. The reading is inverse in
the quantities that set the count, so the error is not a sum of the terms: with
`N = K_actual / I_true`, the reading over the true current is
`K_nom / K_actual`, and `K_actual / K_nom` is the product of the factors below.
The bound is the exact worst case of that product.

**Conditions.** `K_r` assumes `vbias` = 1.0 V (nominal swing 0.65 V) and the
nominal 20 MHz clock supplied exactly; a clock error scales the reading
one for one and is the user's. A different `vbias` is outside the bound: the
swing is `vdd / 2 − vbias`, so 1.1 V alone changes it by −15.4 % (a reading
+18.2 % high at 3.3 V). A user who measures the supply and `vbias` can compute
`K_r` at the applied values and removes both.

| Factor of `K_actual / K_nom` | R1, R2 | R3 | Basis |
|---|---|---|---|
| Integration capacitor | 0.90 to 1.10 | 0.90 to 1.10 | PDK `mimcap_ff` 0.90, `mimcap_ss` 1.10 for `cap_mim_2f0ff` |
| Swing: `(vdd / 2 x (1 ± 0.01) − 1.0 V ∓ 18.8 mV) / 0.65 V`, over 3.3 V ± 10 % | 0.694 to 1.311 | same | Trip point is half the supply, through the divider of [DR-0003](DR-0003-reuse.md) §1; 18.8 mV is the 15 mV amplifier offset allowance (not computed) plus the 3.8 mV (3σ) comparator offset, each taken in the worst direction. **±1 % is the trip divider's ratio error, an allowance:** no requirement row bounds that divider, which this block designs. 1 % of ratio is 16.5 mV at 3.3 V, 2.5 % of the swing, the size of the offset allowances above. Issue #3 either adds a row for it or records the value it achieves |
| Quantization | 0.99 to 1.01 | 0.99 to 1.01 | 1 count at 100 |
| Divider ratio | 1 | 0.97 to 1.03 | §3: mismatch and lithography; not computed |

The reading is high when `K_actual` is smallest (`mimcap_ff`, `vdd` = 2.97 V,
offsets and a −1 % trip ratio reducing the swing to 0.4514 V) and low when it is largest.

| Bound on `I / I_true − 1` | R1, R2 | R3 | Table |
|---|---|---|---|
| Full supply range, high | +61.6 % | +66.6 % | `1 / (0.90 x 0.4514 / 0.65 x 0.99 [x 0.97]) − 1` |
| Full supply range, low | −31.3 % | −33.3 % | `1 / (1.10 x 0.8520 / 0.65 x 1.01 [x 1.03]) − 1` |
| Fixed nominal 3.3 V, high | +18.7 % | +22.3 % | swing 0.6147 V |
| Fixed nominal 3.3 V, low | −14.6 % | −17.1 % | swing 0.6853 V |

Row 4b is these figures rounded outward: +62 % / −32 % and +67 % / −34 % over
the supply range; +19 % / −15 % and +23 % / −18 % at nominal supply. (The previous
revision, without the trip-divider factor, read +57 % / −30 %, +62 % / −32 %,
+16 % / −13 % and +20 % / −16 %.) **Row 4b is
open, not shown:** the swing factor relies on the uncomputed 15 mV amplifier
offset allowance ([DR-0003](DR-0003-reuse.md) §4) and the comparator's 3.8 mV
(3σ) offset recorded at 1.65 V only (165 mV from each supply extreme,
[DR-0003](DR-0003-reuse.md) §3), the uncomputed ±1 % trip-divider ratio, and the R3 figures rely on an uncomputed ±3 %
divider-ratio allowance; issue #3/#5 measures those terms. An earlier draft of
this record summed the terms linearly and stated ±40 % and ±45 % (±15 % and
±20 % at nominal supply); that sum understates the high side, and at `mimcap_ff`
with 2.97 V it is exceeded even with every offset at zero
(`1 / (0.90 x 0.485 / 0.65) − 1` = +48.9 %).

Before calibration the reading is a function of the supply. A user who measures
the supply and the `vbias` pin can remove the supply and `vbias` parts of the swing factor and is left with the
capacitor, quantization and divider factors and the trip divider's ratio error.

## 7. Consequences

- Issue #5's floor bench must run with the comparator strobing and the counter
  clock running at each range's rate, or it will not see the kickback term.
  On an extracted netlist, which carries real junction areas, it will see the
  model's junction term: about 1 pA to 2 pA at 125 °C for a 1 µm-wide divider
  output device (§2.5), not 0.5 pA. It cannot see the lifetime-dependent part of
  the physics estimate; its result is a lower bound on the silicon floor.
- Issue #3 must show the divider's ratio change by mismatch Monte Carlo, and
  the reset switch's injected charge by transient simulation, against the
  allowances in §6.1.
- A floor measured in silicon above 10 pA at 27 °C supersedes row 5 and, if it
  is above 30.5 pA, breaks the overflow guarantee of §2.6 on R1.
- If the junction term at 125 °C turns out near 30 pA, the ±5 % claim on R1 at
  125 °C starts at 3 nA, not 100 pA.

## Spec lines affected

Rows 1 to 10 of [`spec/target-spec.md`](../target-spec.md), and accuracy rows 4a
and 4b. The calibration procedure in its §3 comes from §6 here.
