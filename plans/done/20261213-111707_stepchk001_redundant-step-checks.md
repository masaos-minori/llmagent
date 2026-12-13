## Goal
- State once, in the validation sequence that already describes `tools/run_validation_gates.py`, that a gate run includes `check_workitem_structure.py --file` for every changed work item file, so a workflow step does not repeat that check after a gate run with no edit in between.

## Priority
Low

## Scope
- **In-Scope**: one sentence in `rules/toolchain.md` that names the overlap and the checks that stay (the pre-read check and the check right after a document is written); a recorded measurement of the overlap in this Plan.
- **Out-of-Scope**: any change to `tools/manage_workitem_stage.py`, `tools/_workitem_stage_parser.py`, or any other tool; any change to the three skill workflow files named by the Issue; the pre-read fail-fast structure check; checker rules, gate definitions, and exit codes; merging the procedure check runners.
- **Dependencies**: Related to the open Issue `procchk001` (unify the procedure check runners) and `compatshim001` (commit-time cost of another gate); neither blocks this Plan and no ordering is required. `N/A: none` otherwise.

## Background
Source Issue claims, verified against master at `21c173e10` (labels per `skills/DESIGN.md`):
- `Explicit in code`: `tools/_validation_gate_defs.py` maps the gate `check_workitem_structure` to `tools/check_workitem_structure.py --file <changed files>` for `issues/*.md`, `plans/*.md`, and `implementations/*.md` in fast mode, so a gate run already checks every changed work item file.
- `Explicit in docs`: the explicit structure checks that the workflows prescribe are `skills/issue-creator/workflow.md` Step 10.4 (right after writing an Issue, with the stated reason that it catches a leftover at the step that produced it), `skills/plan-to-implementation-procedure/workflow.md` "Output structure check" (per generated procedure, before Step 3d), and the pre-read checks in `skills/plan-to-implementation-procedure/workflow.md` Step 2 and `skills/code-implementation/workflow.md` Step 3a. None of them is followed by a gate run in the same workflow step: `skills/code-implementation/workflow.md` Step 3e and Step 6 run the gate once after the edits, and `skills/issue-creator/workflow.md` and `skills/plan-to-implementation-procedure/workflow.md` prescribe no gate run. The Issue's premise that workflow text asks for both an explicit check and a gate run in one step therefore does not hold for the prescribed steps.
- `Operationally observed` (29 session transcripts, 2026-11-29 to 2026-12-13, Bash calls only; a heuristic, not an exact count): 639 `check_workitem_structure.py --file` calls; 59 of them (about 9%) were followed next, ignoring read-only commands, by a `run_validation_gates.py` run with no edit or state change in between. A looser count that ignores edits to other files gives 293, which also contains the required pre-read check followed later by a gate run after implementation edits, so it overstates the overlap. 446 `manage_workitem_stage.py` status or close calls were followed by a gate run within five calls 197 times, and by a structure check on the same file first only 25 times.
- `Explicit in code`: `tools/_inprocess_checks.py` `run_checker` already runs the structure checker in process; each run takes about 0.12 s on this host, so the saving per avoided call is small.
- `Needs confirmation`: whether each of the 59 observed pairs named a file that the gate run also saw as changed. The transcripts cannot show it.

## Problem
Agents repeat a structure check after a gate run that has already covered the same changed work item file, and no instruction says that the gate includes it. The repetition is not prescribed by the workflow text; it comes from the missing statement in the one file that describes the gate run.

## Reason for Change
Each avoided call saves a command, an output to read, and tokens, not wall time. Nothing fails, so the change is not time-sensitive. The measured overlap is small, which is why the change is limited to one sentence instead of a tool option.

## Implementation Intent
Add one sentence to the paragraph of `rules/toolchain.md` "Standard validation sequence" that introduces `tools/run_validation_gates.py`. It states that the run includes the structure check for each changed `issues/`, `plans/`, or `implementations/` document, that repeating that check after the run with no edit in between adds nothing, and that the pre-read check and the check right after a document is written stay as their workflows prescribe. No tool, gate, or workflow file changes. The tool option the Issue proposed (a post-status structure check in `tools/manage_workitem_stage.py`) is not planned: only 25 of 446 status calls were followed first by a structure check on the same file.

