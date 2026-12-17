## Goal
- Read each stale row once: widen the scan to the full row, map it once, feed that object to the resolver and delete the resolver-path requery, keeping the post-UPDATE re-read as a documented hedge (`REQ-001` to `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the scan statement, the loop of `classify_stale_pending()` up to the UPDATE parameters, the re-read docstring sentence. The WHERE clause, the state tuple, the `# nosec B608` justification, the UPDATE text, `db.commit()`, `_resolved_target()` and `get_tool_call_state()` stay.

## Assumptions
- Execution preconditions: the flowrev013 and flowrev006 procedures are executed first (the row mapper is typed and the replay filter has one owner); locate the scan and the loop by content. Execution order inside this procedure: write both companion tests against the current code (the count test is recorded failing against the current query shape, the hedge test passes), then change the scan and the loop, then re-run; one commit.
- Step 3a re-run at HEAD: the two-column scan, the resolver-path requery with its justifying comment, the post-UPDATE re-read and the commit position are as the Plan describes. Overlap judgments (Step 2): flowrev008 edits another function of the same module and the same test file (disjoint regions); the flowrev017 Plan edits the timeout default at the caller and a test of the same file (different statements); compatible, locate by content.
- Correction carried from the Plan: with the post-UPDATE re-read kept, the exact statement count for N transitioned rows is one scan SELECT, N UPDATEs and N re-read SELECTs; the resolver-path SELECTs are what disappear. `_resolved_target()` keeps its `None` branch because a test pins it.


## Design decisions
- Map every scanned row once through `_row_to_state()` and use the object for `source_state`, for the resolver argument and for the key bound into the UPDATE; the resolver then receives a fully populated record without an extra query.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/tool_call_state_ops.py`

### Procedure
1. Write the two companion tests first. 2. Widen the scan. 3. Map once at the top of the loop. 4. Pass the mapped row to the resolver and delete the requery and its comment. 5. Add the docstring sentence. 6. Re-run.

### Method
- Replace the column list `idempotency_key, state` by `*` in the scan statement; keep the rest of the string and the justification text.
- In the loop: `scanned = _row_to_state(row)`; `source_state = scanned.state`; `_resolved_target(resolver, scanned)`; bind `scanned.idempotency_key` in the UPDATE parameters.
- Keep the post-UPDATE re-read and its `is not None` guard; the docstring gains one sentence: the re-read returns the persisted row after the guarded UPDATE, so a concurrent re-transition or deletion in that window is reflected or skipped rather than masked by the intended state.

### Details
- All eight columns are NOT NULL, so mapping cannot fail on a null; the returned value stays the list of transitioned rows as state objects.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: after `test_classify_stale_pending_forwards_the_resolver` add (1) a statement-count test: seed one pending row and two dispatched rows older than the timeout, record statements through a trace callback on the store connection (reset in a `finally`), call the store's classify method with a resolver answering `completed` and recording the keys it saw, then assert one scan SELECT plus one re-read SELECT per transitioned row (4 SELECT statements for 3 rows), 3 UPDATE statements, and that the resolver saw exactly the two dispatched keys with fully populated rows; (2) a hedge test that wraps the store connection's execute so that right after the guarded UPDATE a second UPDATE moves the same row to `failed`, and asserts the returned row's state is `failed`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q`; the count test fails against the pre-change module (record this as evidence) and passes after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow tests/agent/workflow`; `uv run bandit scripts/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No lookup call remains before the UPDATE inside the loop, the re-read is documented and both new tests pass (the count test fails on the old shape) (`REQ-001` to `REQ-005`).

## Out of Scope
- The timeout default (flowrev017); the replay-directive scan; replacing the re-read by a field replacement; the audit read interface.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the count and hedge tests and record the count test failing on the current shape | Pending | — | — | |
| 2 | Widen the scan and map each row once | Pending | — | — | |
| 3 | Pass the mapped row to the resolver, delete the requery and document the re-read | Pending | — | — | |
| 4 | Run the suites and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`
- **Source issue**: issues/20261214-135119_flowrev019_avoid-stale-scan-requery.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-205320_flowrev019_avoid-stale-scan-requery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192532
- **Related target files**: `scripts/agent/workflow/tool_call_state_ops.py`, `tests/agent/workflow/test_workflow_state_store.py`