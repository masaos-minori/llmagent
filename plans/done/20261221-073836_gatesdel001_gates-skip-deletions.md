## Goal
- Make `tools/run_validation_gates.py` select gates for deleted files as `rules/tool-gates.md` documents, while keeping `__CHANGED_FILES__` expansion restricted to paths that exist.

## Priority
Medium

## Scope
- **In-Scope**: include deleted paths (git diff filter `D`) in the changed-file set used for gate selection; filter sentinel expansion to existing paths; print the deleted-path count in the summary; unit tests pinning deletion selection and the existence filter
- **Out-of-Scope**: adding new gates; the mapping defect in `propose_step_mapping.py` (issue `stepmap001`)
- **Dependencies**: Related to issue `stepmap001` by subject (the same deletion fact in a different tool); no ordering: this Plan changes no file `stepmap001` touches

## Background
- `rules/tool-gates.md:26` names "A file was added to or removed from `tools/`" as the trigger for `check_tool_descriptions_sync.py`, and `:29` names "added, edited, renamed, or removed" for `check_skills_references.py`.
- `tools/run_validation_gates.py:137` and `:138` ask git with `--diff-filter=AMRC`, so deletions never enter the changed set; a deletion-only change prints "changed files: 0" and runs nothing (observed 2026-12-20 on commit `617594d1d`, where the sync check had to be run by hand).
- The skills tell the executor to trust the runner over the table by hand (`skills/code-implementation/workflow.md` Step 3e), so the mismatch removes the two gates that catch dangling references to a deleted file.

## Problem
A change that only deletes files gets no gate. The gates the rule table names for deletion are exactly the ones that catch stale references left by the deletion.

## Reason for Change
The runner and the rule table disagree, and the runner is the one the skills make the executor trust.

## Implementation Intent
Collect deleted paths as well, select gates with them through the existing pattern matching, expand `__CHANGED_FILES__` only with paths that exist, and report the deleted count in the summary. Keep the change small and covered by tests.

## Requirements
- `REQ-001`: Include deletions in the changed set: `_changed_files` adds diff filter `D` to the staged and unstaged queries, keeping the union order.
- `REQ-002`: Gates that carry the `__CHANGED_FILES__` sentinel expand only to paths that exist; gates without the sentinel run as they do now.
- `REQ-003`: The summary prints the number of deleted paths next to the changed-file count.
- `REQ-004`: Unit tests pin the behavior: a deletion-only change under `tools/` selects the sync check; a skills-file deletion selects the reference check; no sentinel gate receives a deleted path; a rename contributes one entry, not two; exit-code rules and the `Pass` / `Fail` / `Not available` vocabulary are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/run_validation_gates.py` | Modify | `_changed_files` omits `D` from `--diff-filter=AMRC` (`tools/run_validation_gates.py:137-138`); `run_gate` computes the per-gate expansion inputs (`tools/run_validation_gates.py:303`); the summary call site must pass the deleted count | REQ-001, REQ-002, REQ-003 | `tools/run_validation_gates.py:137-138` carry `--diff-filter=AMRC`; `tools/run_validation_gates.py:303` computes the expansion inputs (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/_validation_gate_report.py` | Modify | The summary lines print only `changed files: {len(changed)}` and need the deleted count | REQ-003 | `tools/_validation_gate_report.py:43` and `:65` print `changed files: {len(changed)}` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` (`report.render_summary` cases at lines 1251-1288) | Verified |
| `tests/tools/test_run_validation_gates.py` | Modify | Add the deletion-selection, existence-filter, rename-single-entry, and summary-count tests | REQ-004 | The file is the companion test and already drives gates through fixtures: `_fixture_repo_file` (line 928) and `report.render_summary` calls (lines 1251-1288) (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `rules/tool-gates.md` | The trigger wording the runner must match (rows 26 and 29); no wording change is planned | REQ-001 |
| `tools/_validation_gate_defs.py` | `ROUTING_GATES` patterns and commands; the only sentinel-carrying commands are the `ruff` pair at lines 714-715 | REQ-002 |
| `tools/_validation_gate_coverage.py` | Coverage adaptation consumes the changed list and must keep tolerating deleted entries | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): after `git rm` of a file under `tools/`, fast mode selects `check_tool_descriptions_sync`; verified by the new unit test and a scratch-clone run.
- `AC-002` (REQ-001): after `git rm` of a file under `skills/`, fast mode selects `check_skills_references`; verified by the new unit test.
- `AC-003` (REQ-002): no gate command receives a path that does not exist; verified by the new unit test asserting the sentinel expansion.
- `AC-004` (REQ-003): the fast-mode summary prints the number of deleted paths next to the changed-file count; verified by the extended `render_summary` unit cases.
- `AC-005` (REQ-004): the existing test suite for these modules passes, and the fast gate on the current tree reports the same selections as before the change.

## Tests
- `REQ-001`, `REQ-004`: deletion-only change under `tools/` (unit test calls `_changed_files` with `_git_diff_name_only` monkeypatched) selects the sync gate; skills-file deletion selects the reference gate; rename contributes a single entry.
- `REQ-002`, `REQ-004`: a changed set holding a deleted `scripts/` path expands the `ruff` sentinel to existing paths only.
- `REQ-003`, `REQ-004`: the rendered summary contains the deleted-path count.
- `REQ-004`: manual run of `uv run python tools/run_validation_gates.py` in a scratch clone (under `/tmp/opencode`, never the working repository) with one deleted tool file — sync check selected.
- `REQ-004`: targeted run `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_validation_gate_coverage.py -m "not integration and not production_paths_allowed"` and the fast gate over the repository.

## Documentation Impact
N/A: the `rules/tool-gates.md` rows already name removal, so no covered instruction file changes.

## Assumptions
- `git diff --name-only` detects renames by default on this host's git, so a rename appears as one `R` entry (new path) and adding `D` does not double-count it; the new rename test pins this.
- The changed-list consumer `adapt_coverage` tolerates deleted entries; the targeted test run confirms it.
- `adapt_ci_parity` takes the gate list only, not the changed list, so deletions cannot reach it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any gate pattern in the table is written so a deleted path selects it wrongly (the Issue's Unresolved Question) | None remaining: pattern audit recorded in Design | Resolved by the Design pattern audit (Step 3) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/run_validation_gates.py` | Modify | Medium: every skill's validation step uses this runner | 9 | High (100% single author) | not applicable (not rsynced) |
| `tools/_validation_gate_report.py` | Modify | Low: summary rendering only | 2 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low: test additions | 9 | High (100% single author) | rsynced |

