## Goal
- Make the local fast validation gate check `ruff format` and `ruff check` on the changed Python files under `tests/` and `tools/` as well as `scripts/`, so a formatting regression in a diff fails locally before push instead of failing the CI `Pre-commit` step.

## Priority
Medium

## Scope
- **In-Scope**:
  - Extend the fast-mode ruff gate's path-keyed scope to changed Python files under `tests/` and `tools/`.
  - Add a unit test proving the fast gate fails on a `ruff format` rewrite in a changed `tests/` Python file.
  - Update `rules/tool-gates.md`'s ruff row wording and record the hook-rev policy decision.
  - Update `rules/toolchain.md` section 1's fast-gate scope wording.
  - Re-record the `rules/tool-gates.md` size baseline entry when the row wording grows.
- **Out-of-Scope**:
  - Unifying the two ruff versions in force (`ruff-pre-commit` hook rev `v0.15.14` against `uv.lock` ruff `0.15.16`): policy recorded only, enforcement needs owner approval.
  - Any change to `.github/workflows/ci.yml`.
  - Reformatting existing files; HEAD is format-clean for `scripts/`, `tests/` and `tools/`.
  - Adding a whole-tree fast-mode scan (the fast gate stays changed-file-only).
  - Python files outside `scripts/`, `tests/`, `tools/` (for example `.github/run_cited_adr_tests.py`): still covered only by the full-mode `pre-commit` gate.
- **Dependencies**: N/A: none

## Background
- `.github/workflows/ci.yml` lint job runs three format-related steps: `Lint check` (`uv run ruff check scripts/`), `Format check` (`uv run ruff format --check scripts/`, `uv.lock` ruff), and `Pre-commit` (`uv run pre-commit run --all-files`), whose `ruff-pre-commit` hook at rev `v0.15.14` covers all Python files (no `files:` filter in `.pre-commit-config.yaml`; the hook scope comes from the upstream hook definition as `types_or: [python, pyi, jupyter]`, not from a `types: [python]` line in this repository. Corrected in the procedure cycle.)
- The local fast gate runs `ruff format --check` and `ruff check` only on the changed files that match the `ruff_format_check_changed` gate patterns, which are `scripts/*.py` and `scripts/**/*.py` (`tools/_validation_gate_defs.py`, `Gate(name="ruff_format_check_changed", ...)`). The `__CHANGED_FILES__` sentinel expands to the changed paths that match the gate's own patterns (`tools/run_validation_gates.py`, `_expand_changed_files` and `run_gate`), so the gate never scans the whole repository and never receives a non-Python path (checked in Step 3).
- The `drift` check compares checker ids derived from `rules/tool-gates.md` "Run" cells against the gate mapping ids (`tools/_validation_gate_drift.py`, `drift_report`); it does not compare file scopes, so a scope wording change cannot break `drift` (checked in Step 3).
- `pyproject.toml` sets `[tool.ruff] line-length = 88` with `E501` ignored. Ruff format still wraps past 88, so an 89-character statement is not conformant; probes confirmed that a top-level 80-character statement is already formatted and an 89-character statement at indent 12 is reformatted (checked in Step 2).

## Problem
A batch commit pushed a `tests/` file containing an 89-character line (`tests/rag/ingestion/test_file_routing.py`, `TestJournalReadCache`, line 228 at commit `78aa54401^`, 89 characters). The local fast gate did not select the file because it is outside the gate patterns, and the CI `Format check` step passed because it covers `scripts/` only. The CI `Pre-commit` step then reformatted the file (reported run 50318127582, commit `6eeae40ce`) and a follow-up style commit `78aa54401` was needed. Two claims in the Issue need correction:
- The formatter versions are not the cause: ruff `0.15.14` (hook rev) and `0.15.16` (`uv.lock`) behave identically on the probe lines, and both demand the reformat at `line-length = 88` (confirmed in Step 2).
- `78aa54401`'s commit message states "both variants pass ruff format --check". That is false for the pre-reflow variant, which `uv run ruff format --check` reports as needing a reformat; the reflow is what makes it conformant (checked in Step 2). The problem statement is otherwise correct: the gap is gate scope.

## Reason for Change
CI format noise recurred in recent batch cycles and each occurrence added a post-hoc style commit, weakening the CI signal and wasting a commit cycle. Catching the same failure in the local fast gate removes the post-hoc commit.

