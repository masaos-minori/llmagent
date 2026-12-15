## Goal
Delete `_interruptible_poll_sleep`, call the shared helper by keyword at the poll loop, and fix the module docstring that names it (`REQ-002`), with the clock-advancing test re-pointed (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the helper definition, the call at the poll loop, the import, and docstring line 11. Not in scope: the poll loop logic.

## Assumptions
- The call becomes `await interruptible_sleep(shutdown_event=shutdown_event, delay=poll_interval_sec)`; keyword arguments remove the swapped-order hazard.
- The fake at `tests/agent/test_http_lifecycle_health_check.py:731-734` is `_advance(delay, shutdown_event)` and is patched at `hc_module._interruptible_poll_sleep` (`:740`); both the patch name and the fake's parameter order must change or the fake receives `shutdown_event` as `delay`.
- Overlap with the capability resolver Plan on `scripts/agent/startup_mcp_starter.py` and `tests/agent/test_http_lifecycle_health_check.py` was judged compatible: that Plan edits the catalog resolver and its patches, this one the sleep and the clock-advancing fake; disjoint hunks, land one at a time.

## Design decisions
- Import `interruptible_sleep` from `agent.shared.retry_helper` at module level; `agent/shared` does not import services, so no cycle.
- Update the module docstring to name the shared helper.

## Alternatives considered
Keeping a local alias was rejected: it keeps a second name for the same function.

## Implementation
### Target file
`scripts/agent/http_lifecycle_health_checker.py`

### Procedure
1. Import the helper and change the call at `:223`. 2. Delete `_interruptible_poll_sleep`. 3. Fix the docstring at `:11`. 4. In the companion test patch `hc_module.interruptible_sleep` and define `_advance(shutdown_event, delay)`.

### Method
The fake keeps advancing the fake clock by `delay` and returning `False`. Verify the deadline-capping test still asserts `recorded` reads of `0.02` and `0.01`.

### Details
`rg -n "_interruptible" scripts/agent/http_lifecycle_health_checker.py tests/agent/test_http_lifecycle_health_check.py` must return no match.

### Companion test files
- `tests/agent/test_http_lifecycle_health_check.py`
  - Procedure: Patch `hc_module.interruptible_sleep` and change the fake `_advance` to `(shutdown_event, delay)`.
  - Validation: `uv run pytest tests/agent/test_http_lifecycle_health_check.py` passes.

## Compatibility considerations
N/A: private helper; shutdown semantics are unchanged.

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
- No `_interruptible_poll_sleep` or stale docstring reference remains (`REQ-002`).
- The deadline-capping test passes with the corrected fake (`REQ-005`).

## Out of Scope
- The capability resolver consolidation, `retry_once_with_delay` semantics and its pre-sleep `is_set()` check, the other `asyncio.wait(FIRST_COMPLETED)` races, and any `asyncio.wait_for` rewrite.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Migrate the poll loop to the shared helper and fix the docstring in `scripts/agent/http_lifecycle_health_checker.py` | Completed | 20261215-184500 | 20261215-184500 | executed 2026-12-15: helper deleted, call at the poll loop replaced by the keyword call, module-level import added after `agent.secrets_masker`, docstring now names the shared helper; `rg -n "_interruptible" scripts` no match (AC-2) |
| 2 | Re-point the patch and fix the fake's parameter order in `tests/agent/test_http_lifecycle_health_check.py` (companion) | Completed | 20261215-184500 | 20261215-184500 | the fake is now `_advance(shutdown_event, delay)` and the patch is `hc_module.interruptible_sleep`; the deadline-capping test's `recorded` assertions unchanged; 30 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-184500 | 20261215-184500 | ruff format/check clean; mypy: changed source file clean, test file keeps the 28 pre-existing baseline errors verified identical at HEAD; bandit CI gate unchanged at 1 pre-existing High (B404); lint-imports 10 kept/0 broken; `pytest tests/agent` 5765 passed. The full gate sequence with coverage runs once at commit time for the three-procedure unit. Recorded known false positives: `symbol_missing` for the deleted helper in this procedure is the expected post-execution state (the checker cannot represent a symbol its own procedure removes); the `/health` backticked URL-path citation in this module's docstring is a pre-existing false positive verified identical at HEAD |
| 4 | Update documentation: N/A | Completed | 20261215-184500 | 20261215-184500 | confirmed at execution: `rg -n "_interruptible" docs` no match before and after; the generated docs gained an entry only from procedure 01's public rename |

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
- **Requirement ID**: `REQ-002`, `REQ-005` (health checker migration)
- **Source issue**: issues/20261214-141005_mcprev005_share-interruptible-sleep.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095633_mcprev005_share-interruptible-sleep.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101543
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`, `tests/agent/test_http_lifecycle_health_check.py`
