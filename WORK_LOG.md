# Work Log

Chronological record of completed work in this repository, maintained by the Guide role.

Entries are grouped by date, newest first. Each entry references the merged PR or closed issue.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

## Archives

## Entries

### 2026-12-31

- **PR #108**: refactor: share transfer grid construction across bias settings
- **PR #107**: sim: reuse mixed-check counter limits in the vbias replay runner
- **Issue #104** (closed): Build each transfer request once with its own bias and current grid
- **Issue #105** (closed): Reuse mixed-check counter limits in the vbias replay runner

### 2026-12-30

- **PR #20**: spec: add the proposed f_out port row to target-spec §4 and count 24 pads (#15)
- **Issue #21** (closed): Scope the "more than 10,000 pulses" out-of-range figure to nominal K_r in target-spec §4 and DR-0004 §2.2 (low-K is 6,190)
- **Issue #15** (closed): Add the f_out row to target-spec §4 once PR #10 is on main

### 2026-12-29

- **PR #102**: sim(floor): cite the #70 tightened-tolerance record; #67 grids still pending

### 2026-12-26

- **PR #100**: sim(pex): add fleet runs beside the first reports and finish the floor, halving and transfer grids (#70)
- **PR #98**: sim(pex): read the floor grid from fleet reports beside the local record (#70)
- **PR #99**: sim(pex): share the deck list between the generator and the reducer (#97)
- **PR #92**: sim: name the solver tolerances once for the bench and PEX scripts (#90)
- **PR #96**: refactor(fv): share the klt launch with the transfer-vbias replay (#95)
- **PR #93**: test(signoff): share the mint tests' file comparison and change report (#89)
- **PR #91**: sim: share the input-node operating points with the amp-offset request generators (#86)
- **PR #94**: refactor(fv): share the klt launch between the two cocotb record writers (#88)
- **PR #87**: sim(transfer-vbias): transfer grid and counts at vbias 0.9 V and 1.1 V (#69)
- **PR #80**: design: declare the switches' junctions as the layout draws them, and check it (DR-0007)
- **PR #85**: refactor(tb): run the record-writing runners on the pinned klt (#82)
- **PR #84**: signoff: one generator array feeds the item 2 scratch build and its claim (#83)
- **Issue #70** (closed): Extract the analog macro parasitics and re-run the floor and transfer benches on the extracted netlist
- **Issue #97** (closed): Share the PEX deck list between generation and validation
- **Issue #90** (closed): Share the solver option names and assignment matcher across bench and PEX scripts
- **Issue #95** (closed): Reuse the shared klt launcher for the transfer-vbias replay
- **Issue #89** (closed): Share the signoff mint tests’ file comparison and change report
- **Issue #86** (closed): Share the 30 operating points between the input-node and amplifier-offset request generators
- **Issue #88** (closed): Share the klt subprocess launch between the two cocotb record writers
- **Issue #69** (closed): Run the transfer grid at vbias 0.9 V and 1.1 V to cover the binding cases of spec Rows 1 and 3
- **Issue #79** (closed): Switch junction sizes differ between the schematic netlist and the layout, lowering the schematic-level floor
- **Issue #82** (closed): Simplify: run the record-writing cocotb runners on the pinned klt and drop the _resolve_fv_cmd fallback ladder
- **Issue #83** (closed): Use one generator command for the item 2 scratch build and its signoff claim

### 2026-12-25

- **PR #78**: pex: extract the analog macro and compare the floor and transfer benches on the extracted netlist (#70)
- **PR #75**: sim: amplifier input-offset Monte Carlo bench and summary (#71)
- **PR #76**: sim: tightened-tolerance decks and solver-band reducer for floor, comparator, input-node (refs #67)
- **PR #74**: ci: run the signoff gate and the unit tests on every pull request (#68)
- **Issue #71** (closed): Run mismatch Monte Carlo on the integrating amplifier offset and combine it with the comparator offset
- **Issue #67** (closed): Set and record ngspice tolerances for the floor, comparator and input-node benches, then re-run them

### 2026-12-22

- **PR #60**: refactor(signoff): drop the layout build from item 1 freshness
- **Issue #58** (closed): Remove the layout build from the item 1 SPICE freshness check

### 2026-12-21

