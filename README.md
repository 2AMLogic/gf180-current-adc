# gf180-current-adc

A Current-input integrating ADC on the [gf180mcu](https://github.com/google/gf180mcu-pdk) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — cocotb + Icarus and Yosys/OpenROAD on the digital side, xschem + ngspice
on the analog side.

It measures a small current over a wide range and reports it as a number: the
current charges a capacitor, a counter counts clock cycles until a comparator
trips, and the count is the reading. The first intended use is reading the
current through a memory cell on a test chip, where the same instrument has to
cover a conducting cell and a nearly open one.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Specification phase.** Nothing is designed yet, nothing has been taped out,
and nothing has been measured.

There is no schematic, no testbench, no RTL and no layout. The target
specification is in [`spec/target-spec.md`](spec/target-spec.md), taken through
issue #2; design and simulation wait on issue #3 (the simulation harness) and
its split issues #5 to #7.

Deliberately out of scope until the single-range converter is verified: a
voltage-input mode, an on-chip reference current, a serial interface of its
own, and automatic range selection. The device being measured and the circuit
that biases it belong to the chip that uses this block.

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using gf180mcu, not just this repo.

## Target specification

The target table is [`spec/target-spec.md`](spec/target-spec.md): a
current-input integrating ADC partially ratified on its direct-integrator core
— **100 pA to 1 µA across two 100:1 ranges (R1, R2)**, a 15-bit count with
`ovf`, `≤ 20 ms` conversion time on a `20 MHz ± 1 %` clock, `3.3 V ± 10 %`
supply and `−40 °C to 125 °C` functional operating range and PVT-verification
scope. The top range extension R3 (`1 µA to 100 µA`), worst-case low-`K`
quantization (`≤ 2.2 %`, Row 3), accuracy after and before calibration (Rows
4/4a/4b), 27 °C and 125 °C zero-input floor candidates (`≤ 10 pA` and `≤ 50 pA`,
Rows 5/6), input-node voltage (Row 7) and area (`0.05 mm²`, Row 13) remain
**DRAFT** pending issue #3/#5/#6 simulation and layout verification. Each row states its status, commercial comparable, what it
was tested against and how it departed from the draft that stood here until
issue #2; the reasoning is in the decision records under [`spec/`](spec/README.md).
No row is measured yet: the rows are design-to bounds, and issue #3 and its
split issues measure the design against them.

The table's status line says whether it is ratified. Ratification is a merged
PR. A separate EE reviewer and a separate market reviewer, neither the author
of the PR or of the design, read centrally pinned instructions and record their
reviews against the PR's current head; the operator then ratifies, and the
`2am/ratification` status turns green. The review instructions are not stored
in this repo, and a new push to the PR starts the reviews over.

## Repo layout

```
design/        schematics (xschem)
flow/          synthesis + place-and-route (Yosys, OpenROAD)
layout/        GDS + DRC/LVS reports (klayout-tools driven)
measurements/  silicon characterization (empty until tape-out)
rtl/           Verilog sources
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
verification/  cocotb testbenches
WORK_LOG.md    record of merged PRs and closed issues (Guide-maintained)
WORK_PLAN.md   backlog snapshot from label state (Guide-maintained)
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
