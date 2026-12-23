## Goal
- A Traceability `Source *` citation with a trailing space or an annotation inside its backticks resolves to its exact path, and the generation step runs the traceability check on the generated procedure so a failure is seen at generation.

## Priority
High

## Scope
- **In-Scope**: `clean_path` normalization of a backticked citation; a read-only `--file` filter of `check_workitem_traceability.py`; the traceability check in Step 3c of `plan-to-implementation-procedure`; catalog rows of the two tools.
- **Out-of-Scope**: Changing the generator (`tools/generate_workitem.py` writes no annotation); the lifecycle-move resolution of the checker; any other finding category or exit-code rule; rewriting archived documents; line-number citation policy.
- **Dependencies**: N/A: none

## Background
During batch `20261222-200149` the checker reported four `missing-source-file` findings on two procedures whose `Source issue` / `Source plan` values carried `(moved after generation)` and a trailing space before the closing backtick. Verification on 2026-12-23: a citation of the pre-move path is not a problem (`_source_path_exists` in `tools/check_workitem_traceability.py` resolves a missing or extra `done/` segment); `rg -n "moved after generation" --glob '!issues/**' --glob '!plans/done/**' --glob '!implementations/done/**' .` has no hit and `generate_workitem.py` writes an unannotated path, so the annotation was typed by the executing session; `templates/implementation-procedure.md` already requires the exact path. The failure comes from `clean_path` in `tools/_workitem_fields.py`: it splits on whitespace before unwrapping the backtick pair, so `` `plans/x.md ` (moved after generation) `` returns `` `plans/x.md `` (measured with `uv run python`).

## Problem
A citation that holds a space or an annotation inside its backticks is read as a path with a leading backtick and reported missing. The failure first appears at the commit gate because Step 3c lists only `detect_stale_references.py` and `check_workitem_structure.py`, and Step 4 runs `--plan-coverage`, which reports coverage findings only.

## Reason for Change
The mismatch blocked commit creation and needed manual normalization; a generation-time check keeps the batch self-verifying.

## Implementation Intent
Decided by the user on 2026-12-23: fix the checker side and add the generation-time check. `clean_path` takes the first token inside the first backtick pair. `check_workitem_traceability.py --file PATH...` reports only the named documents' findings. Step 3c runs it on each generated procedure.

## Requirements
- `REQ-001`: `clean_path` returns the exact path for the exact, trailing-space, and annotated forms of one backticked citation.
- `REQ-002`: `check_workitem_traceability.py --file PATH...` restricts the reported findings to the named documents; the tool stays read-only and the exit-code rule is unchanged.
- `REQ-003`: Step 3c of `plan-to-implementation-procedure` runs `check_workitem_traceability.py --file {procedure_path}` after writing a document, in `workflow.md` and in the card `quickref.md`.
- `REQ-004`: The catalog rows of `_workitem_fields.py` and `check_workitem_traceability.py` describe the changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_workitem_fields.py` | Modify `clean_path` to unwrap the first backtick pair and return the first token inside it | Whitespace splitting runs before the backtick pair is unwrapped | `REQ-001` | `clean_path` takes `cleaned.split(None, 1)[0]` first, then removes a matching pair; the two annotated forms return `` `plans/x.md `` (checked in Step 3) | `tests/tools/test_workitem_fields.py` | Verified |
| `tests/tools/test_workitem_fields.py` | Modify `test_clean_path` parameters with the trailing-space, annotated, and unterminated-backtick forms | Each decision case needs a test | `REQ-001` | `test_clean_path` is a parametrized test of six forms (checked in Step 3) | itself | Verified |
| `tools/check_workitem_traceability.py` | Modify `build_arg_parser` and `main` to add `--file` and filter the findings by the named documents | Step 3c needs the findings of one document, and `--active-only` reports every active document | `REQ-002` | `main` has `--active-only` and `--plan-coverage` only; findings carry a `file` repository path (checked in Step 3) | `tests/tools/test_check_workitem_traceability.py` | Verified |
| `tests/tools/test_check_workitem_traceability.py` | Modify by adding `--file` cases | The filter and its exit code need tests | `REQ-002` | `TestPlanCoverage` calls `cwt.main([...])` for the option mode (checked in Step 3) | itself | Verified |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify the Step 3c post-write bullet by replacing text so the check is added and the byte count does not grow | The generation step lacks the traceability check | `REQ-003` | the bullet starting `After writing it, run` names `detect_stale_references.py` only; the file equals its size ceiling 31110 B (checked in Step 3) | N/A: instruction text | Verified |
| `skills/plan-to-implementation-procedure/quickref.md` | Modify item 3c of the Order list to add the check | The card must agree with `workflow.md` | `REQ-003` | item `3c.` lists `detect_stale_references.py` and `check_workitem_structure.py` (checked in Step 3) | N/A: instruction text | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the `check_workitem_traceability.py` rows and the `_workitem_fields.py` row | The catalog describes tool behavior | `REQ-004` | rows for both tools in the shared-base and work-item tables (checked in Step 3) | N/A: documentation of tools | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/generate_workitem.py` | Confirms the generator writes an unannotated `Source plan` path. | `REQ-001` |
| `templates/implementation-procedure.md` | Already requires the exact repository-relative path. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The exact, trailing-space, and annotated forms of one citation resolve to the same path and produce no `missing-source-file` finding.
- `AC-2` (`REQ-002`): `--file` reports only the named documents' findings and keeps the exit-code rule.
- `AC-3` (`REQ-003`): Step 3c names the traceability check in `workflow.md` and `quickref.md`.
- `AC-4` (`REQ-004`): The catalog rows describe `--file` and the `clean_path` behavior.

