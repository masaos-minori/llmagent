# Decide the write-outcome vocabulary for the intent-before-dispatch plan

## Priority
High

## Summary
Record the four owner decisions that Plan `auditsql004` cannot make on its own: the spelling of the
not-applied outcome, which candidate labels become write outcomes and join the no-auto-retry set,
whether a refused dispatch adds a persisted state member, and how write outcomes are stored in
`tool_call_state`. The output is a recorded decision; implementation stays with the plan's rows.

## Background
Filed from `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` Unknowns
`UNK-01`–`UNK-04`, all `Blocking: True`. The plan is `Draft` because none of these decisions has a
recorded owner approval; `rules/coding.md` Explicit sign-off gates require the owner, not the
implementer, to make them. Evidence re-measured 2026-12-04 against current source:
- `Confirmed by repository evidence`: `scripts/shared/write_outcome.py` defines three outcomes
  (`outcome_unknown`, `applied_audit_failed`, `confirmed-not-applied`, lines 21-27) and
  `NO_AUTO_RETRY_OUTCOMES` as a two-member set (lines 33-35).
- `Confirmed by repository evidence`: the set has one `scripts/` consumer,
  `scripts/agent/tool_loop_guard.py` (import line 26, `record_no_auto_retry()` line 330, decision
  check line 483); the replay-directive gate and the recovery service do not consult it.
  `tests/shared/test_write_outcome.py` pins the literal value at line 25 and the exact set at line 34.
- `Confirmed by repository evidence`: the `tool_call_state.state` CHECK
  (`scripts/db/schema_sql.py` line 275) and `TOOL_CALL_STATES` (`scripts/agent/workflow/models.py`
  lines 24-34) hold nine states, none named `aborted`.
- `Confirmed by repository evidence`: `scripts/shared/mcp_call_state_contract.py` maps ledger
  statuses, not write outcomes; no outcome-to-state mapping exists.
- `Confirmed by repository evidence` (re-verified 2026-12-04, adversarial pass): Plan `auditsql002` is
  implemented (commit `997f7967f`, `scripts/audit_store/`), so the "must be frozen first" dependency is
  met. `scripts/audit_store/events.py` line 55 derives `WRITE_OUTCOME_VALUES` from
  `get_args(WriteOutcome)` and `scripts/shared/http_transport.py` line 27 does the same, so a spelling
  rename or a new outcome propagates to both without a separate edit, and the closed vocabulary is no
  longer only a contract: an event with an outcome outside it is rejected (`events.py` line 199).
- `Needs confirmation`: the plan's statement that the source issue recommends underscore spelling
  everywhere is a recommendation, not a recorded approval.

## Problem
Four vocabulary questions block the freeze of Plan `auditsql004`, and one of them (`UNK-01` spelling,
`UNK-02` membership) is upstream of the assertion rows of Plan `auditsql003`, so the two plans cannot
be sequenced or executed until the decisions exist.

## Reason for Change
The plans list these items as owner decisions and their dependent rows stay `Needs confirmation`.
Without a recorded decision the plans cannot move to `Frozen`, the implementation procedure documents
cannot be generated for the affected rows, and an implementer would be forced to invent a vocabulary
choice that the governance rules reserve to the owner.

## Implementation Intent
Resolve each question as a recorded decision against the owning plan entry, in the order the plan
needs them: the spelling first (it changes a pinned test assertion and two doc quotes), then the
outcome membership, then the persisted state vocabulary, then the storage mapping. Keep each decision
narrow: a decision that renames the value propagates through the constant and the pinned test; a
decision that adds a persisted CHECK member activates `rules/persisted-schema-change.md` including
the fingerprint mismatch and archive-and-recreate path for existing databases. Prefer not adding a
state member when an existing terminal state can carry the refused-dispatch case, and prefer recording
the outcome in the audit event when `tool_call_state` has no field for it.

## Target Files or Areas
- `scripts/shared/write_outcome.py` (value definition and no-auto-retry set)
- `scripts/shared/mcp_call_state_contract.py` (the single authoritative mapping)
- `scripts/agent/workflow/models.py` (`TOOL_CALL_STATES`)
- `scripts/db/schema_sql.py` (`tool_call_state` CHECK)
- `tests/shared/test_write_outcome.py` (pins the literal value and the exact set)
- `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py`
- `docs/22_mcp/mcp_04_05_git.md` (quotes the hyphenated value, lines 127 and 131)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (decision record)

## Required Changes
- Record the owner decision on the spelling of the not-applied outcome (keep `confirmed-not-applied`
  or rename to `confirmed_not_applied`), and note whether the pinned test assertion and the two doc
  quotes change.
- Record which of `rejected`, `denied`, `partially_applied`, `applied_postcondition_failed`,
  `termination_unconfirmed` become write outcomes, and which join `NO_AUTO_RETRY_OUTCOMES`; confirm
  `applied_postcondition_failed` membership separately.
- Record whether a refused dispatch uses an existing terminal state (`failed` or
  `reconciliation_required`) or adds `aborted` to the persisted CHECK.
- Record how `applied_audit_failed` and the not-applied outcome are stored in `tool_call_state`: as a
  state, as a separate value, or only in the audit event.
