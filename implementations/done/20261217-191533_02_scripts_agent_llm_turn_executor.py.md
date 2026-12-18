## Goal
- Type the executor's `tracer` parameter and drop the now-unused `Any` import (`REQ-002`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the parameter annotation, the protocol import and the `typing` import (its only `Any` use is this parameter).

## Assumptions
- Execution preconditions: the flowrev007 procedures are executed first (the shared `SpanProtocol`, `TracerProtocol` and `NoOpSpan` are in place and the engine's private `_Span` is deleted); locate by content and stop and report if the engine still defines `_Span`. Execution order across this Plan's procedures: 01 (runner), 02 (executor), 03, 04, 05 (stored-tracer components), 06 (orchestrator boundary); one commit.
- Step 3a re-run at HEAD: `tracer: Any = None` is unchanged in the six constructors and `workflow_engine: Any = None` in the orchestrator; the `Any` import counts are as the Plan recorded. Overlap judgments (Step 2): the flowrev009 Plan deletes one adapter line in another region, the flowrev015 Plan edits the adapter's `verify_fn` comment, and the flowrev007 Plan edits `llm_turn_runner.py` imports and the no-op class (sequenced by the structured dependency); compatible, locate by content.
- The executor forwards the tracer to the runner (typed by document 01).


## Design decisions
- Annotation only; no runtime behavior changes, parameter names, order and defaults are kept.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/llm_turn_executor.py`

### Procedure
1. Add the import. 2. Change the annotation. 3. Run mypy and the tests.

### Method
- Import `TracerProtocol` from `shared.otel_tracer`; `tracer: TracerProtocol | None = None`; remove `Any` from the `typing` import.

### Details
- No new `type: ignore`; the stored tracer is never called here unless noted.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run mypy scripts/agent scripts/shared`; `uv run ruff check scripts/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run pytest tests/agent -q`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The parameter is typed as the shared protocol and mypy is clean (`REQ-002`, `REQ-004`).

## Out of Scope
- Adding tracing; removing the parameter; other `Any` uses.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and change the annotation | Completed | 20261218-110650 | 20261218-110650 | Commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). Claim confirmed before the edit: the parameter was the module's only Any use besides the import, so the typing import is now TYPE_CHECKING only and ruff reports no unused import. The forwarding call to the typed runner is checked by mypy. |
| 2 | Run mypy, the agent tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-110650 | 20261218-110650 | Precondition verified before the edit: the shared protocol pair and NoOpSpan are in place and the engine no longer defines its private span class, so the stop-and-report branch did not apply; the stale checker reports only the symbol named in this document's precondition sentence, which states a deletion. Gates green, mypy clean, ruff clean on the changed file. test_llm_turn_executor.py 16 passed. Run-unit sequence as recorded in document 01. |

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
- **Requirement ID**: `REQ-002`, `REQ-004`
- **Source issue**: issues/20261214-135111_flowrev011_type-workflow-engine-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201743_flowrev011_type-workflow-engine-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191533
- **Related target files**: `scripts/agent/llm_turn_executor.py`