## Design
Path A classification: three target rows, direct verification in Step 3; the change is contained in the gate runner, its report module, and the companion test.

- Pattern audit (the Issue's Unknown, resolved here): all `ROUTING_GATES` patterns were read (`tools/_validation_gate_defs.py:84-773`). Every pattern family that a deletion now matches is one whose `rules/tool-gates.md` row names removal as a trigger (`tools/**` line 26, `skills/**`/`rules/**`/`prompts/**`/`templates/**` line 29, `docs/**` rows, `plans/**`/`implementations/**` work-item rows, `scripts/**/*.py` size and drift rows).
  - The `rename_doc` gate carries runtime placeholders `<old> <new>` (`tools/_validation_gate_defs.py:203-211`) and is reported `Not available` on any docs touch, deletions included — no new wrong selection.
  - The `check_canonical_source_registry` gate takes no file arguments (`tools/_validation_gate_defs.py:403-414`).
  - The `diff-review` gate takes no file arguments either (`tools/_validation_gate_toolchain.py:174-180`).
  - Only the ruff format/check commands carry the sentinel (`tools/_validation_gate_defs.py:714-715`), so the existence filter fully answers "no gate receives a deleted path".
- Selection flow unchanged otherwise: `select_gates` (`tools/run_validation_gates.py:218-239`) matches patterns against the changed list; adding deletions feeds the same matcher. `_expand_changed_files` (`tools/run_validation_gates.py:198`) is existence-filtered at its call site (`tools/run_validation_gates.py:303-308`), keeping gates without the sentinel untouched.
- Order preservation: `_changed_files` keeps its first-seen union order; `D` joins the existing `AMRC` filter in both the staged and the unstaged query.
- Predictable fallout check (Step 3): module size — `tools/run_validation_gates.py` is 19,364 B and `tools/_validation_gate_defs.py` 23,091 B, both under the 32,768 B gate, and the edits are small additions, so no split row is needed; skill size `not affected: no covered instruction file gains text`; pinned counts — no test pins gate counts except the mapping-consistency test (`tools/run_validation_gates.py:425` output `OK: {len(ROUTING_GATES)} ... mapped`), which this Plan adds no gate to; tool inventory `not affected: no tool added or removed`; generated blocks `not affected`.
- Validation quality baseline: `N/A: no scripts/ Python target` (`rules/toolchain.md` section 7 measures coverage only for `scripts/`).
- The Issue's AI Implementation Instruction (read `_ALL_GATES` and every row's patterns first) is satisfied by the pattern audit above and is restated as a Phase 1 constraint.

## Implementation steps
1. **Phase 1: Summary count plumbing**
   - [ ] Add an optional deleted-count parameter to `render_summary` in `tools/_validation_gate_report.py` (default: no count shown, so existing calls render unchanged) and print it next to the changed-file count (REQ-003, AC-004; File Path `tools/_validation_gate_report.py`)
   - [ ] Extend the `report.render_summary` cases in `tests/tools/test_run_validation_gates.py` to pin the count text and the unchanged rendering when the count is absent (REQ-004; File Path `tests/tools/test_run_validation_gates.py`)