## Implementation Intent
Extend the existing fast-mode ruff gate's path patterns to `tests/` and `tools/` rather than creating a new checker, and record the hook-rev policy as a decision note. Do not add a whole-tree scan: the full-mode `pre-commit` gate (`uv run pre-commit run --all-files`, `tools/_validation_gate_toolchain.py`, `Gate(name="pre-commit", ...)`) already is the batch-close step.

## Requirements
- `REQ-001`: The fast-mode ruff gate selects changed Python files under `tests/` and `tools/` in addition to `scripts/`.
- `REQ-002`: `rules/tool-gates.md`'s ruff row states the corrected path-keyed scope and states that the `drift` check compares checker ids only, never scopes.
- `REQ-003`: `rules/toolchain.md` section 1 states the corrected fast-gate scope, including that the sentinel expands to changed files matching the gate patterns only.
- `REQ-004`: A unit test proves the fast gate reports `Fail` for a changed `tests/` Python file that `ruff format` would rewrite.
- `REQ-005`: `rules/tool-gates.md` records the hook-rev policy decision as a normative rule; enforcement in `.pre-commit-config.yaml` stays gated on owner approval.
- `REQ-006`: Fast mode stays changed-file-only per gate pattern; no whole-tree scan and no added runtime beyond the seconds range.
- `REQ-007`: The size growth of `rules/tool-gates.md` is recorded in its baseline entry in the same change, because that file is already at its recorded ceiling.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | Modify the `ruff_format_check_changed` `Gate` entry's `patterns` tuple to add `tests/*.py`, `tests/**/*.py`, `tools/*.py`, `tools/**/*.py`. | The gate's path-keyed scope is the only place that decides which changed files the format and lint commands receive. | `REQ-001`, `REQ-006`, `AC-001`, `AC-002`, `AC-006` | `tools/_validation_gate_defs.py`, `Gate(name="ruff_format_check_changed", ...)`, patterns `scripts/*.py`, `scripts/**/*.py` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tests/tools/test_run_validation_gates.py` | Add a selection test and a fail test for a changed `tests/` and `tools/` Python file with an over-long line. | Required to prove the extended scope and that a ruff finding fails locally before push. | `REQ-004`, `AC-004`, `AC-005` | Existing gate-selection tests (`test_selection_scripts_full_includes_toolchain`, `test_selection_no_match_fast_mode_empty`) and the injectable-runner helper `_runner_for` at line 55 used by `test_workitem_structure_gate_fail_and_pass_via_runner` (checked in Step 3). Corrected in the procedure cycle: the file has no repository-fixture pattern, so the new test introduces one and the committed `Fail` verdict is produced through the injected runner; `AC-005` is proven by the `T-003` probe. | itself | Verified |
| `rules/tool-gates.md` | Rewrite the ruff row's Situation cell to name `scripts/`, `tests/` and `tools/`, add one clause stating that `drift` compares ids only, and add the hook-rev policy decision note. | The documented gate scope must match actual tool behavior, and the hook-rev policy must be recorded. | `REQ-002`, `REQ-005`, `AC-003`, `AC-006` | Line 72, Situation cell "A scripts Python file changed", 359 B; whole file 20914 B at its recorded ceiling with 0 B headroom (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/check_skill_size_baseline.txt` | Re-record the `rules/tool-gates.md` entry with `--update-baseline` in the same change when the row wording grows. | The file is baselined at 20914 B, so any growth past the ceiling fails `check_skill_size.py`; the change adds wording. | `REQ-007`, `AC-007` | `rules/tool-gates.md	20914` entry, note dated 2026-12-16 (checked in Step 3) | `tests/tools/test_check_skill_size.py` | Verified |
| `rules/toolchain.md` | Update section 1's fast-mode wording to the corrected scope. | Section 1 documents the fast gate as changed `scripts/` Python files only, which becomes stale. | `REQ-003`, `AC-003` | Section 1 "Format and lint (ruff)" states `<changed scripts/>` and "the gate never scans the whole repository"; file 19263 B, ceiling 20480 B, headroom 1217 B (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/run_validation_gates.py` | Selection and sentinel expansion logic (`select_gates`, `_matches`, `_expand_changed_files`) must be read to confirm that no code change is needed: the pattern change alone extends the scope, and matched paths always satisfy the gate's own patterns. | `REQ-001`, `REQ-006` |
| `tools/_validation_gate_drift.py` | Confirms that `drift_report` compares checker ids only, so wording changes cannot break `drift`. | `REQ-002` |
| `pyproject.toml` | `[tool.ruff] line-length = 88` with `E501` ignored is the contract that makes an 89-character line non-conformant. | `REQ-004` |
| `.pre-commit-config.yaml` | Hook rev `v0.15.14` and the hook's `types: [python]` scope. Read only: modifying the rev needs owner approval, so it is not a target row. | `REQ-005` |
| `.github/workflows/ci.yml` | The three format-related lint steps that define the CI scope the local gate is aligned to. Read only: CI changes need owner approval. | `REQ-001` |
| `tests/tools/test_validation_gate_coverage.py` | Holds the CI-command-to-gate mapping coverage assertions; read to confirm the pattern change does not break them. | `REQ-001` |