## Tests
- `REQ-001`: parametrized cases for the exact form, a trailing space inside the backticks, an annotation inside the backticks, and an unterminated backtick in `tests/tools/test_workitem_fields.py`.
- `REQ-002`: cases for a named document with a missing source (exit 1, only its finding), a named clean document (exit 0), and another document's finding suppressed, in `tests/tools/test_check_workitem_traceability.py`.
- `REQ-003`: `run_validation_gates.py` passes and `check_skill_size.py` reports no growth of `workflow.md`.
- `REQ-004`: `uv run python tools/check_tool_descriptions_sync.py` reports no issue.

## Documentation Impact
N/A: no `docs/*.md` change; the change is confined to the files in Implementation Target Files.

## Assumptions
- `clean_path` is the single reader of `Source *` values (`source_plan`, `source_issue`, `release_unit`), so one fix covers the checker and the other tools that read them.
- A finding's `file` field is the repository-relative path of the document, so `--file` can match it after resolving the argument.
- Overlap judgment (Step 8b): `tools/TOOL_DESCRIPTIONS.md` is also a target of the plan of wf004 (row mapping report); compatible, because that plan edits the `view_workitem.py` rows only.
- `tools/check_workitem_traceability.py` stays below the 32768 B module ceiling with about 700 B added (31887 B now).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | N/A: none | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_workitem_fields.py` | Modify | Medium | 1 | High | not applicable |
| `tests/tools/test_workitem_fields.py` | Modify | Low | 1 | High | not applicable |
| `tools/check_workitem_traceability.py` | Modify | Medium | 2 | High | not applicable |
| `tests/tools/test_check_workitem_traceability.py` | Modify | Low | 0 | High | not applicable |
| `skills/plan-to-implementation-procedure/workflow.md` | Modify | Low | 27 | High | not applicable |
| `skills/plan-to-implementation-procedure/quickref.md` | Modify | Low | 3 | High | not applicable |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 142 | High | not applicable |

## Design
- Unwrap the first backtick pair, then take the first token of its inside; a value without a leading backtick keeps the current rule.
- `--file` is a filter on the findings list, applied before printing and exit evaluation, after `--active-only`; it does not change discovery or other categories.
- Alternative rejected: write the annotation rule into the generator, which emits no annotation, and the template, which already requires the exact path.
- Architecture and dependency analysis: `tools/_workitem_fields.py` is a leaf module with `re` only; `rg -n "clean_path" tools tests` lists its callers inside `tools/` (`source_plan`, `source_issue`, `release_unit`, `check_workitem_traceability.py`); no import cycle. Operational inspection: no service or database.
- Instruction text: `workflow.md` of `plan-to-implementation-procedure` equals its size ceiling, so the Step 3c edit replaces text and adds no bytes.

## Implementation steps
1. **Phase 1: Citation normalization**
   - [ ] Update `clean_path` in `tools/_workitem_fields.py` (REQ-001).
   - [ ] Add the cases to `tests/tools/test_workitem_fields.py` (REQ-001).
2. **Phase 2: Per-document traceability filter**
   - [ ] Add `--file` to `tools/check_workitem_traceability.py` (REQ-002).
   - [ ] Add the cases to `tests/tools/test_check_workitem_traceability.py` (REQ-002).
3. **Phase 3: Generation-time check and catalog**
   - [ ] Replace text in the Step 3c bullet of `skills/plan-to-implementation-procedure/workflow.md` with the check, adding no bytes (REQ-003).
   - [ ] Update item 3c of `skills/plan-to-implementation-procedure/quickref.md` (REQ-003).
   - [ ] Update the catalog rows in `tools/TOOL_DESCRIPTIONS.md` (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `clean_path` | Unit | `uv run pytest tests/tools/test_workitem_fields.py` | all pass | 86 passed with the traceability tests (2026-12-23) |
| traceability checker | Unit | `uv run pytest tests/tools/test_check_workitem_traceability.py` | all pass | 86 passed with the fields tests (2026-12-23) |
| archived batch | Integration | `uv run python tools/check_workitem_traceability.py --active-only` | no missing-source-file | N/A: run after the change |
| instructions | Gate | `uv run python tools/run_validation_gates.py` | no Fail | N/A: no baseline needed |

## Risks
- **Risk**: The `clean_path` change alters another reader of `Source *` values → **Mitigation**: every existing `clean_path` case stays in the parametrized test, and the work-item tool tests run in the validation plan.
- **Risk**: The `--file` option pushes `check_workitem_traceability.py` over the module size ceiling → **Mitigation**: the filter is a few lines; run the tools module-size check before commit.
- **Risk**: The net-zero rewrite of the Step 3c bullet drops a rule → **Mitigation**: compare the diff sentence by sentence before commit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Citation normalization | Completed | — | 20261223-101340 |  |
| 2 | Per-document traceability filter | Completed | — | 20261223-101340 |  |
| 3 | Generation-time check and catalog | Completed | — | 20261223-101340 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-100921_1_tools__workitem_fields.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-100921_3_tools_check_workitem_traceability.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-100921_5_skills_plan-to-implementation-procedure_workflow.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-100921_6_skills_plan-to-implementation-procedure_quickref.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-100921_7_tools_TOOL_DESCRIPTIONS.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-092803_wf001_traceability-citation-exact-paths.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-100107
- **Evidence revision**: 4b6b9f6f6ad32e06c86e8b582e1c0e5c25490128
- **Related target files**: `tools/_workitem_fields.py`, `tests/tools/test_workitem_fields.py`, `tools/check_workitem_traceability.py`, `tests/tools/test_check_workitem_traceability.py`, `skills/plan-to-implementation-procedure/workflow.md`, `skills/plan-to-implementation-procedure/quickref.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: exact citation | `tools/_workitem_fields.py` | 1 | AC-1 | `tests/tools/test_workitem_fields.py` | Confirmed by repository evidence |
| REQ-001 | Testing Expectations: annotated and trailing-space cases | `tests/tools/test_workitem_fields.py` | 1 | AC-1 | `tests/tools/test_workitem_fields.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: per-document check | `tools/check_workitem_traceability.py` | 2 | AC-2 | `tests/tools/test_check_workitem_traceability.py` | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria: unit test pins the behavior | `tests/tools/test_check_workitem_traceability.py` | 2 | AC-2 | `tests/tools/test_check_workitem_traceability.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: Step 3c runs the check | `skills/plan-to-implementation-procedure/workflow.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria: Step 3c lists the check | `skills/plan-to-implementation-procedure/quickref.md` | 3 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-004 | Documentation Impact: tool behavior | `tools/TOOL_DESCRIPTIONS.md` | 3 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-100921 -->
