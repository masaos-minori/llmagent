## Goal
- Record the four owner decisions that the audit-intent-before-dispatch Plan (`auditsql004`) was blocked on, as approved decisions with date and decider, and update that Plan's Unknowns and dependent rows accordingly. No code, test, or product-doc file changes in this Plan.

## Priority
High

## Scope
- **In-Scope**: Record the approved decisions UNK-01 to UNK-04 on the owning Plan entry (`rules/coding.md` Explicit sign-off gates, preferred channel); change the Plan's dependent rows from `Needs confirmation` to `Verified` where the decision settles them; correct the Plan's rows whose scope the decisions shrink (no persisted schema change, no vocabulary extension); close the `Freeze status` blocker caused by `UNK-01` to `UNK-04`.
- **Out-of-Scope**: Implementing the rename, the intent gate, the replay gate, or the recovery service (Plan `auditsql004` rows own them); the transport and write-outcome field (archived filemcp003); `UNK-05` and `UNK-06` of Plan `auditsql004`; the File write audit policy (companion Issue); any edit to Plan `auditsql003`.
- **Dependencies**: Plan `auditsql002` (the event-store contract) is implemented, so the "frozen first" dependency of the Issue is met. This Plan is the upstream decision record for Plan `auditsql004` and for the assertion rows of Plan `auditsql003`; neither is a prerequisite of this Plan.

## Background
Plan `auditsql004` carries four `Blocking: True` Unknowns that need an owner decision, so it cannot be `Frozen`. The repository owner approved all four on 2026-12-04 in the working session (decider: repository owner; reference: session statement of 2026-12-04, recorded here as the maintainer statement required by `rules/coding.md` Explicit sign-off gates). Approved decisions:
- `UNK-01`: the not-applied outcome is spelled `confirmed_not_applied` (underscore everywhere).
- `UNK-02`: no new write outcome is added; `rejected`, `denied`, `partially_applied`, `applied_postcondition_failed`, and `termination_unconfirmed` are all out; `NO_AUTO_RETRY_OUTCOMES` stays `{outcome_unknown, applied_audit_failed}`, so `applied_postcondition_failed` is not a member.
- `UNK-03`: `aborted` is not added; no persisted `tool_call_state` CHECK member is added.
- `UNK-04`: the write outcome is recorded only in the audit event; `tool_call_state` gets no state and no field for it.
- Follow-up (2026-12-04, same decider and reference): a refused dispatch reuses the existing terminal state `failed`, as the evidence-based recommendation proposed; `reconciliation_required` is not used.

## Problem
Plan `auditsql004` stays `Draft` with rows marked `Needs confirmation`, and its rows still describe a vocabulary extension and a conditional schema change that the decisions remove. Without recording the decisions on the Plan, the implementation procedure documents cannot be generated and an implementer would have to choose the vocabulary.

## Reason for Change
The Plan's dependent rows gate the pipeline: `plan-to-implementation-procedure` stops on a blocking Unknown, and Plan `auditsql003` assertion rows read the outcome vocabulary that this decision fixes.

## Implementation Intent
Edit only the Plan `auditsql004` document: close its four Unknowns with the approval cited, narrow the affected rows, and record the derived refused-dispatch state. Record, not implement. The rename touches `scripts/shared/write_outcome.py`, `tests/shared/test_write_outcome.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` line 118, and `docs/22_mcp/mcp_04_05_git.md` lines 127 and 131, all already target rows of Plan `auditsql004`.

