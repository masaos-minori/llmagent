## Goal
- Session retention never deletes a recently used conversation, and sessions without messages never push a conversation out of the retention limit.

## Priority
High

## Scope
- **In-Scope**: the age and count rules of `purge_old_sessions`; the affected tests; the retention description.
- **Out-of-Scope**: retention default values, Episodic Memory retention, lazy session creation, `/session list` output, and any new deletion of empty sessions.
- **Dependencies**: `N/A: none`. The agentdb001 Issue adds maintenance tests; no ordering is required.

## Background
The age rule compares `sessions.created_at`, the count rule orders by it, and every REPL start and `/clear new` creates a session before any message.

## Problem
A long-running conversation expires by its creation date, and empty sessions occupy the `sqlite_retention_max_sessions` slots, so real conversations are deleted while empty ones stay.

## Reason for Change
Purge deletes history the user still relies on; deletion is irreversible without a backup.

## Implementation Intent
Age a session by its newest message (creation time when it has none) and rank only sessions that have messages in the count rule.

## Requirements
- `REQ-001`: the age rule MUST compare the newest `messages.created_at` of a session, falling back to `sessions.created_at` when it has no message.
- `REQ-002`: the count rule MUST rank and delete only sessions that have at least one message, newest activity first, equal activity deleting the lowest `session_id` first.
- `REQ-003`: the active-session exemption and the single-transaction behaviour MUST be unchanged.
- `REQ-004`: the documentation MUST state the new definition of age and limit.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify `_delete_sessions_by_age` and `_delete_sessions_beyond_limit` (and the `RetentionConfig` docstring) to use last activity. | Both rules use `sessions.created_at` and count empty sessions. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `scripts/db/maintenance.py:415` age `DELETE`; `:458` `ORDER BY created_at DESC, session_id DESC` (checked in Step 2) | `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify: give ranked fixture sessions messages and add activity and empty-session cases. | Six tests insert only empty sessions and expect the count rule to delete them. | `REQ-001`, `REQ-002`, `REQ-003` / `AC-1`, `AC-2`, `AC-3` | `tests/db/test_db_maintenance.py:151` `_make_session_db` inserts sessions only; six failures in the scratch run (checked in Step 3) | itself | Verified |
| `tests/agent/services/test_db_maintenance_service.py` | Modify: give the sessions of the max-sessions override case messages. | The case inserts only empty sessions. | `REQ-002` / `AC-2` | `test_purge_max_sessions_override_keeps_only_that_many_sessions` failed in the scratch run (checked in Step 3) | itself | Verified |
| `tests/integration/test_standard_config_integration.py` | Modify: give the sessions of the shipped-policy case messages. | It expects 101 empty sessions to exceed the limit of 100. | `REQ-002` / `AC-2` | `tests/integration/test_standard_config_integration.py:380` insert loop; failed in the scratch run (checked in Step 3) | itself | Verified |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify the `purge_old_sessions` and `RetentionConfig` paragraphs. | They describe the count rule by `created_at` ties. | `REQ-004` / `AC-4` | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md:32` `equal-`created_at` ties` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify `Session Retention Policy`. | It does not say what age and limit mean. | `REQ-004` / `AC-4` | `docs/23_agent/agent_09_01_data-layer-session-db.md:41` `### Session Retention Policy` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify the `/session purge` row. | The limit no longer counts empty sessions. | `REQ-004` / `AC-4` | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md:61` `/session purge` (checked in Step 2) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/repl_input_loop.py` | `ctx.session.start()` creates a session before any message. | `REQ-002` |
| `scripts/agent/session_store_repo.py` | `create_session` inserts the empty row. | `REQ-002` |
| `scripts/agent/services/db_maintenance_service.py` | `purge` passes the active session and verifies the row counts. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): a session created long ago with a recent message survives the age rule; an old one with only old messages, and an old empty one, are removed.
- `AC-2` (`REQ-002`): with more empty sessions than the limit, no session with messages is deleted; non-empty sessions beyond the limit are removed by oldest activity, and the count rule deletes no empty session.
- `AC-3` (`REQ-003`): the guard and rollback tests pass.
- `AC-4` (`REQ-004`): the three pages state the rule and the documentation gates pass.

## Tests
- `tests/db/test_db_maintenance.py` (`REQ-001`..`REQ-003`): one case per branch of `AC-1` and `AC-2`, the activity tie, and the guard on an old empty and on a ranked session, against a temporary database.
- Fixture updates in the service and integration modules (`REQ-002`).

## Documentation Impact
Update `db_06`, `agent_09_01` and `agent_07_07` (`REQ-004`).

