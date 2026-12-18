## Goal
- Give the workflow status-vocabulary write guard one implementation: add `require_vocabulary()` to `scripts/agent/workflow/models.py` and make `update_task_status()`, `finish_attempt()` and `finalize_tool_call()` call it, so the `invalid {column} {value!r} (allowed: {sorted(allowed)})` message and its membership test exist once, with no behavior or message change.

## Priority
Medium

## Scope
- **In-Scope**: one typed helper next to the three vocabulary frozensets in `scripts/agent/workflow/models.py`; replacing the three inline guard blocks in `task_ops.py`, `attempt_ops.py` and `tool_call_state_ops.py` with calls that pass the same column label and the same frozenset; a `models.py` comment/docstring sentence naming the enforcing helper.
- **Out-of-Scope**: status transitions or a state-machine validator; merging the three writers into one generic UPDATE helper; changing `updated_at` types or the `commit=` flag surface; DDL `CHECK` changes; a dedicated error type (the guard stays `ValueError`); the read-side fallback in `tool_call_state_ops._resolved_target()` (it normalizes a resolver answer and does not raise); any edit to the existing tests.
- **Dependencies**: Builds on the closed `wfaudit005` work that introduced the three guards. This plan edits `finish_attempt()` in `attempt_ops.py`, a module that the flowrev002 plan (merge of the attempt and lease modules) also edits, so it is ordered after that plan (structured bullet below). The flowrev005 plan (ISO timestamp format) also touches `attempt_ops.py` but a different region (`lease_expires_from()`); the flowrev001 plan lists `models.py` only as a reference. Both overlaps are compatible, so no further ordering is imposed.
  - **Depends on**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md | phase 1 | flowrev002 phase 1 moves `begin_stage_if_new()` and the lease helpers into `scripts/agent/workflow/attempt_ops.py`; this plan then replaces the guard in `finish_attempt()` in the surviving file, so the guard edit is applied after the module has taken its final shape.

## Background
- `scripts/agent/workflow/task_ops.py:118-121` guards `update_task_status()` with `if status not in TASK_STATUSES: raise ValueError(f"invalid tasks.status {status!r} (allowed: {sorted(TASK_STATUSES)})")`, then runs `UPDATE tasks SET status=?, updated_at=? WHERE task_id=?` with `_now()` and an optional `db.commit()` (`commit: bool = True`; the recovery path passes `commit=False`).
- `scripts/agent/workflow/attempt_ops.py:54-57` has the identical shape for `finish_attempt()` against `ATTEMPT_STATUSES` with the label `attempts.status`, then `UPDATE attempts SET status=?, ended_at=?, error_msg=?, error_kind=?, error_detail=? WHERE attempt_id=?` and `db.commit()`.
- `scripts/agent/workflow/tool_call_state_ops.py:113-116` has the identical shape for `finalize_tool_call()` against `TOOL_CALL_STATES` with the label `tool_call_state.state`, then `UPDATE tool_call_state SET state=?, updated_at=? WHERE idempotency_key=?` using `time.time()` and `db.commit()`.
- `rg "invalid " scripts/agent/workflow` returns exactly these three message lines (task_ops.py:120, attempt_ops.py:56, tool_call_state_ops.py:115). The membership tests `not in TASK_STATUSES`, `not in ATTEMPT_STATUSES`, `not in TOOL_CALL_STATES` match four times: the three guards and `tool_call_state_ops.py:196`, the read-side fallback `if value not in TOOL_CALL_STATES: return "outcome_unknown"` in `_resolved_target()`, which is a classifier and not a guard.
- The message is pinned per table by tests: `tests/agent/workflow/test_workflow_status_vocabulary.py` lines 115, 128, 145 and 189 (the last for `commit=False`), and `tests/agent/workflow/test_workflow_state_store.py` lines 128, 172 and 929. The vocabularies are single-sourced in `scripts/agent/workflow/models.py:16-41` with a comment saying the writers validate against them, and `tests/db/test_create_schema.py:764-778` pins the DDL `CHECK` sets to them.
- `updated_at` types differ on purpose: ISO strings from `shared.json_utils.now_iso` for `tasks.updated_at` and `attempts.ended_at`, a REAL from `time.time()` for `tool_call_state.updated_at`.
- `models.py` currently imports only `dataclasses.dataclass` and has no other helper functions; the three ops modules already import their frozenset from it, so a helper there adds no import edge.