## Requirements
- `REQ-001`: Record the spelling decision (`confirmed_not_applied`) on `UNK-01` of Plan `auditsql004` with date, decider, and reference, and state which sites change: the definition and the pinned assertion at line 25 of `tests/shared/test_write_outcome.py`, line 118 of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, and lines 127 and 131 of `docs/22_mcp/mcp_04_05_git.md`.
- `REQ-002`: Record the membership decision on `UNK-02`: each of the five candidate labels answered out, no outcome added, `NO_AUTO_RETRY_OUTCOMES` unchanged, `applied_postcondition_failed` answered separately as not a member.
- `REQ-003`: Record the state decision on `UNK-03`: no `aborted` member and no persisted schema change, so `rules/persisted-schema-change.md` does not apply; a refused dispatch reuses the existing terminal state `failed`, confirmed by the owner on 2026-12-04 on the strength of the repository evidence (see Design and `UNK-01`).
- `REQ-004`: Record the storage decision on `UNK-04`: the outcome lives only in the audit event, with no `tool_call_state` state or field and no outcome-to-state mapping.
- `REQ-005`: Update the dependent rows and sections of Plan `auditsql004` (Freeze status note, rows whose Validation Status is `Needs confirmation`, Phase notes "Blocked by UNK-xx", the Execution Status blocker entries) to match the decisions, and correct the stale transport-field claim (row 186 `scripts/mcp_servers/dispatch.py`, the Phase 5 and Blocker Log entries that wait for the open transport issue), without reordering the Implementation Target Files table.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | Modify: close `UNK-01` to `UNK-04` with the approved decisions, set the dependent rows to `Verified`, narrow the `scripts/shared/write_outcome.py`, `scripts/agent/workflow/models.py`, `scripts/db/schema_sql.py`, `scripts/shared/mcp_call_state_contract.py`, and `docs/41_db/db_02_architecture_and_schema-schema-reference.md` row descriptions to the decisions, and update the Freeze status note and the blocked Execution Status rows | The Plan is the owning entry for the decision record (`rules/coding.md` Explicit sign-off gates), and its rows still describe options the decisions removed | REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; AC-1, AC-2, AC-3, AC-4, AC-5 | The Plan has `UNK-01` to `UNK-04` at lines 322-325 as `True`, a Draft Freeze status at line 163, and rows with `Needs confirmation` at lines 175, 177, 178, 184, 186, and 202 (checked in Step 3; row 186 is blocked by a stale transport-field claim, not by `UNK-01` to `UNK-04`, see Assumptions) | `tools/check_workitem_structure.py` (structure check of the edited Plan) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/write_outcome.py` | Confirms the three outcomes, the hyphenated value at lines 22 and 27, and the two-member no-auto-retry set | REQ-001, REQ-002 |
| `tests/shared/test_write_outcome.py` | Pins the literal value at line 25 and the exact set at line 34 | REQ-001, REQ-002 |
| `scripts/agent/workflow/models.py` | `TOOL_CALL_STATES` holds nine states, none named `aborted` | REQ-003 |
| `scripts/db/schema_sql.py` | The `tool_call_state.state` CHECK at line 275 stays unchanged | REQ-003 |
| `scripts/agent/tool_runner.py` | Line 121 already finalizes a pre-dispatch failure as `failed` | REQ-003 |
| `scripts/agent/workflow/workflow_engine.py` | Replay directives are built only from `interrupted` rows (lines 193 and 223) | REQ-003 |
| `scripts/shared/mcp_call_state_contract.py` | Maps ledger statuses to states only; no outcome mapping is added | REQ-004 |
| `scripts/audit_store/events.py` | Line 55 derives `WRITE_OUTCOME_VALUES` from `WriteOutcome`, so the rename propagates | REQ-001 |
| `scripts/shared/http_transport.py` | Line 27 derives the same set for transport validation | REQ-001 |
| `scripts/agent/tool_loop_guard.py` | The only `scripts/` consumer of `NO_AUTO_RETRY_OUTCOMES` | REQ-002 |
| `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` | Line 118 quotes the hyphenated value; row 21 of Plan `auditsql004` owns the edit | REQ-001 |
| `docs/22_mcp/mcp_04_05_git.md` | Lines 127 and 131 quote the hyphenated value; Plan `auditsql004` owns the edit | REQ-001 |
| `plans/20261203-092459_auditsql003_audit-emission-migration.md` | Reads the outcome enum from the contract and has no hyphenated literal, so it needs no edit | REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): `UNK-01` of Plan `auditsql004` reads `False`, cites the 2026-12-04 approval, and names the five sites that change.
- AC-2 (REQ-002): `UNK-02` reads `False` and lists each of the five candidate labels as out, with `applied_postcondition_failed` answered separately.
- AC-3 (REQ-003): `UNK-03` reads `False`, states that no CHECK member is added and `rules/persisted-schema-change.md` does not apply, and names `failed` as the reused state with the owner confirmation of 2026-12-04 cited.
- AC-4 (REQ-004): `UNK-04` reads `False` and states the audit-event-only storage; the mapping row no longer extends the state mapping with outcomes.
- AC-5 (REQ-005): no row of Plan `auditsql004` stays `Needs confirmation` because of `UNK-01` to `UNK-04` or the stale transport-field claim, the Implementation Target Files row order is unchanged, and `uv run python tools/check_workitem_structure.py --file plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` reports no new finding.

## Tests
- No code tests (documentation-only Plan). `REQ-001` to `REQ-005` are validated by `tools/check_workitem_structure.py`, `tools/finalize_plan.py` style checks of Plan `auditsql004`, and a read-back of the edited rows.
- Downstream (owned by Plan `auditsql004`): `tests/shared/test_write_outcome.py` keeps the pinned literal (updated to the decided spelling) and the exact two-member set; `tests/agent/test_tool_loop_guard.py` must not regress.

## Documentation Impact
N/A: this Plan edits only a Plan document. The product docs that quote the old spelling (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_04_05_git.md`) are edited by Plan `auditsql004` rows, not here.

