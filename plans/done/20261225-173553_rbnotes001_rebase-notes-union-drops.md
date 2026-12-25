## Goal
- Make `tools/fix_rebase_notes_union.py` write a resolved Execution Status row with its Step cell, refuse a conflict whose two sides name different Steps, and pin both with tests, so a resolved work item keeps every table column.

## Priority
Medium

## Scope
- **In-Scope**: capture and re-emit the Step cell in the resolved row; a `step differs` refusal; two test changes (the union pin asserts the full row, one new refusal pin); local mutation checks.
- **Out-of-Scope**: new conflict kinds (multi-line blocks, non-row conflicts); any change to how rebases are run; the Started/Completed/Notes merge rules; `tools/TOOL_DESCRIPTIONS.md` (its row at `:271` describes the tool without naming the row shape, so no edit is needed).
- **Dependencies**: N/A: none

## Background
The tool resolves rebase conflicts where two sessions recorded the same Execution Status row (remote side first, incoming side second). It was found while adding its first companion test (`plans/done/20261225-095249_toolcov001_four-untested-tools-lack.md`), whose union assertion starts at the description cell so that it would not freeze the defect. No gate, hook, or skill runs the tool; it is invoked by hand during a rebase. The Issue's line citation for `ROW` (`:36-38`) drifted: at HEAD `2a26569fc` the pattern is at `tools/fix_rebase_notes_union.py:32-35` and the row writer at `:83-89` (checked in Step 2).

## Problem
`ROW` matches the Step cell `(?:[1-9]\d*|—)` without a capture group, and the writer builds `"| {d} | {s} | {st} | {c} |{n} |\n"` from the description onward, so a resolved row has five cells where the table has six. Measured in Step 2 on a copy of an archived plan with a one-row conflict: the resolved line starts `| Add the identity-row ...` and `uv run python tools/check_workitem_structure.py --file` reports `Execution Status row outside the vocabulary: ... has status '2026-12-25'` — the damage is detected, but only as a shifted-cell symptom, and only if the checker is run. A resolved row without its Step number also cannot be found by `manage_workitem_stage.py set-step-status`.

## Reason for Change
The tool is the documented way to resolve Execution Status conflicts between sessions, which happens routinely; its output must be safe to commit.

## Implementation Intent
Add a named capture group for the Step cell to `ROW`, refuse when the two sides carry different Steps (the same shape as the existing Status refusal), and write the Step back as the first cell. Update the union pin to assert the six-cell row and add one pin for the Step refusal. Direct route: two files, no open design decision.

## Requirements
- `REQ-001`: Capture the Step cell in `ROW` and write it as the first cell of the resolved row; a resolved row has the column count of its table.
- `REQ-002`: When the two sides name different Steps, refuse with `refused <path>: step differs (<a> vs <b>)`, exit 1, file unchanged.
- `REQ-003`: Update the union pin to assert the full six-cell row, and add a Step-mismatch refusal pin in `TestRefusals`; the existing refusal messages, exit codes (0, 1, 2) and merge rules stay as they are.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/fix_rebase_notes_union.py` | Capture the Step cell in `ROW` (`:32-35`); compare it between sides next to the Status check (`:76-80`); emit it in the row writer (`:83-89`). | The writer drops the Step cell, so every resolved row is one column short. | REQ-001, REQ-002; AC-1, AC-2 | itself (checked in Step 2) | `tests/tools/test_fix_rebase_notes_union.py` | Verified |
| `tests/tools/test_fix_rebase_notes_union.py` | Change the union pin's expected row to include the Step cell; add `test_step_mismatch_is_refused_and_file_unchanged` to `TestRefusals`. | The current pin starts at the description cell on purpose and must now assert the whole row. | REQ-003; AC-1, AC-2, AC-3 | `tests/tools/test_fix_rebase_notes_union.py:41-101` (checked in Step 2) | itself | Verified |

### Direct route details
- `tools/fix_rebase_notes_union.py`: location: `ROW`, the status check, the row writer; method: `(?P<step>[1-9]\d*|—)` as the first group, refuse on `ma.group('step') != mb.group('step')` before the Status check, `"| {step} | {d} | ..."` in the writer; validation: the two mutations in `AC-3` and `uv run pytest tests/tools/test_fix_rebase_notes_union.py -q`.
- `tests/tools/test_fix_rebase_notes_union.py`: location: `TestRowUnion` first def and `TestRefusals`; method: expected row `| 1 | step | Completed | 2026-12-24 | 2026-12-26 | remote note | incoming note |`, and a conflict whose sides are Step 1 and Step 2 refused with `step differs`; validation: the `AC-3` mutations and `uv run pytest tests/tools/test_fix_rebase_notes_union.py -q`.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_workitem_structure.py` | Read-only: the detector of a shifted row, used in `AC-2`. | REQ-001 |
| `tools/manage_workitem_stage.py` | Read-only: `set-step-status` finds rows by Step, the consumer harmed by the defect. | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-003): a one-row conflict resolves to a row whose cell count equals the table's, with the Step first; `uv run pytest tests/tools/test_fix_rebase_notes_union.py -q` passes (baseline 7 passed, 9 expected).
- `AC-2` (REQ-001): `uv run python tools/check_workitem_structure.py --file <a copy of an archived plan after a resolved one-row conflict>` reports no finding (baseline: 1 finding, status `2026-12-25` outside the vocabulary).
- `AC-3` (REQ-002, REQ-003): the union pin fails when the Step is dropped from the writer again, and the new pin fails when the step comparison is removed; the repo is unchanged afterwards.
- `AC-4` (REQ-001 to REQ-003): the Status refusal, the multi-line refusal, the no-conflict path and exit codes 0, 1, 2 behave as before (existing pins unchanged and passing); only the two target files are in the diff.

