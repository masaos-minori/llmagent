## Goal
- Define the typed error as the subsystem domain exception with aggregate-only diagnostic fields, and carry it on `TurnResult` through the existing `exception` and `error_kind` fields (`REQ-003` typed error, `REQ-010` aggregate-only / `AC-3`).

## Scope
**Release unit**: Contract and enforcement

- In scope: `scripts/agent/turn_result.py` only.

## Assumptions
- `error_kind` stays a string; the orchestrator sets it from `exc.__class__.__name__` at `scripts/agent/orchestrator.py:213`, so a domain exception needs no new orchestrator branch (plan Evidence).
- The exception belongs in this module because it is the contract shared by `scripts/agent/llm_turn_runner.py` and `scripts/agent/orchestrator.py` without a circular import; the plan names this file as its owner.
- Aggregate fields only: window, effective limit, per-category counts, stages applied, reason code. No field may hold content, path or secret.

## Design decisions
- Subclass `RuntimeError`, following the domain-exception convention in `scripts/agent/tool_exceptions.py` (`PolicyViolationError(RuntimeError)`).
- Name: `ContextBudgetExceededError` (new). The `exception` field annotation widens to the union of `LLMTransportError` and this exception; `compare=False` on that field is kept, so equality semantics of `TurnResult` do not change.

## Alternatives considered
- Defining the exception in `scripts/agent/tool_exceptions.py`: rejected, that module owns tool-execution exceptions and `TurnResult` would then need a second import for a contract already owned here.
- Raising the exception from `scripts/shared/token_counter.py` (row 11): rejected, `shared` is a leaf layer and must not import the agent layer (`.importlinter` contract `shared-is-leaf`).

## Implementation
### Target file
`scripts/agent/turn_result.py`

### Procedure
1. Define `ContextBudgetExceededError` (new) with a reason-code field and the aggregate numeric fields; the message is built from field-path names and counts only, never from content.
2. Widen `TurnResult.exception` (`scripts/agent/turn_result.py:27`) to `LLMTransportError | ContextBudgetExceededError | None`; keep the field default `None` and `compare=False`.
3. Do not add a new `TurnResult` field: the outcome travels on the existing `exception` and `error_kind` fields.

### Method
- Edit the dataclass annotation and add the exception class; change no existing field, default or import besides the exception's own type reference.
- Keep the `TYPE_CHECKING` import style used by the module for `shared.llm_exceptions`.

### Details
- The documented `error_kind` value for this outcome is `context_budget_exceeded` (new), a string the executor sets (row 9).
- Reason codes must match the constants defined by row 7, so this exception takes the codes as arguments rather than defining its own.

## Compatibility considerations
- Importers `scripts/agent/orchestrator.py` and `scripts/agent/workflow_engine_adapter.py` read `error_kind` and `exception`; a widened annotation does not change their behavior because no branch tests a single exception type.
- `process_turn_result()` in `scripts/agent/llm_turn_executor.py` tests `isinstance(result.exception, LLMTransportError)` for partial text, so the new exception yields `is_partial = False` (`scripts/agent/llm_turn_executor.py:122`).

## Security considerations
- Aggregate-only shape is the control for REQ-010: repository text, Episodic contents, secrets, personal data and raw tool results cannot enter a class with no content field.

## Rollback considerations
- Revert the commit together with rows 7, 9 and 10 (one release unit).

## Validation plan
- `uv run pytest tests/agent/test_llm_turn_executor.py` — the exception carries aggregate metadata only and no content appears in the message (plan Tests, `REQ-010` / `AC-3`).
- Full sequence: `uv run python tools/run_validation_gates.py --full`.

## Completion criteria
- The domain exception exists with aggregate-only fields and `TurnResult` can carry it without a new field.
- The test asserts no content, path or secret appears in the exception message or its fields.

## Out of Scope
- The budget model and its reason codes (row 7), the mapping in `LlmTurnExecutor` (row 9), the enforcement call (row 10), the tokenizer failure exception (row 11), prose documentation (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Define `ContextBudgetExceededError` (new) with aggregate-only fields | Completed | 20261204-125827 | 20261204-125827 | Needs row 7's reason codes Applied in scripts/agent/turn_result.py: RuntimeError subclass, aggregate-only fields, message built from field-path names and counts. The documented error_kind value is the module constant ERROR_KIND_CONTEXT_BUDGET_EXCEEDED, which row 9 uses. |
| 2 | Widen `TurnResult.exception` to the union | Completed | 20261204-125827 | 20261204-125827 | Annotation widened to the union of LLMTransportError and ContextBudgetExceededError with None; default None and compare=False kept, so TurnResult equality is unchanged. |
| 3 | Add the exception cases in `tests/agent/test_llm_turn_executor.py` (aggregate-only payload, no content in the message) | Completed | 20261204-125849 | 20261204-125849 | TestContextBudgetDomainException in tests/agent/test_llm_turn_executor.py (6 cases): aggregate fields, message is names and counts only, no content parameter, unresolved value naming, no new field, process_turn_result behavior. Targeted run 16 passed. |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261204-125857 | — | Fast gates pass (module size, docs policy, workitem structure, stale references, mock patch targets, reference table, docstrings, taxonomy); mypy 692 files, lint-imports 10 kept, bandit clean on the file. Full suite deferred to the end of the release unit per batch mode. Release-unit close numbers: full suite 18065 passed, 6 skipped, 1 flaky failure outside this plan (tests/mcp_servers/test_mcp_dispatch_concurrency.py TestLeaseHeartbeat test_lease_renewed_while_the_handler_runs, passes on isolated and module re-run), diff coverage 100 percent over 319 diff lines against the 90 percent threshold. Fast gates pass on the target files. |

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
- **Requirement ID**: `REQ-003` (typed error), `REQ-010` (aggregate-only) / `AC-3`
- **Source issue**: issues/20261127-085935_amem007_context-budget-diagnostics.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261204-090845_amem007_context-budget-diagnostics.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-102028
- **Related target files**: `scripts/agent/turn_result.py`
