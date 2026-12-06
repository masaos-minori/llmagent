## Goal

Make the turn-entry gate refuse replay for a no-auto-retry outcome.

## Scope
**Release unit**: C replay and recovery gate

Phase 4 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 09): Modify: the replay-directive gate must skip a row whose write outcome is in the no-auto-retry set, so `retry_class` alone cannot authorize a replay.

## Assumptions

- Baseline (2026-12-04): `build_turn_control_message()` lines 183-229, `_build_replay_directives()` lines 231-241, unreplayable condition at line 223.
- The outcome is recorded only in the audit event (UNK-04, closed 2026-12-04), so the gate reads the outcome through the audit path, not through a state member.
- Correction (2026-12-06): the audit path has no read interface, so the gate cannot read the outcome at turn entry. `scripts/audit_store/client.py` is append-only, and the query interface is `NC-004` (open), owned by Plan `auditsql005`. The only injected read the engine has is `CallStateResolver.resolve_state()` (`scripts/agent/workflow/tool_call_state_ops.py` lines 43-51), which returns a state and cannot return an outcome. At HEAD `7df285b9c3aa` the gate at line 223 refuses a replay for `interrupted` rows whose `retry_class` is not `retryable`, and dispatched rows never reach a directive because `classify_stale_pending()` maps them to `outcome_unknown`; that already covers one member of `NO_AUTO_RETRY_OUTCOMES`. The second member, `applied_audit_failed`, needs an owner decision on the outcome source before this row can be implemented.
- Owner decision (2026-12-06): this row enforces `outcome_unknown` only, which the resolver can already return, and adds no audit read path. `applied_audit_failed` remains vocabulary-only for this row, with enforcement deferred to `NC-004` (Plan `auditsql005`). The docs statement in Plan row 27 says the same.

## Design decisions

- The gate builds directives from `interrupted` retryable rows only; the outcome rule has no enforcement point today.

## Alternatives considered

N/A: `retry_class` alone accepting a no-auto-retry row is the state the plan removes.

## Implementation
### Target file
`scripts/agent/workflow/workflow_engine.py`

### Procedure
Skip a row whose write outcome is in the no-auto-retry set when building replay directives.

### Method
Read the no-auto-retry vocabulary through `scripts/shared/write_outcome.py` at the existing unreplayable condition, for `outcome_unknown` only; `applied_audit_failed` has no state representation and is recorded as deferred to `NC-004` (Plan `auditsql005`). No audit read path is added.

### Details
No new state or field is added for the outcome.



## Compatibility considerations

The engine reads the state vocabulary and the shared mapping; behavior change is limited to the directive gate.

## Security considerations

Fail-closed: no automatic retry for a no-auto-retry outcome.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/workflow/test_workflow_engine.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The gate skips a no-auto-retry row and the assertion passes.

## Out of Scope

The stale classification, which Plan row 5 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261206-133558 | Both gates read the set from shared.write_outcome.NO_AUTO_RETRY_OUTCOMES (no literal). The unreplayable-section filter uses set membership instead of the state name; _build_replay_directives() filters through the same vocabulary. The row stores no outcome, so only outcome_unknown is representable and the outcome itself stays in the audit event. |
| 2 | Run the tests named by Related Tests per Validation plan | Completed | — | 20261206-133558 | tests/agent/workflow/test_workflow_engine.py: 2 assertions in TestBuildTurnControlMessage — a retryable row already at outcome_unknown yields no directive and appears only in the unreplayable section; set membership is read through the module so a future member is covered. The store-side gate case is in row 05's file. Correction: 1 test added, test_gate_skips_a_row_in_the_shared_no_auto_retry_set, with 3 assertions (no directive, the unreplayable line, no replay line). Membership is read through the module constant, patched on the engine module only so the store gate keeps its closed membership. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261206-133558 | 13 passed for TestBuildTurnControlMessage, 43 for the file. Fast gates pass for the changed files. Full suite deferred to the release-unit boundary (row 09, unit C). Correction: 12 passed for TestBuildTurnControlMessage, 43 for the file. |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan No docs row in docs/00_index.md maps this procedure's scope. |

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
- **Requirement ID**: REQ-003, REQ-007; AC-4, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/agent/workflow/workflow_engine.py`
