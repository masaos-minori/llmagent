## Goal
Replace the `getattr` fallback with the typed `lifecycle.get_process_info(key)` read and read `termination_outcome` by attribute (`REQ-002`), keeping the row output identical (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `scripts/agent/services/mcp_status.py` lines around the snapshot read and the `ProcessInfoSnapshot`-typed use, plus the migrated stubs in the companion test. Not in scope: the cast, the `cfg` parameter, and the probe deletion.

## Assumptions
- The Plan corrected the Issue: `tests/agent/commands/test_cmd_mcp.py:52,341,381` stub `get_process_snapshot` with dicts on a `MagicMock` lifecycle; with the consumer switched, `get_process_info()` would return an auto-created mock, so the three stubs must move in the same step.
- `last_shutdown_result` keeps its `str` contract and the `or ""` normalization.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Read `snapshot.termination_outcome if snapshot is not None else None`; no coercion at the consumer.
- Migrate the stubs to real `ProcessInfoSnapshot` values with the same field values as the former dicts.

## Alternatives considered
Leaving the dict read was rejected: it keeps an untyped `Any` in a user-visible column.

## Implementation
### Target file
`scripts/agent/services/mcp_status.py`

### Procedure
1. In the companion test, replace the three `get_process_snapshot` stubs: default `None` at the fixture and two `ProcessInfoSnapshot(server_key="svc", managed=True, pid=..., pgid=..., running=True, last_exit_code=None, stderr_log="", termination_outcome=...)` values. 2. In the source, replace `snapshot_fn = getattr(...)` and `snapshot = ...` with `snapshot = lifecycle.get_process_info(key)` and the field read. 3. Run the status tests.

### Method
Keep the exit-unconfirmed and signal-not-delivered rows' assertions unchanged. Import `ProcessInfoSnapshot` from `agent.services.models` in the test (the source needs no runtime import).

### Details
`rg -n "getattr\(lifecycle" scripts` and `rg -n "snapshot.get\(" scripts/agent/services/mcp_status.py` must return no match; `rg -c "type: ignore" scripts/agent/services/mcp_status.py` reports no match. Static proof (scratch): rename the dataclass field and confirm mypy errors in `mcp_status.py`.

### Companion test files
- `tests/agent/commands/test_cmd_mcp.py`
  - Procedure: Replace the default stub at `:52` with `None` for `get_process_info` and the two retained-record dicts at `:341` and `:381` with `ProcessInfoSnapshot` values carrying the same fields.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes with the rendered `last_shutdown_result` and operator-action assertions unchanged.

## Compatibility considerations
N/A: private method; `/mcp status` values are unchanged for the same `record.last_outcome`.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_mcp.py tests/agent/services/test_agent_mcp_status.py`
- `uv run mypy scripts/agent` and `uv run ruff check scripts/agent tests/agent`
- `uv run pytest tests/agent`

## Completion criteria
- No `getattr` lifecycle fallback and no dict `.get` remain in the status service (`REQ-002`).
- The three stubs return `ProcessInfoSnapshot` values and the row assertions pass unchanged (`REQ-003`, `REQ-006`).

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the `getattr` read with `get_process_info` in `scripts/agent/services/mcp_status.py` | Completed | — | — | getattr dance replaced by snapshot = lifecycle.get_process_info(key); all five dict .get reads (termination_outcome, pid, pgid, running, last_exit_code) became attribute reads, so the no-match completion scan holds for snapshot.get(. last_shutdown_result kept its or "" normalization. Static proof reproduced: in a scratch mirror tree (needed package __init__.py files so mypy resolved agent.services.models to the scratch rename), the field rename made mypy report ProcessInfoSnapshot has no attribute termination_outcome at mcp_status.py:183, proving the reads are now checked, not Any. |
| 2 | Migrate the three lifecycle stubs in `tests/agent/commands/test_cmd_mcp.py` to `ProcessInfoSnapshot` | Completed | — | — | three stubs migrated on the same MagicMock lifecycle: the default None and the two retained-record dicts became ProcessInfoSnapshot values with the same field values (exit_unconfirmed at pid 4242, signal_not_delivered at pid 4343); assertions on the rendered row unchanged. Work order per the procedure: tests first, then source. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation green: test_cmd_mcp + test_agent_mcp_status 78 passed, mypy scripts/agent clean (174 files), ruff clean over scripts/agent tests/agent, tests/agent 5737 passed. Full filtered suite confirmation: 19,744 passed, 1 skipped, green, no flaky occurrence in this run. Completion scans: getattr(lifecycle no match in scripts, snapshot.get( no match in the file, no type: ignore. |
| 4 | Update documentation: N/A | N/A | — | — | confirmed no document names the getattr fallback or the status snapshot read: rg over docs matches only unrelated words. |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-006` (typed status read and migrated stubs)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `scripts/agent/services/mcp_status.py`, `tests/agent/commands/test_cmd_mcp.py`
