## Goal
- Emit the startup recovery summary once per completed pass and document the report attribute as a test seam (`REQ-001`, `REQ-002`, `REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the position of the summary log call in `recover_stale_attempts()`, the docstring sentence about the report attribute and a comment at the attribute assignment in the constructor. The guarded UPDATE, the pair deletion, the reconciliation transaction, the commit placement, the returned count and the first docstring line of `RecoveryReport` stay.

## Assumptions
- Owner decision recorded on 2026-12-16 in the Plan and taken here: startup recovery is log-only (option 2): the summary log line is the documented record, the attribute stays only as a test observation seam, and nothing is wired to the stats surfaces. Execution preconditions: the flowrev012 procedure is executed first (the classified rows are typed). Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 with its companion tests (the tests are written first and the mutation check recorded), then 03, 04, 05 (docs); one commit.
- Step 3a re-run at HEAD: the summary call still sits inside the `if stale:` block next to the commit; the attribute is read only by tests; the docs still name the attribute (three sentences in `agent_03_03` and the ADR, one clause in `db_07`, which now sits in the logical-recovery paragraph). Overlap judgments (Step 2): the flowrev001, 002, 003, 005 and 012 procedures edit other regions of the store module; the flowrev002 and flowrev015 procedures edit other sentences of `agent_03_03`; compatible, locate by content.


## Design decisions
- The log call moves after the `if stale:` block (next to the report assignment) with identical text and values; the commit and the reconciliation loop stay inside the block.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow/state_store.py`

### Procedure
1. Write the companion tests first (the live-only test is recorded failing against the current position). 2. Move the log call. 3. Add the seam wording. 4. Run the mutation check.

### Method
- Move the `logger.info("startup recovery: ...")` statement out of the `if stale:` block; the four values are unchanged.
- Docstring: the classification and reconciliation counts are logged in the summary line; the report attribute is a startup-scoped test observation seam, not an operator surface. Add a one-line comment at the attribute initialization saying the same.
- Mutation check recorded as evidence: moving the call back inside the block makes the live-only test fail; revert.

### Details
- A pass with no running rows now also logs the summary line (all counts zero).
- Executed at HEAD in the prescribed order (tests first, then the move, then the wording). Verified against the source: the call was inside `if stale:` immediately before `db.commit()`; `tasks_reconciled` is initialised to `0` before the block, so a pass with no stale rows logs zeros with no new variable. The call is now after the block and before the `RecoveryReport(...)` assignment; `db.commit()` and the guarded reconciliation loop stayed inside the block, and the four values and the message text are unchanged.
- Companion tests were written first in `TestRecoverStaleAttemptsOptimisticLocking` next to `test_recover_unparseable_lease_is_reported_not_skipped`: `test_live_only_pass_logs_the_summary_line` (one live-leased row, `recovered=0 still_live=1`) and `test_unparseable_only_pass_logs_the_summary_line` (one unparseable row, `recovered=0 unparseable=1`), both reading INFO records of `agent.workflow.state_store` with `caplog`. They failed (2 failed) against the unmodified code and pass after the move.
- Test detail found during the red run: the unparseable assertion must test `recovered=0` and `unparseable=1` as separate substrings, because the message puts `still_live=0` between them; a single contiguous string does not match.
- Mutation check: moving the call back inside `if stale:` makes both new tests fail; reverted. Four-file run (this file, `test_workflow_state_store.py`, `test_stale_recovery_lease.py`, `tests/agent/test_orchestrator.py`) is 239 passed, with no existing assertion changed or retargeted.
- Seam wording: the `recover_stale_attempts()` docstring now names the `startup recovery:` line as the operator-visible record emitted once per completed pass and `last_recovery_report` as a startup-scoped test seam; the comment at the `__init__` assignment says the same. `RecoveryReport`'s first docstring line is byte-identical and `generate_reference_table.py --check` reports no drift.
- Finding on the Plan's `Depends on` bullet: the flowrev012 plan has no executed procedure (its procedure `20261217-192629_01` is still Pending) and `_classify_running_attempts()` still returns `list[dict]`, so the stated precondition was unmet. The two edits touch different statements of the same function body, so the move was executed against the untyped state; pending procedures `20261217-192629_01` and `20261217-192801_10` target other regions of this module.
- Findings on the Validation plan: `uv run python tools/check_docs_links.py` does not exist in `tools/`; internal link reachability is the `check_docs_structure.py` row of `rules/tool-gates.md`, which passes, and the `db_02` link to `db_07` section 9.7 still resolves because the heading was not changed. `check_docs_japanese.py` reports "No Japanese files found", so its row is a no-op for these English documents.
- Baseline re-measured at execution: module size 19707 B (the Plan recorded 19095 B at the evidence revision), still below the 32768 B gate; `radon cc` shows `recover_stale_attempts` C (14) unchanged; `vulture` at 80 percent and `bandit` on the file report nothing. `rg "last_recovery_report" scripts` shows the two writes plus the docstring mention; the `RecoveryReport` class definition itself does not name the attribute.
- Full validation sequence and `diff-cover --fail-under=90` pass (changed executable line covered at 100 percent). One full-suite pytest run failed on tests unrelated to this change (`tests/eventbus` isolation cases); three subsequent runs of the same command passed, so it is a parallel-execution flake.

### Companion test files
- `tests/agent/workflow/test_state_store.py`
  - Procedure: next to `test_recover_unparseable_lease_is_reported_not_skipped` add tests that capture INFO records of the store logger with `caplog` and assert the summary line with `recovered=0 still_live=1` for one live-leased row and `recovered=0 unparseable=1` for one unparseable row.
  - Validation: `uv run pytest tests/agent/workflow/test_state_store.py -q`; the live-only test fails when the call is inside the `if stale:` block (evidence) and passes after.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow tests/agent/test_orchestrator.py -q`; `uv run pytest tests/agent -q`; `uv run mypy scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow tests/agent/workflow`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The summary is emitted once per completed pass, the seam is documented and existing readers pass unmodified (`REQ-001`, `REQ-002`, `REQ-007`).

## Out of Scope
- Wiring the counts to stats surfaces; renaming the attribute; recovery behavior; the per-row unparseable log.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the companion tests first and record the failing mutation | Completed | 20261218-154815 | 20261218-154815 | Two caplog INFO tests added next to test_recover_unparseable_lease_is_reported_not_skipped; both red against the unmodified code, green after the move. |
| 2 | Move the summary log call and add the seam wording | Completed | 20261218-154815 | 20261218-154815 | Call moved after the if stale: block and before the RecoveryReport assignment; db.commit() stays inside the block. Seam wording in the docstring plus the comment at the __init__ assignment. |
| 3 | Run the suites and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-154815 | 20261218-154815 | 239 passed for the four reader files, 20063 passed full suite; mutation check fails the two new tests; radon C(14), vulture, bandit, module size, reference-drift and mock-patch gates clean. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-007`
- **Source issue**: issues/20261214-135110_flowrev010_wire-recovery-report-reader.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-210618_flowrev010_wire-recovery-report-reader.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192700
- **Related target files**: `scripts/agent/workflow/state_store.py`, `tests/agent/workflow/test_state_store.py`