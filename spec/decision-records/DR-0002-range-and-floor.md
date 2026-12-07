# DR-0002: Range and floor

- **Status**: RATIFIED (partial — Rows 1 and 2 for R1/R2 and Rows 8, 9 and 10
  RATIFIED; R3 and Rows 3, 4, 4a, 4b, 5, 6 and 7 remain DRAFT, with
  [`spec/target-spec.md`](../target-spec.md))
- **Date**: 2026-12-06
- **Decided by**: Builder agent, issue #2. Ratified with the target table by the
  PR that carries both.
- **Related**: [DR-0001](DR-0001-topology.md) (the switch arrangement whose
  leakage is measured here), [DR-0003](DR-0003-reuse.md) (the amplifier and
  comparator rows this record assumes),
  [`DR-0002-switch-leakage.spice`](DR-0002-switch-leakage.spice) (the device-model
  calculation the zero-area figures below come from; the junction-area figures
  come from [`sim/switch-leakage/junction/`](../../sim/switch-leakage/junction/README.md)),
  [`DR-0002-calc.py`](DR-0002-calc.py) (the committed Python verification script
  reproducing every count, time, overflow, area and error-budget figure below),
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

1. **Row 5 (DRAFT):** the 27 °C floor candidate moves from 50 pA to **10 pA**,
   with a 1 pA stretch (not shown reachable). Held **DRAFT** until issue #5
   measures comparator kickback with the strobe and counter clocks running.
2. **Row 6 (DRAFT):** the 125 °C floor moves from unbounded ("no bound") to a
   concrete **DRAFT** candidate of **`≤ 50 pA` total at 125 °C** (`≤ 10 pA`
   extracted-simulation gate with clocks running, reserving 40 pA for unmodelled
   depletion-region generation; measured and reported). With [DR-0003](DR-0003-reuse.md)
   §4 tightening the gate-only amplifier 125 °C input-current allowance from
   10 pA to `≤ 1 pA`, the predicted 125 °C floor is 2.5 pA to 32 pA (3.5 pA to
   33 pA at larger NMOS areas).
3. **Rows 1 and 2 (R1/R2 RATIFIED; R3 DRAFT):** the direct-integrator core of
   two 100:1 ranges covering **100 pA to 1 µA** (R1 100 pA to 10 nA, R2 10 nA to
   1 µA) is **RATIFIED**. The top range R3 (**1 µA to 100 µA**, through a 100:1
   divider) is held **DRAFT** until issue #3 resolves the divider's ~0.4 mm²
   effective-area conflict against Row 13 and derives its Row 7 input circuit.
4. **Rows 8, 9 and 10 (RATIFIED):** the counter is 15 bits with `ovf`; the
   user-supplied clock is `20 MHz ± 1 %` (`19.8 MHz` to `20.2 MHz`); any
   conversion, overflow included, finishes in `≤ 20 ms` (`16.55 ms` max overflow
   at `19.8 MHz`, `1.21x` margin; `≤ 20 ms` holds for any `f_clk ≥ 16.384 MHz`).
5. **Rows 3, 4, 4a, 4b and 7 (DRAFT):** Row 3 quantization (candidate `≤ 2.2 %`
   at worst-case low-`K` across PVT, `vbias = 0.9 V` to `1.1 V` and Row 9's
   clock tolerance, keeping nominal `0.77 pF / 7.7 pF` capacitors so the 15-bit
   counter does not overflow at `vbias = 0.9 V` high-`K`), accuracy after
   calibration (candidate ±5 % of reading for inputs at least 100x the
   operating-temperature floor, hand budget supporting R1 at nominal supply,
   nominal `K_r` and 27 °C only), near range bottom (± floor), before
   calibration (+62 % / −32 % on R1/R2 over supply, +67 % / −34 % on DRAFT R3),
   and input node voltage (`vbias ± 50 mV`) are all held **DRAFT** until issue
   #3/#5 closes whole-comparator `V_cm` characterization over `1.485 V` to
   `1.815 V` (or clamps `V_trip` at `1.65 V ± 1 %` per [DR-0003](DR-0003-reuse.md)
   §3), trip-divider `±1 %` verification ([DR-0003](DR-0003-reuse.md) §4), Monte
   Carlo, transient kickback/reset-injection, and low-`K` / R2 / R3 budgets.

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
and 125 °C is 21.7 pA, twice the 10 pA floor candidate on its own. A longer channel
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

