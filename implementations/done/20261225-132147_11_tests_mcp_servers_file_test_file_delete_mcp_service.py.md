## Goal

- Satisfy REQ-012: replace the `assert result is not None` in
  `tests/mcp_servers/file/test_file_delete_mcp_service.py::test_delete_inside_allowed_dir_succeeds`
  (`:396-404`) with assertions on the dry-run delete result (`AC-3`, `AC-7`).

## Scope
**Release unit**: accepted-population counts

## Assumptions

- `DeleteFileResponse` carries `path` and `deleted`
  (`scripts/mcp_servers/file/delete_models.py:88-92`); with `dry_run=True` the service
  does not delete, so `deleted is False`.
- The def pre-writes the target (`target.write_text("x")`), so a correct dry run
  leaves it in place: `target.exists()` holds after the call.
- The Plan's probe verified the strengthened copy ran `21 passed`, and its mutation run
  reported `1 failed, 20 deselected`.

## Design decisions

- Assert `result.deleted is False`, `result.path == str(target)`, and `target.exists()`
  — the delete side of the Plan's rejection-result pair (the write side is the
  companion row in `tests/mcp_servers/file/test_file_write_mcp_service.py`).
- The def keeps its `audit: AuditClientFixture` parameter and its pre-write of the
  target.

## Alternatives considered

- Assert only `deleted is False` — rejected: the Plan's pair also names the echoed
  path and the target's survival; each assertion pins a distinct contract part.

## Implementation

### Target file
`tests/mcp_servers/file/test_file_delete_mcp_service.py` (Modify)

### Procedure

1. Replace the single `assert result is not None` with the three assertions listed in
   Design decisions.

### Method

Test-side only; the `service` fixture, the `audit` fixture, and the pre-write stay
unchanged.

### Details

The assertion is 1 of the 11 strengthenings that move the repo-wide bare-
`is not None` count from 34 to 23 (`AC-3`). The def sits in `TestPathAllowlist` (`:384`).

## Compatibility considerations

- No symbol is removed or renamed; the consumer scan is not triggered.
- The adjacent allowlist-rejection def above (with its
  `pytest.raises(FileAuthorizationError)`) is untouched.

## Security considerations

N/A: the change is test-only; no production module, config, or deploy file is touched.

## Rollback considerations

`git checkout -- tests/mcp_servers/file/test_file_delete_mcp_service.py` restores the
def. The strengthening lands in the Phase 4 commit, separate from the deletions
(`AC-13`).

## Validation plan

- `uv run pytest tests/mcp_servers/file/test_file_delete_mcp_service.py -q` → 21 defs
  pass (21 collected at the plan-time HEAD); the strengthened assertion fails under its
  named mutation.
- Mutation (`AC-7`, scratch copy inside the same directory): flip `dry_run` to `False`
  → `deleted is False` and `target.exists()` fail; unlink the scratch copy.
- `uv run ruff check tests/mcp_servers/file/test_file_delete_mcp_service.py` and
  `uv run ruff format --check tests/mcp_servers/file/test_file_delete_mcp_service.py` → clean.

## Completion criteria

- `AC-3`: the bare-`is not None` assertion is gone (1 of the 11 strengthenings,
  repo-wide count 34 → 23).
- `AC-7`: the strengthened assertions fail under the named mutation.

## Out of Scope

- No other def in the module is touched.
- No production file is edited.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-151244 | 20261225-151332 | Files: tests/mcp_servers/file/test_file_delete_mcp_service.py REQ-012: three assertions (deleted False, echoed path, target survives); ruff check + format clean |
| 2 | Add or update tests per Validation plan | Completed | 20261225-151332 | 20261225-151332 | Module: 21 collected/21 passed (1 pre-existing warning); AC-7 scratch mutation (dry_run flipped) failed the def, scratch unlinked |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-153519 | 20261225-153519 | end-of-batch filtered full suite: 20474 passed, 10 failed (all pre-existing baseline: 7 tests/deploy/, 3 tests/agent/test_tool_runner.py database_unavailable), 1 skipped, 299.96s; gates Pass except check_test_taxonomy (3 pre-existing upstream findings, taxyrule001; changed files clean) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: REQ-012
- **Source issue**: issues/20261224-111433_taudit002_placeholder-and-weak-asserts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-132147
- **Related target files**: `tests/mcp_servers/file/test_file_delete_mcp_service.py`
