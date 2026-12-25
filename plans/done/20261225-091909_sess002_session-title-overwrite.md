## Goal
- Automatic title generation writes a title only for a session that has no title of its own, so a stored or user-entered title is never replaced.

## Priority
High

## Scope
- **In-Scope**: the decision to generate and the generated/fallback title writes; the `(New Session)` placeholder treatment; tests; the fallback documentation.
- **Out-of-Scope**: the title prompt and model; `/session rename` behaviour; the first-turn trigger and the background-task bookkeeping.
- **Dependencies**: `N/A: none`

## Background
The title task starts on the first turn counted by `ctx.stats.stat_turns`. Every session transition and `/clear` resets that counter, and `set_title` writes unconditionally.

## Problem
After `/session load`, `/clear` or `/clear new`, the next message replaces the stored title. A rename issued before the first message, or while generation is in flight, is also overwritten.

## Reason for Change
User-entered data is lost without notice.

## Implementation Intent
Decide from the persisted title: skip the LLM call when the session already has one, and make the automatic write a single conditional UPDATE so a concurrent rename wins.

## Requirements
- `REQ-001`: automatic generation MUST NOT call the LLM when the target session has a title other than the placeholder.
- `REQ-002`: the generated and fallback writes MUST be atomic conditional writes that leave an existing title unchanged, including one set while generation was in flight.
- `REQ-003`: a NULL, empty or `(New Session)` title counts as untitled; the placeholder literal MUST have one definition.
- `REQ-004`: `/session rename` and the stale-target refusal MUST behave as before.
- `REQ-005`: the documentation MUST state when a title is generated.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify: add the placeholder constant, a title-needed read and a conditional title UPDATE. | Only an unconditional `set_title` statement exists. | `REQ-002`, `REQ-003` / `AC-2`, `AC-3` | `scripts/agent/session_store_repo.py:74` `set_title`; `:67` `INSERT INTO sessions (title) VALUES (NULL)` (checked in Step 2) | `tests/agent/test_session_title_preservation.py`, `tests/agent/test_session_store_repo.py` | Verified |
| `scripts/agent/session.py` | Modify: add `needs_title` and `set_generated_title` beside `set_title`. | The facade exposes no conditional write. | `REQ-002`, `REQ-004` / `AC-2`, `AC-4` | `scripts/agent/session.py:242` `set_title` (checked in Step 2) | `tests/agent/test_session_title_preservation.py` | Verified |
| `scripts/agent/commands/session_title.py` | Modify `SessionTitleGen`: return early when no title is needed; write the fallback through the conditional path; use the placeholder constant. | It starts generation without reading the stored title. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/commands/session_title.py:88` `generate`; `:47` literal `(New Session)` (checked in Step 2) | `tests/agent/test_session_title_preservation.py`, `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `scripts/agent/services/session_title.py` | Modify `_save` to write through `set_generated_title` and word the refusal log for both causes. | It writes unconditionally through `set_title`. | `REQ-002` / `AC-2` | `scripts/agent/services/session_title.py:48` `ctx.session.set_title(title, target=target)` (checked in Step 2) | `tests/agent/services/test_session_title.py` | Verified |
| `scripts/agent/services/conversation_service.py` | Modify `clear_conversation` to write the shared placeholder constant. | It holds a second copy of the placeholder literal. | `REQ-003` / `AC-3` | `scripts/agent/services/conversation_service.py:43` `set_title("(New Session)")` (checked in Step 2) | `tests/agent/services/test_conversation_service.py` | Verified |
| `tests/agent/test_session_title_preservation.py` | Create regression tests over a temporary database: load, clear, rename, in-flight rename, placeholder, untitled. | No test covers title preservation. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `rg -n "New Session\|set_title" tests` shows no preservation case (checked in Step 3) | itself | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify the title-generation tests to the new session methods. | They assert `set_title` calls and use a fake session without the new methods. | `REQ-004` / `AC-4` | `tests/agent/commands/test_agent_cmd_session.py:586` `set_title.assert_called_with` (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_session_title.py` | Modify the service tests to assert `set_generated_title`. | They assert and fault-inject `set_title`. | `REQ-002` / `AC-4` | `tests/agent/services/test_session_title.py:120` `set_title.assert_called_once_with` (checked in Step 3) | itself | Verified |
| `tests/agent/test_session_store_repo.py` | Modify: add cases for the title-needed read and the conditional UPDATE. | The new statements need repository-level pins. | `REQ-002`, `REQ-003` / `AC-3` | `tests/agent/test_session_store_repo.py:115` `repo.set_title` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify the title-generation section. | It implies every first turn generates and writes a title. | `REQ-005` / `AC-5` | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md:72` `Session Title Generation Fallback Logic` (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/conversation_state_manager.py` | The `stat_turns == 1` trigger in `append_user_message`, which stays. | `REQ-001` |
| `scripts/agent/session_lifecycle.py` | `reset_session_stats` explains why the counter cannot mean a new session. | `REQ-001` |
| `scripts/agent/services/session_transition.py` | Load and clear-new reset the counters. | `REQ-001` |
| `scripts/agent/commands/cmd_session.py` | `_session_rename` uses `set_title`, unchanged. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): loading or clearing a titled session and sending a message keeps the title and makes no title LLM request.
- `AC-2` (`REQ-002`): a rename made before the first message or during generation survives, for both the generated and the fallback write.
- `AC-3` (`REQ-003`): a new session, a `/clear new` session holding the placeholder, and an untitled loaded session each receive a generated title.
- `AC-4` (`REQ-004`): rename and stale-target tests pass.
- `AC-5` (`REQ-005`): the documentation states the rule and the documentation gates pass.

## Tests
- `tests/agent/test_session_title_preservation.py` (`REQ-001`..`REQ-003`): the cases of `AC-1` to `AC-3`, one per branch, plus a failing title read (no LLM call, no write, warning logged).
- `tests/agent/test_session_store_repo.py` (`REQ-002`, `REQ-003`): conditional UPDATE over NULL, empty, placeholder, real title and missing session.
- Updated expectations in the two existing title test modules (`REQ-004`).

## Documentation Impact
Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`REQ-005`): a title is generated only for an untitled session, and the automatic write never replaces a title.

## Assumptions
- Decision D-1 (the Issue's open question): the `(New Session)` placeholder IS replaced by a generated title. Rationale: the program writes it, not the user (`/clear new` and the empty-input fallback), and replacing it keeps today's visible behaviour for `/clear new`. Keeping it would leave every `/clear new` session permanently unnamed. A user who renames a session to exactly `(New Session)` is treated as untitled; that is accepted.
- Decision D-2: the existing placeholder is kept rather than switching `/clear new` to NULL. Rationale: rows already stored hold the literal, so it must be recognised anyway, and `/session list` output stays unchanged.
- Decision D-3: a session that was never titled (for example a failed earlier write) receives a title from the first message after load. Rationale: the Issue's rule is 'only when the stored title is empty'.
- Decision D-4: if reading the title fails, generation is skipped. Rationale: a missing title is cosmetic and recoverable; an overwrite is not.
- Titles already overwritten cannot be recovered; this Plan makes no data change.
- Overlap judgment: the cmdrm001 command-removal and ctxasm001 context-assembly Plans also target `session.py`, `session_store_repo.py`, `conversation_service.py` and the state-model page. Compatible: their code is in HEAD.
- Overlap judgment: the taudit002 weak-assert Plan (not started) also targets `tests/agent/commands/test_agent_cmd_session.py`, in other test cases. Compatible: either order works; the later one rebases its line references.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/session_store_repo.py` | Modify | Low: additive | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session.py` | Modify | Low: additive methods; widely imported class | 12 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/commands/session_title.py` | Modify | Low | 7 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_title.py` | Modify | Low | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/services/conversation_service.py` | Modify | Low: one literal | 6 | High (94% single author) | not applicable (rsynced) |
| `tests/agent/test_session_title_preservation.py` | Create | Low: test only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low: test only | 18 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_session_title.py` | Modify | Low: test only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_store_repo.py` | Modify | Low: test only | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | Modify | Low: documentation | 15 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: ten files and a new method on the session facade.

Verification (throwaway script: real `AgentSession`, `ConversationStateManager` and `SessionTitleGen`, stubbed LLM service, in-memory database): the title was replaced after `/clear` (counter reset) and after a session switch, confirming the Issue. Two further losses the Issue does not name were reproduced: rename before the first message, and rename while generation is in flight. Gating only the trigger would not fix the second; the write itself must be conditional.

- `SessionStoreRepository`: `UNTITLED_SESSION_PLACEHOLDER`; `needs_title(session_id) -> bool` (False when the row is missing); `set_title_if_untitled(session_id, title) -> bool` with `WHERE session_id = ? AND (title IS NULL OR title = '' OR title = ?)`, returning `rowcount == 1`.
- `AgentSession.set_generated_title(title, *, target) -> bool`: same target check and pending-flag handling as `set_title`, then the conditional write. `set_title` is unchanged.
- `SessionTitleGen.generate`: read `needs_title(target.session_id)` before setting the pending flag; on False or `sqlite3.Error`, return.
- The Issue lists `conversation_state_manager.py`; it needs no change, because the decision belongs to the title generator, which owns the target.
- A refused fallback write emits no fallback audit record, as for a stale target today.

Consumer scan: `set_title` keeps its signature. Callers of automatic writes are the two title modules only (`rg set_title scripts`). Test doubles that reach `generate` are the two updated test modules; `test_lifecycle_audit_best_effort.py` and `test_turn_path_write_offload.py` call only `_emit_fallback_audit` (not affected). Size gate: all target modules are far below 32768 B.

## Implementation steps
1. **Phase 1: Repository and facade**
   - [ ] Add the constant and the two statements in `scripts/agent/session_store_repo.py` (`REQ-002`, `REQ-003`).
   - [ ] Add `needs_title` and `set_generated_title` in `scripts/agent/session.py` (`REQ-002`, `REQ-004`).
2. **Phase 2: Callers**
   - [ ] Update `scripts/agent/commands/session_title.py`, `scripts/agent/services/session_title.py` and `scripts/agent/services/conversation_service.py` (`REQ-001`, `REQ-002`, `REQ-003`).
3. **Phase 3: Tests**
   - [ ] Create `tests/agent/test_session_title_preservation.py` and confirm it fails without Phases 1-2 (`REQ-001`, `REQ-002`, `REQ-003`).
   - [ ] Update `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_session_title.py` and `tests/agent/test_session_store_repo.py` (`REQ-002`, `REQ-004`).
4. **Phase 4: Documentation and verification**
   - [ ] Update `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` (`REQ-005`).
   - [ ] Run ruff, mypy, lint-imports, `tests/agent`, coverage and `tools/run_validation_gates.py`.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`: commit and push first; deploying is the user's decision.

### Release units
**Unit**: conditional-title | **Phases**: 1, 2, 3 | **Reason**: switching the callers breaks the existing title tests until they are updated.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/test_session_title_preservation.py` | Integration | `uv run pytest tests/agent/test_session_title_preservation.py -q` | Pass; fails without the change | File absent; the throwaway script reproduced four overwrites |
| `tests/agent` | Unit and integration | `uv run pytest tests/agent -n logical -q -m "not integration and not production_paths_allowed and not repo_scan"` | No new failure | With `tests/db`: 6552 passed, 3 failed, all in `tests/agent/test_tool_runner.py` |
| `scripts/agent` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | No finding | `lint-imports`: 10 kept; ruff and mypy not run at plan time |
| changed lines | Coverage | `rules/toolchain.md` section 7 with `--fail-under=90` | At least 90% of changed lines | No `scripts/` diff at plan time; full coverage run not executed |
| documentation | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run: no change yet |

## Risks
- **Risk**: a `MagicMock` session in another test returns a truthy mock from `needs_title`. → **Mitigation**: the full `tests/agent` run in Phase 4.
- **Risk**: an extra synchronous read on the event loop. → **Mitigation**: one primary-key read per first turn, inside a background task; the existing title write already runs there.
- **Risk**: the placeholder rule overwrites a deliberate `(New Session)` rename. → **Mitigation**: accepted and recorded (D-1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Repository and facade | In Progress | — | — |  |
| 2 | Callers | In Progress | — | — |  |
| 3 | Tests | In Progress | — | — |  |
| 4 | Documentation and verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-114124_01_scripts_agent_session_store_repo.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-114124_02_scripts_agent_session.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-114124_03_scripts_agent_commands_session_title.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-114124_04_scripts_agent_services_session_title.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-114124_05_scripts_agent_services_conversation_service.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-114124_06_tests_agent_test_session_title_preservation.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-114124_10_docs_23_agent_agent_04_01_state-and-persistence-state-model.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-091909
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/agent/session_store_repo.py`, `scripts/agent/session.py`, `scripts/agent/commands/session_title.py`, `scripts/agent/services/session_title.py`, `scripts/agent/services/conversation_service.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/commands/test_agent_cmd_session.py`, `tests/agent/services/test_session_title.py`, `tests/agent/test_session_store_repo.py`, `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `scripts/agent/session_store_repo.py` | 1 | AC-2, AC-3 | `tests/agent/test_session_title_preservation.py`, `tests/agent/test_session_store_repo.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Unresolved Questions | `scripts/agent/session_store_repo.py` | 1 | AC-2, AC-3 | `tests/agent/test_session_title_preservation.py`, `tests/agent/test_session_store_repo.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `scripts/agent/session.py` | 1 | AC-2, AC-4 | `tests/agent/test_session_title_preservation.py` | Derived from confirmed evidence |
| REQ-004 | AI Implementation Instruction | `scripts/agent/session.py` | 1 | AC-2, AC-4 | `tests/agent/test_session_title_preservation.py` | Explicit in issue |
| REQ-001 | Required Changes | `scripts/agent/commands/session_title.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_title_preservation.py`, `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `scripts/agent/commands/session_title.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_title_preservation.py`, `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Unresolved Questions | `scripts/agent/commands/session_title.py` | 2 | AC-1, AC-3 | `tests/agent/test_session_title_preservation.py`, `tests/agent/commands/test_agent_cmd_session.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `scripts/agent/services/session_title.py` | 2 | AC-2 | `tests/agent/services/test_session_title.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Unresolved Questions | `scripts/agent/services/conversation_service.py` | 2 | AC-3 | `tests/agent/services/test_conversation_service.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/test_session_title_preservation.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_session_title_preservation.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `tests/agent/test_session_title_preservation.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_session_title_preservation.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Unresolved Questions | `tests/agent/test_session_title_preservation.py` | 3 | AC-1, AC-2, AC-3 | `tests/agent/test_session_store_repo.py` | Derived from confirmed evidence |
| REQ-004 | AI Implementation Instruction | `tests/agent/commands/test_agent_cmd_session.py` | 3 | AC-4 | `tests/agent/commands/test_agent_cmd_session.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `tests/agent/services/test_session_title.py` | 3 | AC-4 | `tests/agent/services/test_session_title.py` | Derived from confirmed evidence |
| REQ-002 | Acceptance Criteria; in-flight rename reproduction | `tests/agent/test_session_store_repo.py` | 3 | AC-3 | `tests/agent/test_session_store_repo.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Unresolved Questions | `tests/agent/test_session_store_repo.py` | 3 | AC-3 | `tests/agent/test_session_store_repo.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/23_agent/agent_04_01_state-and-persistence-state-model.md` | 4 | AC-5 | `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-114124 -->