- **PR #64**: fix(sim): publish bench values.json once after reductions succeed
- **PR #62**: fix(signoff): refuse the mint when a re-pin skips an entry
- **PR #57**: feat(signoff): cite analog DRC for item 3 with its coverage declared
- **PR #56**: feat(signoff): attest the analog GDS as T1 item 2 layout evidence
- **PR #55**: fix(signoff): verify analog LVS against the item 1 reference
- **PR #51**: docs: write the roadmap
- **Issue #61** (closed): Publish each completed bench reduction only once
- **Issue #59** (closed): run_signoff.sh --mint publishes records after a skipped re-pin
- **Issue #54** (closed): Disclose the analog DRC deck coverage when grading T1 item 3
- **Issue #53** (closed): Attest the reproducible analog GDS as T1 layout evidence
- **Issue #52** (closed): Check LVS against the current SPICE reference before crediting analog item 4

### 2026-12-17

- **PR #49**: Bump Repo Skills 0.27.11 -> 0.29.20

### 2026-12-15

- **PR #48**: feat(signoff): add mixed-signal T1 baseline with item-1 attestations
- **Issue #46** (closed): T1 baseline — grade the current-input ADC from a clean checkout

### 2026-12-12

- **PR #39**: docs: propose DR-0006; README design stage to layout-DRC-LVS-clean
- **Issue #36** (closed): README status prose and DRAFT row statuses are stale: says nothing is designed, cites closed issues #3/#5/#6

### 2026-12-11

- **PR #45**: refactor(sim): single-source FLOOR_RES_A in sim/nominal_values.py
- **Issue #44** (closed): Single-source FLOOR_RES_A in sim/nominal_values.py (duplicated floor threshold)

### 2026-12-10

- **PR #43**: refactor(sim): single-source nominal C_R1/C_R2 across sim scripts
- **PR #42**: docs(sim/floor): restate -40 C running/kickback range over the 14 readings
- **PR #38**: chore: drop dead sim/harness ignore rules from .gitignore
- **PR #35**: chore(sim): remove the unused sim/harness scaffold
- **PR #34**: chore: remove superseded verification/ smoke bench
- **Issue #41** (closed): Single-source the nominal C_R1 (0.7702 pF) across sim scripts instead of 'must equal' comments
- **Issue #40** (closed): sim/floor/README.md quotes a below-floor reading as a value (-40 C running: 4.4 fA)
- **Issue #37** (closed): .gitignore: drop the dead sim/harness scratch rules (keep the live tb/ and sim/ reports negations)
- **Issue #33** (closed): Remove unused sim/harness scaffold (nothing imports or executes it)
- **Issue #32** (closed): Remove auxiliary verification/ bench superseded by tb/ and sim/mixed-check/

### 2026-12-08

- **PR #30**: feat(flow): wire synthesize and place-and-route requests for current_adc_ctrl
- **PR #29**: test(sim): add mixed check: trip time into the counter model
- **PR #28**: docs(sim): correct stale comments and claims in the bench records
- **PR #26**: test(sim): add the floor, transfer, input-node and comparator fleet benches
- **Issue #27** (closed): sim benches: stale deck header thresholds, a dead node, summary output ordering, and two unpinned constants
- **Issue #7** (closed): Harness bootstrap: Mixed check: trip time into counter model
- **Issue #5** (closed): Harness bootstrap: Analog benches: floor, transfer, input voltage, comparator
- **Issue #3** (closed): Harness bootstrap: integrator, comparator and counter benches
- **PR #24**: fix(tb): keep the run artifacts the fv/mutation records name
- **Issue #23** (closed): tb/run_functional.py: committed mutation records reference deleted mutant logs
- **PR #22**: test(tb): harden the ctrl bench against stale-result restarts
- **Issue #6** (closed): Harness bootstrap: Digital cocotb benches for counter and control
- **PR #19**: feat(macro): build 0-DRC LVS-clean current_adc_macro + RTL/LibreLane views

### 2026-12-07

- **Issue #17** (closed): Refresh DR-0004's quoted floor, budget and overflow figures after PR #10
- **PR #10**: docs: ratify the target specification with topology, range/floor and reuse records
- **Issue #2** (closed): Ratify the target spec
- **Issue #12** (closed): Shared-instrument interface: input mux, ranges for every block, readout through the shared counter
- **PR #14**: docs: propose DR-0004 die interface with per-user current coverage

### 2026-12-05

- **PR #8**: chore: pin klt in layout/toolchain.json and name the digital sibling
- **PR #1**: chore: install Repo Skills v0.27.11
- **Issue #4** (closed): Harness bootstrap: Pin layout toolchain and choose digital sibling
