## Goal
Delete `McpServerStarter._interruptible_sleep` and call the shared helper at the stagger path (`REQ-003`), correcting the two test docstrings that name it (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the method, the call at the stagger path, and the import. Not in scope: the capability resolver edits of another Plan in this file.

## Assumptions
- `startup_mcp_starter.py` already imports `retry_once_with_delay` from `agent.shared.retry_helper`, so the helper's module is an existing dependency.
- `tests/agent/test_startup_mcp_lifecycle.py:198,507` name `_interruptible_sleep()` in docstrings only; no test patches the method.
- Overlap with the capability resolver Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py` was judged compatible: that Plan edits the catalog resolver and its patches, this one the sleep and the clock-advancing fake; disjoint hunks, land one at a time.

## Design decisions
- Call `await interruptible_sleep(shutdown_event=self._shutdown_event, delay=stagger_delay)` and keep `StartupInterrupted` raising on `True`.

## Alternatives considered
Keeping a private forwarding method was rejected: it is the duplicate being removed.

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`

### Procedure
1. Extend the `agent.shared.retry_helper` import with `interruptible_sleep`. 2. Replace the call at the stagger path. 3. Delete the method. 4. Reword the two docstrings in the companion test to name the shared helper.

### Method
Do not change the surrounding `StartupInterrupted` message. Docstring edits only in the companion test.

### Details
`rg -n "_interruptible" scripts tests` must return no match after this row.

### Companion test files
- `tests/agent/test_startup_mcp_lifecycle.py`
  - Procedure: Reword the docstrings at the two interruption tests to name `interruptible_sleep`.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_lifecycle.py` passes.

## Compatibility considerations
N/A: private method; behavior unchanged.

## Security considerations
N/A: shutdown timing and cancellation are unchanged; no input handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_retry_helper.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py`
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`
- `uv run pytest tests/agent`

## Completion criteria
- The method is gone and the stagger path uses the shared helper (`REQ-003`).
- `rg -n "_interruptible" scripts tests` returns no match (`REQ-005`).

## Out of Scope
- The capability resolver consolidation, `retry_once_with_delay` semantics and its pre-sleep `is_set()` check, the other `asyncio.wait(FIRST_COMPLETED)` races, and any `asyncio.wait_for` rewrite.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Migrate the stagger path to the shared helper and delete the method in `scripts/agent/startup_mcp_starter.py` | Completed | 20261215-190000 | 20261215-190000 | executed 2026-12-15: the import was extended with `interruptible_sleep`, the stagger call replaced by the keyword call, the method deleted (the module-level `asyncio` import stays, still used by the `asyncio.Event` annotation); `StartupInterrupted` message unchanged |
| 2 | Correct the two docstrings in `tests/agent/test_startup_mcp_lifecycle.py` (companion) | Completed | 20261215-190000 | 20261215-190000 | both docstrings now name the shared `interruptible_sleep()`; tests run unchanged, 45 passed across the two companion files. Per the Plan Tests condition, `rg -n "stagger" tests` showed no test covering `start_servers` stagger interruption, so `test_shutdown_event_during_stagger_delay_raises_promptly` was added (first start records a start time, event fires mid-stagger); it also closes the diff-cover gap on the changed call line (the file now 22 passed) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-190000 | 20261215-190000 | ruff clean; mypy: starter source clean, test file keeps the 15 pre-existing baseline errors verified identical at HEAD; AC-1/AC-2 `rg` checks empty for this file; the full gate sequence with coverage runs once at commit time for the three-procedure unit |
| 4 | Update documentation: N/A | Completed | 20261215-190000 | 20261215-190000 | confirmed at execution: `rg -n "_interruptible" docs` no match before and after |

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
- **Requirement ID**: `REQ-003`, `REQ-005` (starter migration)
- **Source issue**: issues/20261214-141005_mcprev005_share-interruptible-sleep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095633_mcprev005_share-interruptible-sleep.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101543
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`
