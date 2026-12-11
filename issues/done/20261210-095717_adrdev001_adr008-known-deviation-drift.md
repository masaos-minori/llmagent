# Reconcile the ADR-008 Known Deviations and the security overview with the retention configuration, the audit capacity policy, and the missing SHARED-009 entry

## Priority
Medium

## Summary
Two ADR-008 Known Deviations bullets describe states that the repository no longer has, and both lean on a ledger ID, SHARED-009, that has no entry in the issue and uncertainty inventory. The security overview also says the Audit Writer is "not implemented yet (SHARED-009)". Bring the ledger and the three documents back into agreement through the governed path for Known Deviations, without writing an approval or settling a pending decision.

## Background
- ADR-008 `## Known Deviations` says, for SHARED-005, that "Episodic retention configuration (periods per event type) is not defined" (`docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md:378`). The inventory entry SHARED-005 says the periods and defaults are approved and the keys exist, and that only the recurrence step (NC-013) and the execution cadence (NC-014) are open (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:174-192`). `config/agent.toml:144-149` defines `memory_episodic_retention_periods`, the batch size, the per-cycle bound, the importance threshold, and the recurrence step (Explicit in docs and config).
- For SHARED-006 the same section says `audit.sqlite` has no capacity policy "because no process opens it (SHARED-009)" (`...adr_02_05_008...md:379`). The Audit Writer opens it and carries its own capacity model: `scripts/audit_store/capacity.py` classifies readings into the shared levels, and `scripts/audit_store/writer_server.py` builds thresholds from `WriterConfig` (`thresholds_from_config`) and samples them; `docs/41_db/db_10_audit_store.md:186` documents the classification (Explicit in code and docs). The inventory entry SHARED-006 is titled for "the five non-EventBus stores" and does not mention the audit store (Explicit in docs).
- SHARED-009 has no entry: Part 1 of the inventory holds SHARED-003 to SHARED-006 only (`rg "^#### SHARED-"` in `governance_03_issue-and-uncertainty-management.md`). The ID is cited in ADR-008 (`:379`), in `docs/91_security/security_01_architecture-and-trust-boundaries.md:125` ("the Writer process is not implemented yet (SHARED-009)"), and in comments of `tests/conftest.py`, `tests/integration/test_audit_emission_migration.py`, `tests/integration/test_shell_audit_correlation.py`, `tests/agent/test_mcp_call_recovery.py`, `tests/audit_store/test_client.py`, and `tests/agent/test_agent_factory.py` (Operationally observed, `rg SHARED-009`).
- The Writer is implemented (`scripts/audit_store/writer_main.py`, `writer_server.py`; launched by `deploy/start_agent.sh`), so the security overview sentence is stale for the same reason as the ADR statements in `issues/20261210-093032_adrstat001_audit-writer-status-drift.md` (Explicit in code).
- `uv run python -m tools.check_known_deviation_sync` exits 0 at HEAD although a cited ID has no entry; the documented rule treats a dangling ID outside an ADR's Known Deviations as an Error (`docs/00_governance/governance_04_documentation-checks.md`, GV-022) (Operationally observed; the cause is not traced).
- The Known Deviations section and the Approval section are protected: `tools/check_adr_preservation.py` reports a changed `## Known Deviations` as an ERROR, and a Known Issue bullet is removed or reworded only through the owner-approved route recorded in the inventory.

## Problem
A reader of ADR-008 learns that retention periods are undefined and that the audit store cannot have a capacity policy, both untrue, and follows a reference to an inventory entry that does not exist. The checker that is meant to catch dangling and stale references reports success.

## Reason for Change
The inventory and the ADR Known Deviations are the place where open work is tracked, and they drive what an implementer treats as undecided. A wrong "not defined" can send someone to design configuration that exists. The statements mislead understanding but do not fail anything, which keeps this Medium.

## Implementation Intent
Update the ledger and the three documents so each states the current state: the retention periods are approved and configured with only NC-013 and NC-014 open, the audit store has its own capacity model owned by the Writer, and the Writer is implemented. Decide whether SHARED-009 is a resolved entry to be recorded as resolved or a stale reference to remove, and apply that once. Make the changes through the governed route for Known Deviations and keep every pending decision pending.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `docs/91_security/security_01_architecture-and-trust-boundaries.md`

## Required Changes
- Rewrite the SHARED-005 and SHARED-006 Known Deviations bullets so they match the inventory entries and the code, citing only IDs that exist.
- Resolve SHARED-009: remove the citation or record the entry's resolution, and update the inventory entry SHARED-006 if the audit store's capacity policy is part of it.
- Correct the security overview sentence about the Writer and keep its statement about retention and rotation only if it still holds.
- Run the Known Deviation sync check and find out why it did not report the dangling ID; list the cause without changing the checker in this issue.

## Constraints
- The owner's approval is required before a Known Deviations bullet changes; an implementer MUST NOT write or infer an approval, and a pending item (NC-013, NC-014, AAL-044) stays pending.
- `tools/check_adr_preservation.py` reports no ERROR other than the intended, approved change to `## Known Deviations`; `## Approval`, invariants, and decisions are unchanged.
- ADR-008 is at 68132 bytes against a recorded ceiling of 66597; the edit must not add bytes (`issues/20261210-094739_ci004_governance-docs-content-failures.md` owns that finding).
- `docs/` text is English and follows `skills/DESIGN.md` Docs content policy; no code or config inventory is added.

## Acceptance Criteria
- No document states that the retention periods are undefined or that no process opens `audit.sqlite`.
- Every `SHARED-NNN` cited under `docs/` has an inventory entry, or the citation is removed.
- The three documents agree with `config/agent.toml`, `scripts/audit_store/`, and the inventory entries.
- `uv run python -m tools.check_known_deviation_sync`, `check_adr_preservation.py`, `check_adr_reference.py`, `check_adr_structure.py`, and `check_docs_content_policy.py --strict` report no new finding.
- The ADR-008 byte size does not increase.

## Testing Expectations
- Documentation checks only (no behavior change): the checkers above plus `uv run python tools/run_validation_gates.py`, with commands and exit codes recorded.
- Manual comparison of each rewritten statement with `config/agent.toml` and `scripts/audit_store/capacity.py`.

## Documentation Impact
The three documents above change, stating current state and the open decisions only. No new inventory of keys or functions is added.

## Out of Scope
- ADR-001, ADR-012, and ADR-018 status text (`issues/20261210-093032_adrstat001_audit-writer-status-drift.md`) and the ADR Index INV-20/21/22 cells (the memory documentation gate Plan, archived, with its procedures under `implementations/20261210-085517_*`).
- The comments in test files that cite SHARED-009 (listed for a follow-up once the ID is resolved).
- The ADR-008 size ceiling decision (`issues/20261210-094739_ci004_governance-docs-content-failures.md`).
- Deciding NC-013, NC-014, or any capacity threshold.

## Dependencies
- Coordinate with `issues/20261210-093032_adrstat001_audit-writer-status-drift.md` (both state the Writer is implemented): keep wording identical and edit different passages.
- Coordinate with `issues/20261210-094739_ci004_governance-docs-content-failures.md`: both edit ADR-008 or its size gate; apply the size-neutral rule above and re-measure after either lands.
- Re-verify the line numbers against current source before editing.

## Unresolved Questions
- What SHARED-009 was meant to track and whether it was resolved by the Writer implementation (`不明`; no entry or history in the inventory).
- Why the Known Deviation sync check passes with a dangling ID in `docs/91_security/` (`Needs confirmation`; not traced).
- Whether the audit store's capacity policy belongs in SHARED-006 or in its own entry (`不明`).
- Whether the security overview's "no application-level retention" sentence is still accurate after the audit maintenance surface was added (`Needs confirmation`).

## AI Implementation Instruction
Edit only the three documents and only the statements named above. Do not write an approval, settle a pending decision, or change an invariant, decision, or approval section. Verify each rewritten claim against the code and config before writing it. Do not let the ADR-008 byte size grow. Run the checkers and report commands and exit codes; stop and report if the owner's approval is missing for a Known Deviations change.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261210-095717
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`