#### 2.4.1 Kickback is not in the margin (Row 5 held DRAFT)

The margins above count leakage and the amplifier's allowance. Comparator
kickback is a term of the same row (Row 5's own definition includes "with every
clock running") and has no number. The bound's size in that unit: at R1's 2 MHz
strobe, 10 pA is 5 aC per decision (10 pA / 2 MHz). The sibling comparator's
recorded input disturbance, ~10 mV (a recorded 45/45 post-layout miss of
8.49 mV to 14.58 mV, [DR-0003](DR-0003-reuse.md) §3), across the 0.77 pF
integration capacitor of §4 is about 8 fC per decision — unattenuated, that is
about **16 nA equivalent on R1 (~1600x the 10 pA bound)**, so the bound is met
only if the net charge reaching the current-input node is under 0.07 % of that
disturbance (5 aC / 8 fC) on every decision. The kickback lands on the amplifier
output ([DR-0001](DR-0001-topology.md) §3) and is attenuated by the loop before
it reaches the input node, by an amount that is not computed. **Row 5 is
therefore held DRAFT** until issue #5, running the strobe at each range's clock,
shows the residual under about 5 aC per decision on R1 (the same figure scales
with the strobe rate on R2 and DRAFT R3), following the `sky130-sar-adc`
precedent of holding Kickback DRAFT. Until then the margin is not claimed as
9.5x, only as the margin of the leakage terms.

The 1 pA stretch is **not shown reachable**: the amplifier allowance alone is
1 pA, so the total with it, 1.05 pA, is already past the stretch.

The draft's 50 pA was reachable with 1000x to spare, so the bound is tightened
rather than kept. The bound is a claim about the block, not about a die: pad,
ESD and routing leakage are outside it.

### 2.5 Floor at 125 °C (Row 6 — DRAFT)

| Term | Prediction |
|---|---|
| Model with junction areas passed (§2.3): three NMOS off switches at 0.19 pA each (0.75 µm², 3.5 µm; 0.53 pA each at 3 µm², 7 µm), the DRAFT R3 PMOS divider output at 0.62 pA (ff, 1 µm wide, areas as the first set; about 0.6 pA per µm of width, open until issue #3 sizes it, §3), the capacitor at 5 fA | **1.2 pA** (2.2 pA at the larger NMOS areas; **0.39 pA** / **1.07 pA** on the ratified R1/R2 core alone without DRAFT R3's PMOS) |
| Junction leakage, physics estimate (depletion-region generation: a different mechanism from the model's diffusion term above, so it **adds** to it, §2.3) | 0.3 pA to 30 pA (lifetime 1 µs to 10 ns) |
| Amplifier input bias current, as allowed by [DR-0003](DR-0003-reuse.md) §4 (tightened from 10 pA for a gate-only MOS input) | `≤ 1 pA` (allowance, not computed) |
| Comparator kickback reaching the input node | **none computed**; issue #5 measures with clocks and strobe running (§2.4.1) |
| **Predicted floor (leakage + amp allowance)** | **about 1.5 pA to 31 pA from switches + generation (2.5 pA to 32 pA at larger NMOS areas); 2.5 pA to 32 pA with the tightened `≤ 1 pA` amplifier allowance (3.5 pA to 33 pA at the larger areas)** |
| **DRAFT bound candidate (Row 6)** | **`≤ 50 pA` total at 125 °C** (`≤ 10 pA` extracted-simulation gate with clocks running, reserving 40 pA for unmodelled depletion-region generation; measured and reported). Sits ~25x above TI DDC112's `2 pA typ` while within its `50 pA max at +75 °C` design-ensured ceiling (SBAS085B p.3; specified to `+85 °C` only) at a 50 °C higher temperature, and 10x looser than TI LMP7721's `±5 pA max` over `−40/+125 °C` — noting both comp figures are static DC input-bias currents without dynamic comparator kickback (`target-spec.md` §7) |

The model-only terms rise from under 0.01 pA at 27 °C (junction areas passed) to
1.2 pA to 2.2 pA at 125 °C (0.39 pA to 1.07 pA on R1/R2 alone), more than 100x,
and the generation estimate (0.3 pA to 30 pA) is about 500x its 27 °C value at
the same lifetime (0.0006 pA to 0.06 pA). Including the tightened `≤ 1 pA`
amplifier allowance, the predicted floor goes from 1.05 pA at 27 °C to 2.5 pA to
32 pA at 125 °C (2.4x to 31x), well inside the `≤ 50 pA` DRAFT bound. What that
means for the range:

- **The whole range stays in its ±5 % claim if the floor is under 1 pA**, which
  is 100x below the 100 pA range bottom.
- **If the floor is 2.5 pA to 10 pA** (the 1 µs-lifetime prediction, 2.5 pA to
  3.5 pA, up to the `≤ 10 pA` extracted-sim gate), the claim holds from 0.25 nA
  to 1 nA up, **inside the first consumer's 12.5 pA 125 °C need** (1.25 nA /
  100), and zero input still overflows mechanically (`ovf` high) on R1 at all
  corners above the 14.8 pA low-`K` overflow guard.
- **If the floor is 30 pA to 33 pA** (the pessimistic 10 ns-lifetime tail), the
  claim holds from 3 nA to 3.3 nA up. The first consumer's 1.25 nA programmed
  read current is then reported to ±32 pA (2.6 %), past its 12.5 pA 125 °C
  criterion; its 32 pA unprogrammed sneak path sits at the floor and never
  reports a value (`target-spec.md` §5).
- **At the `≤ 50 pA` DRAFT bound**, R2 (10 nA to 1 µA) stays >200x above the
  floor across −40 °C to 125 °C, and on R1 `100x` the floor is `5.0 nA` — still
  inside R1's `[1/10, 1/2]` reference window (`1 nA` to `5 nA`), with zero-input
  subtraction `N_0` (`target-spec.md` §3) and §2.6 rule 2 applying wherever the
  floor exceeds the overflow guard (30.5 pA nominal, 19.1 pA low-`K`, 44 pA to
  49 pA high-`K`).

Row 6 is held **DRAFT** (not ratified here) because comparator kickback with
clocks running is uncomputed until issue #5 and the depletion-generation
lifetime is unmodelled in the PDK. A simulation in issue #5 on an extracted
netlist carries real junction areas and verifies the `≤ 10 pA` extracted-sim
gate (modelled diffusion ~1 pA to 2 pA plus amplifier input plus kickback); the
lifetime-dependent part above it is known in silicon or not at all.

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
   the input pad open. At 125 °C (Row 6 DRAFT bound `≤ 50 pA`), wherever the
   floor exceeds the counter's overflow level, this rule is the one that
   applies.

An input under the floor is never reported as a current, with either rule.

## 3. Range

**Bottom: 100 pA (count-scaling bottom ratified; resolvability governed by the
operating-temperature floor of DRAFT Rows 5 and 6).** The first consumer needs
1.25 nA and cannot use a reading of its 32 pA sneak path ([target-spec](../target-spec.md)
§5). A 10 pA bottom, the draft's stretch, equals the 27 °C floor candidate and is
dropped. Ratifying the `100 pA` bottom fixes R1's in-range count scaling
(`N_bot = 10,000` nominal, `6,190` to `16,271` across PVT and Row 9's clock
tolerance — always inside Row 10's 15-bit counter, because even the `44 pA` to
`49 pA` worst-case high-`K` counter-overflow threshold of §2.6 sits `> 2x` below
`100 pA`). Resolvability and accuracy near `100 pA` depend on the
operating-temperature floor (DRAFT Rows 5 and 6) and §2.6's below-floor rule:
across `−40 °C to 27 °C` (against Row 5's `≤ 10 pA` candidate), `100 pA` is
`≥ 10x` the floor (`± floor` additive accuracy after calibration from `100 pA`
to `100x floor = 1 nA` per DRAFT Row 4a, and relative accuracy after calibration
above `1 nA` per DRAFT Row 4); at `125 °C` (against Row 6's `≤ 50 pA` candidate,
predicted `2.5 pA` to `32 pA`), `100 pA` is `≥ 2x` the candidate (`± floor`
additive accuracy after calibration with zero-input subtraction `N_0` per
`target-spec.md` §3 wherever `I_f > K_r / 2^15`, while relative accuracy after
calibration starts at `100x floor`, up to `5 nA`). **If issue #5 or silicon
measures Rows 5 or 6 higher than their DRAFT candidates:** by §2.6 and
`CLAUDE.md`, any input at or below the measured operating-temperature floor (or
at or above the zero-input count `N_0`) is reported `"below floor"`, never as a
value; DRAFT Rows 4, 4a, 5 and 6 move with the measured floor; and if the
measured floor reaches `≥ 100 pA` at `125 °C` (leaving the bottom of R1
unresolvable at `125 °C`), qualifying or narrowing Row 1's ratified `100 pA`
bottom by temperature cannot be done silently — per `CLAUDE.md`, it requires a
superseding decision record and fresh EE and market ratification.

**Top: 1 µA RATIFIED (R1, R2); 100 µA DRAFT (R3, through a divider).** A count
is one clock period of ramp. At the top of a range the integration capacitor
must take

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
about 400,000 µm² (0.4 mm², 8x the whole 0.05 mm² area candidate). Holding the
100x side to 4,000 µm² leaves the 1x device at 40 µm², where σ is about 0.80 mV
(1σ), more than twice the 0.36 mV used above. An equal-device pair, such as two
830 µm / 5 µm devices, is a 1:1 mirror and is not an example of this divider.
**Therefore R3 (1 µA to 100 µA) and Row 13 are both held DRAFT:** only R1 and R2
(100 pA to 1 µA, direct integrator, no divider) are ratified by this PR. The
0.0083 mm² divider row in [DR-0003](DR-0003-reuse.md) §6 is a placeholder with
no sizing behind it, and issue #3 either shows a divider (a cascade, a different
ratio split, or unit-element averaging) that fits both Row 13 and Row 7, or
records a decision dropping R3 or re-opening Row 13.

The divider's output device is the PMOS of §2.1, turned off at `vdd`. The 429 fA
at the fast corner and 125 °C in §2.2 is the zero-area figure for a **1 µm-wide**
device; with junction areas passed (§2.3) the same device reads 0.62 pA. Leakage
scales with width, so the 1.2 pA model total of §2.5 holds only for an output
device about 1 µm wide. A wider output device adds about 0.6 pA per µm of width at
that corner; the divider's output width is not fixed here, so that term is open
until issue #3 sizes it.

## 4. Ranges, counter and timing

One setting that satisfies every row at once at nominal `K_r` (every count, time,
overflow threshold, area and corner figure in §3–§6 is reproduced and checked by
[`DR-0002-calc.py`](DR-0002-calc.py)). It is an existence proof that the
rows agree, not a design: issue #3 may choose other capacitors and divisors.

`N = f x C x V_sw / I`, with `V_sw` = 0.65 V and the 20 MHz clock divided where
shown.

| Range | Status | Input current | Into the integrator | Capacitor | Count clock | Counts at top (nom) | Counts at bottom (nom) | Time at top (nom) | Time at bottom (nom) |
|---|---|---|---|---|---|---|---|---|---|
| R1 | **RATIFIED** | 100 pA to 10 nA | direct | 0.77 pF | 2 MHz | 100 | 10,000 | 50 µs | 5 ms |
| R2 | **RATIFIED** | 10 nA to 1 µA | direct | 7.7 pF | 20 MHz | 100 | 10,000 | 5 µs | 0.5 ms |
| R3 | DRAFT | 1 µA to 100 µA | through 100:1 | 7.7 pF | 20 MHz | 100 | 10,000 | 5 µs | 0.5 ms |

**Counter width against clock against conversion time against range.** The
largest in-range count is 10,000, which needs 14 bits. A 15-bit counter gives
3.3x of headroom over it at nominal `K_r` (2.3x at the high-`K` corner of §2.6 with
`vbias` = 1.0 V, where the count at 100 pA is 14,420; 2.03x at `vbias` = 0.9 V
and 20 MHz, 16,110; `2.01x` at `20.2 MHz`, +1 % Row 9 tolerance, `16,271`)
and saturates at 32,767 (2¹⁵ − 1) on the 32,768th count clock, where the
overflow flag asserts: after 16.38 ms on the nominal 2 MHz clock (`16.55 ms` at
Row 9's `19.8 MHz` −1 % minimum, `1.21x` inside Row 8; Row 8 holds for any
`f_clk ≥ 16.384 MHz`), and 1.64 ms (1.65 ms at `19.8 MHz`) on the 20 MHz clock.
Both are inside the 20 ms row, so the row covers overflow as well as readings.
The draft's 24 bits at 20 MHz saturate after 0.84 s, 42x the row; no conversion
can last that long, so 9 bits of the draft counter could never be used. The
stretch, 2 ms, is met on paper by R2 and DRAFT R3 and not by R1 (5 ms); R1 would
need a 77 fF capacitor on the undivided clock.

**Quantization against counter width and area (Row 3 DRAFT vs Row 13 & Row 10).**
One count is 1.00 % of the reading at 100 counts (top of a range at nominal
`K_r`, 20 MHz) and 0.01 % at 10,000 counts (bottom). At the worst-case low-`K`
corner of §6.3 (`mimcap_ff` 0.90, `vdd` = 2.97 V, −1 % trip divider per
[DR-0003](DR-0003-reuse.md) §4, 15 mV amplifier offset + 3.8 mV comparator
offset) and Row 9's `19.8 MHz` (−1 %) minimum clock, `N_top` on R1/R2 falls to
61.9 (floor 61, `1.64 %`; 62.5 / `1.61 %` at 20 MHz) at `vbias` = 1.0 V and
48.2 (floor 48, `2.08 %`; 48.6 at 20 MHz) at `vbias` = 1.1 V — and even if the
comparator reached its full 15 mV target-spec offset at `1.485 V`, `N_top` =
46.6 (floor 46, `2.17 %`), inside **`≤ 2.2 %`** (comparator offset > 23 mV
breaks `2.2 %`, with ~7.9 mV combined swing margin shared with trip-divider
error). **Row 3 is held DRAFT** because comparator offset at `1.485 V` (165 mV
below its single characterized whole-comparator point `dut_vcm = 1.65 V`, with
no ratified `V_cm` row at `cc289f9`; DR-0003 §3) and the `±1 %` trip-divider ratio
requirement (DR-0003 §4) are unverified until #3/#5. **Coupling decision:** Row
3 keeps the nominal capacitor sizing (`0.77 pF / 7.7 pF`, `0.0043 mm²`), rather
than upsizing `C` to hold 100 counts at the low-`K` corner. Upsizing `C` by
2.06x to hold 100 counts at `vbias = 1.1 V` low-`K` not only pushes the
capacitor line from 0.0043 mm² to 0.0088 mm² (driving
[DR-0003](DR-0003-reuse.md) §6's 3-range total to 0.0544 mm², past Row 13's
0.05 mm² candidate), it also **overflows the ratified 15-bit counter** at the
opposite corner (`vbias = 0.9 V` high-`K`: `K_max / K_min = 3.3115`, so
`N_bot = 33,115 > 32,767`, making Row 3's `≤ 1 %` stretch unreachable with
Row 10). Keeping nominal `C` keeps all three rows consistent.

**Selectable ranges against span.** Two ratified ranges of 100:1 make four
decades: 100 pA x 100² = 1 µA. Adding DRAFT R3 extends the span to six decades:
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
and are not computed here. Row 7 is held **DRAFT** on R1/R2 (uncomputed amplifier offset allowance and
transient kickback/reset-switch injection) and on DRAFT R3 until issue #3/#5
derives and simulates them with the strobe and reset switch running.

## 6. Accuracy before and after calibration (Rows 4, 4a, 4b — DRAFT)

### 6.1 After calibration, single reference (Rows 4, 4a — DRAFT)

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
`I_f` / min(`I_u`, `I_ref`). At 27 °C with the 10 pA candidate and both currents at 1 nA or more that is
under 1 %, inside the term below. At 125 °C with a 32 pA predicted floor (or the
50 pA DRAFT bound), `I_ref` at 1/10 of the top of R1 (1 nA) and the unknown at
the top (10 nA), the plain-ratio error is −2.8 % (or −4.3 % at 50 pA), taking
the R1 budget to ~6.5 % (or ~8.0 %) at nominal supply and `K_r`; the `≥ 100x`
floor condition on `I_ref` excludes it (requiring `I_ref ≥ 3.2 nA` at 32 pA, or
`5.0 nA` at the 50 pA DRAFT bound — still inside R1's 1 nA–5 nA window), and
Rows 4, 4a and 6 stay **DRAFT** until issue #5 measures the floor.

| Term | R1, R2 | R3 | Basis |
|---|---|---|---|
| Floor added to the reading | 1.0 % | 1.0 % | For an input and a reference at least 100x the floor at the operating temperature: 1 nA at 27 °C (10 pA candidate). At 125 °C the predicted floor is 2.5 pA to 32 pA (§2.5; DRAFT bound `≤ 50 pA`), so R1's claim starts at 100x the measured/bounded floor (up to 5 nA), while R2 (10 nA to 1 µA) stays >200x above floor |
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

**Corner `K_r` quantization (why Rows 4 and 4a stay DRAFT).** The table is at
nominal `K_r`, where `N_top` is 100. By §6.3's factors `K_actual / K_nom` falls
to 0.6249 (R1, R2) and 0.6062 (DRAFT R3) at `vbias` = 1.0 V, and to 0.4865
(R1, R2) and 0.4719 (R3) at `vbias` = 1.1 V (swing 0.3514 V), so on the §4
setting `N_top` is about 62 (R1/R2), 61 (R3) at 1.0 V and 48 (R1/R2), 47 (R3) at
1.1 V. The quantization term (1 LSB of `N` plus 1 LSB of `N_ref` at twice the
count) becomes 2.4 % (R1, R2) and 2.5 % (R3) at `vbias` = 1.0 V, and 3.1 %
(R1, R2) and 3.2 % (R3) at `vbias` = 1.1 V, which takes the totals to about
5.6 % (R1), 5.9 % (R2) and 6.7 % (R3) at `vbias` = 1.0 V, and 6.3 % (R1), 6.6 %
(R2) and 7.4 % (R3) at `vbias` = 1.1 V (with the 0.4 % noise term at nominal
swing, so lower bounds). Because §4 keeps nominal capacitor sizing (upsizing `C`
would both exceed Row 13 and overflow the 15-bit counter at `vbias` = 0.9 V
high-`K`), the ±5 % accuracy-after-calibration candidate is **not supported at the
low-`K` corner, on R2 (linear noise), or on R3**, and has no Monte Carlo. Rows 4
and 4a are therefore held **DRAFT** until issue #3/#5 runs Monte Carlo and
either tightens the error budget (e.g. by clamping `V_trip` at `1.65 V` within
DR-0003 §4's `±1 %` tolerance — or characterizing the whole comparator across a
regulated `V_trip` band — which also discharges the comparator `V_cm` gate of
DR-0003 §3) or
records a decision setting the ratified accuracy-after-calibration bound and conditions.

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

### 6.3 Before calibration (Row 4b — DRAFT)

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
| Swing: `(vdd / 2 x (1 ± 0.01) − 1.0 V ∓ 18.8 mV) / 0.65 V`, over 3.3 V ± 10 % | 0.694 to 1.311 | same | Trip point is half the supply, through the divider of [DR-0003](DR-0003-reuse.md) §1; 18.8 mV is the 15 mV amplifier offset allowance (not computed) plus the 3.8 mV (3σ) comparator offset, each taken in the worst direction. **±1 % is the trip divider's ratio requirement** ([DR-0003](DR-0003-reuse.md) §4, unverified until #3/#5): 1 % of ratio is 16.5 mV at 3.3 V, 2.5 % of the swing, the size of the offset allowances above |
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
the supply range; +19 % / −15 % and +23 % / −18 % at nominal supply. (The
previous revision, without the trip-divider factor, read +57 % / −30 %, +62 % /
−32 %, +16 % / −13 % and +20 % / −16 %.) **Row 4b is held DRAFT:** the swing
factor relies on the uncomputed 15 mV amplifier offset allowance
([DR-0003](DR-0003-reuse.md) §4), the comparator's 3.8 mV (3σ) offset recorded
at fixed `dut_vcm = 1.65 V` only (165 mV inside the 1.485 V / 1.815 V supply
extremes, with no ratified `V_cm` row at `cc289f9`, [DR-0003](DR-0003-reuse.md) §3), the uncomputed ±1 %
trip-divider ratio, and an uncomputed ±3 % divider-ratio allowance on DRAFT R3;
issue #3/#5 measures those terms. Compared with a trimmed standalone commercial
IC such as TI DDC112 (±5 % FSR untrimmed, `target-spec.md` §7), this block
deliberately omits an on-chip voltage reference and trim network (`CLAUDE.md`),
making external-reference calibration its intended operating mode; clamping
`V_trip` at `1.65 V` (`±1 %`) in issue #3 (or characterizing the whole comparator
across a regulated `V_trip` band) would both discharge DR-0003 §3's comparator
`V_cm` gate and narrow the supply-driven part of Row 4b. An earlier draft of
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
- A floor measured in silicon above 10 pA at 27 °C supersedes Row 5's DRAFT
  candidate and, if it is above 30.5 pA (19.1 pA at low-`K`), breaks the
  overflow guarantee of §2.6 on R1.
- If the 125 °C floor turns out near 30 pA to 50 pA, the ±5 % accuracy after
  calibration candidate on R1 at 125 °C starts at 3 nA to 5 nA, not 100 pA,
  while R2 (10 nA to 1 µA) retains full range. If a measured floor reaches
  `≥ 100 pA` at 125 °C (or 27 °C), inputs at or below that floor report
  `"below floor"` (§2.6), and qualifying or narrowing Row 1's ratified `100 pA`
  bottom by temperature requires a superseding decision record and fresh EE and
  market ratification (§3).

## Spec lines affected

Rows 1 and 2 (**RATIFIED** for R1/R2; **DRAFT** for R3), Rows 8 to 10
(**RATIFIED**), and Rows 3, 4, 4a, 4b, 5, 6 and 7 (**DRAFT**) of
[`spec/target-spec.md`](../target-spec.md). The calibration procedure in its §3
comes from §6 here.