## Assumptions
- The Issue's precondition is met: no page or ADR states that session age is creation time on purpose. `db_06` mentions `created_at` only for tie order and format; `agent_09_01` says only age-based then count-based. Implementation may proceed.
- Decision D-1: empty sessions are excluded from the count rule rather than deleted by it, and sessions are not created lazily. Rationale: deleting empty sessions could remove the current session of another running agent process (`keep_session_id` protects only the caller's), which would break its next write; lazy creation changes session identity for audit, workflow and MCP correlation. Exclusion only ever retains more.
- Consequence of D-1: empty rows are removed only by the age rule, so with `max_age_days = 0` they accumulate. Accepted: they hold no conversation.
- Decision D-2: loading a session without sending a message is not activity; the Issue defines age by last message time.
- Decision D-3: every message row counts as activity, including the `system` rows of a summary.
- The sess005 index is not required: the new queries group `messages` once. It only makes them cheaper.
- Overlap judgment: the sess005 index Plan also targets the session data-layer page, in the schema-mismatch paragraph; this Plan edits the retention section. Compatible: either order.
- Overlap judgment: the cmdrm001 command-removal Plan (completed) also targets that page and the session command page, and the agentdb001 maintenance-test Plan also targets `tests/agent/services/test_db_maintenance_service.py`, whose module is already in HEAD. Compatible: this Plan changes one case there.- Adversarial verification (2026-12-25): no counter-evidence. `messages.created_at` is set only by the DDL default, in the cutoff's format; the changes made since the evidence revision do not touch the retention rules.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/maintenance.py` | Modify | Medium: changes which rows the only session-deleting batch removes | 9 | High (97% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low: test only | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_db_maintenance_service.py` | Modify | Low: test only | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_standard_config_integration.py` | Modify | Low: test only | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Modify | Low: documentation | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low: documentation | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | Modify | Low: documentation | 13 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: seven files.

Verification (throwaway script, `purge_old_sessions` on a canonical-schema temporary database): the age rule deleted a 120-day-old session holding a message from today; with `max_sessions = 2` the count rule deleted both sessions that had messages and kept the two empty ones. Confirmed, and the second is worse than the Issue states.

- One shared subquery yields the expired ids: sessions left-joined to `SELECT session_id, MAX(created_at) FROM messages GROUP BY session_id`, filtered on `COALESCE(last_at, sessions.created_at) < cutoff`. The age rule's guard `SELECT` and both `DELETE` forms use it, so they cannot drift.
- The count rule inner-joins the same aggregate and orders by `last_at DESC, session_id DESC`.
- The Issue names `repl_input_loop.py` and `session.py`; neither changes (D-1).
- Scratch-copy run with this design: the only failures were eight tests in the three test modules listed, all because their fixtures hold no messages.
- No signature or schema change. `maintenance.py` is 22839 bytes, under the gate.

## Implementation steps
1. **Phase 1: Retention rules**
   - [ ] Update both delete helpers and the docstring in `scripts/db/maintenance.py` (`REQ-001`, `REQ-002`, `REQ-003`).
2. **Phase 2: Tests**
   - [ ] Update and extend `tests/db/test_db_maintenance.py` (`REQ-001`, `REQ-002`, `REQ-003`).
   - [ ] Update `tests/agent/services/test_db_maintenance_service.py` and `tests/integration/test_standard_config_integration.py` (`REQ-002`).
3. **Phase 3: Documentation and verification**
   - [ ] Update `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md` and `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` (`REQ-004`).
   - [ ] Run ruff, mypy, the DB, service and integration tests, coverage and `tools/run_validation_gates.py`.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`: commit and push first; deploying is the user's decision.

### Release units
**Unit**: activity-rule | **Phases**: 1, 2 | **Reason**: eight existing tests fail between the code change and their fixture update.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/db/test_db_maintenance.py` | Integration | `uv run pytest tests/db/test_db_maintenance.py -q` | Pass; new cases fail without the change | Current tree: passes with the two other modules (176 passed) |
| service and integration modules | Integration | `uv run pytest tests/agent/services/test_db_maintenance_service.py tests/integration/test_standard_config_integration.py -q` | Pass | Passed in the same 176 |
| changed lines | Static and coverage | `uv run ruff check scripts tests && uv run mypy scripts`; `rules/toolchain.md` section 7 | No finding; at least 90% of changed lines | Not run: no `scripts/` diff at plan time |
| documentation | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run: no change yet |

## Risks
- **Risk**: an operator relied on creation-date expiry to remove old data. → **Mitigation**: the documentation states the new rule; `/session delete` still removes a specific session.
- **Risk**: the database keeps more sessions than before. → **Mitigation**: intended; bounded by the age rule.
- **Risk**: a wrong query deletes too much. → **Mitigation**: one shared expiry subquery, per-branch tests, and the existing single transaction with rollback.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retention rules | In Progress | — | — |  |
| 2 | Tests | In Progress | — | — |  |
| 3 | Documentation and verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123202_01_scripts_db_maintenance.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123202_04_tests_integration_test_standard_config_integration.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123202_05_docs_41_db_db_06_api_and_operations-maintenance-and-rotation.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123202_06_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123202_07_docs_23_agent_agent_07_07_cli-and-commands-slash-commands-session-mcp.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211811_sess006_session-purge-activity-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-093230
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/db/maintenance.py`, `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py`, `tests/integration/test_standard_config_integration.py`, `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Acceptance Criteria | `scripts/db/maintenance.py` | 1 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `scripts/db/maintenance.py` | 1 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py` | Explicit in issue |
| REQ-003 | Constraints | `scripts/db/maintenance.py` | 1 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py`, `tests/agent/services/test_db_maintenance_service.py` | Explicit in issue |
| REQ-001 | Required Changes; Acceptance Criteria | `tests/db/test_db_maintenance.py` | 2 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `tests/db/test_db_maintenance.py` | 2 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-003 | Constraints | `tests/db/test_db_maintenance.py` | 2 | AC-1, AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `tests/agent/services/test_db_maintenance_service.py` | 2 | AC-2 | `tests/agent/services/test_db_maintenance_service.py` | Explicit in issue |
| REQ-002 | Required Changes; Acceptance Criteria | `tests/integration/test_standard_config_integration.py` | 2 | AC-2 | `tests/integration/test_standard_config_integration.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_07_07_cli-and-commands-slash-commands-session-mcp.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123202 -->