## Tests
- `test_single_row_keeps_status_larger_stamp_and_joins_notes_remote_first` (changed, `REQ-001`, `REQ-003`): expects the leading Step cell.
- `test_step_mismatch_is_refused_and_file_unchanged` (new, `REQ-002`, `REQ-003`): Step 1 versus Step 2 refuses, exit 1, file bytes unchanged.

## Documentation Impact
N/A: the tool's row in `tools/TOOL_DESCRIPTIONS.md` (`:271`) does not describe the row shape; no `docs/` change.

## Assumptions
- Both sides of a same-row conflict carry the same Step; a difference means the sessions renumbered rows and is not safely resolvable (stated as an assumption: no recorded case of a Step mismatch was found; the refusal is the conservative reading).
- The placeholder Step `—` is valid on both sides and compares equal to itself.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a real Step mismatch can occur after a session renumbers rows. | No recorded rebase conflict with differing Steps. | Recommended and adopted: refuse (exit 1) rather than pick a side; the owner can relax it later. Not blocking. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/fix_rebase_notes_union.py` | Modify | Low: manual CLI, no importer, no gate or hook (`rg -l fix_rebase_notes_union` outside plans, issues and tests: `tools/TOOL_DESCRIPTIONS.md` and the audit report) | N/A | N/A | none: `tools/` is not deployed |
| `tests/tools/test_fix_rebase_notes_union.py` | Modify | Low: its own pins only | N/A | N/A | none |

## Design
1. `ROW` gains `(?P<step>[1-9]\d*|—)`; the surrounding pattern and the other groups are unchanged, so every row that matched before still matches.
2. The step comparison runs before the Status comparison so the refusal names the first difference; both refusals print the file and leave it unwritten (the file is written only after every block resolves, `:91`).
3. Compatibility: the resolved line gains one cell; callers that parsed the old five-cell output do not exist (no importer or gate), and the new shape equals the input shape.
4. Step 2 corrections to the Issue: the line citations drifted (`ROW` at `:32-35`, writer at `:83-89`), and its Unknown about `check_workitem_structure` is answered (it detects the shifted row, indirectly).
5. Overlap: no other open Plan or Issue targets these two files (`uv run python tools/check_plan_target_overlaps.py` reports none for them); toolcov001, which created the test module, is archived.

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] No preparation needed: the companion module and fixtures exist (REQ-003; `tests/tools/test_fix_rebase_notes_union.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Capture the Step cell in `ROW`, add the step refusal, and emit the Step in the writer (REQ-001, REQ-002; `tools/fix_rebase_notes_union.py`)
   - [ ] Update the union pin, add the step-mismatch pin, and run the two mutations of `AC-3` (REQ-003; `tests/tools/test_fix_rebase_notes_union.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run `uv run pytest tests/tools -q`, the `AC-2` check on a copy, and the standard validation gates (`run_validation_gates.py`); no deploy: `tools/` is not deployed (REQ-001 to REQ-003; both target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/tools/test_fix_rebase_notes_union.py` | Unit | `uv run pytest tests/tools/test_fix_rebase_notes_union.py -q` | 9 passed (7 + 2 new or changed) | 7 passed (2026-12-25) |
| `tools/fix_rebase_notes_union.py` | Mutation | drop the Step from the writer; remove the step comparison; re-run the pins | each mutation fails its matching pin; repo restored | 7 pins pass |
| resolved work item | Detector | run the tool on a copy of an archived plan with a one-row conflict, then `check_workitem_structure.py --file` | no finding | 1 finding (status `2026-12-25` outside the vocabulary) |
| `tools/` | Suite | `uv run pytest tests/tools -q` | all pass | 3942 passed |
| diff-cover baseline (Step 5 record) | N/A: no `scripts/` Python target | `rules/toolchain.md` section 7 applies to `scripts/` rows | N/A | N/A: no scripts/ Python target |

## Risks
- **Risk**: a stricter Step refusal blocks a conflict a session would have resolved by hand → **Mitigation**: the refusal prints both Steps and leaves the file unchanged, so the operator resolves that row manually, as before the tool existed
- **Risk**: the fixed writer hides that earlier resolved files already lost their Step → **Mitigation**: `uv run python tools/check_workitem_structure.py` over `plans/` and `implementations/` is the detector; this Plan does not repair already-committed rows (none are known)

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Capture and re-emit the Step cell, add the step refusal (`tools/fix_rebase_notes_union.py`) | Completed | — | — |  |
| 2 | Update the pins and run the mutations (`tests/tools/test_fix_rebase_notes_union.py`) | Completed | — | — |  |
| 3 | Run the suites, the `AC-2` check, and the gates (both target files) | Completed | — | — | tests/tools 3943 passed; both mutations fail the pins |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-164931_rbnotes001_rebase-notes-union-drops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-25
- **Evidence revision**: eadadb91c1fd67a40353a5af16f3cdc8453f2eed
- **Related target files**: `tools/fix_rebase_notes_union.py`, `tests/tools/test_fix_rebase_notes_union.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; `tools/fix_rebase_notes_union.py:32-35,83-89` | `tools/fix_rebase_notes_union.py` | Phase 2 step 1 | AC-1, AC-2 | Validation plan rows 1, 3 | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2 | `tools/fix_rebase_notes_union.py` | Phase 2 step 1 | AC-3, AC-4 | Validation plan rows 1, 2 | Explicit in issue |
| REQ-003 | Issue Required Changes bullets 3-4 | `tests/tools/test_fix_rebase_notes_union.py` | Phase 2 step 2 | AC-1, AC-3, AC-4 | Validation plan rows 1, 2 | Explicit in issue |