## Requirements
- `REQ-001`: `rules/toolchain.md` states that a `tools/run_validation_gates.py` run includes `check_workitem_structure.py --file` for every changed work item file, so repeating it after the run with no edit in between is unnecessary.
- `REQ-002`: The same statement names the checks that stay (the pre-read check and the check right after a document is written, before any gate run) so the sentence cannot be read as permission to skip them, and it adds no more than one sentence and no table, code block, or per-tool detail (`skills/DESIGN.md` "Avoid implementation-reference duplication").

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify: add one sentence to the "Standard validation sequence" paragraph that introduces `tools/run_validation_gates.py` | The only file that describes the gate run as one entry point for a diff; it is loaded with every skill, so the statement reaches the agents that repeat the check | `REQ-001`, `REQ-002`; AC-1, AC-2, AC-3 | The paragraph opening "Run in this order after each implementation step. As one command, the full sequence runs via" exists in this file (checked in Step 3); the file is 11538 B against a 20480 B limit, 8942 B headroom, so no size baseline row is involved (checked in Step 3); `tools/_validation_gate_defs.py` maps the `check_workitem_structure` gate to `issues/*.md`, `plans/*.md`, `implementations/*.md` (checked in Step 2) | `tests/tools/test_run_validation_gates.py` (existing; reads `rules/toolchain.md` for the gate drift check, run only, no edit) | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_validation_gate_defs.py` | Confirms which changed paths the `check_workitem_structure` gate receives | `REQ-001` |
| `rules/tool-gates.md` | Its "When to run which tool" row for work item documents is the table of record the new sentence must agree with (10 B of size headroom, so it is not edited) | `REQ-001`, `REQ-002` |
| `skills/issue-creator/workflow.md` | Step 10.4 is a check that stays, with its stated reason | `REQ-002` |
| `skills/plan-to-implementation-procedure/workflow.md` | Its pre-read check and "Output structure check" stay | `REQ-002` |
| `skills/code-implementation/workflow.md` | Its pre-read check (Step 3a) stays; Step 3e and Step 6 run the gate once after edits | `REQ-002` |

## Acceptance Criteria
- AC-1: `rules/toolchain.md` contains one added sentence that says the `tools/run_validation_gates.py` run includes `check_workitem_structure.py --file` for every changed work item file (`REQ-001`).
- AC-2: The sentence names the pre-read check and the check right after a document is written as checks that stay, and adds no table, code block, or per-tool detail (`REQ-002`).
- AC-3: `uv run python tools/check_skill_size.py` reports no regression, `uv run python tools/run_validation_gates.py drift` passes, and `uv run pytest tests/tools/test_run_validation_gates.py` passes (`REQ-001`, `REQ-002`).

## Tests
- No new test: the change is one sentence of documentation (`REQ-001`, `REQ-002`).
- Run the existing `tests/tools/test_run_validation_gates.py` to confirm the drift coupling to `rules/toolchain.md` still holds (`REQ-001`).

## Documentation Impact
`docs/*.md` needs no update (`REQ-001`, `REQ-002`). The only edited document is `rules/toolchain.md`, which is not under `docs/`.

## Assumptions
- The new sentence reaches the agents that repeat the check, because `rules/toolchain.md` is loaded alongside every skill (`routing.md` "Always load alongside the skill"). This is a judgment, not a measurement (`UNK-01`).
- Overlap judgment (Step 8b): compatible with the Frozen Plan `hookperf001` (hook and suite timing), which also modifies `rules/toolchain.md`. Its edits are the timing statements of sections 6, 7, and 8; this Plan edits one sentence in the "Standard validation sequence" paragraph before section 1. The two regions do not overlap, and the combined growth stays inside the file's 8942 B headroom (this Plan adds about 400 B). Whichever Plan is implemented second re-reads the file before editing.
- The 59-of-639 figure is a lower-bound heuristic for avoidable calls: it counts only a gate run that follows with no edit or state change in between.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the added sentence reduces repeated structure checks after a gate run | Transcripts after the change | Repeat the same transcript count over later sessions and compare with 59 of 639; decide then whether anything more is needed | False |
| UNK-02 | Whether each of the 59 observed pairs named a file the gate run also saw as changed | Per-pair changed-file sets are not in the transcripts | None required; the figure is recorded as an upper bound on avoidable calls in this respect | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `rules/toolchain.md` | Modify | Low: documentation only; read by agents and cited by `tools/run_validation_gates.py` comments, not parsed for prose | N/A | N/A | not applicable (rsynced) |

## Design
- Decision: documentation only, one file. The measurement shows the prescribed workflow steps do not duplicate a following gate run, and the tool option has weak support (25 of 446), so no tool or workflow file changes.
- Predictable fallout check (`workflow-edge.md`): module size is not affected, no `scripts/` or `tools/` file gains code. Skill size: `rules/toolchain.md` has 8942 B of headroom against the 20480 B limit, so no baseline row is needed. Pinned counts: not affected, no list or inventory changes. Tool inventory: not affected, no tool is added or removed. Generated blocks: not affected, no generated-reference domain changes. Consumer scan: not affected, no schema, public API, shared constant, or symbol changes. The one coupling is `tools/_validation_gate_toolchain.py` and the drift check, which transcribe the command sequence from `rules/toolchain.md`, not its prose; Phase 2 runs the drift check to confirm.
- Proposed wording for the implementation to refine, English, one sentence: "For a changed `issues/`, `plans/`, or `implementations/` document, this run includes `check_workitem_structure.py --file`, so repeating that check after it with no edit in between adds nothing; the check before reading a work item and the check right after writing one, before any gate run, stay as their workflows prescribe."

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.
Declare a release unit (see `### Release units` below) when a phase breaks existing callers or
tests until another phase lands (for example a `NOT NULL` column added before its write path):
one line per unit, `**Unit**: {name} | **Phases**: {N, N} | **Reason**: {why the members cannot be
validated alone}`. Phases that land together in one commit cannot be validated alone: declare them
as a unit; `N/A` is only for a Plan whose every phase passes validation alone.

1. **Phase 1: Add the statement**
   - [ ] Add the one sentence to the "Standard validation sequence" paragraph that introduces `tools/run_validation_gates.py` in `rules/toolchain.md` (`REQ-001`, `REQ-002`; row 1).
2. **Phase 2: Verify**
   - [ ] Run `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`, `uv run python tools/run_validation_gates.py drift`, `uv run python tools/run_validation_gates.py`, and `uv run pytest tests/tools/test_run_validation_gates.py` against the edited `rules/toolchain.md` (`REQ-001`, `REQ-002`; row 1).

No deploy step: no `scripts/` or `config/` file changes.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `rules/toolchain.md` | Documentation check: size and gate drift | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md`; `uv run python tools/run_validation_gates.py drift` | Size stays under the limit; no drift reported |
| `rules/toolchain.md` | Unit: existing gate coupling test | `uv run pytest tests/tools/test_run_validation_gates.py` | All tests pass |
| `rules/toolchain.md` | Routing checkers for the changed file | `uv run python tools/run_validation_gates.py` | Every gate Pass |

## Risks
- **Risk**: The sentence is read as permission to skip the pre-read check or the check after writing a document → **Mitigation**: `REQ-002` requires the sentence to name both checks as staying; Acceptance criterion 2 verifies it.
- **Risk**: The gate does not receive a changed file (for example an untracked new file, which the gate never sees) and the sentence misleads → **Mitigation**: the wording says "changed", and the paragraph already states elsewhere in the workflows that `git add -N` is needed for a new file; Phase 1 checks the sentence against `rules/tool-gates.md`.
- **Risk**: The added text affects the gate drift check that transcribes `rules/toolchain.md` → **Mitigation**: Phase 2 runs the drift check and `tests/tools/test_run_validation_gates.py`; the sentence is prose outside any command block.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the one sentence about the gate's structure check to `rules/toolchain.md` | Completed | — | 20261213-113721 |  |
| 2 | Verify size, gate drift, the gate coupling test, and the routing gates for `rules/toolchain.md` | Completed | — | 20261213-113721 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-112828_01_rules_toolchain.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261213-110832_stepchk001_redundant-step-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-111707
- **Evidence revision**: 21c173e10b7fce3f7a94b265225448fc2bfd1fcf
- **Related target files**: `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Implementation Intent; gate mapping in `tools/_validation_gate_defs.py` (checked in Step 2) | `rules/toolchain.md` | 1, 2 | AC-1, AC-2, AC-3 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-002 | Issue Implementation Intent (checks that stay) and Out of Scope; workflow text of the three skills (checked in Step 2) | `rules/toolchain.md` | 1, 2 | AC-1, AC-2, AC-3 | `tests/tools/test_run_validation_gates.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-112828 -->
