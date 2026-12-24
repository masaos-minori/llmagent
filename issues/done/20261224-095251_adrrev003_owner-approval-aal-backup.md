# Resolve pending ADR approvals AAL-021, AAL-022, AAL-023, AAL-044 and fix the backup-method cells

## Priority
Medium

## Summary
Four pending approval ledger entries leave ADR-003 Decision Details 15 to 17 and four ADR-008 `audit.sqlite` recovery cells formally unapproved although the implementation and tests match. Obtain the owner's decision, and correct the rag/session/workflow backup-method cells that disagree with the implementation.

## Background
- ADR-003 Decision Details 15 (drift aborts startup), 16 (posture-rejected server excluded from RuntimeToolRegistry), 17 (dynamic health hints are advisory) are pending via AAL-021/022/023. They mostly restate approved decisions (ADR-004 INV-02 and FAILED posture; ADR-003 Decisions 11/12). `scripts/agent/services/mcp_tool_discovery.py` makes drift, write-classification drift, and duplicate tool names FATAL; `uv run pytest tests/agent/test_startup_severity_classification.py tests/agent/test_mcp_health_posture.py` passed 85 tests in this review.
- ADR-008 AAL-044 covers four `audit.sqlite` Recovery Policy Matrix cells (recovery source, manual restore, backup method, physical integrity verification). They match `scripts/audit_store/maintenance_backup.py`, `maintenance_restore.py`, and `tests/audit_store/test_maintenance_backup.py` / `test_maintenance_restore.py`.
- Separate defect: the rag/session/workflow cells say "regular file copy via `rotate_all_dbs()`", but `scripts/db/rotation.py` `archive_db_file` uses the SQLite online backup API (`src.backup(dst)`) and `_verify_archive`.
- Adversarial verification result: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 5 already states that AAL-021, AAL-022, and AAL-023 are blocked because the owner decision was requested on 2026-12-19 and not given; the ledger removes an entry once the approval is recorded in the ADR's `### Approval Record` in the minimal form of the ADR Acceptance Evidence Standard (`governance_01`), or the pending change is reverted.
- The backup-method statement appears in more than the matrix cells: ADR-008 states "Backups are periodic file copies (`rotate_all_dbs()`), not continuously verified Snapshots" (Background list, near line 69) and the Backup method row of the Recovery Policy Matrix (near line 98). `scripts/db/rotation.py` `archive_db_file` documents "a WAL-consistent, verified backup" made with the SQLite online backup API followed by `_verify_archive`.
- Dependents that cite ADR-003 Decision 17 without a pending note: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` and `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`. Adding temporary pending notes there is rejected as churn (they would be removed at approval); the index row already carries the pending marker.
- Governance: an implementer must not write approval text or ledger entries; the owner states approver, date, and reference (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 5).

## Problem
Pending items block the "Accepted" state of two ADRs and leave dependents (ADR-004 Decision 23, ADR-014, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`, `docs/23_agent/agent_06_01_tool-execution-and-approval-execution.md`, index INV-04 row) ambiguous. The backup-method cells state something the code does not do.

## Reason for Change
Approvals that match the implementation should be closed rather than left pending indefinitely, and a decision text that misdescribes the backup method can mislead a restore procedure.

## Implementation Intent
This issue is mostly an owner decision. After the owner decides, an implementer applies only the mechanical edits: remove the pending bullets and ledger entries once an owner-written approval record exists, and amend the backup-method cells through the pending-amendment form (the cells are decision text).

## Target Files or Areas
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` (Approval Record, Decision Details 15 to 17)
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` (AAL-044 bullet, Recovery Policy Matrix cells)
- `docs/10_adr/adr_01_index.md`, `config/adr_authority.toml` and generated authority blocks if affected
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (ledger, only if an entry must change)

## Required Changes
- Owner: approve or reject each of AAL-021, AAL-022, AAL-023, AAL-044 and provide approver (role), date, and reference.
- On approval: record it under `### Approval Record`, remove the pending bullets and ledger entries, and drop the "approval pending" note in the index.
- Add a pending amendment for the rag/session/workflow backup-method cells (online backup API with archive verification).
- Do not add temporary pending notes to the dependents (verification result above).

## Constraints
- Do not write approval text or ledger entries without the owner's statement.
- Approvals are recorded by role, not by personal name.

## Acceptance Criteria
- No pending bullet remains for the four entries, or each remaining one states the owner's rejection and follow-up.
- The backup-method cells match `scripts/db/rotation.py` or carry a pending amendment.
- `uv run python tools/check_adr_structure.py`, `tools/check_adr_authority.py`, `tools/generate_adr_authority.py --check`, and `tools/run_validation_gates.py` pass.

## Testing Expectations
Not required (documentation only); run the ADR checkers and validation gates listed above.

## Documentation Impact
ADR-003 and ADR-008 Approval Records, the index row, and dependents' pending notes.

## Out of Scope
- Re-opening the content of Decision Details 15 to 17.
- Code changes to backup or startup validation.

## Dependencies
- issues/20261224-095254_adrrev006_adr008-remove-store-count.md edits the same ADR-008 file (title and store count); coordinate order to avoid conflicts.

## Unresolved Questions
- Owner decision on all four entries: 不明.
- `rotate_all_dbs()` exists (`scripts/db/rotation.py`, confirmed); the EventBus store uses its own tool (`db_tools.py`, per the matrix) and is not part of the correction.

## AI Implementation Instruction
Do not author approval statements. Prepare mechanical edits only after the owner supplies approver, date, and reference.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095251
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/10_adr/adr_01_index.md`
