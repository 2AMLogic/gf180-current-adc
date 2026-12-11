# SPDX-License-Identifier: Apache-2.0
"""Nominal conversion constants, defined once for every sim script that converts with it.

`C_R1` is one 19.44 x 19.44 um Option-B MIM unit in farads (`XC_r1` in
`design/current_adc_macro.spice`). R2 is that unit plus nine more of the same size (`XC_r2_0` to
`XC_r2_8`): `R2_UNITS` units, `C_R2` farads. `FLOOR_RES_A` is the floor-bench resolution in
amperes: one ngspice `vntol` (1 uV) over the 100 us window across `C_R1` (7.702 fA rounded to
8 fA), under which a reading is reported as "below floor", never as a value. A change to the unit
or threshold moves all of them together.
"""

C_R1 = 0.7702e-12
R2_UNITS = 10
C_R2 = R2_UNITS * C_R1
FLOOR_RES_A = 8e-15  # one ngspice vntol (1 uV) over the 100 us window across C_R1 (7.702 fA rounded to 8 fA)
