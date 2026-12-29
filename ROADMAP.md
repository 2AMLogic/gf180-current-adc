# Roadmap

gf180-current-adc is a current-input integrating ADC on the open gf180mcu PDK,
designed and verified by AI agents: a current charges a capacitor, a counter
runs until a comparator trips, and the count is the reading. It is driving
toward a converter whose ratified core (100 pA to 1 µA over ranges R1 and R2, a
15-bit count with `ovf`, `≤ 20 ms` per conversion on a `20 MHz ± 1 %` clock,
`3.3 V ± 10 %`, `−40 °C to 125 °C`) has a recorded result behind every spec row,
climbing the README's stage ladder `spec` → `schematic-sim` →
`layout-DRC-LVS-clean` → `extracted-verified` → `silicon`. As a canary it has a
second job: every gap it hits in klayout-tools is filed against the tool
([`CLAUDE.md`](CLAUDE.md), "Friction protocol").

Status as of 2026-12-21, `main` @ `41b1c1d`. This file orders the work. It is
not evidence and it sets no spec value: the evidence of record is
[`spec/target-spec.md`](spec/target-spec.md), the decision records under
[`spec/decision-records/`](spec/README.md) (above all
[DR-0006](spec/decision-records/DR-0006-recorded-evidence-and-status.md)), and
[`signoff/README.md`](signoff/README.md). Where this file and those disagree,
they win. `WORK_PLAN.md` is a generated snapshot of the tracker, not direction.

## Where it stands

- **Stage: `layout-DRC-LVS-clean`, carried by the analog macro only**
  ([`README.md`](README.md) status block; DR-0006 §1). Designed and simulated,
  not taped out, nothing measured in silicon.
- **Spec: partially ratified.** Rows 1 and 2 (R1, R2) and Rows 8 to 12 are
  RATIFIED. Rows 1 and 2 for R3, and Rows 3, 4, 4a, 4b, 5, 6, 7 and 13 are
  DRAFT (`spec/target-spec.md` status line; DR-0006 §3). DR-0004 (die
  interface) and DR-0005 (controller ports) are on `main` as `Status: proposed`.
- **Analog macro:** schematic benches across PVT under [`sim/`](sim/README.md)
  (amplifier open loop, floor, transfer, input node, comparator), and a layout
  of 224.0 × 196.0 µm (0.043904 mm²) that is DRC-clean and LVS-matched
  ([`layout/`](layout/README.md); DR-0006 §2.1, §2.3). The LVS match is on
  topology, device count and W/L, not on MIM capacitance.
- **Controller:** RTL with a cocotb bench (5 of 5 tests, 35 of 35 mutants
  killed) and a mixed check through the RTL; a first-run synthesis and
  place-and-route response, with no DRC or LVS record and no signoff
  ([`rtl/`](rtl/README.md), [`tb/`](tb/README.md), [`flow/`](flow/README.md);
  DR-0006 §2.2, §2.4).
- **Signoff baseline:** `tier: none`, T1 2 of 22 items met. Only item 1 (design
  sources) is attested, once per partition (`signoff/README.md`, from #46).
- **Not done, as DR-0006 §4 and §5 record it:** no parasitic extraction and
  nothing re-simulated on an extracted netlist; no Monte Carlo; solver
  tolerances unset, so the floor, comparator-offset and most input-node
  readings sit below ngspice's default tolerance band; floor and transfer grids
  at `vbias` 1.0 V only; no accuracy figure for Rows 4a and 4b; `measurements/`
  empty.
- **Area:** the macro plus the controller is larger than the Row 13 candidate of
  0.05 mm² under either recorded controller figure (DR-0006 §3, Row 13).
- **Tracker:** no issue is ready to build. The three open issues are #15 (held
  with PR #20), #21 (blocked on #20) and #11 (an automated digest, not a work
  item).

## Now

- **Cite the evidence that already exists into the signoff manifest**, T1 items
  2 to 5 and 9, one item per change, each with the limit it has to disclose.
  `signoff/README.md` ("Unresolved checks", 1 and 4) names this as the next
  item to take up. No issue is filed for it yet.

## Next

The repository names each of these as an open gap and says what would close it.
It does not order them against each other (see the open questions).

- **Set and record tighter solver tolerances, then re-run** the floor,
  comparator and input-node benches, and check each result against both the
  solver tolerance band and the bench's own measurement resolution (DR-0006
  §5, "Solver tolerances", "Tolerance band", "Floor resolution"). DR-0006
  names that re-run as what would close its tolerance-band limit; it does not
  by itself make a reading a resolved value. The comparator's systematic
  offset is also below that bench's 0.04 mV strobe step, which a solver
  tolerance does not change
  ([`sim/comparator/README.md`](sim/comparator/README.md), "Measurements" and
  "Results"; DR-0006 §2.1). Keep "below floor" wherever a floor reading is
  under the floor bench's resolution, 8 fA in the committed record
  ([`sim/floor/README.md`](sim/floor/README.md), "Results"; `CLAUDE.md`). The
  Row 5 gate cannot be called met without the re-run.