## Problem
The guard is the second line of defense after the SQL `CHECK` and the layer that produces the operator-facing message. Changing the message contract (column naming, sorted versus vocabulary order, or a typed error) must be applied in three files, and nothing forces a fourth writer to copy the guard at all. Three byte-identical copies of the check and message are the duplication left behind by the `wfaudit005` fix.

## Reason for Change
`wfaudit005` established the rule "declare the vocabulary, validate before writing". This change finishes it by giving validation one implementation site beside the one declaration site (`models.py`).

## Implementation Intent
Add one helper in `models.py`, `require_vocabulary(value: str, column: str, allowed: frozenset[str]) -> str`, which returns `value` or raises `ValueError` with the exact text `invalid {column} {value!r} (allowed: {sorted(allowed)})`. Each writer calls it with its own label and frozenset and keeps its own UPDATE, timestamp source and commit behavior. The writers are not merged and the per-table vocabularies are not merged.

## Requirements
- `REQ-001`: `scripts/agent/workflow/models.py` defines `require_vocabulary(value: str, column: str, allowed: frozenset[str]) -> str` beside the three frozensets; it returns `value` when it is a member and otherwise raises `ValueError` whose message is byte-identical to `invalid {column} {value!r} (allowed: {sorted(allowed)})`; the `models.py` comment above the vocabularies names this helper as the enforcer.
- `REQ-002`: `update_task_status()` in `scripts/agent/workflow/task_ops.py` replaces its inline guard with `require_vocabulary(status, "tasks.status", TASK_STATUSES)`; its UPDATE, `_now()` timestamp, `commit=` handling and docstring `Raises` section are unchanged.
- `REQ-003`: `finish_attempt()` in `scripts/agent/workflow/attempt_ops.py` replaces its inline guard with `require_vocabulary(status, "attempts.status", ATTEMPT_STATUSES)`; its UPDATE, `_now()` timestamp and `db.commit()` are unchanged.
- `REQ-004`: `finalize_tool_call()` in `scripts/agent/workflow/tool_call_state_ops.py` replaces its inline guard with `require_vocabulary(state, "tool_call_state.state", TOOL_CALL_STATES)`; its UPDATE, `time.time()` timestamp and `db.commit()` are unchanged, and the read-side fallback in `_resolved_target()` stays as it is.
- `REQ-005`: Observable behavior is unchanged: the three writers reject an out-of-vocabulary value with the same exception type and message before any write, and the guard's membership test and message template exist only in `require_vocabulary()`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Add `require_vocabulary()` after `TOOL_CALL_STATES`; extend the vocabulary comment (lines 12-15) with one sentence naming the helper as the enforcer | The helper owner must sit beside the vocabularies it validates; the DDL-mirroring note must stay traceable to the enforcing code | REQ-001, REQ-005, AC-1, AC-2 | `scripts/agent/workflow/models.py:12-41` holds the comment and the three frozensets; the only import is `dataclasses.dataclass`; 3527 B, far below the 32768 B module gate (checked in Step 3) | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/db/test_create_schema.py` | Verified |
| `scripts/agent/workflow/task_ops.py` | Replace the guard at lines 118-121 with a `require_vocabulary()` call; import it next to `TASK_STATUSES` | Remove the first of three duplicated guard copies | REQ-002, REQ-005, AC-2, AC-3 | Guard at `scripts/agent/workflow/task_ops.py:118-121`, UPDATE at 122-125, `commit` branch at 126-127; imports `TASK_STATUSES, TaskRecord` at line 12; 6196 B (checked in Step 3) | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Verified |
| `scripts/agent/workflow/attempt_ops.py` | Replace the guard at lines 54-57 with a `require_vocabulary()` call; import it next to `ATTEMPT_STATUSES` | Remove the second duplicated guard copy | REQ-003, REQ-005, AC-2, AC-3 | Guard at `scripts/agent/workflow/attempt_ops.py:54-57`, UPDATE at 58-61, `db.commit()` at 62; import of `ATTEMPT_STATUSES` at line 13; 2081 B (checked in Step 3) | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/workflow/tool_call_state_ops.py` | Replace the guard at lines 113-116 with a `require_vocabulary()` call; import it next to `TOOL_CALL_STATES`; leave line 196 unchanged | Remove the third duplicated guard copy while keeping the read-side classifier | REQ-004, REQ-005, AC-2, AC-3 | Guard at `scripts/agent/workflow/tool_call_state_ops.py:113-116`, UPDATE at 117-121; `TOOL_CALL_STATES` also used at lines 152 and 196 so the import stays; 12540 B (checked in Step 3) | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/workflow/test_workflow_status_vocabulary.py` | Pins the message per table (lines 115, 128, 145, 189) and the writer-literal subsets; must pass unmodified, and is the mutation-check subject | REQ-005 |
| `tests/agent/workflow/test_workflow_state_store.py` | Also asserts the three messages (lines 128, 172, 929) | REQ-005 |
| `tests/db/test_create_schema.py` | Pins the DDL `CHECK` sets to the three frozensets (lines 764-778); the helper must not change the frozensets | REQ-001 |
| `tests/agent/workflow/test_stale_recovery_lease.py` | Exercises the recovery path that uses `update_task_status(..., commit=False)` | REQ-002 |
| `scripts/db/schema_sql.py` | Holds the DDL `CHECK` clauses the vocabularies mirror (lines 201, 212, 245); read only | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `require_vocabulary` exists in `scripts/agent/workflow/models.py` with a `frozenset[str]` parameter type (no `Any`), and the vocabulary comment names it.
- `AC-2` (REQ-001, REQ-002, REQ-003, REQ-004): `rg "not in TASK_STATUSES|not in ATTEMPT_STATUSES|not in TOOL_CALL_STATES" scripts/agent/workflow` returns exactly one match, the read-side fallback in `tool_call_state_ops._resolved_target()`, and the write-guard membership test exists once, inside `require_vocabulary()`; `rg "invalid " scripts/agent/workflow` returns only the helper.
- `AC-3` (REQ-002, REQ-003, REQ-004, REQ-005): the three writers still reject an out-of-vocabulary value with the same message and write nothing, and `tests/agent/workflow/test_workflow_status_vocabulary.py` and `tests/agent/workflow/test_workflow_state_store.py` pass unmodified.
- `AC-4` (REQ-002, REQ-005): recovery-path behavior is unchanged: `tests/agent/workflow/test_stale_recovery_lease.py` and `tests/agent/workflow/test_workflow_state_store.py` stay green, including the `commit=False` rejection test.
- `AC-5` (REQ-001, REQ-005): a mutation check (the helper skips the membership test) makes the vocabulary tests fail for all three tables, and the helper is restored afterwards.