## Assumptions
- The 2026-12-04 session statement of the repository owner is the maintainer statement that `rules/coding.md` Explicit sign-off gates requires; the decider is not named, as in ADR-018's Approval Record.
- "No new member" for `UNK-03` means no persisted CHECK member; the reused existing state is `failed`, confirmed by the owner on 2026-12-04 (see `UNK-01` below).
- The persisted databases hold no value equal to the hyphenated outcome (carried from Plan `auditsql004` Assumptions), so the rename needs no data migration.
- Step 3a finding (plan-to-implementation-procedure, 2026-12-04): Plan `auditsql004` row `scripts/mcp_servers/dispatch.py` says `CallToolResponse` has no write-outcome field and waits for the open transport issue, but the field already exists (`scripts/mcp_servers/models.py` line 85, set at `scripts/mcp_servers/dispatch.py` lines 257, 476, and 562; landed by commit `491371c1b`). That row's `Needs confirmation` is stale and its Phase 5 and Blocker Log entries are corrected in the same edit pass; the correction needs no owner decision.
- This Plan's single target is an in-repository Plan document; it is Path A (1 file, no interface, no schema change).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Closed 2026-12-04: the refused-dispatch state reuses the existing terminal state `failed`. The owner approved the evidence-based recommendation (decider: repository owner; reference: session statement of 2026-12-04). Evidence: `scripts/agent/tool_runner.py` line 121 already finalizes a pre-dispatch failure as `failed`, replay directives are built only from `interrupted` rows, and `reconciliation_required` is vocabulary-only until a writer exists (`scripts/agent/workflow/models.py` line 23) | Nothing missing | Closed by the recorded approval; Plan `auditsql004` names `failed` on its `UNK-03` decision row | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | Modify | Low (a Plan document with no code importers; it is read by `plan-to-implementation-procedure` and the plan checkers) | N/A | N/A | not applicable (rsynced) |

