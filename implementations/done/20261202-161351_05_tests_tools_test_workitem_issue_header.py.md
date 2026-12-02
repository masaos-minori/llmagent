## Goal
Create the test module for the issue header findings and their wiring in the checker (`REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one new test module.
- Not in scope: changes to existing test modules, except a Fallout fixture fix reported by the checker document.

## Assumptions
- Evidence of the Plan was unchanged at the recorded revision (`check_evidence_freshness.py`: 23 unchanged, 0 changed), so Step 3a re-verification was skipped.
- The module follows `tests/tools/test_check_workitem_structure.py`, which monkeypatches `tools.check_workitem_structure.ROOT_DIR` to `tmp_path` and installs copies of the real templates under it (see its module docstring); reuse that helper or copy its few lines.
- The new file is not a companion because two rows name it; it is a standalone document.

## Design decisions
- Test the finder directly for the format rules and through `collect_single_file_findings` and `collect_findings` for the wiring and the archived skip.

## Alternatives considered
Rejected: adding the tests to the 45 KB existing module (it is already large, and the Plan keeps the new rule's tests together).

## Implementation
### Target file
`tests/tools/test_workitem_issue_header.py` (new)

### Procedure
1. Create the module with a docstring naming the tools it covers and a helper that writes an issue document (first line, Traceability bullet value) into `tmp_path/issues/` or `tmp_path/issues/done/`.
2. Finder cases: a valid header gives no findings; a value that is not `YYYYMMDD-HHmmss`; a value differing from the filename timestamp; a filename without a timestamp prefix with a valid value (no finding); a first line that is not a `# ` heading; a document without the bold bullet (no `generated-at-invalid`).
3. Wiring cases: `collect_single_file_findings` reports the findings for `issues/<file>.md` and none for the same content under `issues/done/`; `collect_findings({"issue"}, include_done=True)` reports the active file only.

### Method
- Use `monkeypatch` for `ROOT_DIR`; no test writes into the repository tree.
- Run `uv run ruff format` and `uv run ruff check --fix` on the file; keep type annotations (tests of `tools/` are type-checked only when passed to mypy explicitly).

### Details
- Expected detail strings are those of the finder document (row 3); assert on the finding category and on a stable part of the detail, not the full text.

## Compatibility considerations
N/A: new test module.

## Security considerations
N/A: tests use `tmp_path` only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_workitem_issue_header.py -v` (all pass).
- `uv run ruff format --check tests/tools/test_workitem_issue_header.py`; `uv run ruff check tests/tools/test_workitem_issue_header.py`.
- `uv run python tools/check_test_taxonomy.py` (the new module satisfies the taxonomy gate).

## Completion criteria
- The module covers both findings, the clean cases, the archived skip, and the filename-without-timestamp case, and passes.

## Out of Scope
- Behavior outside the issue header rules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-165447 | 20261202-165447 | Files: `tests/tools/test_workitem_issue_header.py`; stale check clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-165447 | 20261202-165447 |  |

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
- **Requirement ID**: `REQ-003`, `REQ-004` (tests for the findings and the wiring)
- **Source issue**: issues/20261202-153146_pipeaudit002_issue-batch-generated-at.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261202-154626_pipeaudit002_issue-batch-generated-at.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-161351
- **Related target files**: `tests/tools/test_workitem_issue_header.py`
