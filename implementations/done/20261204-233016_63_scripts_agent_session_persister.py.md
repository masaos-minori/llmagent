## Goal

Carry out the frozen row 63 change on `scripts/agent/session_persister.py` (Modify): Remove the session-end memory persist call so write success depends only on the SQLite commit.

## Scope
**Release unit**: single atomic cutover

Phase 6 of Plan `plans/20261204-210831_amem008_legacy-memory-removal.md`. Change Responsibility (frozen row 63): Modify. Requirement: REQ-008 (runtime call sites that still depend on the legacy path); REQ-012 (write success reported only from the SQLite commit). Acceptance criterion: AC-08, AC-12.

## Assumptions

- Verified at the current source: Step 3 consumer scan: `:45` imports the retired model and `:448-456` route session-end persistence through the retired services.
- Confirmed at HEAD: `:45` is the import of the retired model and `:448-456` the session-end persist call.
- Verified at HEAD: `:448-456` is the memory block inside `persist_session_memories()` (`:412-462`), which exists only for that call; its helpers `_history_messages()` (`:383-397`) and `_already_finalized()` (`:399-409`) had no other user. Per the caller decision the whole method and both helpers are removed, together with the `HistoryMessage` and `unexpected_message_keys` imports (`unexpected_message_keys` keeps its own module tests in `tests/agent/test_message_schema.py`).
- Plan gap handled in this cycle per the caller decision: the only production caller of `persist_session_memories()` was `scripts/agent/services/session_transition.py:158` (no plan row); the call is removed there and its module docstring's UNK-03 duplicate-entry sentence is corrected because the guard belonged to the removed step. `scripts/agent/session.py:131-142` (`memory_finalized_count`, `record_memory_finalized`, `_memory_finalized`) has no plan row and is kept as an orphan per the row 58 precedent; `tests/agent/test_agent_session.py`'s 3 cases stay green.
- Plan gap recorded: `SessionPersistenceSnapshot.history` and `_capacity_refuses_write()` have no production consumer after this row (the admission guard's only guarded write was the memory persist); both are kept, per the row 58 precedent.

## Design decisions

- Caller rewiring keeps the canonical owners: `scripts/agent/memory/snippet_filter.py` is retained and its call sites are not rewired, so only the retired services, degraded-state fields and retired counters are removed.

## Alternatives considered

Re-point the retired name at a canonical owner instead of deleting it: rejected, because the plan's classification for this file is a removal and a re-point would create a second owner.

## Implementation
### Target file
`scripts/agent/session_persister.py`

### Procedure
- Remove the session-end memory persist call so write success depends only on the SQLite commit.
- Apply the change at `scripts/agent/session_persister.py:45`, `scripts/agent/session_persister.py:448-456`.
- Remove the retired name without adding a replacement symbol, alias or re-export.

### Method
Symbol deletion inside this file only; callers and patch targets that name the removed symbol are handled by their own rows of this plan.

### Details
- Plan evidence (revalidated at HEAD): Step 3 consumer scan: `:45` imports the retired model and `:448-456` route session-end persistence through the retired services.
- Companion test coverage: `tests/agent/test_session_memory_boundary.py`.

### Companion test files
- `tests/agent/test_session_memory_boundary.py`
  - Procedure: Rebuild the boundary test on the canonical shape and remove the manual-write assertions (frozen row 72, Modify).
  - Validation: `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`, plus `uv run pytest tests/agent/test_session_memory_boundary.py -q`

## Compatibility considerations

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py` are unchanged, so startup and shutdown behavior is only trimmed by the retired state fields.

## Security considerations

N/A: removal only; no new trust boundary or secret-handling path is introduced.

## Rollback considerations

The single-commit cutover prevents an independent revert of this row; the release unit is reverted as a unit.

## Validation plan

- `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py`.
- Plan-wide gates for every Python target: `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, the coverage gate (`uv run pytest --cov`, `uv run diff-cover coverage.xml --fail-under=90`), `uv run pre-commit run --all-files` and `uv run python tools/run_validation_gates.py`.

## Completion criteria

- `scripts/agent/session_persister.py` contains no reference to the retired names this row is responsible for, and AC-08, AC-12 hold.
- No import, patch target or inventory entry outside this row names the removed symbol, and the retained canonical names are unchanged.

## Out of Scope

The retained `snippet_filter` call sites and the budget attribution in `scripts/agent/llm_turn_runner.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261205-152357 | 20261205-152357 | HistoryMessage import removed; persist_session_memories() (:412-462 at HEAD), _history_messages() (:383-397) and _already_finalized() (:399-409) removed with no other users; unexpected_message_keys import dropped; module and class docstrings corrected to the single remaining step  plan gap (unplanned consumers handled at the unit end of the cutover unit in this cycle): tests/agent/services/test_session_transition.py and tests/agent/services/test_conversation_service.py have no plan row and asserted the retired memory-finalization step - the persister double, two order assertions and the finalization-failure case are re-pointed at the retained diagnostics step, the vacuous no-call assertions are re-pointed, and TestFinalizationIsNotRepeated is removed because no producer remains for the finalized-session marking |
| 2 | Add or update tests per Validation plan | Completed | 20261205-152357 | 20261205-152357 |  row 72 executed in this cycle - rebuilt on the canonical shape (7 cases): the hand-written legacy DDL block, MemoryEntry, the manual-write cases and TestSchemaProvenance's 'Provenance only' claim (not present in the DDL at HEAD) are gone; TestSchemaProvenance is rebuilt as the canonical event table having no foreign key. Gap files handled in-cycle: tests/agent/test_session_persister.py (4 memory-gate, 3 finalization-guard, 2 deadline and 5 admission cases removed; 3 snapshot cases and 1 admission case re-pointed at the diagnostics step; AsyncMock and SimpleNamespace imports dropped), tests/agent/test_session_correlation_refresh.py (2 dead persist_session_memories mocks removed). Unplanned production caller scripts/agent/services/session_transition.py:158 removed in-cycle; session.py finalize methods kept as orphans per the row 58 caller decision |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261205-152357 | 20261205-152357 | tests/agent/test_session_memory_boundary.py 7 passed, tests/agent/test_session_persister.py 27 passed, tests/agent/test_session_correlation_refresh.py 6 passed, tests/agent/test_agent_session.py 68 passed; doc validation set 291 passed, 1 skipped, 2 failed in tests/agent/test_startup.py (memory cases owned by row 69). Gates clean except the recorded amem009 generate_reference_table --check drift unit single atomic cutover end run: full suite 7 failed 17537 passed 4 skipped, 6 recorded amem009 documentation-scope red-state cases plus one concurrency case that passes in isolation; diff-cover 36 lines 1 missing 97 percent (fail-under 90 passes); compare_test_baseline 7 new failures 0 unchanged, baseline not modified per caller decision |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | 20261205-152357 | 20261205-152357 | No `docs/` file is modified by this row; amem009 owns the generated block |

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
- **Requirement ID**: REQ-008 (runtime call sites that still depend on the legacy path); REQ-012 (write success reported only from the SQLite commit)
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261204-210831_amem008_legacy-memory-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-233016
- **Related target files**: `scripts/agent/session_persister.py`, `tests/agent/test_session_memory_boundary.py`