## Design
- Decision record location: the Plan entry, the preferred channel of `rules/coding.md` Explicit sign-off gates. The governance approval ledger (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 5) records ADR decision approvals and the active Needs-Confirmation inventory removes resolved items, so no ledger entry or Needs-Confirmation item exists for these four decisions and none is added.
- Consumer scan (rename of `confirmed-not-applied`): literal occurrences outside archived work items are `scripts/shared/write_outcome.py` (lines 22 and 27), `tests/shared/test_write_outcome.py` (line 25), `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (line 118), and `docs/22_mcp/mcp_04_05_git.md` (lines 127 and 131); `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_git_write_postconditions.py`, `tests/mcp_servers/git/test_repository_state.py`, and `tests/agent/test_tool_loop_guard.py` use the constant `CONFIRMED_NOT_APPLIED`, so the value change does not touch them. `scripts/audit_store/events.py` and `scripts/shared/http_transport.py` derive their sets from `WriteOutcome`. The Issue's Target list omitted `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`; it is already row 21 of Plan `auditsql004`, which this Plan reminds to include line 118.
- Effect on Plan `auditsql004`: the rows for `scripts/agent/workflow/models.py` and `scripts/db/schema_sql.py` change to "no change expected, retained to prove the vocabulary is unchanged" or are reduced to verification; the row for `scripts/shared/mcp_call_state_contract.py` no longer adds an outcome mapping. Rows are not removed or reordered, because the Plan is edited in place and its row order stays canonical.
- Rename direction and hazards: only the constant's string value changes; persisted data holds none of the old value, and the Agent loop guard keys on constants, not the literal.
- Predictable fallout check: no code is added, no inventory or tool is changed, and no covered instruction file gains text, so no module-size, pinned-count, or generated-block check is triggered by this Plan.

## Implementation steps
1. **Phase 1: Record the decisions on Plan `auditsql004`**
   - [ ] Close `UNK-01` to `UNK-04` in the Unknowns table with the approval cited, cite the owner confirmation of the `failed` reuse (2026-12-04), and update the Freeze status note, the Assumptions bullet about the spelling, the rows with `Needs confirmation`, the phase notes "Blocked by UNK-xx", and the Execution Status blocker entries, and correct the stale transport-field claim (row 186, Phase 5 note, Blocker Log row 5) in `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` (REQ-001, REQ-002, REQ-003, REQ-004, REQ-005; row 1).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | Structure and traceability check of the edited Plan | `uv run python tools/check_workitem_structure.py --file plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | No new finding |
| `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | Read-back that no `Needs confirmation` remains for `UNK-01` to `UNK-04` and the row order is unchanged | `rg -n "Needs confirmation" plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | No row blocked by the four decisions |

## Risks
- **Risk**: The `failed` reuse could be redirected later → **Mitigation**: Closed by the owner confirmation of 2026-12-04 (`UNK-01`); a later change is a Plan amendment, and the impact stays one string in the `scripts/agent/workflow/models.py` comments and the runner row.
- **Risk**: Editing a Plan whose target table is not yet frozen could be mistaken for reordering a frozen table → **Mitigation**: Row order is kept; rows are narrowed, not moved or removed.
- **Risk**: The rename misses a literal that appears outside the five listed sites → **Mitigation**: The consumer scan (`rg "confirmed-not-applied"`, archived work items excluded) was run in Step 3; Plan `auditsql004` Phase 6 repeats the `rg` as a validation item.
- **Risk**: Open issues and plans (`issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`, `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`) still quote the hyphenated value → **Mitigation**: They are inputs to other cycles and are corrected when those cycles run; the decision is recorded here and on Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Record the decisions on Plan `auditsql004` | Completed | — | 20261204-095611 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-093314_01_plans_20261203-094337_auditsql004_audit-intent-before-dispatch.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261204-072855_auditedec001_write-outcome-vocabulary-decision.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261204-091340
- **Evidence revision**: 4db99c48d4ba08b96c57cef10eff28902ef1fde5
- **Related target files**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (spelling decision); Plan `auditsql004` `UNK-01` | `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | 1 | AC-1 | `tools/check_workitem_structure.py`; `rg` consumer scan (Step 3) | Explicit in issue |
| REQ-002 | Required Changes (membership decision); `scripts/shared/write_outcome.py` lines 33-35 | `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | 1 | AC-2 | `tools/check_workitem_structure.py`; read-back of `UNK-02` | Confirmed by repository evidence |
| REQ-003 | Required Changes (state decision); `scripts/agent/workflow/models.py` lines 24-34, `scripts/agent/tool_runner.py` line 121 | `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | 1 | AC-3 | `tools/check_workitem_structure.py`; read-back of `UNK-03` | Derived from confirmed evidence |
| REQ-004 | Required Changes (storage decision); `scripts/shared/mcp_call_state_contract.py` maps ledger statuses only | `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | 1 | AC-4 | `tools/check_workitem_structure.py`; read-back of `UNK-04` | Confirmed by repository evidence |
| REQ-005 | Required Changes (update Unknowns and dependent rows); Plan `auditsql004` Freeze status note | `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` | 1 | AC-5 | `rg -n "Needs confirmation"` on Plan `auditsql004`; structure check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-093314 -->
