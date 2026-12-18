## Goal
- Type the runner's `tracer` parameter and the `_span_ctx()` return against the shared protocols (`REQ-002`, `REQ-003`, `REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `tracer` parameter annotation, the `_span_ctx()` return annotation and the protocol imports. The body, the `attributes=` handling and every other `Any` stay.

## Assumptions
- Execution preconditions: the flowrev007 procedures are executed first (the shared `SpanProtocol`, `TracerProtocol` and `NoOpSpan` are in place and the engine's private `_Span` is deleted); locate by content and stop and report if the engine still defines `_Span`. Execution order across this Plan's procedures: 01 (runner), 02 (executor), 03, 04, 05 (stored-tracer components), 06 (orchestrator boundary); one commit.
- Step 3a re-run at HEAD: `tracer: Any = None` is unchanged in the six constructors and `workflow_engine: Any = None` in the orchestrator; the `Any` import counts are as the Plan recorded. Overlap judgments (Step 2): the flowrev009 Plan deletes one adapter line in another region, the flowrev015 Plan edits the adapter's `verify_fn` comment, and the flowrev007 Plan edits `llm_turn_runner.py` imports and the no-op class (sequenced by the structured dependency); compatible, locate by content.
- The runner is the only component that calls the tracer; `TracerProtocol.start_as_current_span(name, **kwargs)` accepts the `attributes=` call, so no cast is needed.

## Design decisions
- Return `SpanProtocol | nullcontext[NoOpSpan]`, the shape the flowrev007 Plan gives the engine's `_span_ctx()`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`scripts/agent/llm_turn_runner.py`

### Procedure
1. Import the protocols. 2. Change the parameter. 3. Change the return annotation. 4. Run mypy.

### Method
- Import `SpanProtocol` and `TracerProtocol` from `shared.otel_tracer` (`NoOpSpan` is imported by the flowrev007 procedure); `tracer: TracerProtocol | None = None`; `_span_ctx(...) -> SpanProtocol | nullcontext[NoOpSpan]`.

### Details
- `rg "tracer: Any" scripts/agent/llm_turn_runner.py` returns nothing; the `typing.Any` import stays (other signatures use it).

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run mypy scripts/agent scripts/shared`; `uv run ruff check scripts/agent`; `PYTHONPATH=scripts uv run lint-imports`; `uv run pytest tests/agent -q`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The tracer and the span helper are typed and mypy is clean (`REQ-002`, `REQ-003`, `REQ-004`).

## Out of Scope
- The body; the runner's other `Any` uses.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import the protocols and type the parameter and return | Completed | 20261218-110650 | 20261218-110650 | Commit 931b528b1 (recorded as c196851b2 before the rebase onto 00df26f43). Located by content: the Plan row's cited positions are stale against HEAD. Only the protocol import is added, because nullcontext and NoOpSpan were already imported by the flowrev007 row, so the new names are SpanProtocol and TracerProtocol. The typing import keeps Any for its five remaining uses outside the tracer. The union mypy accepted is the one recorded in A-6, so the AbstractContextManager fallback was not needed; the attributes call is now checked against TracerProtocol.start_as_current_span. |
| 2 | Run mypy, the runner tests and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-110650 | 20261218-110650 | Precondition verified before the edit: the engine no longer defines its private span class and the shared protocol pair and NoOpSpan are in place, so the stop-and-report branch did not apply. Pre-execution stale detection reports only the symbol named in this document's own precondition sentence, which states a deletion; accepted as an archived-document artifact. Gates green. mypy clean, which is AC-3. test_llm_turn_runner.py 65 passed, tests/agent 5791 passed in 91.52s. Run-unit sequence: full suite 19929 passed and 1 skipped in 336.68s, diff-cover exit 0 with the 8 measurable changed lines at 100 percent, lint-imports 10 kept and 0 broken, no reference-table drift. |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261214-135111_flowrev011_type-workflow-engine-injection.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-201743_flowrev011_type-workflow-engine-injection.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191533
- **Related target files**: `scripts/agent/llm_turn_runner.py`