- **Extract the macro and re-simulate on the extracted netlist.** This is the
  `extracted-verified` rung (DR-0006 §4), T1 item 7, and the reading Row 6
  names as its gate.
- **Monte Carlo** for the random offset and noise terms that hold Rows 3, 4 and
  7 DRAFT (DR-0006 §3, §5 "Nominal devices"); T1 item 6.
- **Cover the `vbias` corners** the floor and transfer grids leave out: Row 3's
  binding worst case at 1.1 V and Row 1's high-`K` overflow at 0.9 V (DR-0006
  §5, "`vbias` scope").
- **Take the controller to a layout record:** a DRC and LVS run on the routed
  controller, the two unrun power reads of `flow/README.md`, gate-level and
  parasitic timing, and the PDN and tap-pitch warnings in
  `flow/reports/par.json` (DR-0006 §2.4). The flow ran in a different cell
  family from the one the macro's row pitch follows (DR-0006 §5, "Controller
  library").
- **Attest T1 item 10 (repo hygiene).** CI runs the gate on every pull request
  and push to `main` (`.github/workflows/ci.yml`, #68). Once a run on `main`
  exists, both partitions need an item 10 inventory and an owner's attestation
  (`signoff/README.md`, "Unresolved checks", 3).

## Later

- **Ratify the DRAFT rows**, each by a later decision record once its named
  gate has evidence (DR-0006 §3). An agent does not relax a ratified row to
  make a result pass (`CLAUDE.md`).
- **A measured block area** in the README's `Area` field, which needs a
  DRC-clean, LVS-matched layout of the whole block (DR-0006 §1).
- **A characterization report**, T1 item 8, which has no artifact today.
- **Silicon characterization** under `measurements/`, empty until tape-out
  (`README.md`, "Repo layout"). Row 6 also names silicon for a leakage term the
  PDK does not model.

## Blocked and waiting

- **#15 and PR #20, the `f_out` port row in `target-spec.md` §4.** Parked by an
  operator ruling of 2026-12-19 on PR #20: the open EE and market findings need
  spec decisions, not text edits (`f_out` duty-cycle bounds, the 20 MHz pin
  rate on R2, the sub-count offset, and a 24 or 26 pad count). Blocker: an
  operator decision.
- **#21, scoping the "more than 10,000 pulses" figure to nominal `K_r`.**
  Blocked on PR #20, which adds one of the rows it edits.
- **DR-0004 and DR-0005 ratification.** Both are `Status: proposed`; the
  `f_out` row inherits DR-0004's status (PR #20). Blocker: their ratifying PRs,
  with the reviews `CLAUDE.md` requires and the operator's ratification.
- **Row 13 (area) and the R3 range.** Each waits on a decision record that the
  repository has not written (see the open questions).

## Not planned

- A voltage-input mode, an on-chip reference current, a serial interface of its
  own, and automatic range selection: out of scope until the single-range
  converter is verified (`README.md`). "This block measures a current and
  nothing else" (`CLAUDE.md`).
- The device being measured and the circuit that biases it; they belong to the
  chip that uses this block (`README.md`).
- An input mux or serial readout in this block. The operator's ruling on #12
  kept the block's boundary; its interface is the current-input and
  frequency-output pins, and the rest is die-level
  ([DR-0004](spec/decision-records/DR-0004-die-interface.md)).
- A second design of a sub-block a sibling canary already builds, unless a
  decision record says why (`CLAUDE.md`;
  [DR-0003](spec/decision-records/DR-0003-reuse.md)).
- Reporting an input under the zero-input floor as a value, or an accuracy
  figure that does not say "after calibration" or "before calibration"
  (`CLAUDE.md`; `spec/README.md`).

## Open direction questions

1. Row 13: the block as built is larger than the 0.05 mm² candidate (DR-0006 §3). Should the next record revise the area candidate, or should the design shrink to meet it?
2. R3 (1 µA to 100 µA): no divider exists in the schematic, the layout or the controller. Is the direction a divider that fits Row 13, or a decision record that drops R3?
3. PR #20 is parked on four `f_out` spec decisions (duty-cycle bounds, the 20 MHz pin rate on R2, the sub-count offset, 24 or 26 pads). Should they be settled by re-scoping `f_out` to R1, or by a new decision record for the pin's bounds with PR #20 closed?
4. In what order should the evidence gaps under "Next" be closed (recorded tolerances and re-run, extraction, Monte Carlo, `vbias` corners, controller layout signoff), and is a T1 signoff tier a goal for this block before silicon?
5. Which klt build should the controller's synthesis record be minted under, so that `klt synthesize --check` can re-derive it (`signoff/README.md`, "Unresolved checks", 2)?
