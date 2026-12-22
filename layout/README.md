# layout — Deterministic `current_adc_macro` Generator, LibreLane Views & Signoff (`GF180MCU-D`)

Deterministic `klayout.db` physical layout generator (`gen_current_adc.py`) and end-to-end physical/LVS verification suite (`verify_current_adc.py`) for `current_adc_macro` (**`224.0 × 196.0 µm = 0.043904 mm²`**, `<= 300 × 300 µm`, `< 0.05 mm²` Row 13 target, site/row aligned to `gf180mcu_fd_sc_mcu7t5v0` `0.56 × 3.92 µm`).

## Generated LibreLane Views (`layout/build/`)

| File | Description |
|---|---|
| `current_adc_macro.gds` | Deterministic GDSII (`dbu = 0.001 µm`, 5 nm grid, timestamps disabled) |
| `current_adc_macro.lef` | LEF 5.8 macro abstract with `0.56 µm` track-aligned `Metal2` signal pins, pin `ANTENNAGATEAREA`/`ANTENNADIFFAREA`, vertical `Metal4` `VDD`/`VSS` PDN straps, and exact-complement `OBS` |
| `current_adc_macro.v` | Blackbox Verilog model (`USE_POWER_PINS`) |
| `current_adc_macro.spice` | Self-contained 80-device LVS/signoff SPICE netlist (leaf-first `.subckt` order for single-pass Netgen.LVS), rendered by `spice_export.py` on the standard library alone; `signoff/check_analog_freshness.py` renders the same text to check this view is fresh |
| `current_adc_macro.lib` | Liberty (`.lib`) timing/pin macro model aligned to `gf180mcu_fd_sc_mcu7t5v0` units (`1ns`, `1V`, `1mA`, `1pf`, `pg_pin` `VDD`/`VSS`) |
| `current_adc_macro.socket.json` | `klt.socket/1` boundary & pin-location contract |
| `manifest.json` | Provenance, SHA-256 hashes, pin coordinates, and foundry density report |

## Committed Signoff Evidence (`layout/reports/`)

- `current_adc_macro.drc.json`: `klt drc --deck gf180mcu` report (`status: "clean"`, `violation_count: 0`); `verify_current_adc.py` also runs the native Foundry KLayout `gf180mcu.drc` runset (`variant=gf180mcuD`, `decks=all,-cup`: FEOL, BEOL, Offgrid, Antenna, Density, Dummy fill = `0` violations) and asserts `0` shapes on passivation `(37, 0)`.
- `current_adc_macro.lvs.json`: `klt lvs --deck gf180mcu` report (`status: "match"`, `error_count: 0`, `80/80` devices matched with `combine_devices: false`, `9/9` top-level pins anchored, MOS `L/W`, resistor `R/L/W`, and MIM capacitor plate area/perimeter `A/P` compared; for `cap_mim_2f0_m4m5_noshield`, `A` and `P` are the LVS-verified physical quantities and nominal `C` follows from the Option-B `2.0 fF/µm²` density, while the `subckt-call` `C=0` placeholder parameter is excluded).

## Reproduction

```bash
uv run --no-project --with klayout==0.30.14 python -I layout/gen_current_adc.py
uv run --no-project --with klayout==0.30.14 python -I layout/verify_current_adc.py
```
