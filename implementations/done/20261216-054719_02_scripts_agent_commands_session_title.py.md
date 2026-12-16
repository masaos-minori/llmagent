## Goal

- Deliver the captured target to the service: the `:91` call becomes `SessionTitleService().generate(self._ctx, first_input, target=target)` and the module and `generate()` docstrings state the command layer is the sole capture owner (REQ-002, REQ-003).

## Scope

**Release unit**: contract commit with its production call site

## Assumptions

- Verified at HEAD 146f02001 (121 lines): capture `:88` (`current_task_target() or session.capture_target()`), pending set `:89`, service call `:91`, generation-failure warning `:93-100`, fallback write `:103`, stale-discard log `:111-117`, `_emit_fallback_audit` call `:119`, pending reset `:121`; audit keys `generation` + `session_id` confirmed at `:60-70`. The pending lifecycle `:89`/`:121`, fallback path `:92-121`, and audit keys stay byte-identical (REQ-003).
- `sessrev009` already repointed the `SessionTarget` import at `:14` to `agent.services.models`; this procedure must not re-edit that import block.
- The commands suite's mock-service pattern patches `agent.commands.session_title.SessionTitleService` with AsyncMock objects that never inspect the call kwargs (`tests/agent/commands/test_agent_cmd_session.py:551-556` pattern), so the new kwarg cannot break the 84 existing tests.
- Re-verified at execution time 2026-12-16 (HEAD 6c4f1c7e2): the commands file sits +1 line against the `146f02001` anchors - `sessrev009`'s import split landed after verification - so capture is `:89`, pending set `:90`, the service call `:92`, the `current_task_target` name at `:9` and `:89` plus the `generate()` docstring mention `:84`, and the generation-failure warning starts `:94`. All cited regions byte-identical in content; the `SessionTarget` import stays `:13` (`agent.services.models`).
- Commit order is the Plan's Implementation steps and Release unit 1: commit 1 (phase 2) adds the failing mid-await services test, commit 2 (phase 3) is the contract (service signature, imports, both docstrings, the `:91` call site), commit 3 (phase 4) updates the 13 service call sites; the three commits revert bottom-up and phases 2-4 form one release unit that must move together for the tree and the suite to be green.
- Verified at HEAD 146f02001: the service reads the target at `scripts/agent/services/session_title.py:38` and writes at `:39`; the sole production call site is `scripts/agent/commands/session_title.py:91`; the three dependency Plans are archived as plans/done/20261215-180605_sessrev013_build-session-test-schemas.md, plans/done/20261215-181516_sessrev009_recheck-stale-lazy-imports.md and plans/done/20261215-182134_sessrev010_name-title-truncation-caps.md (procedure passes 20261216-044110, 20261216-051735, 20261216-053236).

## Design decisions

- Single-statement change at `:91` plus docstrings: the value passed is the same `target` the method already captured for the pending flag, fallback write, and audit - no new capture, no re-derivation (Implementation Intent).
- Docstrings record the Required-Changes bullet 3 decision explicitly: a service call without a target is impossible by signature, and the live-session fallback (`current_task_target() or capture_target()`) remains a command-layer decision (AC-4).

## Alternatives considered

- Re-checking `is_current_target` in the command after the service returns: rejected - the write already happened inside `_save` (Plan Design decision 2).

## Implementation

### Target file
`scripts/agent/commands/session_title.py`

### Procedure

1. In commit 2 (Plan Phase 3, the contract commit shared with `scripts/agent/services/session_title.py`): append `target=target` to the `:91` call; change nothing else in the method body.
2. Extend the module docstring and the `generate()` docstring with the capture-ownership wording of REQ-002.

### Method

- One call-site statement plus docstring prose; statements `:88-89`, `:92-121` are byte-identical in the diff (REQ-003).

### Details

- The docstring must not name `current_task_target` as a service-side concept; it states the command layer's capture chain and its documented live-session fallback (REQ-002).

## Compatibility considerations

- `cmd_session.py` wires `SessionTitleGen` (`:28`, `:59`) and never calls the service directly; it stays untouched (AC-7).

## Security considerations

- Routes the flow's single captured target into the primary write, closing the unchecked-write hole at the service boundary (REQ-003, AC-2).

## Rollback considerations

- Reverts with commit 2/3 bottom-up (Release unit 1); a revert of only this file leaves the service signature requiring a kwarg no caller supplies.

## Validation plan

- `rg -n "current_task_target" scripts/agent/commands/session_title.py`: matches only `:9` and `:88` (AC-1).
- `git diff -- scripts/agent/commands/session_title.py`: only the `:91` call and docstring hunks (REQ-003).
- `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`: baseline unchanged, all pass (AC-5).

## Completion criteria

- The captured value reaches the service write, the docstrings name the ownership split, and every other statement in the flow is untouched (REQ-002, REQ-003; AC-2, AC-4).

## Out of Scope

- the fallback wording and audit key set, `set_title_pending` lifecycle internals, `cmd_session.py`, and the `sessrev009` import split already landed.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass target=target at the service call and rewrite the two docstrings (contract commit half) | Completed | — | 2026-12-16 | REQ-002, REQ-003; commit bbf3a751c; Plan step 3 |
| 2 | Run the AC-1 grep and the commands suite at baseline unchanged | Completed | — | 2026-12-16 | AC-1 grep holds (only command file + bg_task_monitor); commands 84 at baseline |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261214-112929_sessrev011_own-title-target-once.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-182641_sessrev011_own-title-target-once.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-054719
- **Related target files**: `scripts/agent/commands/session_title.py`
## Execution Result (2026-12-16)
- Adversarial verification at HEAD 6c4f1c7e2: +1-line shift recorded (annotation bullet) - capture `:89`, pending set `:90`, service call `:92`; byte-identical content; the `SessionTarget` import stayed `:13` and was not re-edited (procedure rule honored).
- Executed in commit bbf3a751c (call-site half of the contract commit): `target=target` appended to the service call and nothing else in the method body; the module docstring extended with the sole-capture-owner wording and `generate()`'s docstring rewritten to name the once-captured target governing both writes - the live-session fallback is stated as a command-layer decision and `current_task_target` is named only as the command layer's own concept (REQ-002, AC-4).
- Gates in the commit: AC-1 - post-commit the name matches `:16`/`:97` plus the two docstring mentions (`:4`, `:90`), still only this command file and `bg_task_monitor.py`; the commands suite stayed at baseline 84 passed (mock-service pattern unaffected); the `:89`/`:90` and fallback-path statements stayed byte-identical in the diff (REQ-003); full gates Pass at base 6c4f1c7e2.
