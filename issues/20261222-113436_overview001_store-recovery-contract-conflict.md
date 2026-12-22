# Reconcile mcp_dedup recovery wording and stale Audit Writer status across ADR-008, DB inventory, and Overview

## Priority
High

## Summary
ADR-008 and `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` describe different recovery behavior for a lost `mcp_dedup.sqlite`, and ADR-008 still calls the Audit Writer "not yet implemented". Make the approved text agree with inspected code, without touching the pending AAL-044 text.

## Background
Source: `memo-issue.md` (OVR-GOV-01), re-verified against the current tree on 2026-12-22.
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` (store notes, around line 150) says the dedup ledger is "recreated empty on loss, corruption, or shape mismatch". DD-22 says "`mcp_dedup.sqlite` is recreated empty" as an operator step.
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` (state table, around line 225) says that for `lost`, `replaced`, `legacy_or_unverified`, and `schema_mismatch` the open is refused as `DedupStoreError` and the operator resolves by archive-and-recreate; the identity handshake and `lost` classification are described around lines 89-119.
- ADR-008 lines 155, 156, and 318 say the Audit Writer process is "not yet implemented", while `scripts/audit_store/writer_main.py` exists (188 lines) and `tests/audit_store/` exists.
- `docs/01_overview/overview_02_files.md` (around line 120) lists four platform databases plus `mdq.sqlite`; it omits `mcp_dedup.sqlite` and `audit.sqlite`, so it does not show the seven-store classification.
- AAL-044 (four `audit.sqlite` Recovery Policy Matrix cells) is still pending: Approver and Date are "Not recorded" in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Problem
Two approved documents give an operator different instructions for the same failure (automatic empty recreation versus a refused open that needs operator archive-and-recreate). A wrong reading can lead to duplicate non-retryable tool effects or a destructive manual action. Status text for the Audit Writer is stale.

## Reason for Change
The mismatch can make an operator take a wrong recovery action, so it is a critical documentation/code mismatch under the priority rules. It is not tied to a release, but it should be fixed before further Overview edits that cite recovery behavior.

## Implementation Intent
First establish the observed behavior of the dedup store open path (first initialization, `lost`, `replaced`, `legacy_or_unverified`, schema mismatch) from `scripts/shared/mcp_dedup.py` and its tests. Then list the exact conflicting paragraphs and decide, with the maintainer where the text is normative, which source is correct. Keep ADR-008 intent (disposable ledger, not a system of record) and the DB inventory as the owner of operator detail; Overview only classifies the seven stores and links to the owners. Do not promote any AAL-044 proposal to approved text.

## Target Files or Areas
- `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`
- `docs/41_db/db_08_active_databases.md`
- `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
- `docs/41_db/db_10_audit_store.md`
- `docs/01_overview/overview_02_files.md`
- `scripts/shared/mcp_dedup.py`, `scripts/shared/mcp_dedup_schema.py`, `scripts/mcp_servers/dispatch.py` (read-only evidence)
- `tests/shared/test_mcp_dedup.py` (read-only evidence)

## Required Changes
- Record the observed behavior of the dedup store for each store state, citing code and tests.
- List each conflicting paragraph in ADR-008 versus db_09 and correct the one that disagrees with verified behavior; a change to an accepted ADR decision needs maintainer approval first.
- Replace the stale "Audit Writer not yet implemented" status wording after verifying the current code and tests.
- Make `overview_02_files.md` express the seven-store classification (four platform databases, audit store, two non-domain stores) with links to `db_08`, without repeating recovery commands.
- Leave the four AAL-044 cells and the pending record visible and unchanged.

## Constraints
- Do not implement or approve the AAL-044 amendment; prepare a proposal or record a blocker only.
- Do not migrate, reset, or delete any database file or persisted record.
- Preserve the disposable-ledger classification and the fail-closed behavior of non-retryable tools after recreation.
- Docs are written in English and must follow `skills/DESIGN.md` "Avoid implementation-reference duplication" and "Docs content policy - remove".

## Acceptance Criteria
- [ ] ADR-008, db_08, db_09, and Overview give one consistent recovery description for each dedup store state.
- [ ] No statement says the Audit Writer is not implemented unless verified true.
- [ ] `overview_02_files.md` names all seven stores or links to the canonical inventory that does.
- [ ] AAL-044 text is neither hidden nor changed to approved behavior.
- [ ] Every changed factual statement cites approved design, inspected code, or a test; unresolved items are marked `Needs Confirmation`.
- [ ] `uv run python tools/run_validation_gates.py` reports no new finding for the changed docs.

## Testing Expectations
Documentation-only unless a code defect is found. Run `uv run pytest tests/shared/test_mcp_dedup.py -q` as evidence, and the DB/ADR consistency, Known Deviation sync (`tools/check_known_deviation_sync.py`), and docs structure checks through `tools/run_validation_gates.py`.

## Documentation Impact
Yes. Recovery responsibilities (who recreates, who resolves), failure behavior after recreation, ownership of each store, and any new Needs Confirmation item for the text that cannot be settled without the maintainer.

## Out of Scope
- Approving or implementing AAL-044.
- Changing dedup store code or the Audit Writer.
- Process-topology and EventBus wording in Overview (see the sibling Overview issue).
- Known Issue ledger edits (separate issue).

## Dependencies
- Blocks `issues/20261222-113438_overview003_process-topology-audit-writer.md` (Overview store ownership wording should follow this fix).
- Related: `issues/20261222-113437_overview002_stale-memory-known-issues.md` (both touch ADR-008 and the governance ledger; edit ADR-008 in one change at a time).

## Unresolved Questions
- Which text is authoritative for a lost dedup file: ADR-008 ("recreated empty") or db_09 (open refused, operator archive-and-recreate)? Unknown until the code path is read; if ADR-008 is the intended contract, the maintainer must approve the code or text change.
- Does the maintainer approve AAL-044? Not recorded.

## AI Implementation Instruction
Read the code first, then edit documents. Change only the conflicting and stale statements. Stop and report if resolving a conflict would alter an accepted ADR decision. Do not fabricate approvals or test results, and do not hand-edit generated guarded blocks.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261222-113436
- **Related target files**: `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/41_db/db_08_active_databases.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`, `docs/41_db/db_10_audit_store.md`, `docs/01_overview/overview_02_files.md`
