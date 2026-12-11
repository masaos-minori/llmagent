## Goal
- Make `classify_changes.py` report a split archival rename (a tracked file deleted in the work tree beside an added or untracked file of the same name in its sibling `done/` directory) as a blocking warning, and make the commit workflow name `git worktree` instead of `git stash` for baseline checks.

## Priority
Medium

## Scope
- **In-Scope**: the `split-rename` warning, its inclusion in the blocking set and exit code 1, fixtures for it, and one size-neutral sentence in the commit workflow.
- **Out-of-Scope**: repairing a split rename automatically; changing `manage_workitem_stage.py`; other warnings of the tool; the other tooling Issues of the same review.
- **Dependencies**: Sequencing only: the toolwf001, planfin001, and procspec001 Plans also edit rows of `tools/TOOL_DESCRIPTIONS.md`, each a different row (compatible).

## Background
- During the audout001 documentation change a verification step ran `git stash` and `git stash pop`; the pop restored the work tree but not the index, so the staged rename `issues/X -> issues/done/X` became an added `issues/done/X` plus an unstaged deletion of `issues/X`. Commit `f3286249f` recorded the added file and kept `issues/X` tracked; commit `8cb591b78` removed it (git history).
- `tools/classify_changes.py` parses porcelain entries into `Change` objects and warns on `partly-staged` and `unmerged` (`classify` lines 158-181); `blocking` is true for those two warnings (lines 119-123). It has no rule for a deleted-unstaged path with a same-name path under its `done/` sibling.
- `skills/git-commit-and-sync/workflow.md` Phase 6 says "Do not recreate, revert, or `git stash pop` anything" (line 221) and does not say how to check a baseline instead.
- The workflow file is exactly at its size ceiling: `check_skill_size.py --headroom` reports 22914 B, ceiling 22914 B, headroom 0 B.

## Problem
A commit can silently keep both copies of an archived work item, and the duplicate is found only by reading `git status` afterwards.

## Reason for Change
The cost of the incident was a follow-up commit; the detection is a small addition to a read-only tool the commit workflow already runs.

## Implementation Intent
Detect the pair from the porcelain entries (no extra git call) in `classify`, report it with both paths, and treat it like `partly-staged` for the exit code. Edit the workflow text without growing it.

## Requirements
- `REQ-001`: `classify` MUST emit `WARN split-rename: <old> -> <new>` for a tracked path deleted in the work tree (index unchanged) when a staged-added or untracked path exists whose directory is `<old directory>/done` and whose file name is the same, and the warning MUST make `blocking` true (exit 1).
- `REQ-002`: A clean staged rename, a deletion with no `done/` twin, and an addition under `done/` with no deleted original MUST NOT produce the warning.
- `REQ-004`: The `classify_changes.py` row of `tools/TOOL_DESCRIPTIONS.md` MUST state the new warning and exit condition.
- `REQ-003`: `skills/git-commit-and-sync/workflow.md` MUST name `git worktree` rather than `git stash` for baseline checks, and its size MUST NOT exceed 22914 bytes.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/tools/test_classify_changes.py` | Add porcelain fixtures for the split archival rename (staged add or untracked file beside an unstaged deletion), a clean staged rename, and an unrelated deletion with a same-name addition elsewhere | No test pins the split state; the fixtures must fail first | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | Existing tests at lines 45-165 build entries with `_z` and call `cc.classify`; none has a deleted-unstaged path beside an added `done/` path (checked in Step 2) | `tests/tools/test_classify_changes.py` | Verified |
| `tools/classify_changes.py` | Add the `split-rename` warning to `classify` and to the blocking set | `classify` flags `partly-staged` and `unmerged` only; a deleted-unstaged path with a `done/` twin passes silently | REQ-001, REQ-002; AC-1, AC-2 | `Change` properties (lines 66-110), `Classification.blocking` (lines 119-123), `classify` (lines 158-181); size 10299 bytes (checked in Step 2) | `tests/tools/test_classify_changes.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Update the `classify_changes.py` row: the new warning and the exit-1 condition | The row says "exit 1 on partly staged or unmerged paths" and lists the flagged states | REQ-001, REQ-004; AC-5 | Row of `classify_changes.py` at line 152 of the table (checked in Step 3) | N/A: documentation-only | Verified |
| `skills/git-commit-and-sync/workflow.md` | Name `git worktree`, not `git stash`, for baseline checks, size-neutrally | The Phase 6 text forbids `stash pop` as a recovery but does not warn against `stash` for baseline checks | REQ-003; AC-4 | Line 221 of the workflow; `tools/check_skill_size.py --headroom` reports 22914 B against a 22914 B ceiling, headroom 0 B (checked in Step 2) | N/A: instruction file; checked by the skill size and reference checkers | Verified |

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
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_validation_gate_defs.py` | Maps `tools/classify_changes.py` and the commit skill to gates; read, never edited | REQ-001 |
| `tools/manage_workitem_stage.py` | Creates the staged archival renames whose split state is detected; read, never edited | REQ-001 |
| `skills/git-commit-and-sync/SKILL.md` | Core rules list the forbidden commands the workflow sentence must stay consistent with | REQ-003 |
| `tools/check_skill_size.py` | Defines the size ceiling that makes the skill edit size-neutral | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): the split fixture (both the staged-add and the untracked variants) yields the warning and `blocking`.
- AC-2 (REQ-002): the clean-rename and unrelated fixtures yield no warning.
- AC-3 (REQ-001, REQ-002): the existing tests of the tool pass unchanged.
- AC-4 (REQ-003): the sentence exists and `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md` reports no regression.
- AC-5 (REQ-004): the `classify_changes.py` row names the `split-rename` warning and `uv run python tools/check_tool_descriptions_sync.py` passes.
- AC-6: ruff, mypy, bandit pass on the tool and `uv run python tools/run_validation_gates.py` passes.

## Tests
- `REQ-001`, `REQ-002`: fixtures in `tests/tools/test_classify_changes.py` built with `_z`, for `" D issues/X"` with `"A  issues/done/X"` and with `"?? issues/done/X"`, a clean `R` entry, and a deletion paired with an addition in an unrelated directory.
- Mutation check: remove the new rule and confirm the split fixtures fail.
- `REQ-003`: the size checker and the skill reference checker.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` row of `classify_changes.py` (REQ-004) and one sentence in `skills/git-commit-and-sync/workflow.md` (REQ-003). No `docs/*.md` change.