2. **Phase 2: Deletion-aware selection and existence-filtered expansion**
   - [ ] In `tools/run_validation_gates.py`, extend `_changed_files` to `--diff-filter=AMRCD` for both the staged and the unstaged query, keeping the union order (REQ-001; File Path `tools/run_validation_gates.py`)
   - [ ] Compute the deleted subset (paths in the changed set that do not exist under the repository root), pass it to `render_summary`, and filter `matched` at the sentinel call site to existing paths (REQ-002, REQ-003; File Path `tools/run_validation_gates.py`)
   - [ ] Add the tests: `tools/` deletion selects `check_tool_descriptions_sync`; `skills/` deletion selects `check_skills_references`; sentinel expansion with a deleted `scripts/` path yields existing paths only; a rename yields one entry (REQ-004; File Path `tests/tools/test_run_validation_gates.py`)
3. **Phase 3: Verification**
   - [ ] Run `uv run pytest tests/tools/test_run_validation_gates.py tests/tools/test_validation_gate_coverage.py -m "not integration and not production_paths_allowed"` and `uv run python tools/run_validation_gates.py` (fast) on the repository; confirm the same selections as before on the current tree (REQ-004, AC-005)
   - [ ] In a scratch clone under `/tmp/opencode` (not the working repository), `git rm` one tool file and run the fast gate: confirm the sync check is selected and no deleted path appears in any command (REQ-001, REQ-002, AC-001, AC-003)

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/run_validation_gates.py` | Unit (`_git_diff_name_only` monkeypatched) | `uv run pytest tests/tools/test_run_validation_gates.py -m "not integration and not production_paths_allowed" --randomly-seed=1234` then `--randomly-seed=0` | New deletion-selection, rename-single-entry, and existence-filter tests pass; existing tests pass |
| `tools/_validation_gate_report.py` | Unit | same targeted run | Summary shows the deleted count; default rendering unchanged |
| The runner end to end | Integration (scratch clone) | `git rm <tool file>; uv run python tools/run_validation_gates.py` in the scratch clone | `check_tool_descriptions_sync` selected; "changed files" count includes the deletion with its own deleted count; exit code follows the unchanged vocabulary |
| Repository consistency | Gate run | `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` on the repository | Selections identical to the pre-change fast run; drift check exit `0` |

## Risks
- **Risk**: gates newly selected by deletions slow deletion-heavy commits or fail on legitimate deletions → **Mitigation**: the newly selected gates are exactly the table's removal triggers (Design pattern audit); scratch-clone and repository runs confirm they pass on valid changes.
- **Risk**: a rename is counted twice (`D` old + `A` new) and the summary overcounts → **Mitigation**: git's default rename detection yields a single `R` entry; the rename test pins one entry, and the union de-duplicates.
- **Risk**: filtering existence at the sentinel call site changes behavior for non-deletion cases → **Mitigation**: only sentinel-carrying commands (`ruff` pair) are affected and their patterns select only existing-path work; existing sentinel tests run unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Summary count plumbing (report + report tests) | Completed | — | 20261221-151204 |  |
| 2 | Deletion-aware selection and existence-filtered expansion (runner + tests) | Completed | — | 20261221-151204 |  |
| 3 | Verification: targeted runs, repository fast gate, scratch clone | Completed | 20261221-151144 | 20261221-151144 | targeted runs, repo fast gate, scratch clone |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-113045_01_tools_run_validation_gates.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261221-113045_02_tools__validation_gate_report.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261221-113045_03_tests_tools_test_run_validation_gates.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-122354_gatesdel001_gates-skip-deletions.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-073836
- **Evidence revision**: d4342e9ef66f3438c5341c3709ede1b2fae4ee49
- **Related target files**: {to be listed} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Background (facts: --diff-filter=AMRC, tool-gates.md rows 26 and 29) | `tools/run_validation_gates.py` | 2 | AC-001, AC-002 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-002 | Design pattern audit (sentinel-carrying commands are the ruff pair only) | `tools/run_validation_gates.py` | 2 | AC-003 | `tests/tools/test_run_validation_gates.py` | Derived from confirmed evidence |
| REQ-003 | Issue Observed Behavior (the 'changed files: 0' report that hid the deletion) | `tools/run_validation_gates.py` | 2 | AC-004 | `tests/tools/test_run_validation_gates.py` | Derived from confirmed evidence |
| REQ-003 | Issue Observed Behavior (the 'changed files: 0' report that hid the deletion) | `tools/_validation_gate_report.py` | 1 | AC-004 | `tests/tools/test_run_validation_gates.py` | Derived from confirmed evidence |
| REQ-004 | Issue Required Changes (the fix must be covered by unit tests) | `tests/tools/test_run_validation_gates.py` | 1, 2 | AC-005 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-113045 -->
