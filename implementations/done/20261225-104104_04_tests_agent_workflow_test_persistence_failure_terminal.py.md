## Goal
- Create `tests/agent/workflow/test_persistence_failure_terminal.py`: end-to-end regression tests that drive a failing conversation write through a real `WorkflowEngine`, `WorkflowEngineAdapter` and `TurnPersistence`, proving the turn ends after one attempt and the error reaches the caller unchanged (`REQ-001`, `REQ-002`) while other failures keep retrying (`REQ-004`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Verified this cycle at HEAD `c0fee9eb4`: the file does not exist under `tests/agent/workflow/` (directory listing) and `rg -ln "WorkflowEngineAdapter" tests` shows no persistence-failure test — the Plan's `Create` premise holds.
- Fixture precedent: `tests/agent/workflow/test_workflow_stage_persistence.py:18-38` builds temporary session/rag/workflow databases under `tmp_path` via `DbConfig`, `SQLiteHelper`, and `create_workflow_schema` — the new module follows this pattern; each case uses a temporary session database and a temporary workflow database, never `/opt/llm` (Plan Tests).
- Taxonomy obligation (new module in `tests/agent`): `tools/check_test_taxonomy.py` requires every `tests/agent` module to carry a `contract`/`characterization` classification or a baseline entry; per the `ctxtax001` cycle, the new module MUST declare `pytestmark = pytest.mark.contract` with a `REQ-001`-style citation comment (the checker accepts `REQ-\d+` forms) so the gate stays green.
- UNK-01 (non-blocking): pre-existing failures in `tests/agent/test_tool_runner.py` are unrelated to this module; handled in document seq 03.
- Not gated: `tools/compute_plan_dependency_order.py` reports no blocking item for this Plan.

## Design decisions
- Fault injection at the boundary/database layer (not mocks of the engine): the Plan's verified reproduction used a real engine, adapter and boundary with a fault-injected in-memory session database — the tests keep that shape so the assertion "one LLM call, empty turn" is layer-independent (Plan Risks mitigation).
- Red-before-green evidence: confirm the new tests fail before the Phase 1-2 code changes land, using the Plan Phase 4 order: write the module first, run it against the unmodified engine/adapter, record the failures, then let documents seq 01-02 edits make it green (single-path `git checkout` is allowed for the temporary revert per `AGENTS.md` Execution policy; when seq 01-02 have already been applied, run the module at the pre-change ref instead and record both runs in Notes).

## Alternatives considered
- Mock-only unit tests of `_run_stage_with_retry` — rejected: they would not prove `AC-1`/`AC-3` (single LLM call, no residual rows) end-to-end.

## Implementation
### Target file
`tests/agent/workflow/test_persistence_failure_terminal.py` (new)

### Procedure
1. Create the module with a module docstring carrying the taxonomy citation (`REQ-001`, `REQ-002`, `REQ-004`) and `pytestmark = pytest.mark.contract` (accepted `REQ-\d+` citation form).
2. Build fixtures per the `test_workflow_stage_persistence.py:18-38` precedent: temporary session DB + temporary workflow DB + real `StateStore`, `TurnPersistence`, `WorkflowEngine`, `WorkflowEngineAdapter`, with a fault injected so a `boundary` write raises after compensation (`turn_persistence._fail_from_error` path) — e.g. an in-memory session database or `SQLiteHelper` wrapper that raises `sqlite3.OperationalError("database is locked")` on the target write.
3. Case 1 — turn-entry user-row write failure: `execute_turn` raises `ConversationPersistenceError` (not `WorkflowHaltError`), the task row ends `halted`, and the messages table holds no row of the turn (`AC-2`, `AC-3`; Decision D-1).
4. Case 2 — execute-stage final-answer write failure: `execute_turn` raises `ConversationPersistenceError`, the fake LLM is called exactly once, the workflow DB holds exactly one execute attempt row with kind `exception`, the task ends `failed`, and no turn row remains (`AC-1`, `AC-2`, `AC-3`).
5. Case 3 — write failure with `attempt_side_effect` set: `ConversationPersistenceError` still propagates (not the `WorkflowHaltError("stage execute halted: side effect attempted")` wrap) (`AC-2`; Decision D-2).
6. Case 4 — non-persistence `RuntimeError` in the execute stage with `retry_on` `exception` (`config/workflows/default.json`): the stage is still retried three times (`REQ-004`).
7. Confirm red before Phase 1-2 (see Design decisions) and green after documents seq 01-02; record both outcomes in Notes.

### Method
- New file via Write, then iterate with `uv run pytest tests/agent/workflow/test_persistence_failure_terminal.py -q`.

### Details
- Handler non-invocation (`AC-3`: the workflow halt handler never sees the error) is asserted by a recording halt-handler/spy callback on the adapter surface, alongside the raised type.

## Compatibility considerations
- The module is new; nothing imports it. It must pass `tools/check_test_taxonomy.py` (contract citation present) and ruff formatting.

## Security considerations
- N/A: test only; all state stays under `tmp_path` (Plan Tests: never `/opt/llm`).

## Rollback considerations
- N/A: delete the new file (single file, no confirmation needed per `AGENTS.md`).

## Validation plan
- `uv run pytest tests/agent/workflow/test_persistence_failure_terminal.py -q` passes after documents seq 01-02 land; fails before them (Plan Validation plan row 1).
- `uv run pytest tests/agent/workflow -q` — all modules green (`AC-4`).
- `uv run python tools/check_test_taxonomy.py` reports no finding for the new module (`ctxtax001` gate).

## Completion criteria
- The four cases exist, are green on the changed tree, red was recorded on the pre-change tree, the taxonomy checker accepts the module, and `tests/agent/workflow/` stays green.

## Out of Scope
- The code changes themselves (documents seq 01-03), the companion `tests/agent/test_tool_round_completion.py` case (document seq 03), the documentation page (document seq 06), and the compensation algorithm in `scripts/agent/turn_persistence.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create the module (fixtures, four cases, taxonomy marker + REQ citation) | Completed | 20261225-122100 | 20261225-122129 | Plan Phase 4: confirm it fails without the seq 01-02 edits (red-before-green recorded in Notes) Module created: fixtures per test_workflow_stage_persistence precedent (tmp_path DbConfig + create_session_schema/create_workflow_schema + real StateStore/AgentSession/WorkflowLoader/WorkflowEngine/WorkflowEngineAdapter), pytestmark contract with REQ-001/REQ-002/REQ-004 docstring citation, four cases. Red-before-green evidence (pre-change tree, engine+adapter files temporarily reverted via cp+git checkout and restored, diff verified identical): 3 failed, 1 passed at 20261225-122502 - cases 1-3 DID NOT RAISE ConversationPersistenceError (old wrap/retry behavior), case 4 REQ-004 pin green on both trees. Deviation: fault injection patches SessionMessageRepository.save with a plain function (MagicMock side_effect does not bind self and shifted args - first attempt produced a TypeError wrap, test-side fix only) |
| 2 | Make it green with documents seq 01-02 landed; run `tests/agent/workflow -q` | Completed | 20261225-122129 | 20261225-122522 | Green with documents seq 01-02 landed: pytest tests/agent/workflow/test_persistence_failure_terminal.py -q = 4 passed; uv run pytest tests/agent/workflow -q = 273 passed (269 + 4 new) (AC-4) |
| 3 | Run the taxonomy checker and the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125423 | 20261225-125423 | check_test_taxonomy --changed and whole-repo: no findings (module carries contract marker + REQ citation); ruff format/check clean; lint-imports 10 kept, 0 broken. Row 3 stays In Progress until end-of-batch full run + diff-cover (scripts/ changes in this batch) Added a fifth case, test_halted_write_failure_does_not_replace_persistence_error (deviation: beyond the four listed cases): the batch full run's diff-cover flagged adapter lines 288-289 (the turn-entry clause's best-effort halted-write failure branch) as uncovered; the new case patches StateStore.update_task_status to fail and asserts the ConversationPersistenceError still propagates with the row left pending. Full suite diff-cover now Pass (fail-under 90) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004` (regression coverage; `AC-1`-`AC-4`)
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-104104
- **Related target files**: `tests/agent/workflow/test_persistence_failure_terminal.py`
