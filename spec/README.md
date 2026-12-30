# spec/

The target specification and its decision records. Nothing here is measured in
silicon: the rows are design-to bounds. What the simulation and layout records
show against them is restated in
[DR-0006](decision-records/DR-0006-recorded-evidence-and-status.md). A measured
result supersedes a figure in these records only by a later record that says
why.

## Target specification

[`target-spec.md`](target-spec.md) holds the target table, the definitions of
reading, floor, "below floor" and accuracy, the calibration procedure, the
interface (port list) and the requirement rows the first consumer imposes. Each
row carries its disposition against the draft that stood in the top-level
`README.md` until issue #2, and the calculation, device data or sibling record it
was tested against.

## Decision records

A decision record is required whenever a value or approach in the target table
is set, changed or scoped. Each one decides a single subject and carries a
`Status` line.

| Record | Subject |
|---|---|
| [`DR-0001-topology.md`](decision-records/DR-0001-topology.md) | Virtual-ground integrating ADC, against a capacitor at the input node and against a current-controlled oscillator with a gated counter |
| [`DR-0002-range-and-floor.md`](decision-records/DR-0002-range-and-floor.md) | Switch leakage data, floor bounds, ranges, counter and timing, error budgets. For Row 8 timing including the controller reset, see [DR-0004 §2.2](decision-records/DR-0004-die-interface.md#22-f_out-frequency-output) |
| [`DR-0002-switch-leakage.spice`](decision-records/DR-0002-switch-leakage.spice) | The device-model calculation behind every leakage figure in DR-0002 |
| [`DR-0002-calc.py`](decision-records/DR-0002-calc.py) | Deterministic Python verification script reproducing every derived count, time, overflow threshold, area and error-budget figure in `target-spec.md` and DR-0001..DR-0004 |
| [`DR-0003-reuse.md`](decision-records/DR-0003-reuse.md) | Comparator by pinned reference, integrating amplifier designed here, area budget, what issue #3 must pin |
| [`DR-0004-die-interface.md`](decision-records/DR-0004-die-interface.md) | The block's interface to the die: the current-input and frequency-output pins, and each Run 3 user's current against the block's range and floor (proposed, ratified by its own procedure) |
| [`DR-0005-ctrl-ports.md`](decision-records/DR-0005-ctrl-ports.md) | Digital controller reset, busy status, and mid-conversion restart |
| [`DR-0006-recorded-evidence-and-status.md`](decision-records/DR-0006-recorded-evidence-and-status.md) | What the committed simulation and layout records show against each spec row; the `Design stage` token, the measured-area field and the DRAFT row statuses restated against them |
| [`DR-0007-switch-junction-declarations.md`](decision-records/DR-0007-switch-junction-declarations.md) | The three switches' declared junction sizes set to the drawn ones, the check that holds them, and what that does to DR-0002's floor figures (proposed) |

To change a row: add a new `DR-NNNN-<slug>.md` with the next unused number,
state what it supersedes and why, and commit it with the spec change it
justifies. Never edit a ratified record after the fact.

## Ratification

Ratification is a merged PR, and the status line merges with it. A record's PR
opens with `Status: proposed`; before any review is requested, the status line
is set to `Status: RATIFIED` or, for a partial ratification, explicitly marks
which rows are `RATIFIED` and which remain `DRAFT` (matching `CLAUDE.md` and the
`sky130-sar-adc` precedent). A change to a spec row or bound needs an EE review
and a market review; a process record needs only the EE review. The reviewers
must be distinct, and neither may have authored the PR or the design. They
follow centrally pinned instructions and record their reviews against the
current head; a new push starts the reviews again. Reviewer files are kept out
of this repository.

## Accuracy wording

Every accuracy figure in this repository says "after calibration" or "before
calibration". An input below the floor is "below floor", never a value.
