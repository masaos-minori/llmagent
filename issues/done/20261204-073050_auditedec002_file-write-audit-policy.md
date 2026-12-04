# Record the File write dedicated-audit policy decision

## Priority
Medium

## Summary
Record the open owner decision on the File write dedicated audit log: whether the append is mandatory
audit evidence or best-effort supplemental observability. The decision decides whether
`scripts/mcp_servers/file/write_service.py` may report success when the append fails. The output is a
recorded decision; implementation stays with Plan `auditsql003`'s rows.

## Background
Filed from `plans/20261203-092459_auditsql003_audit-emission-migration.md` Unknown `UNK-02`
(`Blocking: True`). The decision was named by `issues/done/20261130-093457_filemcp005_audit-docs-write-policy.md`
(archived) but no approval exists there, so the decision is still open and the plan cannot be `Frozen`.
Evidence re-measured 2026-12-04 against current source:
- `Confirmed by repository evidence`: `scripts/mcp_servers/file/write_service.py`
  `_write_audit_log()` (line 134) states that writing errors are logged but never propagated, so the
  current dedicated-file behavior is best-effort.
- `Confirmed by repository evidence`: `scripts/mcp_servers/file/delete_service.py`
  `_write_audit_log()` (line 91) writes an intent record before the destructive call with
  `fail_closed=True` (lines 163-165) and reports `APPLIED_AUDIT_FAILED` when the completion record
  cannot be written (lines 176-184).
- `Confirmed by repository evidence`: ADR-018 (`Accepted`) fixes part of the question. INV-04 refuses an
  audit-required request that cannot be committed, and INV-06 forbids a second destination for audit
  evidence, so only the classification of the dedicated file as non-evidence observability is still open.
- `Confirmed by repository evidence` (re-verified 2026-12-04, adversarial pass): the cited lines still
  match current source; `tests/mcp_servers/file/test_file_server_audit_records.py`,
  `test_delete_service.py` and `test_call_tool_validation.py` exist. Plan `auditsql002` is implemented
  (commit `997f7967f`), so the "must be frozen first" dependency is met.
- `Needs confirmation`: the per-server decisions recorded 2026-11-27 in
  `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` apply to the legacy JSON-lines path and are
  superseded for a consumer once it writes through the client; they are not amended by the ADR.

## Problem
The policy is an undocumented design choice with an operational consequence: an applied write may have
no dedicated record when the append fails. The delete side already fails closed while the write side
does not, so the two file services report success under different audit conditions, and the plan's
consumer rows cannot be executed or frozen before the classification is recorded.

## Reason for Change
Plan `auditsql003` is `Draft` solely because of this open decision; its `UNK-01` and `UNK-03` are closed
by ADR-018's Approval Record. The plan's Phase 2 release unit is gated on this decision, and the
governance entry `NC-004` records that no `audit.sqlite` code path exists yet, so the classification
must be recorded before the emission-migration rows that assert failure behavior can be validated.

## Implementation Intent
Record one decision against the owning plan entry: mandatory evidence, or supplemental observability.
If mandatory, the dedicated file becomes a client append under the fail-closed policy, and the write
service cannot report success on a failed append. If supplemental, the best-effort behavior is
documented as observability, the conflicting production requirement is removed, and the write service's
success report on a failed append stays legal. In both cases no audit-failure path may turn an applied
write into an automatically retryable failure, consistent with `NO_AUTO_RETRY_OUTCOMES`.