## Acceptance Criteria
- `AC-001`: `select_gates` includes `ruff_format_check_changed` for a changed `tests/` or `tools/` Python file in fast mode (`REQ-001`).
- `AC-002`: The expanded command contains only the changed paths matching the gate patterns (`REQ-001`, `REQ-006`).
- `AC-003`: `rules/tool-gates.md` and `rules/toolchain.md` state the same scope the tool implements, and `uv run python tools/run_validation_gates.py drift` reports zero errors (`REQ-002`, `REQ-003`).
- `AC-004`: A fixture repository with a badly formatted changed `tests/` Python file makes the gate report `Fail` (`REQ-004`).
- `AC-005`: The same fixture produces the same verdict through `uv run ruff format --check <file>` and through the local gate (`REQ-004`).
- `AC-006`: The gate passes cleanly on a format-clean HEAD (`scripts/`, `tests/`, `tools/`) and fast-mode runtime stays in the seconds range (`REQ-006`).
- `AC-007`: `uv run python tools/check_skill_size.py` passes after the wording change with the baseline entry re-recorded in the same change (`REQ-007`).
- `AC-008`: The next batch push passes the CI `Pre-commit` step on the first attempt; this is verified by reading the CI run of the pushed commit and is reported as a cycle next step, not as a Plan step.

## Tests
- `T-001` (`REQ-004`, `REQ-001`): unit test in `tests/tools/test_run_validation_gates.py` — fixture repository with an 89-character statement in a changed `tests/` Python file; fast-mode selection includes the gate and the run reports `Fail`.
- `T-002` (`REQ-001`): selection test for a changed `tools/` Python file in fast mode, and a negative test that a changed Markdown file still does not select the ruff gate.
- `T-003` (`REQ-004`): regression probe run of the fixture file through `uv run ruff format --check` and through `uv run python tools/run_validation_gates.py`; both must produce the same verdict. Recorded as a validation-plan item, not a committed test, because the hook-rev ruff runs in pre-commit's isolated environment.
- `T-004` (`REQ-002`): `uv run python tools/run_validation_gates.py drift` after the rule wording update, plus the existing `test_drift_all_routing_checkers_mapped`.

## Documentation Impact
- No `docs/*.md` update: `docs/00_index.md`'s "Document References by Task" has no task-scope row for the validation-gate toolchain, and the change is confined to `rules/` instruction files, which are the documentation surface for this Plan (`REQ-002`, `REQ-003`, `REQ-005`).

