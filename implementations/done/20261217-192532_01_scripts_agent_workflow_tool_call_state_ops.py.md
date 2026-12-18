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

#### Findings

- Red-first evidence recorded: against the pre-change module the count test failed with `assert 6 == 4` — one scan
  SELECT, two resolver-path SELECTs and three re-read SELECTs. After the change it passes with 4 SELECT and 3 UPDATE, so
  the resolver-path SELECTs are what disappeared, as the Plan's correction states. The hedge test passes before and
  after the change.
- Tests added after `test_classify_stale_pending_forwards_the_resolver`. The count test attaches
  `store._db.conn.set_trace_callback` after the seeding statements and the backdate UPDATE, and resets it in a
  `finally`, following the precedent of `tests/db/test_session_consistency.py`; the hedge test wraps
  `store._db.execute` and asserts the guarded UPDATE was seen.
- Executed in the procedure's order: `SELECT *` in the scan with the `# nosec B608` justification text kept; the loop
  maps once with `scanned = _row_to_state(row)`, `source_state = scanned.state`,
  `_resolved_target(resolver, scanned)`, `scanned.idempotency_key` in the UPDATE parameters; the justifying comment for
  the requery deleted, so no lookup call remains before the UPDATE; the post-UPDATE re-read and its `is not None` guard
  kept; the docstring gained the sentence that the re-read returns the persisted row, so a concurrent re-transition or
  deletion in that window is reflected or skipped.
- bandit: no findings. The tool reports `nosec encountered (B608), but no failed test` on the scan line, and the same
  warning is produced for the pre-change shape (`bandit -q -r` on `git show HEAD:` of the file), so the marker was
  already inert before this change and the widening does not alter bandit's result. Kept as the procedure prescribes.
- Validation: `uv run pytest tests/agent/test_mcp_call_recovery.py tests/agent/workflow -q` 278 passed;
  `uv run pytest tests/agent -q` 5796 passed; `uv run mypy scripts/agent/workflow` clean;
  `uv run ruff check scripts/agent/workflow tests/agent/workflow` clean;
  `uv run bandit -q -r scripts/agent/workflow` no findings; `tools/check_docstrings.py` OK;
  `tools/check_mock_patch_targets.py` no findings. The full sequence (rules/toolchain.md) is run once for Batch F
  before commit.

### Companion test files
- `tests/agent/workflow/test_workflow_state_store.py`
  - Procedure: after `test_classify_stale_pending_forwards_the_resolver` add (1) a statement-count test: seed one pending row and two dispatched rows older than the timeout, record statements through a trace callback on the store connection (reset in a `finally`), call the store's classify method with a resolver answering `completed` and recording the keys it saw, then assert one scan SELECT plus one re-read SELECT per transitioned row (4 SELECT statements for 3 rows), 3 UPDATE statements, and that the resolver saw exactly the two dispatched keys with fully populated rows; (2) a hedge test that wraps the store connection's execute so that right after the guarded UPDATE a second UPDATE moves the same row to `failed`, and asserts the returned row's state is `failed`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_state_store.py -q`; the count test fails against the pre-change module (record this as evidence) and passes after.
- Batch F full validation sequence (`uv run python tools/run_validation_gates.py --full --base origin/master`): every
  gate passes, including the filtered full pytest run, `diff-cover` at 100% on the 10 changed `scripts/` lines,
  `pre-commit`, `check_workitem_structure.py --archived-status`, `check_docs_structure.py` link reachability, and
  `generate_reference_table.py --check` with no drift.
- Gate run recorded as evidence: the first `--full` run reported `pre-commit` as Fail; a direct
  `uv run pre-commit run --all-files` and the second `--full` run both passed all 27 hooks with no change to the tree,
  so the failure is treated as a flake of the gate runner, not as a finding on this procedure's changes.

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
| 1 | Add the count and hedge tests and record the count test failing on the current shape | Completed | 20261218-170941 | 20261218-170941 | Both tests added after test_classify_stale_pending_forwards_the_resolver; count test recorded red on the old shape (6 SELECT vs 4), hedge test green before and after. |
| 2 | Widen the scan and map each row once | Completed | 20261218-170941 | 20261218-170941 | Scan widened to SELECT * keeping the nosec B608 justification; count test green after the change. |
| 3 | Pass the mapped row to the resolver, delete the requery and document the re-read | Completed | 20261218-170941 | 20261218-170941 | Row mapped once, resolver receives the scanned record, requery and its comment deleted, re-read documented as a hedge. |
| 4 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-170941 | 20261218-170941 | Targeted validation green: 278 passed, tests/agent 5796 passed, ruff, mypy, bandit -r, check_docstrings, check_mock_patch_targets. Full sequence run once for Batch F before commit. |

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
