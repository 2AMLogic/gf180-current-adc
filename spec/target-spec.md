# Target specification: current-input integrating ADC (gf180mcu)

- **Status**: PARTIAL RATIFICATION — Rows 1 (R1, R2), 2 (R1, R2), 8, 9, 10, 11
  and 12 **RATIFIED**; Rows 1 (R3), 2 (R3), 3, 4, 4a, 4b, 5, 6, 7 and 13 remain
  **DRAFT**; the §4 `f_out` port is **PROPOSED** only, not ratified
  ([DR-0004](decision-records/DR-0004-die-interface.md) is `Status: proposed`)
- **Date**: 2026-12-06 (issue #2; partial-ratification split updated 2026-12-07;
  `f_out` port row added 2026-12-07, issue #15)
- **PDK**: gf180mcu, open_pdks `f6eeac7dad085ffcc829ccfd721f7b4ce39edcf7` (variant
  `gf180mcuD`) for every device figure quoted here
- **Replaces**: the draft table that stood in `README.md` from the repository's
  first commit (per-row disposition in §6)

**What partial ratification means here.** Following the partial-ratification
precedent of `sky130-sar-adc` (which ratified its derivable rows while holding
its statistical rows and kickback `DRAFT`), this PR ratifies only the rows that
are mechanically derivable and internally consistent without uncomputed
circuit-level terms, and holds every statistical, kickback-dependent,
uncomputed-allowance, supply-extreme-comparator-dependent, and R3-divider row
`DRAFT`:

- **Binding (`RATIFIED` by this PR):** Rows 1 and 2 for the direct-integrator
  core (R1 and R2: 100 pA to 1 µA in two 100:1 ranges), Row 8 (conversion time
  `≤ 20 ms`, under Row 9's clock tolerance), Row 9 (clock `20 MHz ± 1 %`,
  `19.8 MHz` to `20.2 MHz`), Row 10 (`15-bit` unsigned counter + `ovf`), Row 11
  (`3.3 V ± 10 %` supply, carrying the comparator `V_cm` verification gate), and
  Row 12 (`−40 °C to 125 °C` functional operating range and PVT-verification
  scope, with precision/floor temperature tiers scoped to `DRAFT` Rows 4, 5 and
  6). Design, simulation and layout in issues #3 and #5 to #7 may lock to these
  rows.
- **Not binding (`DRAFT`, gated on issues #3, #5 and #6):**
  - **R3 extension (Rows 1 and 2 for 1 µA to 100 µA):** needs a 100:1 divider
    whose effective-area mismatch sizing is ~0.4 mm² (8x the 0.05 mm² area
    candidate) and whose input-node voltage circuit is not yet derived; gated on
    issue #3 showing a divider that fits or recording a decision dropping R3 /
    re-opening Row 13.
  - **Row 3 (quantization within a range, `≤ 2.2 %` low-`K` candidate):** keeps
    nominal capacitor sizing (`0.77 pF / 7.7 pF`, `0.0043 mm²`) to avoid
    overflowing the ratified 15-bit counter at `vbias = 0.9 V` high-`K`
    (`N_bot = 33,115 > 32,767`), but its worst-case low-`K` corner rests on
    comparator offset at `V_trip = 1.485 V` (165 mV below the pinned
    comparator's single characterized whole-comparator point `dut_vcm = 1.65 V`,
    with no ratified `V_cm` row at `cc289f9`; `≤ 23 mV` sensitivity at 20 MHz)
    and the `±1 %`
    trip-divider ratio requirement row in [DR-0003](decision-records/DR-0003-reuse.md)
    §4; gated on #3/#5 verifying both terms.
  - **Rows 4 and 4a (accuracy after calibration, ±5 % / ± floor):** statistical / PVT
    rows with no Monte Carlo; hand budget supports ±5 % after calibration on R1 at nominal supply,
    nominal `K_r` and 27 °C only; gated on #3/#5 Monte Carlo, transient
    reset-injection, supply-extreme comparator verification, and low-`K` / R2 /
    R3 budget closure.
  - **Row 4b (accuracy before calibration):** relies on uncomputed amplifier offset,
    trip-divider ratio, R3 divider ratio, and comparator offset at supply
    extremes; gated on #3/#5.
  - **Row 5 (zero-input floor, 27 °C, 10 pA candidate):** switch/junction
    leakage is well-evidenced, but comparator kickback with clocks running is
    uncomputed (~8 fC/decision unattenuated ≈ 16 nA on R1, ~1600x the bound, and
    the pinned comparator's kickback is a recorded 45/45 post-layout miss of
    8.49 mV to 14.58 mV); gated on #5 measuring the floor with the strobe and
    counter clocks running.
  - **Row 6 (zero-input floor, 125 °C, `≤ 50 pA` total / `≤ 10 pA` extracted-sim
    candidate):** gated on #5 extracted strobe-running simulation and silicon
    characterization for the unmodelled depletion-generation lifetime.
  - **Row 7 (input node voltage, `vbias ± 50 mV` candidate):** steady-state loop
    error is derived on R1/R2 only; amplifier offset allowance, transient
    kickback, reset-switch charge injection, and R3 divider input circuit are
    uncomputed; gated on #3/#5 transient simulation.
  - **Row 13 (area, `0.05 mm²` candidate):** R1/R2 core carries 40 %
    (`0.0167 mm²`) uncomputed allowances and the full-3-range total carries an
    unsubstantiated `0.0083 mm²` divider placeholder; gated on #3/#6 placed/area
    estimates and R3 resolution.

These rows are design-to bounds. No block-level measurement exists: issue #3
builds the benches, and its split issues #5, #6 and #7 measure against these
rows. Ratifying a row commits the design to that bound; it does not claim that
any bound is met. A ratified row is superseded only by a later decision record,
never by editing this file.

## 1. Target table

Every figure is for the block alone. Pad, ESD, package and board leakage belong
to the system that uses the block and are not in the floor rows.

| # | Parameter | Status | Target | Stretch | Disposition | Basis |
|---|---|---|---|---|---|---|
| 1 | Input current range | **RATIFIED** (R1, R2); DRAFT (R3) | **RATIFIED (R1, R2):** 100 pA to 1 µA (direct integrator; count-scaling span ratified across temperature, with resolvability near the 100 pA bottom governed by the operating-temperature floor of DRAFT Rows 5 and 6 and §2's `"below floor"` rule). **DRAFT (R3):** extension to 100 µA (1 µA to 100 µA through a 100:1 divider; gated on #3 fitting area and Row 7) | none | Core R1/R2 (4 decades) ratified; R3 held DRAFT; both draft stretch bounds dropped | [DR-0002](decision-records/DR-0002-range-and-floor.md) §3, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): R1 and R2 need only 0.77 pF and 7.7 pF (0.0043 mm²) with no divider, and `100 pA` always exceeds the `44–49 pA` worst-case high-`K` counter-overflow level (`N_bot` 6,190–16,271 < 32,767). Resolvability near `100 pA` rests on DRAFT Rows 5 and 6 (`≥ 10x` the 10 pA 27 °C candidate; `≥ 2x` the 50 pA 125 °C candidate, resolved to `± floor` after calibration per DRAFT Row 4a with zero-input subtraction `N_0` per §3 whenever `I_f > K_r / 2^15`): if #5 or silicon measures a higher floor, any input at or below the measured floor reports `"below floor"` (§2), and if the 125 °C floor reaches `≥ 100 pA`, qualifying or narrowing Row 1's ratified bottom by temperature requires a superseding DR and fresh EE + market ratification (`CLAUDE.md`). A 10 pA bottom sits at the Row 5 floor candidate. Without a divider, 100 µA needs 770 pF (0.385 mm², 7.7x the 0.05 mm² area candidate), and a 100:1 divider meeting DR-0002 §3's effective-area rule needs ~0.4 mm² (8x that area candidate), so R3 cannot be ratified against Row 13. A 1 mA top is one decade further (77x undivided). The first consumer states no maximum read current, so R3 waits on #3 resolving the divider ([DR-0001](decision-records/DR-0001-topology.md) §4) |
| 2 | Selectable ranges | **RATIFIED** (R1, R2); DRAFT (R3) | **RATIFIED:** 2 direct-integrator ranges of 100:1: R1 100 pA to 10 nA, R2 10 nA to 1 µA (4 decades). **DRAFT:** R3 1 µA to 100 µA (3rd 100:1 range, reserved in `range[1:0]`) | none | Core 2 ranges ratified; R3 held DRAFT with Row 1 | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): each 100:1 range keeps the count at its bottom 100x the count at its top (`K_r`-independent). R1 and R2 cover the ratified 4 decades; R3's encoding (`10`) stays reserved in §4 so the 2-bit port does not change if R3 is later ratified |
| 3 | Quantization within a range | DRAFT | Candidate (R1, R2): 1 LSB `≤ 2.2 %` of reading at the top of a range across all PVT corners, `vbias` = 0.9 V to 1.1 V, and Row 9's `20 MHz ± 1 %` clock (`≤ 1.7 %` at `vbias` = 1.0 V over PVT; `1.0 %` at nominal `K_r`, `0.01 %` at the bottom). Candidate (R3): same sizing (`2.17 %` at 46 counts, `vbias` = 1.1 V, `19.8 MHz`, with ±3 % divider) | `≤ 1 %` across all PVT corners (not shown reachable) | Held DRAFT; stated at worst-case low-`K` corner (**Row 3 moves, not Row 13 / Row 10**); gated on comparator `V_cm` and trip-divider verification | Calculation, [DR-0002](decision-records/DR-0002-range-and-floor.md) §4, §6.1, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): the count is inverse in current, so 1 LSB is largest at the top. Nominal `K_r` (0.77 pF / 7.7 pF, 0.65 V swing, 20 MHz) gives 100 counts (`1.00 %`). At the low-`K` corner (`mimcap_ff` 0.90, `vdd` = 2.97 V, −1 % trip divider per [DR-0003](decision-records/DR-0003-reuse.md) §4, 15 mV amp offset + 3.8 mV comparator offset, `19.8 MHz` −1 % clock): `N_top` = 61.9 (floor 61, `1.64 %`) at `vbias` = 1.0 V and 48.2 (floor 48, `2.08 %`) at `vbias` = 1.1 V; even at the comparator's full 15 mV target-spec offset, `N_top` = 46.6 (floor 46, `2.17 %`), inside `2.2 %`. **Why DRAFT:** comparator offset at `V_trip` = 1.485 V (165 mV below its single characterized `dut_vcm = 1.65 V` point, with no ratified `V_cm` row at `cc289f9`; offset > 23 mV at 20 MHz breaks `2.2 %`) and the `±1 %` trip-divider ratio requirement ([DR-0003](decision-records/DR-0003-reuse.md) §4) are unverified until #3/#5. **Coupling decision (Row 3 vs Row 13 & Row 10):** nominal capacitors (`0.0043 mm²`) are kept because upsizing `C` by 2.06x to hold 100 counts at `vbias` = 1.1 V both pushes Row 13 past 0.05 mm² and overflows the ratified 15-bit counter at `vbias` = 0.9 V high-`K` (`N_bot` = 33,115 > 32,767), making the `≤ 1 %` stretch unreachable with Row 10 |
| 4 | Accuracy after calibration against an externally supplied reference current | DRAFT | Candidate: ±5 % of reading, worst case ([DR-0002](decision-records/DR-0002-range-and-floor.md) §6.1), **currently supported by the hand budget on R1 at nominal supply, nominal `K_r` and 27 °C only (4.7 %)**: hand budget gives 5.0 % on R2 (5.1 % linear noise), 5.7 % on DRAFT R3, 5.6 % to 6.7 % at low-`K` (`vbias` = 1.0 V) and 6.3 % to 7.4 % at `vbias` = 1.1 V. Temperature scope: R1 from 1 nA holds at −40 °C to 27 °C (against Row 5's 10 pA candidate); at 125 °C, R2 (10 nA to 1 µA) holds full range and R1 starts at 100x Row 6's floor (up to 5 nA at the 50 pA DRAFT bound) | ±2 % of reading (not shown reachable) | Held DRAFT (statistical / PVT row; conditions and shortfalls explicit) | [DR-0002](decision-records/DR-0002-range-and-floor.md) §6, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): statistical row with no Monte Carlo (`sky130-sar-adc` precedent). Conditions: calibrated at the operating corner; `I_u` and `I_ref` each at least 100x the floor at the operating temperature (`1 nA` at 27 °C; `100x` Row 6 floor at 125 °C, up to `5 nA` at the `50 pA` DRAFT bound, inside R1's 1 nA–5 nA reference window); `I_ref` between 1/10 and 1/2 of the top of the selected range. The floor enters `N_ref` as well as `N` (relative error under `I_f` / min(`I_u`, `I_ref`), DR-0002 §6.1). **Gated on #3/#5:** (a) whole-comparator offset/noise/decision time are recorded at fixed `dut_vcm = 1.65 V` only, 165 mV inside the 1.485 V / 1.815 V supply extremes, with no ratified `V_cm` row at `cc289f9` ([DR-0003](decision-records/DR-0003-reuse.md) §3); (b) no Monte Carlo for mismatch or transient sim for reset-switch injection (0.5 %) and amplifier offset drift (3 mV); (c) low-`K` quantization (`2.4 %` to `3.2 %`) pushes the hand budget over ±5 % on every range, and R2 (5.0 %–5.1 %) and R3 (5.7 %) sit at or past ±5 % even at nominal `K_r` |
| 5 | Zero-input floor (equivalent input current, 27 °C) | DRAFT | Candidate: `≤ 10 pA` (leakage sub-budget evidenced at `0.05 pA` zero-area / `<1 fA` with areas, `1.05 pA` to `1.11 pA` with amp allowance and 10 ns junction estimate; **comparator kickback with clocks running is uncomputed**, gated on #5) | 1 pA (not shown reachable) | Held DRAFT (moved from draft 50 pA / 10 pA; gated on #5 kickback sim) | [DR-0002](decision-records/DR-0002-range-and-floor.md) §2: PDK switch leakage across 3 corners × 3 temperatures (`sim/switch-leakage/`) is at most 0.05 pA zero-area (`<1 fA` with junction areas passed, `sim/switch-leakage/junction/`); depletion-generation estimate is 0.0006 pA (1 µs) to 0.06 pA (10 ns); amplifier input current allowance is `≤ 1 pA` ([DR-0003](decision-records/DR-0003-reuse.md) §4). Total leakage+allowance is 1.05 pA (1.11 pA at 10 ns), past the 1 pA stretch. **Why DRAFT:** §2's floor definition includes kickback "with every clock running", and kickback is uncomputed. Unattenuated, the pinned comparator's 10 mV disturbance (a recorded 45/45 post-layout miss of 8.49 mV to 14.58 mV, DR-0003 §3) across 0.77 pF is ~8 fC/decision, ~16 nA equivalent at R1's 2 MHz strobe (~1600x the 10 pA bound; bound requires `<0.07 %` / `<5 aC` residual per decision, DR-0002 §2.4.1). Held DRAFT until #5 measures with strobe and clocks running (`sky130-sar-adc` Kickback precedent). Low-`K` overflow level falls to 19.1 pA (14.8 pA at `vbias` = 1.1 V), giving 1.5x–1.9x margin over 10 pA; high-`K` rises to 44 pA–49 pA (DR-0002 §2.6) |
| 6 | Zero-input floor at 125 °C | DRAFT | Candidate: `≤ 50 pA` total at 125 °C (`≤ 10 pA` extracted-simulation gate with clocks and strobe running, reserving 40 pA for unmodelled depletion-region generation; measured and reported) | none | Held DRAFT; concrete bound candidate added (was unbounded "no bound") | [DR-0002](decision-records/DR-0002-range-and-floor.md) §2.5: with junction areas passed (`sim/switch-leakage/junction/`), model diffusion leakage is 1.2 pA across all 4 switches + cap (2.2 pA at larger NMOS areas; 0.39 pA / 1.07 pA on R1/R2 alone without DRAFT R3's 1 µm PMOS; the switches as drawn have 1.0 µm² and 4.0 µm junctions, between those two measured sets and measured as a set by no bench — [DR-0007](decision-records/DR-0007-switch-junction-declarations.md), proposed). Depletion-generation physics estimate adds 0.3 pA (1 µs lifetime) to 30 pA (10 ns lifetime). With the amplifier 125 °C gate-only input-current allowance tightened from 10 pA to `≤ 1 pA` ([DR-0003](decision-records/DR-0003-reuse.md) §4), the predicted 125 °C floor is **2.5 pA to 32 pA** (3.5 pA to 33 pA at larger NMOS areas) — inside the `≤ 50 pA` candidate, ~25x above TI DDC112's `2 pA typ` while within its `50 pA max at +75 °C` design-ensured ceiling (SBAS085B p.3, specified to `+85 °C` only) at a 50 °C higher temperature, and 10x looser than TI LMP7721's `±5 pA max` over `−40/+125 °C`, noting both comp figures are static DC input-bias currents without dynamic comparator kickback (§7). Held DRAFT because comparator kickback with clocks running is uncomputed until #5 and depletion-generation lifetime is unmodelled in the PDK (known in silicon). If the 125 °C floor exceeds the counter overflow level (30.5 pA nominal, 19.1 pA low-`K`), zero-input subtraction `N_0` (§3) and §2.6 rule 2 apply; at 50 pA, `100x` floor = `5 nA`, still inside R1's 1 nA–5 nA reference window, and R2 (10 nA–1 µA) stays >200x above floor |
| 7 | Input node voltage during a conversion | DRAFT | Candidate: equal to `vbias` within ±50 mV (`vbias` 0.9 V to 1.1 V, nominal 1.0 V). Derived for R1/R2 steady-state ramp only (2.7 mV loop error + 15 mV uncomputed amp offset allowance = 17.7 mV); transient kickback, reset-switch injection, and DRAFT R3 are uncomputed | within ±20 mV (not shown reachable) | Held DRAFT (definition made exact; gated on #3/#5 transient sim and R3) | [DR-0001](decision-records/DR-0001-topology.md) §2, [DR-0002](decision-records/DR-0002-range-and-floor.md) §5: virtual-ground steady-state loop error is 2.7 mV at the top of R2 (0.9 mV on R1) plus an uncomputed 15 mV amplifier offset allowance ([DR-0003](decision-records/DR-0003-reuse.md) §4) = 17.7 mV (35 % of target, 88 % of stretch). Held DRAFT because: (1) 15 mV amp offset is an uncomputed allowance; (2) comparator kickback coupled through the feedback network and reset-switch charge injection at conversion start are uncomputed until #3/#5 transient simulation; (3) DRAFT R3's divider input circuit is not fixed |
| 8 | Conversion time (start to done) | **RATIFIED** | `≤ 20 ms` for any conversion, in range or overflow, under Row 9's clock tolerance | 2 ms (R2 only on paper) | Kept, widened to cover overflow, conditioned on Row 9 | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): at 20 MHz nominal, R1 converts in 50 µs to 5 ms in range and overflows in 16.38 ms; R2 converts in 5 µs to 0.5 ms and overflows in 1.64 ms. At Row 9's minimum clock (`19.8 MHz`, −1 %), R1 overflow is `16.55 ms` (`1.21x` inside `20 ms`; `≤ 20 ms` holds for any `f_clk ≥ 16.384 MHz`) |
| 9 | Clock | **RATIFIED** | `20 MHz ± 1 %` (`19.8 MHz` to `20.2 MHz`), supplied by the user | none | Kept with explicit tolerance | Count clock for R2 (and DRAFT R3); R1 uses it divided by 10 (`2 MHz ± 1 %`, [DR-0002](decision-records/DR-0002-range-and-floor.md) §4, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py)). Tolerance bounds Row 8 (`16.55 ms` max overflow at `19.8 MHz`), Row 10 (`16,271` max in-range count at `20.2 MHz` high-`K`), and DRAFT Row 3 (`N_top` scales linearly with `f_clk`) |
| 10 | Counter width | **RATIFIED** | 15 bits, unsigned, with an overflow flag (`ovf`) | none | Moved from 24 bits | [DR-0002](decision-records/DR-0002-range-and-floor.md) §4, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py): largest in-range count is 10,000 nominal (14,420 at high-`K` `vbias` = 1.0 V; 16,110 at `vbias` = 0.9 V and 20 MHz; `16,271` at `20.2 MHz`, +1 % Row 9 tolerance), `2.01x` inside 32,767 (2¹⁵ − 1). Saturates on the 32,768th clock in 16.38 ms nominal / 16.55 ms at `19.8 MHz` on R1 (inside Row 8). Draft's 24 bits at 20 MHz would take 0.84 s to overflow (42x Row 8) |
| 11 | Supply | **RATIFIED** | 3.3 V ± 10 % (2.97 V to 3.63 V) | none | Kept (comparator `V_cm` gate recorded) | Core rail of same-PDK siblings (`gf180-comparator`, `gf180-opamp`); PDK has no core flavour below 3.3 V (`nfet_03v3`, `pfet_03v3`). **Supply-extreme comparator gate ([DR-0003](decision-records/DR-0003-reuse.md) §3):** at `cc289f9`, `gf180-comparator` has no ratified input-common-mode row — whole-comparator offset, noise and decision time sit at fixed `dut_vcm = 1.65 V` (`sim/comparator-offset-cm-index/` over `1.55–1.75 V` is unscored schematic-preamp DC only, verdict `Unknown`). With `V_trip = vdd / 2`, ±10 % supply puts `V_trip` at 1.485 V and 1.815 V, 165 mV from 1.65 V. Every row depending on comparator behaviour away from 1.65 V (Rows 3, 4, 4a, 4b, 5, 6 and 7) is therefore held DRAFT until #3/#5 either characterizes the whole comparator across PVT over the `V_trip` band used (`1.485 V` to `1.815 V` for `vdd / 2`), or records a follow-on DR clamping `V_trip` at `1.65 V` within DR-0003 §4's `±1 %` divider tolerance (with whole-comparator characterization required across any wider band) |
| 12 | Temperature | **RATIFIED** | −40 °C to 125 °C functional operating range and PVT-verification scope | none | Kept; precision/floor temperature tiers made explicit | Matches the gf180 45-corner PVT grid (5 process × 3 temperature × 3 supply); no block-level PVT run exists yet. **Temperature scope of DRAFT precision/floor rows:** R1's 10 pA floor candidate (Row 5) and 1 nA accuracy-after-calibration start (Row 4) apply across −40 °C to 27 °C. At 125 °C, R2 (10 nA to 1 µA) retains full range (>200x above floor), while R1 follows Row 6's `≤ 50 pA` DRAFT floor bound (accuracy after calibration from 100x the 125 °C floor, up to 5 nA, with zero-input subtraction `N_0` per §3, and ± floor below 100x floor per Row 4a) |
| 13 | Area | DRAFT | Candidate: `0.05 mm²` (R1/R2 core budget `0.0416 mm²`, of which 40 % / `0.0167 mm²` is uncomputed allowances; full 3-range budget `0.0499 mm²` carries an unsubstantiated `0.0083 mm²` R3 divider placeholder) | 0.035 mm² (not shown reachable) | Held DRAFT (moved from draft 0.03 mm² / 0.015 mm²; gated on #3/#6 layout) | [DR-0003](decision-records/DR-0003-reuse.md) §6: pinned comparator alone measures 0.0206 mm² (`gf180mcuC` layout, 69 % of draft target and above draft stretch); R1/R2 nominal capacitors are 0.0043 mm² (Row 3 keeps nominal `C`, avoiding the 1.6x–2.1x growth). **Why DRAFT:** (1) amplifier/switches/bias (0.0077 mm²) and counter/control (0.0090 mm²) total 0.0167 mm² of uncomputed allowances (40 % of the 0.0416 mm² R1/R2 core; 33 % of 0.0499 mm²); (2) the 0.0083 mm² R3 divider line contradicts DR-0002 §3's ~0.4 mm² effective-area sizing (48x larger) and is removed from the ratified scope with R3. Held DRAFT until #3/#6 replaces uncomputed allowances with layout/estimated areas. No public die-area comp found (§7) |

Two accuracy rows follow from Row 4. Both are held **DRAFT** alongside Row 4.
Every accuracy figure in this repository is labelled "after calibration" or
"before calibration"; none is unqualified.

| # | Parameter | Status | Value | Basis |
|---|---|---|---|---|
| 4a | Accuracy after calibration, near the range bottom | DRAFT | Candidate (worst case, as Row 4): from the bottom of the range up to 100x the floor at the operating temperature (1 nA at 27 °C against Row 5's 10 pA candidate; 100x Row 6's floor at 125 °C, up to 5 nA at the 50 pA DRAFT bound), reading valid to ± the floor as an absolute current | The floor adds to the reading ([DR-0002](decision-records/DR-0002-range-and-floor.md) §6). Quantization and drift of §6.1 add to this at the corner `K_r`. Held DRAFT with Rows 4, 5 and 6 until #3/#5 closes the floor, kickback and statistical error terms |
| 4b | Accuracy before calibration, at `vbias` = 1.0 V and the nominal 20 MHz clock | DRAFT | Candidate: over 3.3 V ± 10 %, +62 % / −32 % of reading (R1, R2), +67 % / −34 % (DRAFT R3); at fixed nominal 3.3 V, +19 % / −15 % (R1, R2), +23 % / −18 % (DRAFT R3). Positive side is reading above true current | New row ([DR-0002](decision-records/DR-0002-range-and-floor.md) §6.3, [`DR-0002-calc.py`](decision-records/DR-0002-calc.py)), exact worst case of `K_nom / K_actual − 1`. Dominated by supply-tracking `V_trip` and MIM capacitor spread (±10 %, `mimcap_ff`/`mimcap_ss`). At `vbias` = 1.1 V, swing shift adds +18.2 % at 3.3 V. **Market rationale:** per `CLAUDE.md`, this block omits an on-chip voltage reference and trim network (unlike TI DDC112's ±5 % FSR untrimmed spec, §7); external-reference calibration is the intended operating mode, and clamping `V_trip` at `1.65 V ± 1 %` in #3 would cut supply error. **Why DRAFT:** relies on uncomputed 15 mV amplifier offset, ±1 % trip-divider ratio, comparator offset at 1.485 V / 1.815 V (165 mV from its single characterized `dut_vcm = 1.65 V` point, with no ratified `V_cm` row at `cc289f9`, DR-0003 §3), and ±3 % divider ratio on DRAFT R3 |

## 2. Definitions

**Reading.** With an input current `I`, the block reports a count `N = K_r / I`,
where `K_r` is the charge the range `r` integrates per count. `K_r` is the product
of the integration capacitance, the ramp swing and the count clock, divided by the
current-divider ratio where one is used. The relation is inverse: more current,
fewer counts.

**In range.** An input current between the bottom and the top of the selected
range (Row 2).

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
   100x below both currents, Row 4). Where a zero-input count `N_0` exists (see
   the first bullet below), it is `I = I_ref x (1/N − 1/N_0) / (1/N_ref − 1/N_0)`.

The product of integration capacitance, ramp swing and clock cancels in the ratio,
which is what makes calibrated accuracy independent of process spread. Two things
do not cancel and are not removed by this procedure:

- **The floor** adds to every reading. Where the floor is above the counter's
  overflow level `K_r / 2^15` on the selected range (30.5 pA on R1 at nominal
  `K_r`; 19.1 pA at low-`K` `vbias` = 1.0 V; at 125 °C when the floor exceeds it,
  DR-0002 §2.5), a zero-input conversion trips with a finite count `N_0`, and
  `I = I_ref x (1/N − 1/N_0) / (1/N_ref − 1/N_0)` removes the floor's mean from
  both readings: with `N = K_r / (I + I_f)` and `N_0 = K_r / I_f`,
  `1/N − 1/N_0 = I / K_r` exactly, so the floor cancels in `N` and in `N_ref`.
  The earlier form `I_ref x N_ref x (1/N − 1/N_0)` removed it from `N` only and
  returned `I x I_ref / (I_ref + I_f)`, a scale error of `−I_f / (I_ref + I_f)`
  (−3.1 % at a 32 pA floor or −4.8 % at the 50 pA DRAFT bound with a 1 nA
  reference). At 27 °C the 10 pA floor candidate is below the overflow level on
  every range, a zero-input conversion overflows, no `N_0` exists, and the floor
  cannot be subtracted: it stays in the reading as the ± term of Row 4a, and in
  the reference reading too (the condition on `I_ref` in Row 4). What is left is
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
| `vbias` | in (analog) | voltage, high impedance (1 GΩ or more) | Defines the potential of `i_in` (Row 7). It is a bias reference, not a measured signal |
| `vdd`, `vss` | power | 3.3 V ± 10 % | Supply (Row 11) |
| `clk` | in | digital | `20 MHz ± 1 %` (`19.8 MHz` to `20.2 MHz`, Row 9) |
| `start` | in | digital | A rising edge begins a conversion; `range` is sampled at that edge |
| `range[1:0]` | in | digital | `00` R1 (RATIFIED), `01` R2 (RATIFIED), `10` R3 (reserved/DRAFT), `11` treated as `10` |
| `done` | out | digital | High when `count` and `ovf` are valid; they hold until the next `start` |
| `ovf` | out | digital | With `done`: the counter saturated before a trip, which happens when the input is below `K_r / 2^15`: 30.5 pA on R1, 3.05 nA on R2 (305 nA on DRAFT R3) at nominal `K_r` (19.1 pA on R1 at the low-`K` corner, 14.8 pA at `vbias` = 1.1 V; DR-0002 §2.6). At the high-`K` corner the level rises, to 33.6 pA with `mimcap_ss` alone and to 44 pA to 49 pA over the supply range, so there a 32 pA input also overflows (`ovf` high). `count` must not be read as a current. `ovf` low does **not** mean the input is a value: an input under the bottom of the range but above that level (30.5 pA to 100 pA on R1 at nominal `K_r`; the lower edge moves with `K_r` as above) reports a count above 10,000 with `ovf` low, is out of range, and carries no accuracy claim. At 125 °C the floor can exceed the overflow level (DR-0002 §2.5), so a zero input may also read `ovf` low; the user's zero-input count decides (DR-0002 §2.6) |
| `count[14:0]` | out | digital | 15-bit unsigned count (Row 10) |
| `f_out` | out | digital | Proposed, not ratified ([DR-0004](decision-records/DR-0004-die-interface.md) §2.2, `Status: proposed`); the block-side counter and pin exist with a bench (`rtl/current_adc_ctrl.sv`, `f_out` driven at `:109`; `tb/test_current_adc_ctrl.py` counts the pin's edges and asserts pulses = `count` and 32,768 on overflow; recorded PASS in `tb/reports/20261208-064001-7c9e6d9e/record.md`, `35/35` mutants killed), and it stays proposed because DR-0004 is `Status: proposed` and unratified, and the die-side gate, pulse-width and clock-rate items are open. The block-side bench is a digital model of the trip. The analog trip path behind the count is built and simulated (`design/current_adc_macro.spice`; `sim/transfer/`, 225 corners, schematic, on the macro before DR-0007 and superseded by it; `sim/mixed-check/` feeds those trip times into the counter and checks `f_out` pulses = `count`) and has an extracted (post-layout) run: 225 units, all passed, with trip times compared in 180 (−0.006 % to +0.16 % against schematic) and all 45 100 pA units outside the run window (`sim/pex/README.md`, "Transfer grid"). There is no silicon run, and the 100 pA end of R1 is extrapolated (no trip in the 1.2 ms run, 45 of 45 corners). A **gated pulse burst** read by the die's shared counter, not a rate-proportional output: one pulse per count clock of a conversion, the clock the counter counts, passed to the pin for the length of the conversion and no longer. The pin's rate is the count clock (Row 9), `2 MHz ± 1 %` on R1 and `20 MHz ± 1 %` on R2, not a function of `I`; the input is carried by the number of pulses. With `ovf` low, the pulses in a conversion equal `count`; on overflow the pin carries 32,768 pulses while `count` holds 32,767. `N = K_r / I` is the nominal relation, not an exact one: in the composed run (`sim/mixed-check/`, 225 units) `count` reads 0.208 to 1.192 counts above `t_trip / T_count` on R1 and 0.007 to 0.996 counts below it on R2 (at most 1.7 % of reading, at the top of R1); the comparator's strobe, offset and delay are not in that run, and the data are not corrected for the offset. With `ovf` high the pin carries 32,768 pulses (the counter saturating before a trip, Row 10): below floor, never a value. A count at or above the zero-input count for the same range and temperature is below floor too (§2): where the 125 °C floor exceeds the overflow level (Row 6), a zero-input conversion trips with a finite `N_0` and `ovf` low, so such a count, in the band this row also calls out of range, is not a value. 32,768 does not fit `count[14:0]` (maximum 32,767), so a reader counting the pin needs at least 16 bits, and a 15-bit reader wraps 32,768 to 0. At the block boundary each pulse of an uninterrupted conversion is one high phase of the count clock, not one `clk` high phase on both ranges: on R1 the count clock is `clk` divided by 10 and each pulse is high for five `clk` periods (about 247 ns at `20.2 MHz`, five high and five low), and on R2 the count clock is `clk` itself and each pulse is one `clk` high phase, so its width is the user's `clk` high phase (24.75 ns at `20.2 MHz` only at 50 % `clk` duty; `rtl/current_adc_ctrl.sv:93-107`). No minimum high phase is guaranteed: Row 9 and the `clk` row bound frequency, not duty, no load or edge-rate allowance exists, and the bench counts edges and measures no width at any duty, so these widths are read from the RTL, not measured. The reader must count every pulse at up to `20.2 MHz` on R2. The die wiring at a pinned commit does this with a counter clocked by the pin: `gf180-ws-run3` routes `f_out` to channel 3 of its shared frequency counter ([`chip_core.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/chip_core.sv#L263-L273)), where each input edge clocks a Johnson counter whose state crosses into the 25 MHz `CLK` domain ([`freq_counter.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/freq_counter.sv#L117-L129)). In STA, `adc_fout` is constrained at 40 ns (25 MHz) by the integrated [`chip_top.sdc`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/librelane/chip_top.sdc#L84-L88); the 4 ns (250 MHz) input clock belongs to the standalone counter run ([`freq_counter.sdc`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/librelane/freq_counter.sdc#L12-L18)). That is RTL, not silicon; the physical minimum pulse width and the timing of the conversion gate still need their own evidence. At the pinned commit that die wiring does not meet Row 9: [`chip_core.sv`](https://github.com/2AMLogic/gf180-ws-run3/blob/150e7e02121adc7fa0d09e0764d7853776ed61a1/src/chip_core.sv#L633-L634) feeds its 25 MHz `clk` to the ADC wrapper as it does to the counter, and the wrapper passes it straight to the controller, so there the pin runs at 2.5 MHz on R1 and 25 MHz on R2, and a given input and `K_r` give 1.25 times the 20 MHz count. The `2 MHz` / `20 MHz` block contract stands; no rate, width, duration, count or level stated here applies to that wiring, and the mismatch is open. A prescaler is not permitted: it divides the count and coarsens the step beyond Row 3's 1-count resolution. Not a standalone readout: `ovf` is not on the pin, so a reader taking only `f_out` cannot tell an in-range high-`K` count from an out-of-range one, and has no accuracy claim for a burst above 10,000 pulses unless it also takes `done`, `range` and the corner. A count above 10,000 is not by itself out of range: at the high-`K` corner an in-range input can give more than 10,000 pulses (for example Row 10's calculated 16,271 at 100 pA on R1, user `clk` at `20.2 MHz`; `DR-0002-calc.py` calculates 16,479 once the DRAFT 0.77 pF and 15 mV comparator-offset terms are added; neither is a measured minimum, and the 100 pA end stays extrapolated, 45 of 45 corners), while an input between the overflow level and the bottom of the range (the `ovf` row gives the levels and how they move with `K_r`) also gives more than 10,000 pulses with no overflow, out of range and carrying no accuracy claim. Telling them apart takes `done`, the `range` setting and the corner, as for `count`. A pulse count is a reading only over a gate that includes every pulse of exactly one completed conversion and no pulse of any other, completed or abandoned. A gate holding several conversions is not a reading: four complete R2 conversions of 8,192 counts, each with `ovf` low, sum to 32,768, the same as one overflow. A new `start` during a conversion abandons it and its pulses belong to no `count`. It cuts short an R1 high phase in progress; on R2, if the pulse gate is already open (not during reset or the head start), one more pulse rises on the `clk` edge that samples that `start` (a runt if the restart also selects R1; `rtl/current_adc_ctrl.sv:93-107`). So the reader takes its opening baseline after its own priming, after every earlier pulse has reached that baseline and before the first count pulse, and it stays open until the last pulse has been accumulated, not merely until `done`: on R2 the last pulse rises on the `clk` edge that sets `done`, and at the pinned counter (two synchronizer stages, then the adder, on the same `clk`) it is accumulated on the third `CLK` edge after that one. No pin of the two-pin die interface (DR-0004 §1) provides the gate, so its source is die wiring (`gf180-ws-run3#17`): at the commit above it is a length in `CLK` cycles that software programs, after a priming interval, and its sequencing against `start` and `done` has no verification cited here (`gf180-ws-run3#17`, which this work was assigned to, is closed). The pin is a `2 MHz` / `20 MHz` switching output inside the block: its effect on the floor is **not yet measured**. The Rows 5 and 6 floor benches cover the internal `2 MHz` count-clock strobe on R1, at schematic level (`sim/floor/`) and extracted (`sim/pex/`, `comparison.json` `row6_gate`: at most 0.519 pA at 125 °C over 15 units at one `vbias`). Neither has a `f_out` driver or load, `current_adc_macro` has no `f_out` port, R2 is off (`20 MHz` is not covered) and the supply is an ideal source with no series impedance (so they cannot show a shared-rail aggressor). The switching output driver, its load and floor coupling on R2 are open for #5, and the pin is not excluded from the floor. The rates are at the block boundary, the digital output before any pad, ESD structure, package or board; no load or edge-rate figure is guaranteed, and none is assumed with a source (an allowance is open). On DRAFT R3 (`range[1:0]` = `10`, and `11` treated as `10`) the pin's behaviour is not specified: every figure here is R1/R2 only. Not a free-running rate: the pin does not oscillate at a rate set by `I` |

An input above the top of the selected range gives fewer than 100 counts at
nominal `K_r` (fewer than 62 at the low-`K` corner at `vbias` = 1.0 V, fewer than
48 at `vbias` = 1.1 V; DR-0002 §6.3). The count is still reported; its accuracy
after calibration is not specified.

That is 24 signal-level pads, two of them analog, counting the proposed `f_out`.
The 24 counts the signal ports listed in this table; it is not a bond-pad budget.
[DR-0005](decision-records/DR-0005-ctrl-ports.md) (`Status: proposed`) adds
`rst_n` and `busy` to `current_adc_ctrl` and appends them to this table only when
ratified. DR-0005 says `rst_n` adds no die bond pad (it joins the digital core
reset net) and does not say whether `busy` is bonded; bonding `busy` adds one
pad (25). The physical pad budget waits on an explicit bonding decision. A chip
that integrates the block needs pads for what it bonds; the pad table is the
integrator's.

## 5. Consumers

The requirement rows the first consumer imposes, read from
[`gf180-antifuse`](https://github.com/2AMLogic/gf180-antifuse) at
`c1c0dc18a73a976d4dd35f50f800a68e8dbc89ae` on 2026-12-06.

| Requirement | Consumer's value | This table | Verdict |
|---|---|---|---|
| Input node voltage | Bit-line read bias 1.0 V ± 10 % (0.9 V to 1.1 V): `spec/candidate3-read-bias-decision.md`, Regions I and II keep the same bias | Row 7 (DRAFT): `vbias` 0.9 V to 1.1 V | Meets by construction on `vbias`: tie `vbias` to the read rail; transient and offset closure wait on #3/#5 (Row 7 DRAFT) |
| Smallest current to resolve | Programmed read current at least 1.25 nA at every one of 45 corners (the chosen read-bias arrangement) | Row 1 (RATIFIED R1/R2); Rows 4, 5, 6 (DRAFT) | In ratified R1 range (100 pA to 10 nA). At 27 °C, meets DRAFT Row 4's ±5 % hand budget at nominal supply and nominal `K_r` (4.7 % on R1); supply extremes, kickback, Monte Carlo and low-`K` (5.6 % to 6.3 %) stay open until #3/#5. At 125 °C it needs a floor under 12.5 pA: with the tightened `≤ 1 pA` amp allowance (DR-0003 §4), DR-0002 §2.5 predicts 2.5 pA to 3.5 pA at 1 µs lifetime (inside 12.5 pA), rising to 32 pA–33 pA at a pessimistic 10 ns lifetime (past 12.5 pA), so 125 °C remains open until #5 + silicon |
| Largest current | The consumer's decision table states minima only (up to 3.99 µA for a fallback arrangement). Its read current is access-device limited and does not depend on the filament resistance, and no maximum is stated there | Row 1: RATIFIED to 1 µA (R1/R2); DRAFT R3 to 100 µA | Chosen `s3_vb_track` minimum (1.25 nA) sits on ratified R1; no maximum is stated by the consumer. Currents above 1 µA (such as the rejected fallback minima 2.33 µA / 3.99 µA) wait on DRAFT R3 |
| Sneak path | Unprogrammed-cell current `I_zero,f` at most 32 pA (3.2e-11 A) under the chosen read-bias arrangement `s3_vb_track`: `spec/candidate3-read-bias-decision.md`. That figure is the consumer's solver resolution floor, so leakage below it is unresolved there. (14 pA, `1.4e-11` in the same file, is the rejected `s0_placeholder` bias; `spec/architecture.md` states no sneak-current value.) | Rows 1 (RATIFIED R1) and 5 (DRAFT) | Not met, and not attempted: 32 pA is below the 100 pA range bottom and 3.2x the 10 pA DRAFT floor candidate. At nominal `K_r` on R1 it reports a count above 10,000 with `ovf` low (32 pA is above the 30.5 pA overflow level, so it can be told from a zero-input reading, which overflows at 27 °C): out of range, carrying no accuracy claim, and not "below floor" in §2's sense. At the high-`K` corner (overflow level 33.6 pA to 49 pA, DR-0002 §2.6) it overflows: `ovf` goes high, so by §2 the reading is below floor, and it cannot be told from a zero input by `ovf` alone. Neither case reports a value. It still separates a programmed cell (at least 1.25 nA) from an unprogrammed one at every temperature |
| Pads | A site and pad assignments are reserved by the consumer's issue #779 (in progress); its standalone frame has 48 signal slots, all assigned | §4: 24 listed signal ports, counting the proposed `f_out`; bonding DR-0005's proposed `busy` would add one pad (§4) | Open on the consumer's side. §4 lists the ports; the bond-pad count is not fixed until a bonding decision |

No other consumer is named here as of 2026-12-06. The fleet's dependency map
(`repos.yml` in `2AMLogic/2am`, which `REUSE.md` cites) could not be read when
this was written, so the absence of a recorded edge is not claimed.

## 6. Disposition of the draft table

The draft stood in `README.md` from the first commit until this record. Each row
was tested against a calculation, device data or a sibling record.

| Draft row | Draft target | Draft stretch | Disposition | Status in this PR | Tested against |
|---|---|---|---|---|---|
| Input current range | 100 pA to 100 µA | 10 pA to 1 mA | Core 100 pA to 1 µA (R1, R2) ratified (resolvability near 100 pA governed by DRAFT Rows 5/6); R3 (1 µA to 100 µA) held DRAFT; stretch dropped | **RATIFIED** (R1, R2); DRAFT (R3) | Calculation ([DR-0002](decision-records/DR-0002-range-and-floor.md) §3, §4; [`DR-0002-calc.py`](decision-records/DR-0002-calc.py)) and the consumer's currents |
| Selectable ranges | at most 3 | none | 2 direct-integrator ranges (R1, R2) ratified; R3 held DRAFT | **RATIFIED** (R1, R2); DRAFT (R3) | Calculation ([`DR-0002-calc.py`](decision-records/DR-0002-calc.py)): 4 ratified decades need two 100:1 ranges; R3 reserved for 6 decades |
| Quantization | 2 % | 1 % | Stated at worst-case low-`K` corner (`≤ 2.2 %` across PVT, `vbias` and Row 9 clock; `1.0 %` nominal); held DRAFT pending comparator `V_cm` and trip-divider verification | DRAFT | Calculation: count is inverse in current ([DR-0002](decision-records/DR-0002-range-and-floor.md) §4, §6.1); upsizing `C` overflows 15-bit counter |
| Accuracy after calibration | ±5 %, all PVT | ±2 % | Conditions, shortfalls and temperature tiers written in; held DRAFT | DRAFT | Budget in [DR-0002](decision-records/DR-0002-range-and-floor.md) §6; statistical row without MC (`sky130-sar-adc` precedent) |
| Zero-input floor, 27 °C | 50 pA | 10 pA | Candidate moved to 10 pA / 1 pA; held DRAFT pending kickback sim | DRAFT | Device data ([DR-0002](decision-records/DR-0002-range-and-floor.md) §2); kickback uncomputed (`sky130-sar-adc` precedent) |
| Floor at 125 °C | reported, no bound | none | Concrete DRAFT bound candidate added (`≤ 50 pA` total / `≤ 10 pA` extracted-sim); amp allowance tightened | DRAFT | Device data, physics estimate ([DR-0002](decision-records/DR-0002-range-and-floor.md) §2.5), and TI DDC112 comp (§7) |
| Input node voltage change | 50 mV | 20 mV | Definition made exact; held DRAFT pending transient sim and R3 | DRAFT | Calculation ([DR-0001](decision-records/DR-0001-topology.md) §2, [DR-0002](decision-records/DR-0002-range-and-floor.md) §5); transients and R3 uncomputed |
| Conversion time | 20 ms | 2 ms | Kept, widened to cover overflow, conditioned on Row 9 | **RATIFIED** | Calculation against clock and counter ([`DR-0002-calc.py`](decision-records/DR-0002-calc.py): 16.55 ms max overflow at 19.8 MHz) |
| Clock | 20 MHz | none | Kept with `±1 %` tolerance (`19.8 MHz` to `20.2 MHz`) | **RATIFIED** | Calculation against conversion time, counter headroom, and capacitor area ([`DR-0002-calc.py`](decision-records/DR-0002-calc.py)) |
| Counter width | 24 bits | none | Moved to 15 bits + `ovf` | **RATIFIED** | Calculation ([`DR-0002-calc.py`](decision-records/DR-0002-calc.py)): 20 ms x 20 MHz is 400,000 counts; 16,271 max in-range at 20.2 MHz |
| Supply | 3.3 V ± 10 % | none | Kept; comparator `V_cm` gate recorded (Rows 3–7 DRAFT) | **RATIFIED** | Sibling records and PDK device menu |
| Temperature | −40 °C to 125 °C | none | Kept as functional operating range and PVT-verification scope; precision/floor temperature tiers explicit | **RATIFIED** | Sibling records and TI DDC112/LMP7721 comps (§7) |
| Area | 0.03 mm² | 0.015 mm² | Candidate moved to 0.05 mm² / 0.035 mm²; held DRAFT pending #3/#6 layout | DRAFT | Sibling record: comparator 0.0206 mm²; 40 % R1/R2 core allowances uncomputed ([DR-0003](decision-records/DR-0003-reuse.md) §6) |

The draft's floor bound and range bottom were 2x apart, which left a reading at
the range bottom accurate only to ±50 %. Row 4a (DRAFT) now says what a reading
near the bottom is worth.

## 7. Market context and commercial comparables

Every externally observable row (Rows 1–13, including 4a and 4b, and the proposed
§4 `f_out` readout) is positioned against active commercial TI parts with public
datasheets:

- **TI DDC112** (`SBAS085B`, rev. Oct 2004; lifecycle ACTIVE) and **TI DDC118**
  (`SBAS325B`, rev. Apr 2009) — commercial current-input integrating ADCs, the
  closest functional comparables to this block.
- **TI ICL7135C / TLC7135C** (`SLAS074D`, rev. Sep 2003) — a dual-slope ADC
  whose `BUSY`·`CLK` output carries the result as a pulse burst, the closest
  public precedent for the proposed one-wire readout.
- **TI LMP7721** (`SNOSAW6E`, rev. Dec 2014) — an ultra-low input-bias-current
  precision amplifier, used as the high-temperature / low-leakage front-end
  reference.

This canary is an open-PDK (gf180mcu) on-die current monitor designed for compact
co-integration (~0.05 mm² area candidate) with no on-chip voltage reference,
no trim network and no serial interface (`CLAUDE.md`), rather than a standalone
28-pin precision bench IC. Where a row lags DDC112/DDC118, the architectural
trade-off is stated explicitly below.

| # | Row | This block (status) | Commercial comp | Comp value | Market rationale |
|---|---|---|---|---|---|
| 1 | Input range | 100 pA to 1 µA (**RATIFIED** R1/R2); 1 µA to 100 µA (DRAFT R3) | TI DDC112 / DDC118 | DDC112: 50–350 pC internal FS (~100 pA–700 nA continuous at `T_INT` = 500 µs..1 s; 1000 pC Range 0 needs external 250 pF cap); DDC118: 12–350 pC internal FS (~12 pA–875 nA continuous at `T_INT` = 400 µs..1 s) | Ratified 1 µA internal top beats both comps' continuous internal full-scale tops (~700 nA on DDC112, ~875 nA on DDC118) without external capacitors. Bottom end (100 pA) sits 2x–8x above their lowest 1 s full scale (~50 pA / ~12 pA) because Row 8 caps conversion time at `≤ 20 ms` instead of `1 s` (reach-for-speed trade); R3 awaits compact divider in #3 |
| 2 | Selectable ranges | 2 x 100:1 (**RATIFIED**); 3rd range (DRAFT) | TI DDC112 / DDC118 | DDC112: 7 FS ranges + ext. cap; DDC118: 8 FS ranges | Minimal 2-range core covers 4 decades without external components |
| 3 | Quantization | `≤ 2.2 %` worst-case low-`K`, `1.0 %` nominal (DRAFT) | TI DDC112 | 20-bit, DNL ±0.005 % rdg max | ~5.5 bits at the `≤ 2.2 %` worst-case low-`K` corner (~6.6 bits at nominal `K_r`, 13.3 bits at range bottom) vs 20-bit standalone IC; chosen to fit the 15-bit counter and 0.0043 mm² cap without oversampling/delta-sigma complexity |
| 4 | Accuracy after calibration | ±5 % candidate after calibration (DRAFT; 4.7 % R1 nom only) | TI DDC112 | INL ±0.025 % rdg max | 200x looser than standalone precision ADC; adequate for on-die test-chip cell screening (antifuse 1.25 nA vs 32 pA separation) without dual-integrator CDS or factory trim |
| 4a | Accuracy after calibration, near bottom | ± floor candidate after calibration (DRAFT) | TI DDC112 | Offset 600 ppm FSR max | Explicitly bounds small-current readings to ± floor instead of reporting noise as a value |
| 4b | Accuracy before calibration | +62 % / −32 % over supply, +19 % / −15 % at 3.3 V before calibration (DRAFT) | TI DDC112 | Range error ±5 % FSR untrimmed | 12x looser over supply because `CLAUDE.md` forbids an on-chip reference generator or trim network; external-reference calibration is the intended mode of use (and clamping `V_trip` at `1.65 V ± 1 %` in #3 is a path to narrow the supply term) |
| 5 | Floor, 27 °C | `≤ 10 pA` candidate (DRAFT) | TI DDC112 / LMP7721 | DDC112 `I_B`: 0.1 pA typ / 10 pA max at 25 °C; LMP7721 `I_B`: ±20 fA max at 25 °C (static DC input-bias specs) | ~100x above DDC112's `0.1 pA typ` (at its `10 pA max` ceiling) and far behind a discrete electrometer front-end like LMP7721. Both comp lines are static input-bias-current specs, not whole-block floors with dynamic comparator kickback (kickback gated on #5) |
| 6 | Floor, 125 °C | `≤ 50 pA` total / `≤ 10 pA` extracted-sim candidate (DRAFT) | TI DDC112 / LMP7721 | DDC112 `I_B`: 2 pA typ / 50 pA max at +75 °C (design-ensured, SBAS085B p.3; specified to +85 °C only); LMP7721 `I_B`: ±900 fA max at 85 °C, ±5 pA max over −40/+125 °C | ~25x above DDC112's `2 pA typ` (within its `50 pA max` +75 °C ceiling at a 50 °C higher temperature) and 10x looser than LMP7721's electrometer front end; both comp lines are static input-bias-current specs without dynamic kickback, and this row remains gated on #5 extracted strobe-running sim and silicon lifetime |
| 7 | Input node voltage | `vbias ± 50 mV` candidate (DRAFT) | TI DDC112 | Input DC bias 2 mV max | Looser than DDC112's 2 mV DC bias, but comfortably inside the first consumer's ±100 mV read-bias tolerance (`1.0 V ± 10 %`) |
| 8 | Conversion time | `≤ 20 ms` incl. overflow (**RATIFIED**) | TI DDC112 / DDC118 | DDC112: `T_INT` 500 µs–1 s continuous (50 µs min non-continuous); DDC118: `T_INT` 400 µs–1 s continuous (50 µs min non-continuous) | 5 µs to 5 ms in-range: R2's 5 µs minimum beats both comps' 50 µs non-continuous floor by 10x (and their 400–500 µs continuous floors by 80x–100x), R1's 50 µs minimum matches their non-continuous floor, and the 16.55 ms max overflow at 19.8 MHz sits well inside their 1 s maximum `T_INT` |
| 9, 10 | Clock, counter | `20 MHz ± 1 %`; 15-bit parallel + `ovf` (**RATIFIED**) | TI DDC112 / DDC118 | DDC112: `CLK` 1–12 MHz; DDC118: 4 or 16–19.2 MHz; 20-bit serial out | Plain parallel count + `ovf` omits a serial interface per `CLAUDE.md` |
| 11 | Supply | 3.3 V ± 10 % (**RATIFIED**) | TI DDC112 / DDC118 / LMP7721 | DDC112/118 AVDD 4.75–5.25 V; LMP7721 1.8–5.5 V | Competitive single lower rail on a 3.3 V open PDK (±10 % vs DDC112's ±5 %) |
| 12 | Temperature | −40 °C to 125 °C functional scope (**RATIFIED**; tiered floor/accuracy DRAFT) | TI DDC112 / LMP7721 | DDC112 −40/+85 °C specified performance; LMP7721 −40/+125 °C | Extends +40 °C above DDC112's +85 °C ceiling as a functional operating range and PVT-verification scope (not guaranteed performance, since Rows 4–6 stay DRAFT at 125 °C) |
| 13 | Area | `0.05 mm²` candidate (DRAFT) | No public die-area comp found | Public datasheets report package footprint, not die area | On-die area budget cannot be benchmarked against packaged commercial IC datasheets |
| — | `f_out` readout pin (§4) | Gated pulse burst, one pulse per count clock (PROPOSED, not ratified) | TI ICL7135C / TLC7135C; TI DDC112 | TLC7135 (`SLAS074D`, "BUSY Output"): `BUSY`·`CLK` burst carries the result as a pulse count, 10,001 integrate pulses plus the de-integrate pulses, result = total − 10,001, with separate OVER RANGE and UNDER RANGE pins; its `CLK` is supplied from outside, maximum operating frequency 1.2 MHz minimum, 2 MHz typical ("Recommended Operating Conditions"); DDC112: `DCLK` supplied by the reader, rated to 12 MHz (U, Y) or 15 MHz (UK, YK); 28 pins for two channels, serial `DOUT`/`DCLK`/`DVALID` | Like the TLC7135 burst, `f_out` carries the result as a count of count-clock pulses over one conversion, and unlike a rate-proportional current-to-frequency part its rate is fixed (Row 9) and the input is in the count. Burst length differs: `f_out` has no fixed offset to subtract, its burst is `N` pulses (100 to 10,000 in range at nominal `K_r`, 32,768 on overflow, 16.38 ms nominal on R1), where the TLC7135 burst carries its 10,001 integrate pulses first. The TLC7135 has separate OVER RANGE and UNDER RANGE pins; `f_out` has neither, no in-band out-of-range flag and no under-range indication: `ovf` is on the parallel bus only, so `f_out` is not a standalone readout and a reader needs `done`, `range` and the corner (§4). Unlike the DDC112's reader-clocked readout, `f_out` is paced by the block's count clock and guarantees no minimum high phase (§4). On R2 the burst is at up to `20.2 MHz` with a 24.75 ns high phase at 50 % `clk` duty, above these comparables' clock ratings; the die wiring at a pinned commit counts it with a pin-clocked counter but clocks the block at 25 MHz, outside Row 9 (RTL, not silicon; §4), and the minimum pulse width and gate timing are not yet evidenced. The TLC7135 count is linear in the input with a fixed 10,001 offset that the same burst removes, while `f_out`'s `N = K_r / I` is inverse and needs a separate reference conversion (§3). The upside over the 17-wire parallel bus (`done`, `ovf`, 15 `count` bits) is conditional on leaving `count[14:0]` and `ovf` unbonded, which also gives up the in-band overflow flag: with `ovf` kept, `start`, `done`, `ovf` and `f_out` read the block on four signal wires. Per channel that is parity at best with the DDC112's five readout signals (`DCLK`, `DXMIT`, `DIN`, `DOUT`, `DVALID`) for two channels, not a saving (its 28 pins include the integrator capacitors). The listed signal ports here rise from 23 to 24 because the bus is kept (bond pads depend on a bonding decision, §4). Rate-proportional parts (TI LM331, ams TSL237) are not offered: DR-0004 §5 declines one |

## 8. Decision records

| Record | Subject |
|---|---|
| [DR-0001 Topology](decision-records/DR-0001-topology.md) | Virtual-ground integrating ADC against a capacitor at the input node and against a current-controlled oscillator |
| [DR-0002 Range and floor](decision-records/DR-0002-range-and-floor.md) | Switch leakage data, floor candidates, ranges, counter, quantization coupling, error budgets (numeric checks in [`DR-0002-calc.py`](decision-records/DR-0002-calc.py)) |
| [DR-0003 Reuse](decision-records/DR-0003-reuse.md) | Comparator by pinned reference, integrating amplifier designed here, area budget, what #3 must pin |
| [DR-0005 Controller ports](decision-records/DR-0005-ctrl-ports.md) | `rst_n` reset, `busy` status and mid-conversion `start` restart for `current_adc_ctrl` (proposed; not in §4's port table; bears on §4's pad count) |
| [DR-0004 Die interface](decision-records/DR-0004-die-interface.md) | The block's interface to the die: the current-input and frequency-output pins, and each Run 3 user's current against the block's range and floor (proposed; the basis of §4's `f_out` row) |

## Ratification

This record's PR is ratified when both reviewer keys (EE and market), neither an
author of the PR or of the design, approve its current head and the PR merges
through `.loom/scripts/merge-pr.sh`. For this partial ratification, only the
rows marked **RATIFIED** in §1 become binding on merge; rows marked **DRAFT**
remain non-binding candidates until closed and ratified by follow-on decision
records. A new push starts the reviews again.
