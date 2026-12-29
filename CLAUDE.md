# gf180-current-adc — agent instructions

Open-source canary block: a Current-input integrating ADC on the gf180mcu PDK,
designed and verified by AI agents — a **mixed-signal** block.

- **PDK**: gf180mcu (open PDK).
  Digital: cocotb + Icarus, Yosys, OpenROAD. Analog: xschem + ngspice.
  Layout, DRC, and LVS go through klayout-tools (`klt`).
- **Friction protocol (the canary's job)**: every time klayout-tools is
  awkward, missing a capability, or wrong for what you need, file an issue at
  `2AMLogic/klayout-tools` describing the tool gap generically — that tracker is
  scoped to the tool, so keep design-specific detail (spec values, this repo's
  content) out of it and describe the gap, not the design.
- **Verification is the product**: no claim without a testbench. Recorded
  results are append-only evidence; a result is not superseded by deletion, it
  is superseded by a later record that says why.
- Spec changes go through `spec/` with a decision record. Agents do not relax
  the ratified spec to make a result pass.
- **Ratification is a merged PR, and the status line merges with it.**
  Open the record's PR with `Status: proposed`. When ready, set
  `Status: RATIFIED` or mark only the ratified rows for a partial ratification.
  Push the status change in the ratifying PR before requesting any review.
  A change to a spec row or bound needs an EE review and a market review; a
  process record (no spec row or bound) needs only the EE review, and a record
  whose classification is unclear gets both. The reviewers must be distinct,
  and neither may have authored the PR or the design. They follow
  centrally pinned instructions and record their reviews against that head.
  Once the operator ratifies and `2am/ratification` turns green, merge that
  head. If you push again, repeat the reviews that apply on the new head
  before the operator ratifies it. Keep reviewer files out of this repo.

- **A reading below the floor is not a number.** The likeliest mistake here is
  reporting a current the circuit cannot resolve. Measure the zero-input floor
  (switch and junction leakage, comparator offset) at every corner first, and
  report any input under it as "below floor", never as a value. Accuracy
  claims apply only after calibration against the external reference current,
  and say so.
- **This block measures a current and nothing else.** Do not add a voltage
  input, a reference generator, a serial interface or the device under test.
  Before designing the comparator or any other sub-block, look for the sibling
  canary that already builds it (`gf180-comparator`, `gf180-sar-adc`,
  `gf180-bandgap`) and take it by a pinned reference; a second design of the
  same thing needs a decision record saying why.

## Harness bootstrap

Copy the analog half from `gf180-sar-adc`: its `sim/` tree has per-testbench
directories for a comparator and a capacitor array with PVT corner records,
which is the pattern this block's integrator and comparator benches need.

Take the digital half (the counter and its control) from the same sibling,
`gf180-sar-adc`, at commit `c7f03db721c45cc8a6f89f9cd6e0922dd361be89`. It is
the only one of the three sibling canaries with a digital half: as of
2026-12-05, `gf180-comparator` and `gf180-bandgap` hold no Verilog and no
cocotb bench. Its `design/sar-logic/` is also the same shape as this block's
digital half: a synchronous state machine with an output register, clocked
from outside and steered by a comparator's decision. Take the pattern by
pinned reference, not the files: RTL in `rtl/`; a cocotb bench in `tb/` run
through `klt functional-verification`, with a mutation record showing the
bench can fail and per-corner results under `tb/reports/<run>/`; and `klt
synthesize`, `klt place-and-route` and `klt sta` drivers in `flow/`.

## Direction

Where this project is going, and what is next, is in [`ROADMAP.md`](ROADMAP.md).
Read it before proposing or planning work. `WORK_PLAN.md` is a generated
snapshot of the tracker, not direction.

<!-- BEGIN LOOM ORCHESTRATION -->
This repository uses [Loom](https://github.com/2AMLogic/loom) for AI-powered development orchestration — see the Loom repository for the full guide (roles, labels, worktrees, configuration). When installed, Loom also writes a locally-substituted copy of that guide to `.loom/CLAUDE.md`.

Work is coordinated through `loom:` labels on issues and pull requests, and the same roles run either under `loom-daemon` or by hand in an attended session — daemon mode is optional. Create the labels once with `.loom/scripts/sync-labels.sh` (an install ships `.github/labels.yml` but does not create the labels on the forge). A pull request ready for review carries `loom:review-requested`; Judge reviews it and applies `loom:pr` (approved) or `loom:changes-requested`; Doctor fixes a `loom:changes-requested` pull request and returns it to `loom:review-requested`. Only a `loom:pr` pull request gets merged, and always via this repo's merge script (`.loom/scripts/merge-pr.sh`) — never a raw forge merge command such as `gh pr merge`. Full state machine: `.loom/docs/label-state-machine.md`.
<!-- END LOOM ORCHESTRATION -->

<!-- BEGIN REPO-SKILLS -->
This repository has [Repo Skills](https://github.com/2AMLogic/repo) v0.29.20 installed —
general repository hygiene and environment commands invoked as `/repo:<command>`. Run
`/repo:help` for the command list, or see `.claude/skills/repo/SKILL.md` for the full
guide. Hygiene commands apply safe, reversible fixes by default and report each
change; run with `--ask` to review first, and `--prune` to allow irreversible
removals. Managed by `install.sh` — edit outside the markers only.
<!-- END REPO-SKILLS -->
