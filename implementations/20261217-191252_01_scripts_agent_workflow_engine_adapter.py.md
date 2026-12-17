## Goal
- Replace the stale `workflow_loader.py:49` citation in the `verify_fn` comment with the rule and the symbol name `_REQUIRED_STAGES` (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two comment lines above `return None` in `verify_fn`. `verify_fn`'s body and every other line stay.

## Assumptions
- Execution order across this Plan's procedures: 01 (comment), 02, 03, 04 (documents), in any order; all four land in one commit so the docs and the comment agree. Overlap judgments (Step 2): the flowrev002 and flowrev010 Plans also edit `agent_03_03` (other sections: lease and recovery wording), and the flowrev009 and flowrev011 Plans also edit the adapter (other regions: dead fields, injection typing); compatible, locate by content, not line number. The Plan's Step 3a was re-run at HEAD: `verify_fn` still returns `None` with the stale `workflow_loader.py:49` comment; the `verify` row, the step 6 annotation and the `plan_fn`/`verify_fn` sentence are unchanged; `agent_03_03` changed since the evidence revision only outside these lines.
- The edit is a comment only: no executable line changes, so no new test is written.

## Design decisions
- State the rule without a line number so it cannot go stale again.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/workflow_engine_adapter.py`

### Procedure
1. Edit the comment. 2. Check no citation remains.

### Method
- Replace the comment text so it says the verify stage is required by the definition loader (`_REQUIRED_STAGES` in `workflow_loader.py`) and that turn-end work lives in the Orchestrator's `_execute_turn` bracket; keep `No-op.`

### Details
- `rg -n "workflow_loader.py:49" scripts` returns nothing afterwards; `git diff` shows comment lines only.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/agent/workflow -q`; `uv run ruff check scripts/agent/workflow_engine_adapter.py`; `uv run python tools/check_docstrings.py`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The comment names `_REQUIRED_STAGES` and carries no line number (`REQ-004`).

## Out of Scope
- Implementing verification; `_REQUIRED_STAGES`; the retry loop.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the verify_fn comment | Pending | — | — | |
| 2 | Run the workflow tests and the validation sequence (`rules/toolchain.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-135115_flowrev015_correct-verify-stage-docs.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-200545_flowrev015_correct-verify-stage-docs.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191252
- **Related target files**: `scripts/agent/workflow_engine_adapter.py`
