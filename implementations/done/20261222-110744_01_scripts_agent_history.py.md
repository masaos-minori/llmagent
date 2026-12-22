## Goal
Delete the zero-caller members `count_tokens_async`, `snapshot_config`, and `restore_config` together with the imports only they use (`REQ-001`; `REQ-002`).

## Scope
**Release unit**: unowned-surfaces-removal

## Assumptions
- Plan UNK-01 recommendation applies: delete the zero-caller members (re-confirmed at `0c3ef3784`: no `scripts/` caller; the production reload registers no HistoryManager step, see the `No HistoryManager step` comment in `scripts/agent/services/config_reload.py`).
- Cascade (Plan Background): the `get_token_count` import (`scripts/agent/history.py:25`) and the `ServiceSnapshot` import (`:15`) are used only by these members; leaving them fails ruff F401.
- Keep `apply_config` (`:132`) and `get_exact_token_count`: they are outside the member list. `apply_config` has no production caller either; that is an adjacent finding, not changed here.

## Design decisions
- Three independent deletions in one file, each recorded in its own commit message: `count_tokens_async` first, then the snapshot pair.
- The sole-subject tests move in the companion procedures of the same step so the suite stays green after each deletion.

## Alternatives considered
N/A: the Plan records the per-member decisions and the owner-decision recommendations (UNK-01 to UNK-04); no further file-level alternative applies.

## Implementation
### Target file
`scripts/agent/history.py`

### Procedure
- Re-verify before deleting: run `rg -n "<member>" scripts` and confirm the only hits are the definition itself (and the docstring sentence where the procedure names one); if a production caller appears, stop and report instead of deleting.
- Delete `async def count_tokens_async(...)` (`scripts/agent/history.py:242` through its `return await get_token_count(...)` statement) and remove `get_token_count,` from the `shared.token_counter` import block (`:21-26`); keep `TokenizerUnavailableError`, `_WarnOnce`, `get_exact_token_count`.
- Delete `def snapshot_config(self) -> ServiceSnapshot:` (`:153`) and `def restore_config(self, snapshot: ServiceSnapshot) -> None:` (`:172`) including their docstrings, and remove `from shared.config_undo import ServiceSnapshot` (`:15`).
- Run `uv run ruff check scripts/agent/history.py` and fix only unused-import findings that these deletions caused.

### Method
- `apply_config` (`:132`) stays and its docstring is not edited; if it refers to the deleted pair by name, reword that reference minimally.

### Details
- Do not touch `shared/token_counter.py`; `get_token_count` there becomes a test-only function (reported as an adjacent finding).

### Companion test files
- `tests/agent/test_history_manager.py`
  - Procedure: Delete the section header comment and `TestCountTokensAsync` (`tests/agent/test_history_manager.py:923-958`) with its two `agent.history.get_token_count` patches, and delete `TestConfigSnapshotAndRestore` (`:1703-1770`). Keep every other class unchanged; remove an import only if ruff reports it unused.
  - Validation: `uv run pytest tests/agent/test_history_manager.py -q`.
- `tests/agent/services/test_config_reload_transaction.py`
  - Procedure: Delete `test_history_restore_puts_back_the_limits_and_rebuilds_the_policy` and `test_history_restore_leaves_the_compression_counters_alone` (`:490-533`), the helper `_make_history_manager` (`:155-165`), and the `HistoryManager` and `HistorySelectionPolicy` imports (`:17-18`) after confirming nothing else in the file uses them. The rollback pins `:209-230` and the runtime-tools and LLM restore cases stay.
  - Validation: `uv run pytest tests/agent/services/test_config_reload_transaction.py -q`.

## Compatibility considerations
N/A: no production caller of any deleted member exists (re-verified in each procedure); the public inventory change is regenerated in the same release unit.

## Security considerations
N/A: no enforcement path changes; the ephemeral-key pair is kept and documented, and one persistence-filter test is added.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_history_manager.py tests/agent/services/test_config_reload_transaction.py -q`
- `uv run ruff check scripts/agent/history.py tests/agent`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, fast gates.

## Completion criteria
- The three members and the two imports are gone, the remaining suites are green, and ruff reports no unused import.

## Out of Scope
- `HistoryManager.apply_config`, `shared/token_counter.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete `count_tokens_async` and the `get_token_count` import | Completed | 20261222-162743 | 20261222-162743 |  |
| 2 | Delete the snapshot pair and the `ServiceSnapshot` import | Completed | 20261222-162743 | 20261222-162743 |  |
| 3 | Update the companion tests | Completed | 20261222-162743 | 20261222-162743 |  |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-162743 | 20261222-162743 | code landed in ff583880a before this run; tests/agent 5963 passed; check_docs_consistency --domain agent pass |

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
- **Requirement ID**: `REQ-001` (decision), `REQ-002` (zero callers, cascade imports), `REQ-003` (companion tests)
- **Source issue**: issues/20261221-010544_replrev007_unowned-public-surfaces.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-103831_replrev007_unowned-public-surfaces.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-110744
- **Related target files**: `scripts/agent/history.py`, `tests/agent/test_history_manager.py`, `tests/agent/services/test_config_reload_transaction.py`
