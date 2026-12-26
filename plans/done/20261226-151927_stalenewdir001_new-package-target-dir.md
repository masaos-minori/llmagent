## Goal
- Make `tools/detect_stale_references.py` accept a target or companion marked `(new)` in a directory that does not exist yet when the procedure's source Plan lists that exact path as a `Create` row, so a Plan that adds a package or a test directory passes the procedure checks, while a path that the Plan does not create is still reported as `new_target_dir_missing`.

## Priority
High

## Scope
- **In-Scope**: the new-target directory check of `tools/detect_stale_references.py` for the primary target and companions, its fix hint, the tests of that check, the size ceiling row of the module, and the two documents that state the rule (`templates/implementation-procedure.md`, `tools/TOOL_DESCRIPTIONS.md`).
- **Out-of-Scope**: creating directories from any tool; what `plan-to-implementation-procedure` may write; the detector's other checks (symbols, imports, line citations, `# Before:` blocks); the binmod001 Plan and its procedures, which resume after this Plan.
- **Dependencies**: no Plan or Issue blocks this Plan. This Plan blocks the resumption of Step 4 of `plan-to-implementation-procedure` for the binmod001 Plan (build first-party packages as extension modules); the binmod001 Plan records nothing about it, because its procedures are not committed yet.

## Background
- `_new_target_acceptable` in `tools/detect_stale_references.py` requires `source_path.parent.is_dir()` for a target declared `(new)`; the companion check calls the same function (`Explicit in code`, its two call sites in `StaleResult.from_procedure` and the companion check). The check was added by `93c90158b` on 2026-10-12 (`git log -S"Directory for new target file does not exist"`).
- Two tests pin the current rejection: `test_declared_new_target_with_missing_directory_is_reported` and `test_new_companion_in_missing_directory_reports_dir_missing` in `tests/tools/test_detect_stale_references.py` (`Explicit in code`).
- The tool already reads the procedure's Traceability `Source plan` line (`_source_plan_basename`) to resolve names that sibling procedures of the same Plan declare `(new)` (`Explicit in code`).
- `tools/finalize_procedures.py` runs the detector on every procedure of a Plan, and `tools/finish_plan_procedures.py` stops at that stage before it archives the Plan (`Explicit in code`, the `tools/TOOL_DESCRIPTIONS.md` rows of both tools).
- Observed 2026-12-26 (`Operationally observed`): for `plans/20261226-141259_binmod001_build-extension-modules.md`, which creates the new package `scripts/entrypoints/` and the test directory `tests/entrypoints/`, the five procedures targeting those directories each failed with `new_target_dir_missing`, and `uv run python tools/finish_plan_procedures.py plans/20261226-141259_binmod001_build-extension-modules.md --prefix implementations/20261226-150619 --proposal --dry-run` stopped at `stage 1 finalize_procedures: exit 1`. The two other procedures of that Plan passed.
- `tools/detect_stale_references.py` is 43,021 bytes against its 43,072-byte row in `tools/check_module_size_tools_baseline.txt` (`wc -c`), so any growth needs that row re-recorded or code moved out.

## Problem
A procedure cannot mark a file as new in a directory that the same Plan creates without being reported stale, and nothing in a procedure document can satisfy the check other than creating the directory before the implementation phase, which the document-only phase must not do.

## Reason for Change
The binmod001 Plan (new `entrypoints` package) is blocked at Step 4 of `plan-to-implementation-procedure` by this check, and binmod002 to binmod004 wait on binmod001. Every later Plan that adds a package or a test directory hits the same stop.

## Implementation Intent
- The source Plan is the evidence that a missing directory is intended: the detector already reads the procedure's `Source plan` line, and the Plan's `Implementation Target Files` rows are frozen before any procedure exists.
- Read those rows with the shared reader `target_rows` (`tools/_workitem_markdown.py`) and classify each row with the shared `change_kind` (`tools/fill_affected_areas.py`), the same classification that fills the `Change` column of `Affected areas`; no second table parser or create-word list.
- Only the directory requirement changes; `new_target_exists`, `source_missing`, exit codes, and the output format stay as they are.

