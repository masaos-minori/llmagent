## Goal
- Cover the new command: the request the CLI sends for `resolve`, the line it prints, and the refusal of a request
  without the operation identifier (REQ-004; AC-6).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `TestCommands` and `TestRefusedBeforeConnecting` in `tests/audit_store/test_maintenance_cli.py`.
- Out of scope: the existing command tests, the socket path resolver tests, the offline restore tests.

## Assumptions
- The module already runs commands against a stand-in maintenance server through the `stub` fixture, so the new test
  asserts the request the CLI sends rather than the store contents; the append is covered by rows 4 and 8.
- Cross-plan overlap (`tests/audit_store/test_maintenance_cli.py`, `plans/20261212-182237_mcpgate001_...` is not an
  overlap; the only other Plan touching this module is the audit restore test host-store Plan (testfail001), which
  changes one existing restore test in the same file, a different class from the tests added here. Compatible; only
  line numbers move.)

## Design decisions
- Assert the printed line as a full string, matching the style of `test_purge_sends_its_kind_and_prints_the_counts`
  at lines 115-132, so the reply line is pinned as text rather than as a partial match.

## Alternatives considered
- N/A: this row only adds tests for row 9.

## Implementation
### Target file
`tests/audit_store/test_maintenance_cli.py`

### Procedure
- Add `test_resolve_sends_its_operation_and_prints_the_line` (new) in `TestCommands` after
  `test_backup_prints_the_manifest_identifier` (around line 296):
  - `server = stub(_answers("resolve", resolved=1))`;
  - `assert mod.main(["resolve", "--operation-id", "op-1"]) == mod.EXIT_OK`;
  - `assert server.requests == [{"kind": "resolve", "arguments": {"operation_id": "op-1"}}]`;
  - `assert capsys.readouterr().out == "resolve: op-1 resolved=1\n"`.
- Add `test_resolve_without_the_operation_identifier_is_refused_before_connecting` (new) in
  `TestRefusedBeforeConnecting`, following the existing refusal tests: assert `mod.main(["resolve"]) == mod.EXIT_REFUSED`
  and that no request reached the stand-in server.

### Method
- Reuse the module's `stub`, `_answers`, `workdir`, and `capsys` fixtures; no new helper.

### Details
- Keep the refusal test free of any socket call expectation: the refusal happens before the connection is opened,
  which is what the existing class pins.

## Compatibility considerations
- Row 9 must land in the same commit; without the option and the reply line these tests fail.
- The restore test that another Plan changes in this module is unaffected.

## Security considerations
- N/A: test-only change.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_maintenance_cli.py -v`
- `uv run ruff format --check tests/audit_store/test_maintenance_cli.py`, `uv run ruff check tests/audit_store/test_maintenance_cli.py`,
  `uv run mypy tests/audit_store`

## Completion criteria
- Both tests pass: the command sends `{"kind": "resolve", "arguments": {"operation_id": ...}}`, prints the resolve
  line, and a command without the identifier is refused before connecting.

## Out of Scope
- An end-to-end test through the running Writer (row 8 covers the dispatch).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the command test in `TestCommands` | Completed | — | 20261213-110837 | Files: tests/audit_store/test_maintenance_cli.py; stale check clean; command test added in TestCommands after the backup test, printed line pinned as full text |
| 2 | Add the refusal test in `TestRefusedBeforeConnecting` | Completed | — | 20261213-110837 | refusal test added in TestRefusedBeforeConnecting; asserts EXIT_REFUSED, no request reached the stand-in, error names operation_id |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-110837 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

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
- **Requirement ID**: `REQ-004` (the CLI command test and its refusal case)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `tests/audit_store/test_maintenance_cli.py`
