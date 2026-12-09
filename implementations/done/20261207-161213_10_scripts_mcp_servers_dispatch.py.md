## Goal
Make the dispatcher carry the typed result: accept the handler's typed result, propagate the code to the response, pass the write outcome to the dedup finalize, and record a registry code rather than an exception class name on the failed ledger row (REQ-004, REQ-008, REQ-009, REQ-010, REQ-012).

## Scope
**Release unit**: Code carrier and audit derivation
One shared dispatch module. It transports the values the shell module decided; it does not classify a shell failure itself.

## Assumptions
- The normalization step returned display text and the outcome only, and `HandlerResult` was `str | tuple[str, HandlerOutcome]`, so a handler that decides a code had no carrier for it (`scripts/mcp_servers/dispatch.py:285-293` before execution; the step is `_normalize_handler_result` at `:305-320` after execution, Step 3b 2026-12-08).
- The failed ledger row stores `type(exc).__name__` today (`scripts/mcp_servers/dispatch.py:591`, `store.record_failed(key, error_class, owner)` at `:594`); the plan's REQ-012 makes that value a registry code, which is what `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md:270` already documents as `result_code` being the error class on a failed row.
- `_finalize_dedup` (`scripts/mcp_servers/dispatch.py:398-423`) passes only the text, so the terminal outcome is not persisted; row 11 stores it in the existing `result_code` column.
- `side_effect_applied=side_effecting` (`scripts/mcp_servers/dispatch.py:620`) is derived from the tool's declared side-effect flag, not from execution evidence; REQ-008 makes it the mapping's spawn evidence.
- `DispatchResult.error_type` already exists (`scripts/mcp_servers/dedup_gate.py:70`) and the code taxonomy is documented in its docstring (`:37-47`), so this row fills the field for a shell failure rather than adding it.
- Plan row 23 lists `tests/mcp_servers/test_mcp_dispatch.py`, the test row shared by rows 9, 10, and 12, so it is covered by its own document rather than as a companion here.

## Design decisions
- The handler result becomes a typed result that carries text, outcome, code, and the spawn evidence, so the values the shell decided travel unchanged through the dispatcher (REQ-004). The plain-text form stays accepted, because every existing handler that returns text keeps working (`scripts/mcp_servers/dispatch.py:62-64`).
- The dispatcher does not decide a code. For a handler exception it asks the shell's mapping module for the registry code, so a handler that returns no code keeps the current generic classification; the exception-class-name path is replaced only where the exception carries a code.
- `side_effect_applied` is read from the typed result's execution evidence, so the value is a fact about the run and not a property of the tool entry (REQ-008). When the handler returns plain text or the pair, no evidence exists, so those forms keep the tool entry's flag as the value; the pins at `tests/mcp_servers/test_mcp_dispatch.py:534` and `:1437` return plain text from a side-effecting tool, so the typed form is the only source of evidence and the fallback is what keeps those pins passing (Step 3b 2026-12-08).
- The dedup finalize receives the outcome as its own argument, so the persisted row and the response report the same value.

## Alternatives considered
- Keep the tuple pair and add the code as a third element: rejected, because the pair form is pinned by `tests/mcp_servers/test_mcp_dispatch.py:198` (in `test_pair_handler_carries_the_outcome`, `:186-201`) and a positional third element is a shape change without names; a named result is what the tests can assert.
- Map every handler exception through a dispatcher-local table: rejected, because REQ-009 puts the vocabulary and the exception mapping in the per-server module, and a dispatcher table would be a second decision point. The vocabulary itself is the closed set in `scripts/shared/error_codes.py` (plan amendment row 35), so a dispatcher table would also be a second copy of it.

## Implementation
### Target file
`scripts/mcp_servers/dispatch.py`
### Procedure
1. Accept the typed handler result in the normalization step (`scripts/mcp_servers/dispatch.py:305-320`) and keep the plain-text handler form valid.
2. Propagate the code to the constructed result, filling `DispatchResult.error_type` (`scripts/mcp_servers/dedup_gate.py:70`) from the handler's typed result (`scripts/mcp_servers/dispatch.py:664`), and carry it through the response conversion (`scripts/mcp_servers/dispatch.py:335-347`, `error_type` field added by row 9), because REQ-010 requires the response model to serialize the code (Step 3b 2026-12-08).
3. Pass the write outcome to `_finalize_dedup` (`scripts/mcp_servers/dispatch.py:438-466`) so the completed row records the outcome (row 11).
4. Replace the exception-class-name value on the failed path with the registry code the per-server mapping produces, keeping the current class name only when the exception carries no code (`scripts/mcp_servers/dispatch.py:323-332`, used at `:636`).
5. Read `side_effect_applied` from the typed result's execution evidence instead of the tool entry's side-effect flag (`scripts/mcp_servers/dispatch.py:667`, with the documented fallback for the plain-text and pair forms).

### Method
Result-shape change in one shared module: normalization, one finalize argument, and one value substitution; no new module, no storage schema change.