## Requirements
- `REQ-001`: For a primary target marked `(new)` whose parent directory is missing, the detector reports no `new_target_dir_missing` when the Plan named by the procedure's `Source plan` (found as `plans/<name>` or `plans/done/<name>` under the source directory) has an `Implementation Target Files` row with that exact path whose `change_kind` is `Create`; the remaining checks of the target run against an empty file, as for a target whose directory exists.
- `REQ-002`: The same rule applies to a companion test file marked `(new)`.
- `REQ-003`: The detector still reports `new_target_dir_missing` when the procedure has no `Source plan`, the Plan file is not found or not readable, the path is not a row of it, or the row's `change_kind` is not `Create`.
- `REQ-004`: The `new_target_dir_missing` fix hint, the rule text of `templates/implementation-procedure.md` ("Names a procedure creates or cites"), and the "Stale Detector Rules" section of `tools/TOOL_DESCRIPTIONS.md` state the exception.
- `REQ-005`: The module stays within the tools size gate: its row in `tools/check_module_size_tools_baseline.txt` records the new size.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure - five target rows (Path B)
**Verification class**: standard

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify `_new_target_acceptable` and its two callers so a missing parent passes for a path the source Plan creates, add the Plan lookup, and reword the `new_target_dir_missing` entry of `_FIX_HINTS`. | The directory requirement has no exception for a directory that the Plan creates. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2`, `AC-3`, `AC-4` | `_new_target_acceptable` requires `source_path.parent.is_dir()`; called in `StaleResult.from_procedure` and the companion check; `_source_plan_basename` reads the `Source plan` line; `_SIBLING_DIRS = ("implementations", "implementations/done")`; `_FIX_HINTS` entry `new_target_dir_missing`; imports only `tools._workitem_fields` among tools modules (checked in Step 3) | `tests/tools/test_detect_stale_references.py` | Verified |
| `tests/tools/test_detect_stale_references.py` | Modify: add tests for each branch of `REQ-001` to `REQ-003` and the hint text. | The new branches need tests; the two rejection tests stay. | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2`, `AC-3`, `AC-4` | `test_declared_new_target_with_missing_directory_is_reported` (`_write_case`, no `Source plan`) and `test_new_companion_in_missing_directory_reports_dir_missing` (`_companion_procedure`, no `Source plan`); `_write_procedure` writes a `Source plan` line (`PLAN_LINE`); 151 tests pass (checked in Step 3) | itself | Verified |
| `tools/check_module_size_tools_baseline.txt` | Modify the `detect_stale_references.py` row to the module's new size. | The module is 43,021 B against a 43,072 B ceiling; the change adds more than 51 B. | `REQ-005` / `AC-5` | Row `detect_stale_references.py	43072`; `check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`: `43072 B -> 43021 B`, OK (checked in Step 3) | `tests/tools/test_detect_stale_references.py` | Verified |
| `templates/implementation-procedure.md` | Modify the sentence "requires the containing directory of a created file" in "Names a procedure creates or cites". | The rule text must state the exception. | `REQ-004` / `AC-4` | The sentence in the "Names this document creates" bullet; file 10,290 B against a 20,480 B ceiling (`check_skill_size.py --headroom`) (checked in Step 3) | `tests/tools/test_detect_stale_references.py` | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `new_target_dir_missing` hint line and the parent-directory bullet of the "Stale Detector Rules" section. | The tool reference must state the exception. | `REQ-004` / `AC-4` | "Stale Detector Rules" section: hint `(new) needs an existing directory` and bullet "the parent directory must exist (if absent, `new_target_dir_missing`)"; not covered by the size gate; `generate_reference_table.py --check`: no drift (checked in Step 3) | `tests/tools/test_detect_stale_references.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_markdown.py` | `target_rows` and `TargetRow` read the Plan rows; not changed. | `tools/detect_stale_references.py`, `REQ-001` |
| `tools/fill_affected_areas.py` | `change_kind` classifies a row as `Create`; not changed. | `tools/detect_stale_references.py`, `REQ-001` |
| `tools/_workitem_fields.py` | `source_plan` reads the Traceability line; not changed. | `tools/detect_stale_references.py`, `REQ-001` |
| `tools/check_module_size.py` | The tools size gate and its baseline rule. | `tools/check_module_size_tools_baseline.txt`, `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test with a temporary `plans/<name>.md` that lists `pkg/new_mod.py` as a `Create` row and a procedure whose `Source plan` names it reports no mismatch for `pkg/new_mod.py` (new) with `pkg/` absent; the same holds when the Plan is under `plans/done/`. A test fixture shaped like the binmod001 case (new `scripts/<pkg>/__init__.py` and `tests/<pkg>/test_x.py`) passes.
- `AC-2` (`REQ-002`): A test with a companion `tests/newdir/test_new.py` (new) listed as a `Create` row reports no mismatch with `tests/newdir/` absent.
- `AC-3` (`REQ-003`): Tests show `new_target_dir_missing` for: no `Source plan`, a `Source plan` whose file is missing, a path not in the Plan, and a `Modify` row; `test_declared_new_target_with_missing_directory_is_reported` and `test_new_companion_in_missing_directory_reports_dir_missing` still pass unchanged.
- `AC-4` (`REQ-004`): The hint test asserts the new `new_target_dir_missing` hint text; the template sentence and the "Stale Detector Rules" section name the `Create` row exception.
- `AC-5` (`REQ-005`): `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` reports no violation, and `uv run python tools/run_validation_gates.py` reports no `Fail`.

## Tests
- `REQ-001`: primary target in a missing directory, Plan in `plans/`, `Create` row: no mismatch; same with the Plan in `plans/done/`; a nested missing directory (`a/b/new.py`): no mismatch.
- `REQ-002`: companion in a missing directory with a `Create` row: no mismatch.
- `REQ-003`: no `Source plan`; `Source plan` naming a missing file; path absent from the Plan; `Modify` row; each reports `new_target_dir_missing`. The two existing rejection tests stay unchanged.
- `REQ-001`, `REQ-003`: a file that already exists is still `new_target_exists` even when the Plan lists it as `Create`.
- `REQ-004`: the hint line printed for `new_target_dir_missing` names the `Create` row exception.

## Documentation Impact
N/A: no `docs/*.md` change. The rule text lives in `templates/implementation-procedure.md` and `tools/TOOL_DESCRIPTIONS.md`, both target rows (`REQ-004`).

## Assumptions
- `change_kind` of `tools/fill_affected_areas.py` is the shared classification of a row's `Change Responsibility` (it fills the `Change` column of `Affected areas`, which `issue-to-plan` Step 5 requires to be `Create`, `Modify`, or `Delete`), so its `Create` verdict is the intended "created file" mark. This resolves the Issue's first `Needs confirmation`.
- The sibling resolution already treats a `Source plan` in `plans/` and `plans/done/` alike, so looking up the Plan in both directories matches the tool's existing rule. This resolves the Issue's second `Needs confirmation`.
- Importing `tools.fill_affected_areas` from the detector creates no import cycle: neither it nor its tool imports (`tools.amend_plan`, `tools.check_module_size`, `tools._atomic_write`, `tools._workitem_markdown`) imports the detector (`rg "^from tools|^import tools"` on each).
- Overlap on `tools/TOOL_DESCRIPTIONS.md` with three Frozen Plans (taxyrule001, impcyc001, procmut001), judged compatible: they edit the rows of `check_test_taxonomy.py`, `check_import_cycles.py`, and `check_procedure_mutations.py`, and this Plan edits only the "Stale Detector Rules" section; no line is shared.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether importing `tools.fill_affected_areas` (and through it `tools.amend_plan`) adds noticeable start-up time to the detector, which runs once per changed procedure as a fast gate. | A timing of the detector before and after. | The implementer times `uv run python tools/detect_stale_references.py <procedure>` before and after; if it grows noticeably, move `change_kind` and its two patterns into `tools/_workitem_markdown.py` in a separate Issue (not here, to keep the target list frozen). | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/detect_stale_references.py` | Modify | Medium | 7 | High (100% single author) | not applicable (not deployed) |
| `tests/tools/test_detect_stale_references.py` | Modify | Low | 4 | High (100% single author) | not applicable (not deployed) |
| `tools/check_module_size_tools_baseline.txt` | Modify | Low | 18 | High (100% single author) | not applicable (not deployed) |
| `templates/implementation-procedure.md` | Modify | Low | 5 | High (100% single author) | not applicable (not deployed) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 147 | High (100% single author) | not applicable (not deployed) |

## Design
Analyses (Path B, `skills/issue-to-plan/workflow-path-b.md`):
- Architecture: the detector imports `tools._workitem_fields` today; the change adds `tools._workitem_markdown` (`target_rows`) and `tools.fill_affected_areas` (`change_kind`). Neither imports the detector, so no cycle (Assumptions). `lint-imports` covers `scripts/` packages only, so it does not apply.
- Dependency graphing: callers of the detector are `tools/_inprocess_checks.py`, `tools/_procedure_checks.py`, `tools/check_procedures.py`, `tools/finalize_procedures.py`, `tools/generate_procedures_from_spec.py`, `tools/generate_repeated_procedures.py`, `tools/mark_procedure_new_symbols.py`, `tools/check_procedure_line_citations.py`, and the fast gate in `tools/_validation_gate_defs.py` (`rg -l detect_stale_references tools`). They consume the mismatch list and exit code; only the `new_target_dir_missing` verdict changes, and only to fewer findings. No test outside `tests/tools/test_detect_stale_references.py` asserts that kind (`rg new_target_dir_missing tests`), so "these 5 files change".
- Historical (30 days): `tools/detect_stale_references.py` 7 commits, its test 4, the tools size baseline 18, the procedure template 5, `tools/TOOL_DESCRIPTIONS.md` 147.
- Operational: no service, port, database, or dependency change; `ss`, `fuser`, and `pip-audit` do not apply.
- Persisted schema check: does not apply.

Predictable fallout check (Step 3):
- Module size gate: the detector has 51 B of headroom, so its baseline row is a target row (`REQ-005`); `tools/fill_affected_areas.py` and `tools/_workitem_markdown.py` do not change.
- Skill size ceilings: `templates/implementation-procedure.md` 10,290 B of 20,480 B; `tools/TOOL_DESCRIPTIONS.md` is not covered.
- Pinned counts: none found for the finding kinds or the hint table (`rg "_FIX_HINTS" tests` finds only the detector's own tests).
- Tool inventory: no tool is added or removed.
- Generated blocks: `generate_reference_table.py --check` reports no drift; the changed sections are not generated.
- Consumer scan: no persisted schema or public API changes; the only contract change is fewer `new_target_dir_missing` findings, covered above.

Decision entries:
- **D1. Evidence for an intended directory is a `Create` row of the source Plan.** Alternatives: accept any missing directory whose nearest existing ancestor exists (rejected: a typo such as `scirpts/new.py` would pass); accept a directory that an earlier sibling procedure creates (rejected: the first file of a new package, such as `__init__.py`, has no earlier sibling). Compatibility: fewer findings only. Reversibility: easy.
- **D2. Shared readers, no new parser.** `target_rows` for the table and `change_kind` for the classification. Alternative: a local regex over the Plan text (rejected: a fourth table reader and a second create-word list).
- **D3. Lookup per detector run.** The Plan is read at most once per procedure check (both the primary target and the companions use the same set of created paths); a missing or unreadable Plan yields an empty set, which keeps today's verdict (`REQ-003`).
- **D4. Hint text.** The `new_target_dir_missing` hint states the two ways out: an existing directory, or a `Create` row of the source Plan for the exact path.
- Error paths: an unreadable Plan (`OSError`, `UnicodeDecodeError`) is treated as not found, as the sibling scan treats an unreadable procedure; no new exception reaches the caller.

## Implementation steps
1. **Phase 1: Detector change and tests**
   - [ ] Change the new-target check and its two callers, and add the Plan lookup per Design D1 to D3 (`REQ-001`, `REQ-002`, `REQ-003`; `tools/detect_stale_references.py`).
   - [ ] Reword the `new_target_dir_missing` fix hint per Design D4 (`REQ-004`; `tools/detect_stale_references.py`).
   - [ ] Add the tests listed in Tests (`REQ-001` to `REQ-004`; `tests/tools/test_detect_stale_references.py`).
   - [ ] Update the size row of the detector to its new size (`REQ-005`; `tools/check_module_size_tools_baseline.txt`).
2. **Phase 2: Rule text**
   - [ ] Reword the created-file sentence of "Names a procedure creates or cites" (`REQ-004`; `templates/implementation-procedure.md`).
   - [ ] Reword the hint line and the parent-directory bullet of "Stale Detector Rules" (`REQ-004`; `tools/TOOL_DESCRIPTIONS.md`).
3. **Phase 3: Verification**
   - [ ] Run the detector tests, the tools size gate, and `uv run python tools/run_validation_gates.py` (`REQ-001` to `REQ-005`).
   - [ ] Run `uv run python tools/detect_stale_references.py` on a procedure of the binmod001 Plan that targets `scripts/entrypoints/`, where such a procedure is available, and record the result (`REQ-001`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/detect_stale_references.py` (`AC-1` to `AC-4`) | Unit | `uv run pytest tests/tools/test_detect_stale_references.py -q` | All pass, including the new tests | Run 2026-12-26: `151 passed in 1.29s` |
| `tools/check_module_size_tools_baseline.txt` (`AC-5`) | Static | `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt` | No violation | Run 2026-12-26: `detect_stale_references.py: 43072 B -> 43021 B`, `OK - no new violations` |
| whole repository (`AC-5`) | Gates | `uv run python tools/run_validation_gates.py` | No `Fail` | Run 2026-12-26 on `tools/detect_stale_references.py` and its test: ruff `All checks passed!`, mypy `Success: no issues found in 1 source file`; the gate runner itself has no changed file to select before implementation |
| binmod001 procedures (`AC-1`) | Manual | `uv run python tools/detect_stale_references.py <procedure targeting scripts/entrypoints/>` | Not stale | Observed 2026-12-26 in a worktree holding the uncommitted binmod001 procedures: five procedures reported `new_target_dir_missing` |
| changed `scripts/` lines | Coverage | N/A | N/A | N/A: no `scripts/` Python target |

## Risks
- **Risk**: The exception lets a mistyped path through. → **Mitigation**: it applies only to a path equal to a `Create` row of the frozen source Plan; `REQ-003` tests the rejections.
- **Risk**: `change_kind` classifies a row with a create phrase in a `Modify` cell as `Create` (its "create hint wins" rule). → **Mitigation**: the exception only removes a directory finding for a path the Plan names; the file must still be absent (`new_target_exists`), so a misclassified row cannot hide an existing file.
- **Risk**: Importing `tools.fill_affected_areas` slows the fast gate (`UNK-01`). → **Mitigation**: measure; split the helper out in a separate Issue if needed.
- **Risk**: The size row grows again with each change of this 43 KB module. → **Mitigation**: record the size the change needs, not a margin; splitting the module is a separate refactoring decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the detector, its hint, its tests, and its size row | Completed | — | 20261226-154123 |  |
| 2 | Reword the rule text in the template and the tool reference | Completed | — | 20261226-154123 |  |
| 3 | Run the tests, the size gate, the validation gates, and the binmod001 check | Completed | 20261226-154143 | 20261226-154143 | tests, size gate, gates Pass; binmod001 procedures no longer stop at new_target_dir_missing (02-04 now show symbol_missing) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-152845_01_tools_detect_stale_references.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-152845_02_tests_tools_test_detect_stale_references.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-152845_03_tools_check_module_size_tools_baseline.txt.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-152845_04_templates_implementation-procedure.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-152845_05_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-151338_stalenewdir001_new-package-target-dir.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-151927
- **Evidence revision**: 8cc85d86046ac2803ea2e7e5bf4c20a9c279d7d7
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`, `tools/check_module_size_tools_baseline.txt`, `templates/implementation-procedure.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `_new_target_acceptable` in `tools/detect_stale_references.py` | `tools/detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (primary target and companion); companion call site of `_new_target_acceptable` | `tools/detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints and AI Implementation Instruction (keep the rejection of a path the Plan does not create) | `tools/detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact and Required Changes | `tools/detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-001 | Issue Required Changes; `_new_target_acceptable` in `tools/detect_stale_references.py` | `tests/tools/test_detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (primary target and companion); companion call site of `_new_target_acceptable` | `tests/tools/test_detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints and AI Implementation Instruction (keep the rejection of a path the Plan does not create) | `tests/tools/test_detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact and Required Changes | `tests/tools/test_detect_stale_references.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-005 | Issue Background (43,021 B against a 43,072 B row) | `tools/check_module_size_tools_baseline.txt` | 1 | AC-5 | `tests/tools/test_detect_stale_references.py` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact and Required Changes | `templates/implementation-procedure.md` | 2 | AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |
| REQ-004 | Issue Documentation Impact and Required Changes | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | `tests/tools/test_detect_stale_references.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-152845 -->
