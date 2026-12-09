## Goal
Remove the unread `audit_log_path` field from `ShellPolicy` (`REQ-001`, `REQ-008`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 2 of the Plan. `load_shell_policy` in row 4 still passes the field until row 4 lands, so the tree is inconsistent between rows 3 and 4. Rows of this Plan phase land together: a row that removes a field or a key leaves the other rows of the phase failing until they land. Run the static checks per row and the targeted test run named in the last row of the phase.
- No `ShellPolicy.__post_init__` check reads the field (only the declaration at `audit_log_path: str` is named in the Plan evidence; re-confirm with `rg -n audit_log_path scripts/shared/protocols/shell.py` before editing).

## Design decisions
- Delete the dataclass field and nothing else; every consumer of the policy that read the field was removed by the Shell audit-writer-events work (shellmcp003).

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`scripts/shared/protocols/shell.py`

### Procedure
1. Delete the line `audit_log_path: str` from the `ShellPolicy` dataclass.
2. Drop the matching key from the companion test's policy keyword dictionary.

### Method
- Edit only the field list; keep the order and comments of the neighboring fields (`shell_path`, `sandbox_backend`).

### Details
- After the edit `rg -n audit_log_path scripts/shared/protocols/shell.py` prints nothing.
- Row 4 removes the keyword argument in `load_shell_policy`; rows 7, 10, and 12 drop it from the tests that build `ShellPolicy`.

### Companion test files
- `tests/shared/protocols/test_shell_policy.py`
  - Procedure: Remove the `"audit_log_path": str(tmp_path / "audit.log"),` entry from the policy keyword dictionary (line 31 at plan time); keep the rest of the dictionary.
  - Validation: `uv run pytest tests/shared/protocols/test_shell_policy.py -v` passes on its own, because the companion no longer passes the removed argument.

## Compatibility considerations
A `ShellPolicy(...)` call that still passes `audit_log_path` raises `TypeError`; rows 4, 7, 10, 12 remove the remaining callers in the same phase.

## Security considerations
N/A: removes an unread path field; no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared/protocols/test_shell_policy.py -v`
- `uv run ruff format --check scripts/shared/protocols/shell.py` and `uv run ruff check scripts/shared/protocols/shell.py`; `uv run mypy --no-namespace-packages scripts/shared/protocols/shell.py` for a Python file
- The phase-level Shell test run is named in row 12.

## Completion criteria
- `ShellPolicy` has no `audit_log_path` field.
- `tests/shared/protocols/test_shell_policy.py` passes.

## Out of Scope
`load_shell_policy` and `ShellConfig` (row 4); other tests that build `ShellPolicy` (rows 7, 10, 12).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the field and update the companion test | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |
| 2 | Run the validation sequence (`rules/toolchain.md`) for this file | Completed | 20261210-001734 | 20261210-001734 | Closed 2026-12-10 in memo3 batch: Phase 1-2 landed; targeted pytest 371+128 passed; ruff/mypy/module-size/lint-imports/config-comment gates clean |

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
- **Requirement ID**: `REQ-001`, `REQ-008`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `scripts/shared/protocols/shell.py`, `tests/shared/protocols/test_shell_policy.py`