## Assumptions
- The tool-description row is edited by this Plan only for `classify_changes.py`; the other Plans edit other rows.
- The split state is recognized from two entries: a worktree-only deletion (`index` blank, `worktree` `D`) and an added (`A`) or untracked (`??`) path whose parent is the deleted path's parent plus `done`. Both variants are tested because the exact index state after a stash round trip depends on the git version (the incident left the file committed before the state was inspected, so the exact entry was not recorded: UNK-01).
- The sentence replaces words elsewhere in the same file so the net size does not grow; the implementation measures with `check_skill_size.py` before and after.
- Compatible overlap on `tools/TOOL_DESCRIPTIONS.md` with the toolwf001, planfin001, and procspec001 Plans: each edits a different tool's row; re-read the file before editing.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact porcelain entry of the added `done/` file right after a `git stash pop` is not recorded | The incident was inspected after the commit | Cover both the staged-add and the untracked variants in the fixtures | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_classify_changes.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/classify_changes.py` | Modify | Medium: run by the commit workflow for every split commit | 0 | High (100% single author) | not applicable (not rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 133 | High (100% single author) | not applicable (not rsynced) |
| `skills/git-commit-and-sync/workflow.md` | Modify | Medium: instruction file read by every commit run; at its size ceiling | 5 | High (96% single author) | not applicable (not rsynced) |

## Design
- Path B (4 target files), decided in Step 3 after the tool-description row was found to name the exit condition. Python quality baseline for `tools/classify_changes.py`: measured at implementation start; diff-cover `N/A: no scripts/ change`.
- Detection: after the per-entry loop in `classify`, collect the paths of worktree-only deletions and the paths of staged additions or untracked entries; for each deleted path `d`, a candidate is `dirname(d)/done/basename(d)`; a match produces the warning. This uses only the porcelain entries the tool already parses.
- Workflow text: one sentence in Phase 6 or Phase 4; to stay at 22914 bytes, shorten a wordy sentence of the same file by at least the added bytes.
- Consumer scan: `classify` and `Classification.blocking` are used inside the tool and its tests only; no other module imports them (`rg` checked in Step 3: only `tools/_validation_gate_defs.py` names the path as a gate pattern). Predictable fallout: the `tools/TOOL_DESCRIPTIONS.md` row (row 3) and the skill size ceiling (row 4); no tool added or removed; no pinned count.

## Implementation steps
1. **Phase 1: Fixtures**
   - [ ] Add the split-rename, clean-rename, and unrelated-deletion fixtures and confirm the first fails (REQ-001, REQ-002, REQ-003; `tests/tools/test_classify_changes.py`)
2. **Phase 2: Detection**
   - [ ] Add the `split-rename` warning and include it in `blocking` (REQ-001, REQ-002; `tools/classify_changes.py`)