### Details
- The import direction is preserved: `mcp_servers must not import from agent` (kept contract), and the dispatcher reads the per-server mapping module for a handler exception that carries a code (`scripts/mcp_servers/shell/shell_error_codes.py`, the owner decision on 2026-12-08), so the code the shell decided for an exception is resolved by the mapping rather than by a dispatcher table. The shell handler reports its own codes through the typed result, so no per-server table exists in the dispatcher. An exception that carries no code keeps the exception class name, which is the fallback procedure 23 asserts.
- `tests/mcp_servers/test_mcp_dispatch.py:193-197` pins the pair normalization and the outcome reaching the response; the assertion for the code is added in the same file (row 23).
- The exception path is unchanged in behavior otherwise: the exception still propagates to the transport-level handler (`scripts/mcp_servers/dispatch.py:585-592`), and only the recorded value changes.

### Companion test files
N/A: Plan row 23 (`tests/mcp_servers/test_mcp_dispatch.py`) carries its own document, so this row has no companion.

## Compatibility considerations
- Every server's handler keeps the plain-text form, so no other server's handler changes (Plan Out-of-Scope: no other server emits a new member).
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` builds the dispatch table and the registry key set; the tool entries and the key set do not change.
- New symbols must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

## Security considerations
- A registry code on the failed row keeps the audit value inside the closed vocabulary; an arbitrary exception class name is not a vocabulary value and can carry implementation detail into the record (`docs/91_security/security_01_architecture-and-trust-boundaries.md`, AC-5).

## Rollback considerations
N/A: revert the commit; the carrier is read by rows 9, 11, 14, and 16, so the rollback is the whole release unit.

## Validation plan
- `uv run ruff check scripts/mcp_servers/dispatch.py`, `uv run mypy scripts/mcp_servers/dispatch.py`.
- `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q`.
- `uv run lint-imports` (10 contracts kept).
- `uv run python tools/check_docstrings.py`, then `git add -N` for new files and `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The dispatcher accepts the typed handler result, propagates the code to the response, passes the outcome to the finalize, records a registry code on the failed row, and derives `side_effect_applied` from execution evidence (REQ-004, REQ-008, REQ-009, REQ-010, REQ-012, AC-4, AC-5, AC-6).

## Out of Scope
- The code vocabulary and the exception mapping (row 3).
- The persisted column semantics (row 11) and the outcome-based refusal (row 12).
- The transport parser (row 14) and the Agent-side derivation (rows 15, 16).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-173500 | 20261208-175000 | Step 3b corrections recorded before execution: the normalization step is renamed to _normalize_handler_result at 305-320 because it now returns the typed result rather than a pair, the code for a handler exception is resolved by importing the per-server mapping (owner decision 2026-12-08, so the Details line that said the dispatcher does not import a shell module was restated), and side_effect_applied keeps the tool entry flag for the plain-text and pair forms because those pins return plain text from a side_effecting tool. Implemented: HandlerExecutionResult at 69-82 carries text, outcome, code, and execution evidence; HandlerResult at 84 accepts all three shapes; error_type is filled from the typed result at 664 and carried through the response conversion at 335-347; the finalize receives the outcome at 438-466; the failed row value is resolved at 323-332 and used at 636; side_effect_applied is read from the typed result at 667. Post-execution amendment (2026-12-08, plan Design): the import of the per-server mapping is superseded, because the table placed in shell_error_codes made agent reach shell_models through dispatch and broke contract agent-mcp-config-models (.importlinter:83-92). _failed_row_code now reads code_for_reason_code() from scripts/shared/error_codes.py at 323-336; a code the table does not name records unexpected_error, and the exception-class-name fallback for an exception with no code is unchanged. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Plan row 23 (tests/mcp_servers/test_mcp_dispatch.py) carries its own procedure document, so no test is written here. The existing file passes unchanged at 180 tests, including the pair-normalization pin, because the plain-text and pair forms stay accepted. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261208-174437 | 20261208-175000 | ruff format --check and ruff check pass; mypy with the CI invocation reports the only remaining errors in scripts/mcp_servers/shell/shell_service.py, which row 7 owns and which are not from this file; lint-imports 10 kept 0 broken at the time of this run, but the import of the shell mapping added by step 1 broke contract agent-mcp-config-models afterwards (the chain agent.services.mcp_tool_discovery_fetch -> mcp_servers.server -> dispatch -> shell_error_codes -> shell_models); the import was removed by the plan Design amendment on 2026-12-08 and lint-imports reports 10 kept 0 broken again; check_docstrings, check_module_size, check_test_taxonomy, check_mock_patch_targets, generate_reference_table_check, and run_validation_gates pass. tests/mcp_servers/test_mcp_dispatch.py passes at 180 tests unchanged. Full suite and diff-cover run once at the end of the release unit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is row 32 of the Plan, not this row. |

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
- **Requirement ID**: REQ-004, REQ-008, REQ-009, REQ-010, REQ-012
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `scripts/mcp_servers/dispatch.py`
