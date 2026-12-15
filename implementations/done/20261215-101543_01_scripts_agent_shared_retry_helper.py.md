## Goal
Rename the surviving helper to the public `interruptible_sleep(shutdown_event, delay)` (`REQ-001`) and lock its behavior with direct tests (`REQ-004`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the definition rename, its call in `retry_once_with_delay`, and the docstring. Not in scope: `retry_once_with_delay`'s retry logic and the pre-sleep `is_set()` check.

## Assumptions
- Three modules will import the helper, so the leading underscore would mislead; no manifest entry is needed (the manifest lists only `retry_once_with_delay` for this module).
- Corrected during execution: the assumption was disproved. The rename makes the symbol public, and `generate_reference_table.py` lists public symbols of `scripts/agent/shared/` in `registry/manifests/agent_api.yaml`, so the manifest and the guarded block in `docs/23_agent/agent_14_reference-api-subpackages-generated.md` gained one entry for `interruptible_sleep` (same pattern as the mcprev002 correction). Step 4 is no longer N/A.
- An already-set shutdown event returns `True` promptly because `shutdown_event.wait()` completes on the first loop turn (Plan Step 2).
- Overlap with the capability resolver Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py` was judged compatible: that Plan edits the catalog resolver and its patches, this one the sleep and the clock-advancing fake; disjoint hunks, land one at a time.

## Design decisions
- Keep the `(shutdown_event, delay)` order and keep the body byte-identical; merge in the health checker's fuller docstring clause about no configured event.
- The helper must not import `agent.startup` or anything lazily imported inside `retry_once_with_delay`.

## Alternatives considered
Keeping the underscore name was rejected: cross-module private imports hide the shared contract.

## Implementation
### Target file
`scripts/agent/shared/retry_helper.py`

### Procedure
1. Add the companion tests for `interruptible_sleep` (new) and run them against the old name only after the rename in step 2. 2. Rename `_interruptible_sleep` to `interruptible_sleep` (new) and update the call at `retry_once_with_delay`. 3. Replace the docstring with the fuller wording. 4. Run the retry tests.

### Method
Only the function name, its single in-module call, and the docstring change. Tests: event set before the call returns `True` promptly (bounded by a timeout), set mid-delay returns `True` before the delay, `None` event and an unset event return `False` after the delay, and no pending race task remains.

Execution note: the no-pending-task assertion must yield one event-loop turn (`await asyncio.sleep(0)`) after the helper returns before snapshotting `asyncio.all_tasks()`; the losing race task is cancelled on return but is still in the `cancelling` state until the next turn completes it.

### Details
`rg -n "def interruptible_sleep" scripts` must return exactly this definition.

### Companion test files
- `tests/agent/test_retry_helper.py`
  - Procedure: Add async tests for the helper (set before the call, set mid-delay, `None` event, unset event, no pending task) with a bounded timeout.
  - Validation: `uv run pytest tests/agent/test_retry_helper.py` passes.

## Compatibility considerations
N/A: the name is new to other modules, which the next documents migrate.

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
- `interruptible_sleep` (new) is defined once and `retry_once_with_delay` uses it (`REQ-001`).
- The new helper tests pass, including the no-pending-task assertion (`REQ-004`, `REQ-005`).

## Out of Scope
- The capability resolver consolidation, `retry_once_with_delay` semantics and its pre-sleep `is_set()` check, the other `asyncio.wait(FIRST_COMPLETED)` races, and any `asyncio.wait_for` rewrite.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the helper and update its in-module call in `scripts/agent/shared/retry_helper.py` | Completed | 20261215-183000 | 20261215-183000 | executed 2026-12-15: rename plus the in-module call; the docstring gained the full-delay/None clause to carry the behavior the deleted copies documented |
| 2 | Add the direct helper tests in `tests/agent/test_retry_helper.py` (companion) | Completed | 20261215-183000 | 20261215-183000 | 5 helper tests added; the no-pending-task assertion needs one `await asyncio.sleep(0)` after the helper returns because the losing race task is still `cancelling` until the next loop turn |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-183000 | 20261215-183000 | targeted suites green (15 test_retry_helper; 90 across the four Plan files); mypy clean on both changed files; ruff format/check pass; bandit CI gate on the changed source file unchanged at 2 pre-existing High (B404); fast gates Pass. Recorded known false positive: `symbol_missing` for the old private name in this procedure is the expected post-execution state (the checker is a pre-execution check and cannot represent a symbol its own procedure removes); precedents exist in `implementations/done/` |
| 4 | Update documentation: manifest entry added during execution (the assumption was disproved) | Completed | 20261215-183000 | 20261215-183000 | `registry/manifests/agent_api.yaml` gained `interruptible_sleep` and the guarded block in `docs/23_agent/agent_14_reference-api-subpackages-generated.md` was regenerated; `generate_reference_table.py --check` reports no drift |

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
- **Requirement ID**: `REQ-001`, `REQ-004`, `REQ-005` (surviving helper and its tests)
- **Source issue**: issues/20261214-141005_mcprev005_share-interruptible-sleep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095633_mcprev005_share-interruptible-sleep.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101543
- **Related target files**: `scripts/agent/shared/retry_helper.py`, `tests/agent/test_retry_helper.py`
