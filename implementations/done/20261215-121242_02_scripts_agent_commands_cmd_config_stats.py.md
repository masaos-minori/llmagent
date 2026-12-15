## Goal
Delete `_safe`, type `_get_rag_db_configured`, drop the guard (``REQ-001`, `REQ-002`, `REQ-003`, `REQ-005``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Delete `_safe`, type `_get_rag_db_configured`, drop the guard. Not in scope: the other documents of this Plan.

## Assumptions
- No bool-safe helper is needed and `context_view.py` is untouched.
- Corrected at implementation time (Step 3b): the memory-counters Plan has landed, so the three memory reads of the old `ctx.stats` fields no longer exist; the remaining `_safe` reads are the three `llm` counters and the two `hist_mgr` counters, and no bool read remains.
- Corrected at implementation time: the pass-through initializer Plan has landed, so `__init__` and the `Any` import are already gone and this document does not touch them.
- `docs` and `registry` do not mention these helpers, so nothing is regenerated.
- `AppServices.llm` and `hist_mgr` are non-optional in production; the helper's `None` default is for test doubles, so it is kept.

## Design decisions
- Reuse the existing strict helper; write no third variant.

## Alternatives considered
Plain typed attribute reads were rejected: the fixtures set `llm` and `hist_mgr` to `None`.

## Implementation
### Target file
`scripts/agent/commands/cmd_config_stats.py`

### Procedure
1. Complete the companion tests first. 2. Replace every remaining `_safe(obj, attr, default)` int read in `_collect_stats` with `_int_safe(obj, attr, default)`. 3. (No bool read remains after the memory-counters change.) 4. Delete `_safe`. 5. Change `def _get_rag_db_configured(ctx) -> bool` to `def _get_rag_db_configured() -> bool` and the call to `_get_rag_db_configured()`; keep the lazy imports and the `except (ValueError, RuntimeError)`. 6. Build `latency=LatencySnapshot(data=ctx.stats.stat_latency)` unconditionally. 7. Add no `type: ignore`.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `cmd_config_stats.py:19-37,59-82`; `_int_safe` is already imported from `agent.services.context_view`.

### Companion test files
- `tests/agent/commands/test_agent_cmd_config.py`
  - Procedure: Add two `/stats` tests next to `TestCmdStats`: (1) `llm` is a plain `SimpleNamespace()` and `hist_mgr` a `SimpleNamespace()` without the counters: `_cmd_stats` prints the zero values and does not raise; (2) the stub counters are non-int values (a `MagicMock`, a float): the printed values are 0. Keep every existing assertion.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_config.py` passes; test (1) fails against the old `_safe` code.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands -q` (existing `/stats` tests unchanged)
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands`, `PYTHONPATH=scripts uv run lint-imports`
- `rg -n "def _safe|ctx.stats is not None" scripts/agent/commands/cmd_config_stats.py` returns nothing

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- The pass-through `__init__`, the retired masked-arguments DTO, caching the config read, moving `_get_rag_db_configured`, `_cmd_stats` formatting.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-190148 | 20261215-190148 | Step3b: the procedure was corrected first (the memory-counters and pass-through changes had already landed, so no bool read and no __init__ remain). Files: scripts/agent/commands/cmd_config_stats.py, tests/agent/commands/test_agent_cmd_config.py (two tests: missing and non-integer collaborator counters) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-190148 | 20261215-190148 |  |
| 3 | Update documentation: none required | Completed | 20261215-190148 | 20261215-190148 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005`
- **Source issue**: issues/20261214-102130_replrev012_close-stats-type-holes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115739_replrev012_close-stats-type-holes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121242
- **Related target files**: `scripts/agent/commands/cmd_config_stats.py`, `tests/agent/commands/test_agent_cmd_config.py`
