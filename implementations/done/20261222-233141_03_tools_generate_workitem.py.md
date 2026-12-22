## Goal
A scaffolded procedure holds no derivable Traceability placeholder (REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: both procedure scaffold paths (`render_implementation_procedure`, `generate_all_rows`) and their tests.
- Out of scope: the generators that write their own Traceability.

## Assumptions
- `tools/generate_procedures_from_spec.py` rewrites four bullets by label and requires one line of each; prefilled lines satisfy this.
- `tools/generate_repeated_procedures.py` builds its own block; its test compares only file names with `--all-rows`.

## Design decisions
- One helper fills the skeleton by bullet label; both paths call it.
- A value that cannot be derived keeps its placeholder, so the existing leftover check still reports it.

## Alternatives considered
- Fill placeholders by their literal brace text: rejected, the text holds nested backticks and changes with the template.

## Implementation
### Target file
`tools/generate_workitem.py`

### Procedure
1. Add the helper `fill_traceability` (new) near `apply_companions`.
2. Call it in `render_implementation_procedure`, after `apply_companions`.
3. Call it in `generate_all_rows`, after `extract_fenced_skeleton`, with no companions.
4. Update the module docstring: procedure scaffolds now fill derivable Traceability lines.

### Method
- Signature: `fill_traceability(skeleton, plan_path, plan_content, target, companions, timestamp) -> str`.
- Replace each line matching `^- \*\*{label}\*\*:.*$` with a `lambda` replacement.
- Import `field_value` from `tools._workitem_fields`; reuse the imported `target_rows`.

### Details
| Label | Value | When underivable |
|---|---|---|
| Requirement ID | the distinct `REQ-n` ids of the target row's `requirement` cell, joined by `, ` | no matching row or no id: keep |
| Source issue | the Plan's `Source issue` field value as written | absent or contains `{`: keep |
| Source plan | `plan_path` relative to `REPO_ROOT`, POSIX form | outside the repository: the path as resolved |
| Generated at | the pass timestamp | always derivable |
| Related target files | backticked target, then companions | always derivable |

- In `render_implementation_procedure`, read the Plan after `find_or_record_pass_timestamp`.
- `tools/generate_workitem.py` is 28518 B; the gate is 32768 B. If the change passes it, move the helper to a new private module and record a fallout amendment.

### Companion test files
- `tests/tools/test_generate_workitem.py`
  - Procedure: add cases for each value, with and without companions, under `--all-rows`, and for an underivable value; change `test_without_companion_the_scaffold_is_the_unchanged_skeleton` to expect only the filled Traceability lines to differ.
  - Validation: run the file with `uv run pytest`; the new cases fail before the source change.

## Compatibility considerations
- The scaffold differs from the raw template skeleton in up to five lines.
- No CLI option changes.

## Security considerations
N/A: reads a repository Plan file and writes under `implementations/` as before.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_generate_workitem.py tests/tools/test_generate_repeated_procedures.py tests/tools/test_generate_procedures_from_spec.py`.
- `uv run mypy tools/generate_workitem.py`; `uv run ruff check tools tests/tools`.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
Both scaffold paths fill the five values from a Plan that has them (AC-2).

## Out of Scope
Filling `### Target file` without companions; other document kinds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261222-234214 | 20261222-234214 | Files: tools/generate_workitem.py, tests/tools/test_generate_workitem.py |
| 2 | Add or update tests per Validation plan | Completed | 20261222-234214 | 20261222-234214 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-234214 | 20261222-234214 | Full suite 20369 passed, 3 failed (pre-existing host failures: mdq allowed_dirs /opt/llm/docs absent, wfflow002); gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261222-234214 | 20261222-234214 | N/A: no docs/00_index.md task-scope mapping |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261222-225615_wfflow005_align-workitem-tools-templates.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261222-231132_wfflow005_align-workitem-tools-templates.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-233141
- **Related target files**: `tools/generate_workitem.py`, `tests/tools/test_generate_workitem.py`
