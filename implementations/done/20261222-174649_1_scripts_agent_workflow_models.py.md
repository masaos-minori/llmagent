## Goal
Replace the `assert` plus `nosec B101` waiver validating the non-empty-stages invariant in `WorkflowDef.__post_init__` with an explicit `ValueError`, so the invariant survives `python -O`, and move the test pin to the new type (REQ-001 to REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plain `ValueError` (not a workflow-typed error) is the recommended resolution of the Issue's open question (Plan Design D1): `scripts/agent/workflow/workflow_loader.py` imports `models`, so a typed error defined in the loader would create a cycle, and `scripts/agent/memory/models.py` already uses `ValueError` in `__post_init__`.
- Adversarial check recorded in the Plan: nothing catches `AssertionError` on the workflow path, and every other `WorkflowDef` construction passes non-empty `stages`; the loader validates first (`workflow_loader.py:129-130`), so the raise is reachable only from direct construction.
- The `nosec B608` waiver in `scripts/agent/workflow/tool_call_state_ops.py` is a different finding class and stays untouched.

## Design decisions
- Keep the message text identical (`WorkflowDef requires at least one stage`) so log and test matchers keep working; no import is added.

## Alternatives considered
- A workflow-typed error (`WorkflowLoadError`): rejected, import direction (the loader imports `models`).
- Keep the assert and its waiver: rejected, it vanishes under `python -O` and contradicts `skills/DESIGN.md` (explicit exceptions).

## Implementation
### Target file
`scripts/agent/workflow/models.py`

### Procedure
- In `WorkflowDef.__post_init__` replace `assert self.stages, "WorkflowDef requires at least one stage"  # nosec B101 — ...` with `if not self.stages:` followed by `raise ValueError("WorkflowDef requires at least one stage")`.
- Leave the docstring (`Reject a definition with no stages.`) as is.

### Method
- Locate the line by its text (`assert self.stages`); afterwards `rg "assert|nosec" scripts/agent/workflow/models.py` must return nothing.

### Details
- Only the first `nosec B101` waiver in the package goes; do not touch `tool_call_state_ops.py`.

### Companion test files
- `tests/agent/workflow/test_workflow_models.py`
  - Procedure: rename `test_empty_stages_raises_assertion` to `test_empty_stages_raises_value_error` (new) and change `pytest.raises(AssertionError)` to `pytest.raises(ValueError, match="at least one stage")`; keep the construction `stages=[]`.
  - Validation: `uv run pytest tests/agent/workflow/test_workflow_models.py -q`.

## Compatibility considerations
N/A: only direct empty-stages construction changes its exception type (`AssertionError` to `ValueError`); the sole in-repo catcher is the test pin.

## Security considerations
N/A: no input, path, or trust boundary changes; the invariant becomes enforced under `-O`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/workflow -q`.
- `uv run bandit -q -r scripts/agent -c pyproject.toml` (REQ-004: no new finding), `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md` (the renamed test executes the raise).

## Completion criteria
- `WorkflowDef(stages=[])` raises `ValueError` with the same message, no `assert` or `nosec` remains in `models.py`, the workflow test package and bandit pass (AC for REQ-001 to REQ-004).

## Out of Scope
- The loader's validation chain, other packages' asserts, and the `nosec B608` waiver in `tool_call_state_ops.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the assert in `WorkflowDef.__post_init__` with an explicit `ValueError` and delete the `nosec B101` waiver | Completed | 20261222-215808 | 20261222-215808 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Move the test pin to `ValueError` and rename the test method | Completed | 20261222-215808 | 20261222-215808 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 3 | Run the validation sequence (`rules/toolchain.md`): targeted pytest, ruff, mypy, bandit, lint-imports, fast gates, diff-cover | Completed | 20261222-215808 | 20261222-215808 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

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
- **Requirement ID**: `REQ-001` (ValueError, no assert or nosec), `REQ-002` (non-empty construction unchanged), `REQ-003` (pin moves to the new type), `REQ-004` (bandit reports no new finding)
- **Source issue**: issues/20261221-020100_flowrev004_model-invariant-assert.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-223100_flowrev004_model-invariant-assert.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174649
- **Related target files**: `scripts/agent/workflow/models.py`, `tests/agent/workflow/test_workflow_models.py`
