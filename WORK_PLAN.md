# Work Plan

Backlog snapshot from current GitHub label state, maintained by the Guide role.

The body below is a snapshot of GitHub label state as of the last merged docs-maintenance PR — it may lag live labels until the next one merges. The `_Generated:` stamp at the top of the generated region dates the snapshot; `git log -1 -- WORK_PLAN.md` finds the merge that wrote it.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

<!-- guide:plan-body:start -->
_Generated: 2026-12-25T05:30:26Z (snapshot; compare against live labels)_
## Operator Attention: Merge-Risk-Hold Pileup

Judge-approved PRs under a hold (`loom:blocked` or `loom:operator`) — a human merge decision, or the prerequisite shown, is missing.

_None._

## Very Important

`loom:very-important` (one counts per workspace); every stage takes these first.

_None._

## Important

`loom:important`; taken before unlabelled work.

- **#67**: Set and record ngspice tolerances for the floor, comparator and input-node benches, then re-run them

## Ready

Human-approved issues (`loom:issue`) ready for implementation — excluding held (`loom:blocked`/`loom:operator`/`loom:frozen`), `loom:building`, and issues with an open linked PR (native admission `OPEN_PR`; listed under Issues with Open PRs).

- **#67**: Set and record ngspice tolerances for the floor, comparator and input-node benches, then re-run them
- **#68**: Add a CI workflow that runs the signoff gate and unit tests, then attest repo hygiene
- **#69**: Run the transfer grid at vbias 0.9 V and 1.1 V to cover the binding cases of spec Rows 1 and 3
- **#71**: Run mismatch Monte Carlo on the integrating amplifier offset and combine it with the comparator offset

## Issues with Open PRs (Not Dispatchable)

`loom:issue` issues an open linked PR already holds — native admission would refuse them (`OPEN_PR`); listed with the PR and its stage, not counted above.

_None._

## In Progress

Issues currently being built (`loom:building`).

- **#15**: Add the f_out row to target-spec §4 once PR #10 is on main
- **#70**: Extract the analog macro parasitics and re-run the floor and transfer benches on the extracted netlist

## PRs Awaiting Review

PRs waiting on Judge (`loom:review-requested`).

_None._

## Approved (Awaiting Merge)

PRs that passed review (`loom:pr`); unmarked PRs are queued for Champion auto-merge, PRs marked `*(held …)*` are not (the hold decides).

_None._

## Proposed

Issues carrying `loom:curated`.

- **#15**: Add the f_out row to target-spec §4 once PR #10 is on main *(curated)*
- **#67**: Set and record ngspice tolerances for the floor, comparator and input-node benches, then re-run them *(curated)*
- **#68**: Add a CI workflow that runs the signoff gate and unit tests, then attest repo hygiene *(curated)*
- **#69**: Run the transfer grid at vbias 0.9 V and 1.1 V to cover the binding cases of spec Rows 1 and 3 *(curated)*
- **#70**: Extract the analog macro parasitics and re-run the floor and transfer benches on the extracted netlist *(curated)*
- **#71**: Run mismatch Monte Carlo on the integrating amplifier offset and combine it with the comparator offset *(curated)*

## Proposed (Architect / Hermit)

_None._

## Epics

_None._

## Backlog Balance

| Bucket | Count |
|------|-------|
| Operator merge-risk holds | 0 |
| Very important | 0 |
| Important | 1 |
| Ready (`loom:issue`, net of holds/building/open-linked-PRs) | 4 |
| In Progress (`loom:building`) | 2 |
| Held, no other bucket | 2 |
| PRs awaiting review | 0 |
| Approved PRs awaiting merge | 0 |
| Curated | 6 |
| Architect / Hermit proposals | 0 |
| Active epics | 0 |
<!-- guide:plan-body:end -->
