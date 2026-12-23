## Goal
- Modify: import the kinds, delete the local constants and add `_record_failed_attempt` (new) for the four failed writes.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/workflow/workflow_engine.py`.

## Assumptions
- The adapter's `"llm_failure"` literal is a fallback of the outward `error_kind`, not a declaration of the vocabulary.
- The wfref003 Plan has landed; the overlap on `workflow_engine.py` needs no further sequencing.

## Design decisions
- Path B. Decision: public names `RETRY_KIND_TIMEOUT`, `RETRY_KIND_EXCEPTION`, `RETRY_KIND_LLM_FAILURE`, `RETRY_KINDS` (tuples, because the error text needs order) in `models.py`, next to the existing `TERMINAL_TASK_STATUSES`; `models.py` has no internal imports, so no cycle. The helper is `async def _record_failed_attempt(attempt_id, *, error_msg, error_kind, error_detail)` wrapping `run_store_call(self._store.finish_attempt, ...)`; each branch keeps its own `raise`. Consumer scan: the private names are used only in their modules and no test references them. Persisted values are unchanged. Fallout check: files shrink or grow by a few lines; constants are not listed in the API manifest.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`
### Procedure
- Use them in `scripts/agent/workflow/workflow_engine.py` and `scripts/agent/workflow/workflow_loader.py` (REQ-001, REQ-002)
- Add the helper and use it in `scripts/agent/workflow/workflow_engine.py` (REQ-003)
### Method
- Duplicate declarations and branches.
### Details
- Duplicate declarations and branches.
- `REQ-001`: `models.py` declares the three retry-kind constants, `RETRY_KINDS` in the order `exception`, `timeout`, `llm_failure`, and keeps the existing `TERMINAL_TASK_STATUSES`; no other module declares these vocabularies.
- `REQ-003`: `WorkflowEngine` writes failed attempts through one helper with unchanged message, kind, detail and re-raise behavior.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/workflow -q`
- `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`
- `rg -n '_ERROR_KIND_|_RETRY_KINDS|_TERMINAL_TASK_STATUSES' scripts/agent`

## Completion criteria
- `AC-1` (REQ-001): `rg -n '_ERROR_KIND_|_RETRY_KINDS|_TERMINAL_TASK_STATUSES' scripts/agent` returns nothing.
- `AC-3` (REQ-003): The workflow engine tests pass unchanged and `_run_stage` has one `"failed"` write site.

## Out of Scope
- Retry policy semantics; accepted definition values; recorded error kinds; the adapter's outward `"llm_failure"` fallback for a turn-level `error_kind`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153119 | 20261223-153119 | Implemented; validation gates and tests passed |
| 2 | Add or update tests per Validation plan | Completed | 20261223-153119 | 20261223-153119 | Implemented; validation gates and tests passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153119 | 20261223-153119 | Implemented; validation gates and tests passed |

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
- **Requirement ID**: `REQ-001`, `REQ-003`
- **Source issue**: issues/20261223-003114_wfref007_single-workflow-vocabularies.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-021705_wfref007_single-workflow-vocabularies.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151338
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
