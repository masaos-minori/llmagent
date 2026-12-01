## Goal
Delete the four tests of the removed private the old local front-matter function and its import alias (`REQ-004`: the behavior is covered by the shared module's tests).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the four tests and the alias in the import statement of this module.

## Assumptions
- The four tests are the old private-function test, the old private-function test, the old private-function test, and the old private-function test; they call the function through the alias the old alias (verified in Step 3a).
- The `_scan_front_matter` tests stay and cover the checker's behavior; the none, ok, unclosed, and invalid-YAML cases are tested in `tests/tools/test_docs_markdown.py`.
- Overlap judgment carried from the Plan: no other Frozen Plan targets this file.

## Design decisions
- Delete, do not skip or xfail: the function the tests exercised no longer exists.

## Alternatives considered
N/A: removal specified by the Plan.

## Implementation
### Target file
`tests/tools/test_check_metadata_field_policy.py`

### Procedure
1. Delete the four tests.
2. Remove the old private-function alias from the import statement.
3. Run `ruff check --fix` for any import left unused.

### Method
- Keep every other test unchanged.

### Details
- The module collects four fewer tests than before and the rest pass.

## Compatibility considerations
N/A: test-only change.

## Security considerations
N/A: tests write only under `tmp_path`.

## Rollback considerations
N/A: revert the commit together with seq 25.

## Validation plan
- `uv run ruff format tests/tools/test_check_metadata_field_policy.py` and `uv run ruff check tests/tools/test_check_metadata_field_policy.py`.
- `uv run pytest tests/tools/test_check_metadata_field_policy.py -v` (collects four fewer tests).
- `uv run python tools/check_test_taxonomy.py`.

## Completion criteria
- The four tests and the alias are gone; the remaining tests pass; ruff and the taxonomy gate pass.

## Out of Scope
- Any change to the `_scan_front_matter` tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261201-150521 | four tests of removed private function and wrapper deleted |
| 2 | Run the module's tests and the test-taxonomy gate per Validation plan | Completed | — | 20261201-165225 | tests and 18-tool characterization equal to HEAD |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261201-165225 | ruff, mypy, bandit, gates pass |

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
- **Requirement ID**: `REQ-004` (private function's tests removed), `REQ-005`
- **Source issue**: issues/20261201-121206_docstool002_docs-markdown-library.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-143137_docstool002_docs-markdown-library.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-144436
- **Related target files**: `tests/tools/test_check_metadata_field_policy.py`
