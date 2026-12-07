# verification — Mixed-Signal Cocotb + Icarus Verification Suite

- `tb_current_adc.sv`: Mixed-signal SystemVerilog harness pairing `rtl/current_adc_ctrl.sv` with a SPICE-calibrated real-charge behavioral model of `current_adc_macro` (`C_R1 = 0.7706 pF`, `C_R2 = 7.7058 pF`, `V_trip = VDD / 2`, `comparator_dut` StrongARM + NOR SR latch memory) and an independent `f_out` rising-edge counter.
- `test_current_adc.py`: Cocotb 2.x + Icarus Verilog testbench (`5/5` tests + `--verify-mutation` negative-control check) covering reset/idle invariants, R1 (`100 pA .. 10 nA`, incl. `1.25 nA` antifuse read) and R2 (`10 nA .. 1 µA`) calibrated accuracy & exact `f_out == count` pulse agreement, reserved R3 encodings (`10`/`11`), zero-input below-floor saturation (`count = 32,767`, `ovf = 1`, `32,768` `f_out` pulses), and a floor-leakage sensitivity log. **The 100 pA range bottom is unverified: the zero-input floor is not measured at any corner (issue #5); only the digital contract is asserted there.** The bench is a digital/behavioral model; there is no formal flow.

## Reproduction

```bash
uv run --with cocotb python3 verification/test_current_adc.py --verify-mutation
```
