# Correct ADR-001 INV-11 so it matches the audit event's task_id and turn_id semantics

## Priority
High

## Summary
ADR-001 INV-11 says the `tool_approval` audit event carries the turn ID in its `task_id` field. The emitter and its test do the opposite: `turn_id` holds the turn and `task_id` holds the workflow task. Bring INV-11 and its verification row in line with the implemented, tested contract, with the owner approval that amending an accepted invariant requires.

## Background
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` INV-11 states that every tool-level approval decision is recorded as a `tool_approval` event with the `workflow_id` and "a `task_id` field that holds the turn ID". The invariant verification row repeats "the turn ID in `task_id`" and cites `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` (Explicit in docs).
- The cited test asserts the reverse: `event.turn_id` equals the turn id and `event.task_id` equals the workflow task id, with a comment naming `mcpai007` REQ-004 and REQ-007 (Explicit in code and test, `tests/agent/test_tool_audit.py`).
- The emitter in `scripts/agent/tool_audit.py` builds the common event fields with `turn_id` from the current turn and `task_id` from the workflow task, and its approval audit function documents that `task_id` is the workflow task and `turn_id` is always the turn id (Explicit in code).
- The same ADR already says, in its implementation notes, that the INV-11 content rule "stays as stated here", so the status edit made by `issues/done/20261210-093032_adrstat001_audit-writer-status-drift.md` deliberately left the field wording alone (Explicit in docs).
- Re-verified against the current checkout on 2026-12-19; the claim comes from the consolidated notes in `memo-issue.md` (ADR-CLEAN-02) and is narrowed here to the part that still holds. The other part of that note, "not implemented" wording in ADR-018 and ADR-008, no longer appears in `docs/10_adr/` (Operationally observed by search).

## Problem
An implementer or reviewer who follows INV-11 would write the turn id into `task_id`, which breaks correlation between audit events (workflow task versus turn) and contradicts the test that the same invariant cites as its evidence. The ADR checkers do not detect it.

## Reason for Change
The invariant is accepted and binding text, and its verification row cites a test that proves the opposite. The mismatch can lead an implementer to take a wrong audit-correlation action, which Phase 7 treats as a critical documentation and code mismatch. Nothing fails today, so the change is not time-critical beyond that risk.

## Implementation Intent
Correct the field semantics in INV-11, Decision Detail 10 if it repeats them, and the verification row, so they say `turn_id` carries the turn and `task_id` carries the workflow task. Express the rule by field meaning, not by code location. Because INV-11 is an Accepted invariant, record the owner's approval of the wording change in the form the ADR governance requires before editing. Do not change the emitter or persisted audit data.

## Target Files or Areas
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
- `docs/10_adr/adr_01_index.md` (the INV-11 row restates the turn-ID wording)
- `docs/41_db/db_10_audit_store.md` (only to confirm the field meanings it states)
- `tests/agent/test_tool_audit.py` (read-only evidence)
- `scripts/agent/tool_audit.py` (read-only evidence)

## Required Changes
- Confirm once more that the emitter, the audit event schema, and `db_10_audit_store.md` agree on the meaning of `task_id` and `turn_id`; record any disagreement as an open question instead of editing code.
- Obtain and record owner approval for the INV-11 wording change.
- Edit INV-11, the verification-matrix row, Decision Detail 10 (it repeats the wording), and the INV-11 row of `docs/10_adr/adr_01_index.md` to the confirmed meanings, keeping the invariant's intent (every approval decision is audited with workflow linkage). If the index row is generated, change its source and regenerate; do not hand-edit a guarded block.
- Search `docs/` once for the phrase "turn ID in `task_id`" or equivalent and list each hit as fixed or intentionally kept.

## Constraints
- MUST NOT rewrite or rename persisted audit fields, and MUST NOT change emitter behavior in this issue; an emitter change needs its own proven mismatch.
- MUST NOT weaken the audit requirement: approval decisions stay mandatory audit events.
- ADR preservation: Approval Records, Alternatives Considered, and Known Deviations stay unchanged (`tools/check_adr_preservation.py` reports no ERROR).

## Acceptance Criteria
- INV-11, its verification row, Decision Detail 10, and the ADR index INV-11 row state `turn_id` as the turn and `task_id` as the workflow task, consistent with `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` and `docs/41_db/db_10_audit_store.md`.
- An approval record for the amendment exists, or the issue ends `Blocked` with the missing approval named.
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py`, and `tools/run_validation_gates.py` report no ERROR for the changed files.
- `uv run pytest tests/agent/test_tool_audit.py` passes unchanged.

## Testing Expectations
Documentation change only; no new test is expected. Run `tests/agent/test_tool_audit.py` as read-only confirmation that the cited evidence still holds, and run the ADR checkers named above.

## Documentation Impact
Yes. ADR-001 INV-11, its verification row, Decision Detail 10, the ADR index INV-11 row, and any other repeated statement of the field meanings. State intent and field meaning only; no event schema table or code location is copied (`skills/DESIGN.md` Avoid implementation-reference duplication).

## Out of Scope
- Changing `scripts/agent/tool_audit.py`, audit event DTOs, or stored audit evidence.
- ADR-018 and ADR-008 status wording (already corrected by the archived `adrstat001`).
- Other ADR cleanup.

## Dependencies
N/A: none. The approval gate for ADR-003 in `issues/20261219-092847_adrclean001_adr003-pending-approvals.md` is independent: it covers different decisions.

## Unresolved Questions
- Does the owner approve the INV-11 wording change? (不明: no approval evidence exists.)
- Does any other document, such as an operations runbook, repeat the "turn ID in task_id" wording? (Needs confirmation by the one-time `docs/` search in Required Changes.)

## AI Implementation Instruction
Edit only INV-11 and its restatements. If the schema or `db_10_audit_store.md` disagrees with the emitter, stop and report the disagreement rather than choosing one. Do not edit code. Do not claim the amendment is approved without a recorded owner statement.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-092848
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/41_db/db_10_audit_store.md`, `tests/agent/test_tool_audit.py`, `scripts/agent/tool_audit.py`