## Assumptions
- The fast-mode gate is the pre-push signal the Issue targets; the full-mode `pre-commit` gate remains the batch-close safety net and is not made faster or slower by this Plan.
- `tests/` and `tools/` are format-clean at HEAD, so extending scope does not create pre-existing failures: `uv run ruff format --check tests tools` reports "968 files already formatted" and `uv run ruff check tests tools` passes (checked in Step 2).
- The hook-rev policy decision is recorded as SHOULD-track with a review point at each `uv.lock` ruff change; enforcement in `.pre-commit-config.yaml` is not executed in this Plan.
- A recorded size ceiling in `tools/check_skill_size_baseline.txt` is the gate for `rules/tool-gates.md`; the wording change either stays size-neutral or re-records the entry.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves bumping the `ruff-pre-commit` hook rev to track the `uv.lock` ruff version, which would make `.pre-commit-config.yaml` a modification target. | Owner decision; the Issue's Constraint requires explicit approval for enforcement. | Decide the policy in `rules/tool-gates.md` first (record-only); enforce only after owner approval in a separate change. | False |
| UNK-02 | CI run 50318127582 output ("1 file reformatted, 1462 files left unchanged") cannot be re-read from this repository. | No local artifact of the CI run log. | Confirm by reading the CI run log, or accept the local equivalent: `uv run pre-commit run ruff-format --all-files` on the parent commit's file reproduces the reformat. | False |
| UNK-03 | Whether Python files outside `scripts/`, `tests/`, `tools/` should be added to the fast gate's patterns. | No decision recorded in `rules/tool-gates.md`; the Issue's Required Changes name only `tests/` and `tools/`. | Keep them out of scope; the full-mode `pre-commit` gate already covers them. Revisit only if a CI format failure is traced to one of those paths. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_validation_gate_defs.py` | Modify | Low | 12 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `rules/tool-gates.md` | Modify | Medium | 22 | High (100% single author) | not applicable (not rsynced) |
| `tools/check_skill_size_baseline.txt` | Modify | Low | 17 | High (100% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low | 11 | High (98% single author) | not applicable (not rsynced) |

## Design
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed ruff_format_check_changed`): candidates `tools/_validation_gate_defs.py` (gate definition) and `tests/tools/test_run_validation_gates.py` (test helper that reads `ROUTING_GATES` by name); testmon state reported used, `.testmondata` 2.0 days old. Both are target rows (checked in Step 3).
- Architecture analysis: `.importlinter` contracts cover the `scripts/` layers only; `tools/` and `tests/` are outside the layer contract, so a pattern change cannot break a layering contract. `uv run lint-imports` reports 10 contracts kept, 0 broken (checked in Step 3).
- Dependency graphing: the pattern tuple is read only by `select_gates` and the tests that read `ROUTING_GATES`; `adapt_ci_parity` in `tools/_validation_gate_toolchain.py` adapts only the pytest gate, so the ruff gate is returned unchanged (checked in Step 3).
- Historical analysis: `rules/tool-gates.md` 22 commits in 30 days, `tools/_validation_gate_defs.py` 12, `rules/toolchain.md` 11, `tools/run_validation_gates.py` 8, `.pre-commit-config.yaml` 1. `rules/tool-gates.md` is the highest-churn target, hence the Medium blast radius and the baseline handling row (checked in Step 3).
- Operational dependency inspection: `uv run pip-audit` ran with no finding for ruff; no dependency upgrade is planned by this Plan. No DB file or MCP server is involved, so the socket and lock checks are not applicable (checked in Step 3).
- Predictable fallout: module size — `tools/_validation_gate_defs.py` is 22946 B against the 32768 B gate, so the added pattern strings do not need a split row; `tests/tools/test_run_validation_gates.py` is 58026 B but is not covered by the module-size gate (`scripts/` and `tools/` only). Skill size — `rules/tool-gates.md` has 0 B headroom at its recorded ceiling, so the wording growth needs the baseline row (`REQ-007`) or a size-neutral rewrite; `rules/toolchain.md` has 1217 B headroom. Pinned counts — no test pins the ruff gate's pattern tuple length; the pattern-parity tests assert specific gates' `patterns`, not this gate's. Tool inventory — no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is not affected. Generated blocks — no generated-reference domain is touched, so `tools/generate_reference_table.py --check` is not affected. Validation quality baseline: `radon cc` reports A(4) for the `Gate` class and B(9) for `select_gates`; `vulture --min-confidence 80` reports one unused import in `tools/run_validation_gates.py` (pre-existing, not a target row); `bandit -c pyproject.toml` reports 3 low-severity findings, all `B404` subprocess import blacklist entries, pre-existing (checked in Step 3). `diff-cover` is N/A: no `scripts/` Python file is a target, so the section 7 coverage run has nothing to measure.
- Decision D1 (extend the existing gate, not a new checker): keeps one checker id, so the `rules/tool-gates.md` Run cell and the drift mapping stay unchanged, and no `tools/TOOL_DESCRIPTIONS.md` row is needed. Alternative rejected: a separate `tests/`-only gate, which would add a checker id and a drift row.
- Decision D2 (no new batch-close step): the full-mode `pre-commit` gate already runs `uv run pre-commit run --all-files` as an exclusive toolchain gate, so the Issue's second option exists. The fast gate stays changed-file-only per Constraint; the residual gap is a diff that touches Python files outside `scripts/`, `tests/`, `tools/`, which stays covered by the full-mode gate.
- Decision D3 (hook rev policy): record in `rules/tool-gates.md` that the `ruff-pre-commit` hook rev SHOULD track the `uv.lock` ruff version at each dependency review, with a probe of the reference lines before the bump. Behavior on the probe lines is identical between `0.15.14` and `0.15.16` at HEAD, so no enforcement change is required by this Plan; enforcement needs owner approval (UNK-01).