3. **Phase 3: Tool description**
   - [ ] Update the `classify_changes.py` row (REQ-004; `tools/TOOL_DESCRIPTIONS.md`)
4. **Phase 4: Workflow sentence**
   - [ ] Name `git worktree` for baseline checks without increasing the file size (REQ-003; `skills/git-commit-and-sync/workflow.md`)
5. **Phase 5: Verification**
   - [ ] Run the tests, ruff, mypy, bandit on the tool, `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`, a smoke run of the tool on the live tree, and `uv run python tools/run_validation_gates.py` (REQ-001 to REQ-004; `tools/classify_changes.py`, `skills/git-commit-and-sync/workflow.md`). No file under `scripts/` or `config/` changes, so no deploy step is required.

### Release units
**Unit**: split-rename | **Phases**: 1, 2 | **Reason**: the Phase 1 split fixtures fail until the Phase 2 rule lands, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/classify_changes.py` | Unit | `uv run pytest tests/tools/test_classify_changes.py -q` | New fixtures fail before Phase 2, pass after |
| `tools/classify_changes.py` | Lint, type, security | `uv run ruff check`, `uv run mypy`, `uv run bandit` on the file | No findings |
| `skills/git-commit-and-sync/workflow.md` | Size and references | `uv run python tools/check_skill_size.py --headroom skills/git-commit-and-sync/workflow.md`; `uv run python tools/run_validation_gates.py` | No regression; Pass |

## Risks
- **Risk**: a false positive on a legitimate state (a file deleted while another with the same name is added under `done/` on purpose) → **Mitigation**: both must be the same file name in sibling directories; the warning is a stop-and-check, not an action, and the fixture for an unrelated pair pins the negative case.
- **Risk**: the skill sentence grows the file past its ceiling → **Mitigation**: net-zero edit measured with `check_skill_size.py`.
- **Risk**: the exact porcelain shape differs from the fixtures → **Mitigation**: both variants are tested (UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Add the porcelain fixtures in `tests/tools/test_classify_changes.py` | Completed | — | 20261211-141010 |  |
| 2 | Add the `split-rename` rule in `tools/classify_changes.py` | Completed | — | 20261211-141010 |  |
| 3 | Name the worktree approach in `skills/git-commit-and-sync/workflow.md`, size-neutrally | Completed | — | 20261211-141010 |  |
| 4 | Verification: tests, lint, type, bandit, skill size, validation gates | Completed | — | 20261211-141010 | verification ran before archive: targeted 29 passed; end-of-batch full suite 19251 passed, 1 skipped (exit 0); coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change); ruff/mypy/bandit on the tool clean; check_skill_size headroom 23 B; smoke run exit 0; run_validation_gates all reported gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-110951_01_tests_tools_test_classify_changes.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-110951_02_tools_classify_changes.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261211-110951_03_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261211-110951_04_skills_git-commit-and-sync_workflow.md.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261211-104222_gitrename001_detect-split-archival-renames.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-105400
- **Evidence revision**: 836584277e06dd899e5a89b9e9226d0665fc19ac
- **Related target files**: `tests/tools/test_classify_changes.py`, `tools/classify_changes.py`, `tools/TOOL_DESCRIPTIONS.md`, `skills/git-commit-and-sync/workflow.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes 1; Background (classify has no split-rename rule) | `tests/tools/test_classify_changes.py` | 1 | AC-1, AC-2, AC-3 | Split fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria 2 | `tests/tools/test_classify_changes.py` | 1 | AC-1, AC-2, AC-3 | Clean-rename and unrelated fixtures | Explicit in issue |
| REQ-003 | Issue Required Changes 3; Constraints (skill size) | `tests/tools/test_classify_changes.py` | 1 | AC-1, AC-2, AC-3 | `check_skill_size.py --headroom` | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes 1; Background (classify has no split-rename rule) | `tools/classify_changes.py` | 2, 5 | AC-1, AC-2 | Split fixtures; mutation check | Confirmed by repository evidence |
| REQ-002 | Issue Acceptance Criteria 2 | `tools/classify_changes.py` | 2, 5 | AC-1, AC-2 | Clean-rename and unrelated fixtures | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (classify has no split-rename rule) | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | Split fixtures; mutation check | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact; tool row found in Step 3 | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-5 | `check_tool_descriptions_sync.py` | Derived from confirmed evidence |
| REQ-003 | Issue Required Changes 3; Constraints (skill size) | `skills/git-commit-and-sync/workflow.md` | 4, 5 | AC-4 | `check_skill_size.py --headroom` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-110951 -->
