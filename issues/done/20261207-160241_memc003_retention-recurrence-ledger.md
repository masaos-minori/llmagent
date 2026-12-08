# Resolve the retention recurrence-step decision and repair the issue ledger reference

## Priority
Medium

## Summary
Fix the wrong issue reference in the ledger, and record the recurrence step, the approved retention periods and the execution cadence as separate items, without creating speculative components.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C03, covering GOV-M02), checked against `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.
- SHARED-005 lists NC-005 as "the undecided recurrence step value". NC-005 in the same file is about the audit hash-chain stream granularity (`db_10_audit_store.md`). Evidence label: `Explicit in code` (ledger text).
- ADR-008 delegates retention periods and defaults to the Agent Memory specification; the values are read from `config/agent.toml`. Evidence label: `Documentation only`.
- `scripts/agent/services/retention_scheduler.py` and `scripts/agent/services/memory_services.py` do not exist in the repository (verified in this session).
- Adversarial verification (2026-12-08): SHARED-005 (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:186-191`) cites `NC-005`, which is the audit hash-chain stream question (`#### NC-005`, source `db_10_audit_store.md`); confirmed. `docs/23_agent/agent_11_01_memory-overview-and-modes.md:121` and `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:213` repeat the wrong `NC-005`, and `config/agent.toml:142` cites a third, non-existent ID `UNK-001` for the same unapproved candidate; both are outside this issue's single edit target and are handed to the MEM-C05 owner and a config-comment follow-up.
- The key `memory_episodic_retention_recurrence_step` exists with value `0` (`config/agent.toml:143`), `scripts/db/episodic_retention.py:59,95` apply it. `run_retention` is invoked through `scripts/agent/services/db_maintenance_service.py:172` and `scripts/agent/commands/db_session_ops.py:101` (an operator command path); no scheduler or periodic caller exists, and `scripts/agent/services/retention_scheduler.py` and `memory_services.py` are absent (confirmed).

## Problem
The recurrence step has no correct ledger item, and the cadence question is mixed with the period and step questions.

## Reason for Change
The curated design (MEM-C05) must cite a correct ledger ID. A wrong reference sends a maintainer to an unrelated decision.

## Implementation Intent
Correct the reference, represent three separate items (approved periods, pending recurrence step, execution cadence), and trace the real maintenance invocation before deciding whether a cadence is required. Keep runtime behavior unchanged.

## Target Files or Areas
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- Read-only: `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_validators.py`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `config/agent.toml`

## Required Changes
- Correct SHARED-005's reference and scope against NC-005.
- Add or update a distinct approval item for the recurrence step with status pending; assign no value.
- Trace the real maintenance invocation and record whether a scheduled cadence is required and approved.
- After approval, hand config and validator updates to the MEM-C02 owner.

## Constraints
- Do not assign an arbitrary recurrence-step value or create a scheduler.
- Ledger entries follow the structure and checks of the governance documents.

## Acceptance Criteria
- SHARED-005 no longer points to the unrelated audit NC-005.
- Approved retention periods, pending recurrence step and execution cadence are separately represented.
- No nonexistent service or scheduler file is assumed or created.
- Governance and documentation checks have been executed, with commands and exit codes recorded.
- Unresolved decisions are reported separately.

## Testing Expectations
Not required: documentation-only. Run the documentation checks selected by `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Ledger only: record approval state, owner, and the decision each item awaits. No code or config catalog.

## Out of Scope
- Config, validator or scheduler changes (handed to `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md`).
- Choosing a recurrence-step value.

## Dependencies
- Depends on: none. Owner approval is required before any numeric default or scheduler change.
- Blocks: `issues/20261207-160243_memc005_memory-design-reconcile.md` (needs the corrected ledger ID).

## Unresolved Questions
- `不明`: the recurrence-step value and its approver (unchanged; stays pending).
- Resolved by trace: the only maintenance invocation is the operator command path; no scheduled cadence exists, so whether one is required remains an owner decision recorded as pending, not assumed.

## AI Implementation Instruction
Edit only the ledger file. Do not invent values or components. Report unresolved decisions as such.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160241
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