## Implementation steps
1. **Phase 1: Gate scope extension**
   - [ ] Add `tests/*.py`, `tests/**/*.py`, `tools/*.py`, `tools/**/*.py` to the `ruff_format_check_changed` gate's `patterns` tuple in `tools/_validation_gate_defs.py`; no change to `tools/run_validation_gates.py` (`REQ-001`; `tools/_validation_gate_defs.py`)
2. **Phase 2: Tests**
   - [ ] Add `T-001` and `T-002` to `tests/tools/test_run_validation_gates.py` using the fixture-repository and injectable-runner pattern already in that file (`REQ-004`; `tests/tools/test_run_validation_gates.py`)
3. **Phase 3: Gate documentation**
   - [ ] Rewrite `rules/tool-gates.md`'s ruff row Situation cell to the corrected scope, add the ids-only clause, and add the hook-rev policy decision note (`REQ-002`, `REQ-005`; `rules/tool-gates.md`)
4. **Phase 4: Size baseline**
   - [ ] Re-record `rules/tool-gates.md`'s entry in `tools/check_skill_size_baseline.txt` with `--update-baseline` in the same change, or state the text the wording replaces (`REQ-007`; `tools/check_skill_size_baseline.txt`)
5. **Phase 5: Toolchain wording**
   - [ ] Update `rules/toolchain.md` section 1 to the corrected fast-gate scope (`REQ-003`; `rules/toolchain.md`)
6. **Phase 6: Verification and hand-off**
   - [ ] Run the gate set for the changed files, the drift contract check, the skill-size gate, and `T-003`; report the results (`REQ-002`, `REQ-004`, `REQ-006`, `AC-003`, `AC-005`, `AC-006`, `AC-007`; `tools/_validation_gate_defs.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`, `tools/check_skill_size_baseline.txt`, `rules/toolchain.md`)
   - [ ] Deploy hand-off: N/A, no `scripts/` or `config/` file changes, so `skills/deploy/SKILL.md` is not invoked and no deploy approval gate applies to this Plan

### Release units
**Unit**: gate-scope wording | **Phases**: 3, 4 | **Reason**: `rules/tool-gates.md` is at its recorded size ceiling, so Phase 3's wording growth fails `check_skill_size.py` until Phase 4 re-records the baseline entry in the same change; the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tools/_validation_gate_defs.py` | Unit (selection) | `uv run pytest tests/tools/test_run_validation_gates.py -q` | Fast mode selects the ruff gate for a changed `tests/` or `tools/` Python file |
| `tools/_validation_gate_defs.py` | Lint/format on the target | `uv run ruff format --check tools/_validation_gate_defs.py`, `uv run ruff check tools/_validation_gate_defs.py` | Clean |
| `tests/tools/test_run_validation_gates.py` | Unit | `uv run pytest tests/tools/test_run_validation_gates.py -q` | New tests pass, existing selection and drift tests unaffected |
| `tests/tools/test_run_validation_gates.py` | Regression probe (`T-003`) | `uv run ruff format --check <fixture file>` against the same fixture through `uv run python tools/run_validation_gates.py` | Same verdict in both paths |
| `rules/tool-gates.md` | Drift contract | `uv run python tools/run_validation_gates.py drift` | Zero errors (ids unchanged) |
| `rules/tool-gates.md`, `tools/check_skill_size_baseline.txt` | Size gate | `uv run python tools/check_skill_size.py` | Pass with the re-recorded ceiling or a size-neutral row |
| `rules/toolchain.md` | Docs consistency | `uv run python tools/check_skill_size.py --headroom rules/toolchain.md` | Pass within headroom |
| Whole diff | Gates for the changed files | `uv run python tools/run_validation_gates.py` (then `--full` once for the batch) | Pass |

