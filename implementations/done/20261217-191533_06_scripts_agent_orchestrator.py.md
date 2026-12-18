## Goal
- Type the orchestrator's `workflow_engine` as `WorkflowEngine | None` and its `tracer` as `TracerProtocol | None` (`REQ-001`, `REQ-002`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the two parameter annotations and the protocol import. The `_engine` selection and every call stay; the `Any` import stays (callbacks use it).

## Assumptions
- Execution preconditions: the flowrev007 procedures are executed first (the shared `SpanProtocol`, `TracerProtocol` and `NoOpSpan` are in place and the engine's private `_Span` is deleted); locate by content and stop and report if the engine still defines `_Span`. Execution order across this Plan's procedures: 01 (runner), 02 (executor), 03, 04, 05 (stored-tracer components), 06 (orchestrator boundary); one commit.
- Step 3a re-run at HEAD: `tracer: Any = None` is unchanged in the six constructors and `workflow_engine: Any = None` in the orchestrator; the `Any` import counts are as the Plan recorded. Overlap judgments (Step 2): the flowrev009 Plan deletes one adapter line in another region, the flowrev015 Plan edits the adapter's `verify_fn` comment, and the flowrev007 Plan edits `llm_turn_runner.py` imports and the no-op class (sequenced by the structured dependency); compatible, locate by content.
- `WorkflowEngine` is already imported at module level and `from __future__ import annotations` is active; tests inject `MagicMock()` and `tests/agent` is outside mypy's scope.

## Design decisions
- None keeps meaning build my own engine.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/orchestrator.py`

### Procedure
1. Import `TracerProtocol`. 2. Change the two annotations. 3. Run mypy: `_engine` must infer as `WorkflowEngine` at the adapter call.

### Method
- `tracer: TracerProtocol | None = None`; `workflow_engine: WorkflowEngine | None = None`.

### Details
- `rg "workflow_engine: Any|tracer: Any" scripts/agent` returns nothing.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run mypy scripts/agent scripts/shared`; `uv run ruff check scripts/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run pytest tests/agent -q`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Both parameters are typed and mypy accepts the forwarding calls (`REQ-001`, `REQ-002`, `REQ-004`).

## Out of Scope
- The engine construction; the adapter guards.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import the protocol and change both annotations | Completed | 20261218-110650 | 20261218-110650 | Commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). Claims confirmed before the edit: WorkflowEngine was already imported at module level, so only the protocol import is added, and Any stays for the two callback parameters. _engine infers as WorkflowEngine at the adapter call, which is what mypy reports clean. The stored tracer is forwarded to five typed components and is not called here. |
| 2 | Run mypy, the orchestrator tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-110650 | 20261218-110650 | Precondition verified before the edit, as recorded in document 01; the stale checker reports only the symbol named in this document's precondition sentence, which states a deletion. Static proof from a scratch file outside the repository: mypy reports arg-type for a plain object passed as workflow_engine, expected WorkflowEngine or None, and for a plain object passed as tracer, expected TracerProtocol or None, so both annotations are enforced at the call site. AC-1 and AC-2: no tracer Any or workflow_engine Any remains under scripts/agent and the protocol name matches each of the six modules. AC-4: no new suppression. test_orchestrator.py 147 passed, test_agent_factory.py 61 passed. Run-unit sequence as recorded in document 01. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/20261214-135111_flowrev011_type-workflow-engine-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201743_flowrev011_type-workflow-engine-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191533
- **Related target files**: `scripts/agent/orchestrator.py`
