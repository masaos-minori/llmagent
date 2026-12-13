## Goal
- Dispatch the `resolve` kind through its own branch in the Writer's maintenance execution, before the default that
  runs a backup, so a resolution request never reaches the backup path (REQ-004; AC-5, AC-6).

## Scope
**Release unit**: kind-dispatch

- In scope: the import block at lines 44-51 and one branch in `_execute` (lines 530-600) of
  `scripts/audit_store/writer_server.py`.
- Out of scope: the append path, the reply building, the queue, the runtime dispatch, and `_append`, which the audit
  append uncertainty Plan changes.

## Assumptions
- The default branch at the end of `_execute` is `backup`, so a kind added to `MAINTENANCE_KINDS` without its own
  branch would run a backup; that is why rows 5 and 7 form the release unit.
- Cross-plan overlap (`scripts/audit_store/writer_server.py`, `plans/20261212-182918_auditack001_audit-append-uncertainty.md`):
  that Plan changes `_append` in the same file and the timeout classification, not `_execute`. Compatible; no line is
  written twice, only line numbers move.
- The refusal of an unknown operation comes from the new module as `ProtocolError`, which the maintenance dispatch
  answers with `bad_request`; no new reply code is added here.

## Design decisions
- The branch is one delegating call, consistent with the other kind branches: the algorithm lives in
  `scripts/audit_store/maintenance_resolve.py`, not in the dispatch.
- The branch sits before the backup default rather than rewriting the default, so the existing kinds keep their
  fall-through shape.

## Alternatives considered
- Making `resolve` the default branch: rejected, the default is a copy operation and the CLI's default reply line is
  the release line, which would misreport the result.

## Implementation
### Target file
`scripts/audit_store/writer_server.py`

### Procedure
- Add `maintenance_resolve` (new) to the `from audit_store import (...)` block at lines 44-51, in the existing
  alphabetical position after `maintenance_query`.
- Add the branch before the backup default at line 591:

  ```python
  if request.kind == mp.KIND_RESOLVE:
      result = maintenance_resolve.run_resolve(
          conn, append=store.append, request=request, run_id=job.job_id
      )
      return mp.maintenance_reply(mp.KIND_RESOLVE, resolved=result.resolved)
  ```

- Do not change the branches above it.

### Method
- The branch takes the same maintenance connection and the same `store.append` callable as the query and export
  branches, so the identity stamping and the chain stay in the append path.

### Details
- `_execute` is already complexity C (14); one delegating call adds one branch, and the Plan's mitigation is that no
  logic enters the branch.
- Module size 25542 B plus a few lines: below the 32768 B gate.

## Compatibility considerations
- `tests/audit_store/test_writer_server.py` (row 8) is the companion test module for the dispatch assertion; the
  `store_refused` pins there are unaffected.
- The reply shape gains one field, so the CLI's printing switch (row 9) needs its own line; the CLI test pins are in
  row 10.

## Security considerations
- No new boundary: the branch runs only on the maintenance connection, behind the uid allow-list.

## Rollback considerations
- Revert the commit. Removing the branch leaves the kind unreachable, so row 5 must be reverted with it.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -v` with the test from row 8
- `uv run pytest tests/integration/test_audit_maintenance_roundtrip.py -q`
- `uv run ruff format --check scripts/audit_store/writer_server.py`, `uv run ruff check scripts/audit_store/writer_server.py`,
  `uv run mypy --no-namespace-packages scripts/`, `PYTHONPATH=scripts uv run lint-imports`,
  `uv run bandit -r scripts/ -c pyproject.toml -ll`
- `uv run radon cc -s -n C scripts/audit_store/writer_server.py` (`_execute` stays at C)
- `uv run python tools/check_module_size.py`

## Completion criteria
- A `resolve` request is answered by the new module and `print_reply` is not reached by the backup path; the existing
  kind tests still pass.

## Out of Scope
- The append implementation itself (row 3) and the reply printing (row 9).
- The `_append` and timeout changes owned by `plans/20261212-182918_auditack001_audit-append-uncertainty.md`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the `resolve` branch before the backup default | Completed | — | 20261213-110056 | release unit kind-dispatch: lands with row 5 Files: scripts/audit_store/writer_server.py; stale check clean; import added in alphabetical position after maintenance_query, branch added before the backup default |
| 2 | Add or update tests per Validation plan (row 8) | Completed | — | 20261213-113211 | dispatch and refusal tests landed in cycle 08; 49 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-110056 | 20261213-113354 | 5 failed, all baselined in tools/known_test_failures_baseline.txt (tests/tools/test_legacy_memory_surface_inventory.py, owned by issues/done/20261127-085936_amem008_legacy-memory-removal.md, unrelated to this batch), 19630 passed, 10 skipped; diff-cover 100% on the batch diff (threshold 90) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | The dispatch assertion test is owned by sibling procedure 08 under release unit kind-dispatch; recorded at cycle 07 (existing writer tests 47 passed without it), targeted run completes at cycle 08 per the approved plan-batch policy | Yes | 20261213-110056 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-004` (the Writer's explicit dispatch branch)
- **Source issue**: issues/20261211-102350_audout003_operator-resolution-audit-event.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-180559_audout003_operator-resolution-audit-event.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-010816
- **Related target files**: `scripts/audit_store/writer_server.py`