## Target Files or Areas
- `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py`
  (only if the decision changes behavior; the decision itself is recorded, not implemented here)
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
- `docs/91_security/security_02_high-risk-tool-common-policy.md`
- `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (`NC-004`, decision record)

## Required Changes
- Record the owner decision on the File write dedicated-audit policy with date and decider, against
  `plans/20261203-092459_auditsql003_audit-emission-migration.md` `UNK-02`.
- State the resulting classification of the dedicated file: audit evidence, or non-evidence
  observability under the Fallback Policy and INV-06.
- Record the health and readiness impact of a dedicated-file failure, if any.
- Update the plan's `UNK-02` row from `True` to `False` once the decision is recorded, and update the
  `NC-004` entry's evidence and delegated reference (the query interface stays owned by Plan
  `auditsql005`).

## Constraints
- The decision belongs to the owner; an implementer MUST NOT invent an approval or choose the policy.
- No audit-failure path may cause an unsafe automatic retry (`NO_AUTO_RETRY_OUTCOMES`, enforced at the
  loop-guard decision point).
- INV-04 and INV-06 of ADR-018 are accepted and cannot be restated or narrowed by this decision; only
  the classification is open.
- The frozen `Implementation Target Files` table of Plan `auditsql003` cannot be reordered.
- Documentation changes must follow `skills/DESIGN.md` Docs content policy.

## Acceptance Criteria
- The decision is recorded in the governance approval ledger or against the plan entry, with date and
  decider, and states mandatory or supplemental.
- The recorded decision states whether `scripts/mcp_servers/file/write_service.py` may report success
  when the append fails.
- The classification of the dedicated file as evidence or observability is stated, consistent with
  INV-06.
- `UNK-02` reads `False` and Plan `auditsql003` can be `Frozen` after the decision.
- `NC-004` stays open for the query interface owned by Plan `auditsql005` and is not closed by this
  decision.

## Testing Expectations
- Not required for the decision itself; no code changes in this issue.
- After the decision, the implementation rows keep the existing dedicated-file tests green
  (`tests/mcp_servers/file/test_file_server_audit_records.py`, `tests/mcp_servers/file/test_delete_service.py`,
  `tests/mcp_servers/file/test_call_tool_validation.py`), and a mandatory classification requires a new
  test for the failed-append failure behavior.

## Documentation Impact
- The decision record goes to the governance approval ledger or the owning plan entry, per
  `rules/coding.md` Explicit sign-off gates.
- The audit docs record the three-layer model classification and the failure behavior for the
  dedicated file; Needs Confirmation items stay in the governance ledger until the decision.
- `NC-004`'s evidence is updated, its delegated reference to the query interface is kept, and no other
  documentation content changes in this issue.

## Out of Scope
- Implementing the client append, the emission migration, or the fail-closed wiring — Plan `auditsql003`
  owns those rows.
- The audit query interface, owned by Plan `auditsql005` (`NC-004` remains open for it).
- The write-outcome vocabulary decisions, owned by the companion issue
  `issues/20261204-072855_auditedec001_write-outcome-vocabulary-decision.md`.
- The legacy JSON-lines removal, owned by Plan `auditsql006`.

## Dependencies
- `plans/20261203-092459_auditsql003_audit-emission-migration.md` — this issue serves its `UNK-02`;
  the plan is the consumer of the decision.
- `issues/done/20261130-093457_filemcp005_audit-docs-write-policy.md` — named the decision but recorded
  no approval; this issue records the decision only, and must be re-verified against current source if
  the archived issue's other documentation claims are reopened.
- `docs/10_adr/adr_02_01_018_platform-audit-writer-process-boundary.md` (`Accepted`) — fixes INV-04 and
  INV-06; this decision applies inside those boundaries, it cannot narrow them.
- `plans/20261203-072812_auditsql002_audit-event-store-contract.md` — must be frozen first.
- Freeze order: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` vocabulary
  decisions are upstream of Plan `auditsql003` assertion rows, so the companion issue is decided first.

## Unresolved Questions
- `不明` UNK-02 (Plan `auditsql003`): mandatory audit evidence or best-effort supplemental
  observability — no recorded approval.
- `不明`: whether the pre-production fail-open checklist conflicts with a best-effort write audit.
- `不明`: the health and readiness impact of a dedicated-file failure, if any.

## AI Implementation Instruction
Do not choose the policy. Record the owner's decision only, with date and decider, then update the
Unknown row and the `NC-004` entry's evidence. Do not touch code, tests, or the frozen target table. If
the decision is missing, stop and report `UNK-02` still has no approval rather than guessing. Keep the
governance entry open for the query interface owned by Plan `auditsql005`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261204-073050
- **Related target files**: `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py`, `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
