# design — `current_adc_macro` Analog Schematic Netlists (`GF180MCU-D`)

SPICE netlists for the pad-free virtual-ground current-integrating ADC analog core (`current_adc_macro`), implementing [`spec/target-spec.md`](../spec/target-spec.md), [`DR-0001`](../spec/decision-records/DR-0001-topology.md), [`DR-0002`](../spec/decision-records/DR-0002-range-and-floor.md), and [`DR-0003`](../spec/decision-records/DR-0003-reuse.md):

- `vendor/comparator.spice` (`sha256: 0df618e73b1f0736aac33c786eac58e5a7381f55b3a4e41dc4eb56d9a8ad0d8a`): byte-for-byte vendored `comparator_dut` netlist from `2AMLogic/gf180-comparator` at pinned commit `cc289f9b5237be377ef2224008f7a524d99616d4` (`reuse.lock.json`).
- `current_adc_macro.spice`: top-level analog macro netlist combining:
  1. `current_adc_bias`: supply-derived PMOS/poly-resistor reference supplying `~10 µA` `comp_ibias` to `comparator_dut` and `p_bias` to the integrating amplifier.
  2. `current_adc_amp`: in-tree PMOS-input (`pfet_03v3` common-centroid `4 × 10u/1u` per side) two-stage Miller-compensated op-amp (`1.541 pF` MIM `C_c` + `2 kΩ` `ppolyf_u_1k` `R_z`), achieving `> 91 dB` DC gain, `11.34..33.94 MHz` GBW loaded by `7.7 pF + comparator_dut`, `> 70°` phase margin, and `< 5 µV` systematic offset across extreme PVT corners (`sim/verify_analog_ngspice.py`).
  3. Matched 10-unit Option-B MIM integration bank (`19.440 × 19.440 µm` `cap_mim_2f0_m4m5_noshield` = `0.7706 pF`/unit: `1` unit = `0.7706 pF` for R1, `+9` units = `7.7058 pF` for R2) with `Metal4` bottom plates driven by low-impedance `amp_out`.
  4. `DR-0002` §2.1/§2.2 Bias-2 low-leakage NMOS switches (`XM_rst`, `XM_range`, `XM_park`, `nfet_03v3` `W=1u, L=2u`, `V_GS <= -0.9 V` when off with both terminals `>= vbias`).
  5. Matched interdigitated `ppolyf_u_1k` `VDD/2` trip divider (`120 kΩ / 120 kΩ`) + `0.7706 pF` MIM kickback filter feeding `comparator_dut.vinn`.
