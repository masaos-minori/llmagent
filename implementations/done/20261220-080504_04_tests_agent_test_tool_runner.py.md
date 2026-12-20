## Goal

Retarget the `_pc` fixture helper so `context=False` builds a real `ToolExecutionContext` with an
empty `call_id` instead of `None` (REQ-004), and keep
`test_missing_logical_id_denies_side_effecting_call` exercising the fail-closed denial through the
real contract (AC-2).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `tests/agent/test_tool_runner.py` is modified by this document. This is the Plan Phase 1
  fixture retarget and lands before the source rows.

## Assumptions

- The `not key` gate in `tool_runner` already denies the empty-`call_id` shape before any source
  change, so the denial test passes throughout the transition (Plan step note).

## Design decisions

- The helper always constructs `ToolExecutionContext` with the existing field set (`call_id`, `tool`,
  `args_hash`, `operation`, `execution_mode`); the `context=False` case passes `call_id=""` instead
  of `None`, preserving the deterministic-key behavior for the `context=True` path.

## Alternatives considered

N/A: fixed by the Plan decision (helpers must rely on the real contract, not the removed default).

## Implementation
### Target file
`tests/agent/test_tool_runner.py`

### Procedure
1. In the `_pc` helper (flag `context: bool = True` at line 209, construction at line 227): remove
   the `None` branch; when `context=False`, build the same `ToolExecutionContext` with `call_id=""`.
2. Update the helper docstring sentence at line 222: the id-less shape is an empty `call_id`, not
   `None`.
3. `test_missing_logical_id_denies_side_effecting_call` (lines 2824-2827): no assertion change is
   needed; verify it still passes under the retargeted helper and the current source before the
   source rows land.

### Method
Helper construction change plus one docstring sentence; no assertion changes.

### Details

- The helper's `grant=False` path is unchanged.

## Compatibility considerations

N/A: additive retarget; the denial message assertion path is unaffected.

## Security considerations

N/A: test-only change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_tool_runner.py`; then the full tool-runtime group per the Plan's
  Validation plan and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- No helper path constructs `context=None`; the denial test passes against current source and
  against the source rows after they land.

## Out of Scope

- Source modules (rows 1-3 documents).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retarget the helper and docstring as described in Implementation > Procedure/Method/Details | Completed | — | — | Lands first (Plan Phase 1 order) Claim-verified against current source; executed in Plan Phase 1 order (fixture retargets first). |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Targeted pair: 233 passed; primary mypy clean; ruff clean; import contract 10 kept/0 broken. End-of-batch run: filtered full suite 20204 passed/1 skipped; diff-cover 100%. Step 5/6 N/A: no task-scope mapping in docs/00_index.md and no doc claim affected. |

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
- **Requirement ID**: `REQ-004` (fixture retarget to the real contract)
- **Source issue**: issues/20261219-215124_mcpcallrev004_legacy-null-context.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-000602_mcpcallrev004_legacy-null-context.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-080504
- **Related target files**: `tests/agent/test_tool_runner.py`