## Tests
- `REQ-005`: run `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py tests/db/test_create_schema.py` first, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/db`.
- `REQ-001`, `REQ-005`: mutation check, make `require_vocabulary()` return without raising and confirm the three per-table rejection tests fail; restore it.
- `REQ-001` to `REQ-004`: `uv run mypy scripts/agent/workflow` and `uv run ruff check scripts/agent/workflow`.
- No test file is modified: the per-table message assertions already exist for all three tables, so the "message unchanged" test the Issue asks for first is already present (checked in Step 3).

## Documentation Impact
N/A: no narrative doc quotes the guard message (`rg "invalid (tasks|attempts|tool_call)" docs` finds nothing; checked in Step 3). The only prose change is the `models.py` comment sentence, which is code (REQ-001). If the message text were ever changed, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` would need a check for quoted wording.

## Assumptions
- Owner default adopted from the Issue: the guard stays a plain `ValueError` and the message stays byte-identical; no dedicated error type. Falsifiable: a caller that catches the guard distinguished from other `ValueError`s would show a need for a typed error; none exists today (the three writers' callers catch `ValueError` only).
- The helper lives in `scripts/agent/workflow/models.py` next to the frozensets, as the Issue's default says; it is public by name (`require_vocabulary`, no leading underscore) because three other modules import it. Falsifiable: an import-cycle or layering failure in `uv run lint-imports` would contradict it; `models.py` imports nothing from the package, so none is expected.
- No new test is required: the existing per-table assertions already pin the message, so the Issue's "write the assertion test first if missing" condition is not triggered. Falsifiable: the mutation check in `Tests` must fail for all three tables; if one table passes under the mutation, a test row must be added.
- Post-freeze overlap finding (Step 8b) on `scripts/agent/workflow/attempt_ops.py`, targeted by the flowrev005, flowrev002 and this plan: judged a sequencing dependency on flowrev002 (recorded as the `Depends on` bullet) and compatible with flowrev005 (it rewrites only the `lease_expires_from()` return and adds an import, while this plan replaces the guard inside `finish_attempt()`; flowrev002 is itself ordered after flowrev005, so the order is already transitive). No conflict; the flowrev001 plan lists `models.py` as a reference only.
- Line numbers are for HEAD `db23b9054`; the flowrev002 and flowrev005 plans may shift them in `attempt_ops.py`, so the implementer locates the guard by symbol (`finish_attempt`), not by line.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | `radon` and `vulture` are not installed on this host, so the complexity and dead-code baseline was not recorded | Baseline grade for the four target files | Run `uv run radon cc` / `vulture` at implementation if installed; `bandit` ran clean (0 issues) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/models.py` | Modify | Medium | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/task_ops.py` | Modify | Low | 1 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/attempt_ops.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/tool_call_state_ops.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |

## Design
- Helper shape: a plain function returning its input so a call site may be an expression statement or an assignment; it carries the same `ValueError` text the three sites produce today, built with `sorted(allowed)` so the order is deterministic and equal to the current message.
- Alternatives rejected: a `Literal`/`StrEnum` vocabulary (changes the DDL-mirroring contract and the frozenset imports in tests), a single generic `update_status()` writer (the tables differ in columns, timestamp type and the `commit=` flag), and a typed error (no caller distinguishes; owner default is `ValueError`).
- Consumer scan (`tools/scan_change_consumers.py --seed TASK_STATUSES`): the frozensets are not changed, so the ADR test citations, `scripts/db/schema_sql.py` comments, `state_store.py` comments and `tests/agent/workflow/test_state_store.py` / `tests/shared/test_mcp_call_state_contract.py` readers are `not affected: vocabularies unchanged`; the three ops modules are target rows.
- Predictable fallout: module size `not affected: all four files stay under 32768 B (largest 12540 B, and it shrinks)`; pinned counts `not affected: no test counts guard lines`; skill size, tool inventory, generated blocks `not affected: no skill, tool or generated reference changes` (`tools/generate_reference_table.py` lists public functions in `scripts/agent/workflow/models.py`; re-run `--check` at implementation to confirm whether the new public function appears in `registry/manifests/agent_api.yaml`, and treat a drift as a fallout amendment).
- Path B (4 target files). Import graph: `models.py` imports only `dataclasses`; the three ops modules already import from it, so no edge is added; `lint-imports` is the check.
- Historical: `models.py` 4 commits and `tool_call_state_ops.py` 7 commits in 30 days, `task_ops.py` 1, `attempt_ops.py` 0 (checked in Step 5). No process or port is involved (operational dependency inspection: not applicable, no MCP server or DB schema change).

## Implementation steps
1. **Phase 1: Add the helper**
   - [ ] Add `require_vocabulary()` after `TOOL_CALL_STATES` and extend the vocabulary comment (REQ-001; `scripts/agent/workflow/models.py`)
2. **Phase 2: Task writer**
   - [ ] Replace the guard in `update_task_status()` and import the helper (REQ-002; `scripts/agent/workflow/task_ops.py`)
3. **Phase 3: Attempt writer**
   - [ ] Replace the guard in `finish_attempt()` and import the helper; locate it by symbol after the flowrev002 move (REQ-003; `scripts/agent/workflow/attempt_ops.py`)
4. **Phase 4: Tool-call writer**
   - [ ] Replace the guard in `finalize_tool_call()` and import the helper; leave `_resolved_target()` unchanged (REQ-004; `scripts/agent/workflow/tool_call_state_ops.py`)
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the tests, mypy, ruff and the mutation check of `Tests`, and the two `rg` checks of AC-2 (REQ-005; `scripts/agent/workflow/models.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/tool_call_state_ops.py`)
   - [ ] Deployment: `scripts/` changed, so hand off to `skills/deploy/SKILL.md` after the change is committed and pushed; deploying is the user's decision (approval gate)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/models.py` | Unit: vocabulary pinning and DDL equality | `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py tests/db/test_create_schema.py` | Pass, tests unmodified |
| `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/tool_call_state_ops.py` | Unit and integration: writers, recovery path | `uv run pytest tests/agent/workflow` then `uv run pytest tests/db` | Pass, including `commit=False` rejection and stale recovery |
| `scripts/agent/workflow/models.py` | Mutation: helper skips the membership test | edit the helper, run `uv run pytest tests/agent/workflow/test_workflow_status_vocabulary.py`, restore | Rejection tests fail for tasks, attempts and tool_call_state |
| `scripts/agent/workflow` | Static | `uv run mypy scripts/agent/workflow`; `uv run ruff check scripts/agent/workflow`; `uv run lint-imports`; `bandit -r scripts/agent/workflow -c pyproject.toml` | No findings |
| `scripts/agent/workflow` | Grep acceptance | the two `rg` commands of AC-2 | One fallback match; `invalid ` only in the helper |
| `scripts/agent/workflow/models.py` | Diff coverage | `rules/toolchain.md` section 7 diff-cover sequence | At or above the threshold in `rules/toolchain.md` section 7 (baseline not recorded here; the changed lines are covered by the existing rejection tests) |

## Risks
- **Risk**: The helper changes the message text subtly (quote style, sort order) and breaks log scanners or the six existing assertions → **Mitigation**: keep the f-string verbatim and run the per-table message tests unmodified (AC-3).
- **Risk**: The flowrev002 move shifts `finish_attempt()` or its imports in `attempt_ops.py` → **Mitigation**: the `Depends on` bullet orders this plan after it, and the implementer locates the guard by symbol.
- **Risk**: A helper placed in `models.py` adds a layering or cycle issue → **Mitigation**: `models.py` imports nothing from the package; run `uv run lint-imports`.
- **Risk**: Replacing the guard in `update_task_status()` alters the recovery transaction (`commit=False`) → **Mitigation**: the helper is called before the UPDATE exactly where the guard was, and `test_commit_false_still_rejects_out_of_vocabulary` plus the stale-recovery tests stay green (AC-4).
- **Risk**: The read-side fallback at `tool_call_state_ops.py:196` is "cleaned up" with the guards and changes recovery classification → **Mitigation**: REQ-004 and AC-2 name it as the one allowed remaining match.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `require_vocabulary()` and the comment sentence in `scripts/agent/workflow/models.py` | Completed | — | 20261218-143403 |  |
| 2 | Use the helper in `update_task_status()` in `scripts/agent/workflow/task_ops.py` | Completed | — | 20261218-143403 |  |
| 3 | Use the helper in `finish_attempt()` in `scripts/agent/workflow/attempt_ops.py` | Completed | — | 20261218-143403 |  |
| 4 | Use the helper in `finalize_tool_call()` in `scripts/agent/workflow/tool_call_state_ops.py` | Completed | — | 20261218-143403 |  |
| 5 | Verification (tests, mypy, ruff, mutation check, rg checks) and deploy hand-off | In Progress | 20261218-143451 | — | Tests, mypy, ruff, mutation check and rg checks are done; deploy hand-off awaits owner confirmation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-192137_01_scripts_agent_workflow_models.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261217-192137_02_scripts_agent_workflow_task_ops.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261217-192137_03_scripts_agent_workflow_attempt_ops.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261217-192137_04_scripts_agent_workflow_tool_call_state_ops.py.md | 4,5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-135103_flowrev003_single-status-write-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-203144
- **Evidence revision**: db23b905449831377cebaae5b075e1ec3c0f16d2
- **Related target files**: `scripts/agent/workflow/models.py`, `scripts/agent/workflow/task_ops.py`, `scripts/agent/workflow/attempt_ops.py`, `scripts/agent/workflow/tool_call_state_ops.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent and Required Changes; `models.py:12-41` | `scripts/agent/workflow/models.py` | 1, 5 | AC-1, AC-2, AC-5 | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/db/test_create_schema.py`; mutation check | Explicit in issue |
| REQ-002 | Issue Background (`task_ops.py:118-121`) and Constraints (`commit=False`) | `scripts/agent/workflow/task_ops.py` | 2, 5 | AC-2, AC-3, AC-4 | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_stale_recovery_lease.py` | Confirmed by repository evidence |
| REQ-003 | Issue Background (`attempt_ops.py:53-62`, verified at lines 54-57) | `scripts/agent/workflow/attempt_ops.py` | 3, 5 | AC-2, AC-3 | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-004 | Issue Background (`tool_call_state_ops.py:113-121`) and Acceptance Criteria (line 196 fallback) | `scripts/agent/workflow/tool_call_state_ops.py` | 4, 5 | AC-2, AC-3 | `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-005 | Issue Constraints and Acceptance Criteria | `scripts/agent/workflow/models.py` | 1, 5 | AC-3, AC-5 | `tests/agent/workflow/test_workflow_status_vocabulary.py`; `uv run pytest tests/agent/workflow` | Explicit in issue |
| REQ-005 | Issue Constraints and Acceptance Criteria | `scripts/agent/workflow/task_ops.py` | 2, 5 | AC-3, AC-4 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |
| REQ-005 | Issue Constraints and Acceptance Criteria | `scripts/agent/workflow/attempt_ops.py` | 3, 5 | AC-3 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |
| REQ-005 | Issue Constraints and Acceptance Criteria | `scripts/agent/workflow/tool_call_state_ops.py` | 4, 5 | AC-2, AC-3 | `tests/agent/workflow/test_workflow_status_vocabulary.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-192137 -->