- Update the plan's `UNK-01`–`UNK-04` rows and the dependent rows from `Needs confirmation` to
  `Verified` once each decision is recorded.

## Constraints
- The decision belongs to the owner; an implementer MUST NOT invent an approval or choose the
  vocabulary (`rules/coding.md` Explicit sign-off gates).
- Adding a `tool_call_state` CHECK member is a persisted schema change and follows
  `rules/persisted-schema-change.md`, including the fingerprint mismatch path for existing databases.
- No outcome decision may make an applied write automatically retryable; the no-auto-retry rule
  enforced at `scripts/agent/tool_loop_guard.py` must not regress when membership changes.
- The frozen `Implementation Target Files` tables of the two plans cannot be reordered; the decisions
  apply to existing rows only.

## Acceptance Criteria
- Each of the four decisions is recorded in the governance approval ledger or against the owning plan
  entry, with date and decider.
- The recorded spelling decision states whether the definition, the pinned test assertion
  (`tests/shared/test_write_outcome.py` line 25), and `docs/22_mcp/mcp_04_05_git.md` lines 127 and 131
  change or stay.
- The membership decision lists each of the five candidate labels with an explicit in/out answer, and
  `applied_postcondition_failed` is answered separately for the no-auto-retry set.
- The state decision names the chosen terminal state or records the new member and the schema-change
  path.
- The storage decision names one of the three storage shapes.
- After the decisions are recorded, `UNK-01`–`UNK-04` read `False` and Plan `auditsql004` can be
  `Frozen`.

## Testing Expectations
- Not required for the decision itself; no code changes in this issue.
- After the decision, the implementation rows must keep `tests/shared/test_write_outcome.py` green,
  including the pinned literal value and the exact set assertion, and the guard tests in
  `tests/agent/test_tool_loop_guard.py` must not regress.
- If a new `tool_call_state` member is decided, `tests/agent/workflow/test_workflow_status_vocabulary.py`
  and `tests/agent/workflow/test_workflow_state_store.py` must be extended to cover it.

## Documentation Impact
- The decision record goes to the governance approval ledger (`SHARED-009` area) or the owning plan
  entry, per `rules/coding.md` Explicit sign-off gates.
- `docs/22_mcp/mcp_04_05_git.md` lines 127 and 131 quote the hyphenated value; only the spelling
  decision can change them. No other documentation content changes in this issue.
- The plan's Unknowns table and the dependent rows' Validation Status change from `Needs confirmation`
  to `Verified`.

## Out of Scope
- Implementing the vocabulary in code, the intent gate, the replay gate, or the recovery service —
  Plan `auditsql004` owns those rows.
- The transport and the single write-outcome field, owned by the archived issue
  `issues/done/20261130-093455_filemcp003_applied-audit-failed-outcome.md`.
- The `UNK-05` replay-event decision (already a recorded plan decision) and `UNK-06` reconciliation
  details (Needs Confirmation items in the governance doc).
- The File write audit policy decision, owned by the companion issue filed alongside this one.

## Dependencies
- `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` — this issue serves its
  `UNK-01`–`UNK-04`; the plan is the consumer of the decisions.
- `plans/20261203-072812_auditsql002_audit-event-store-contract.md` — must be frozen first; the closed
  outcome vocabulary and the event name space are its contract, so the outcome additions here must be
  confirmed against the contract owner.
- `issues/done/20261130-093455_filemcp003_applied-audit-failed-outcome.md` — landed; it added the
  single write-outcome field this decision reuses and the guard enforcement at the decision point.
- Freeze order: this issue's decisions are upstream of `plans/20261203-092459_auditsql003_audit-emission-migration.md`
  assertion rows, so decide here before freezing that plan.

## Unresolved Questions
- Resolved 2026-12-04 (owner approval in session; recorded by `plans/20261204-091340_auditedec001_write-outcome-vocabulary-decision.md`): UNK-01 rename to `confirmed_not_applied`; UNK-02 no new outcome, `NO_AUTO_RETRY_OUTCOMES` unchanged; UNK-03 no `aborted` member; UNK-04 outcome only in the audit event.
- Open, non-blocking: the owner approved only "no new member"; the reuse of `failed` for a refused dispatch is derived from evidence and awaits confirmation.

## AI Implementation Instruction
Do not choose the vocabulary. Record the owner's decision only, with date and decider, then update the
Unknowns rows and the dependent rows' Validation Status. Do not touch code, tests, or the frozen
target tables. If any decision is missing, stop and report which `UNK` id still has no approval rather
than guessing. Keep `tests/shared/test_write_outcome.py` assertions consistent with the recorded
spelling and membership; do not weaken the pinned literal-value assertion.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-072855
- **Related target files**: `scripts/shared/write_outcome.py`, `scripts/shared/mcp_call_state_contract.py`, `scripts/agent/workflow/models.py`, `scripts/db/schema_sql.py`, `tests/shared/test_write_outcome.py`, `tests/agent/workflow/test_workflow_status_vocabulary.py`, `tests/agent/workflow/test_workflow_state_store.py`, `docs/22_mcp/mcp_04_05_git.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