## Risks
- **Risk**: Extending the scope to `tests/` and `tools/` surfaces pre-existing formatting findings unrelated to the change → **Mitigation**: HEAD verified format-clean for both directories before the change; the Plan forbids reformatting unrelated files, so any new finding must come from the diff.
- **Risk**: The hook rev and the `uv.lock` ruff version diverge again, so a fixture probe can pass locally and fail in CI → **Mitigation**: `REQ-005` records the tracking policy with a probe before any bump; enforcement stays an owner decision.
- **Risk**: `rules/tool-gates.md` wording growth fails the size gate → **Mitigation**: `REQ-007` and the Phase 3/4 release unit; the row rewrite keeps the added text to one clause plus one decision note.
- **Risk**: Python files outside `scripts/`, `tests/`, `tools/` remain outside the fast gate, so a format failure there still reaches CI → **Mitigation**: the full-mode `pre-commit` gate covers them; the residual gap is recorded as UNK-03 and in Scope (Out-of-Scope).
- **Risk**: Fast-mode runtime grows when a batch diff contains many `tests/` files → **Mitigation**: `REQ-006` keeps per-file checks on changed files only; the expected runtime stays in the seconds range measured at HEAD.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend `ruff_format_check_changed` patterns to `tests/` and `tools/` | Completed | — | 20261219-183319 | `tools/_validation_gate_defs.py` |
| 2 | Add selection and fail tests for a changed `tests/`/`tools/` Python file | Completed | — | 20261219-183319 | `tests/tools/test_run_validation_gates.py` |
| 3 | Rewrite the ruff row scope wording and record the hook-rev policy | Completed | — | 20261219-183319 | `rules/tool-gates.md` |
| 4 | Re-record the `rules/tool-gates.md` size baseline entry in the same change | Completed | — | 20261219-183319 | `tools/check_skill_size_baseline.txt` |
| 5 | Update `rules/toolchain.md` section 1 scope wording | Completed | — | 20261219-183319 | `rules/toolchain.md` |
| 6 | Run gates, drift, skill-size, and the regression probe; deploy hand-off `N/A` (no `scripts/` or `config/` change) | Completed | — | — | gates, drift, skill-size, T-003, full suite run in cycle; deploy hand-off N/A |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-152436_01_tools__validation_gate_defs.py.md | 1,6 | Procedure | Completed | — | — |
| implementations/20261219-152436_02_tests_tools_test_run_validation_gates.py.md | 2,6 | Procedure | Completed | — | — |
| implementations/20261219-152436_03_rules_tool-gates.md.md | 3,4,6 | Procedure | Completed | — | — |
| implementations/20261219-152436_04_tools_check_skill_size_baseline.txt.md | 4,6 | Procedure | Completed | — | — |
| implementations/20261219-152436_05_rules_toolchain.md.md | 5,6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-100836_cigat001_close-ruff-format-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-143853
- **Evidence revision**: 44a441f3196c5470bf8122a1a4a08f13ac495628
- **Related target files**: `tools/_validation_gate_defs.py`, `tests/tools/test_run_validation_gates.py`, `rules/tool-gates.md`, `tools/check_skill_size_baseline.txt`, `rules/toolchain.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `tools/_validation_gate_defs.py` gate patterns (checked in Step 3) | `tools/_validation_gate_defs.py` | 1, 6 | AC-001, AC-002 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-006 | Constraints; `run_gate` matched-path filter in `tools/run_validation_gates.py` (checked in Step 3) | `tools/_validation_gate_defs.py` | 1, 6 | AC-002, AC-006 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes; Testing Expectations | `tests/tools/test_run_validation_gates.py` | 2, 6 | AC-004, AC-005 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-002 | Required Changes; Documentation Impact; `drift_report` compares ids only (checked in Step 3) | `rules/tool-gates.md` | 3, 6 | AC-003 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-005 | Implementation Intent; Unresolved Questions; AI Implementation Instruction | `rules/tool-gates.md` | 3, 6 | AC-003 | `tests/tools/test_check_skill_size.py` | Explicit in issue |
| REQ-007 | Derived from `check_skill_size.py --headroom` result: `rules/tool-gates.md` headroom 0 B (checked in Step 3) | `tools/check_skill_size_baseline.txt` | 4, 6 | AC-007 | `tests/tools/test_check_skill_size.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Documentation Impact; `rules/toolchain.md` section 1 (checked in Step 2) | `rules/toolchain.md` | 5, 6 | AC-003 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |

Steps 2 and 3 (issue-side classifications carried forward): `78aa54401`'s commit-message claim that both variants pass `ruff format --check` is `Confirmed by repository evidence` as false; the CI run 50318127582 log line is `Explicit in issue` and cannot be re-read locally (UNK-02).

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-152436 -->
