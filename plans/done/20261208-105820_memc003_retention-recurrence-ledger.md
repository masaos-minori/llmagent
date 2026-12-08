## Goal
- Correct the Episodic retention entry of the governance ledger so that the approved retention periods, the pending recurrence-step value and the pending execution cadence are three separately represented items, and `SHARED-005` no longer points to the unrelated audit `NC-005`.

## Priority
Medium

## Scope
- **In-Scope**: Edit `SHARED-005` (title, summary, current description, related, recommended action); add two Needs Confirmation items (recurrence step value; retention execution cadence) with status open; record the traced maintenance invocation as their evidence.
- **Out-of-Scope**: Choosing a recurrence-step value or approving a cadence; config, validator or scheduler changes; creating `retention_scheduler.py` or `memory_services.py`; correcting the `NC-005` / `UNK-001` citations in other pages and in `config/agent.toml` (handed over, see Unknowns).
- **Dependencies**: none for the Issue; owner approval is required before any numeric default or scheduler change. Blocks the design-reconcile Plan (memc005), which needs the corrected ledger ids. Config and validator updates after approval go to the embedding/dedup contract Plan (memc002).

## Background
`SHARED-005` cites `NC-005` as the undecided recurrence step; `NC-005` is the audit hash-chain stream granularity question (source `db_10_audit_store.md`). Verified 2026-12-08: the key `memory_episodic_retention_recurrence_step` exists with value `0` and is applied by `scripts/db/episodic_retention.py`; the only maintenance invocation is the operator command path through `scripts/agent/services/db_maintenance_service.py` `run_retention`; no scheduler exists and the two service files named by the Issue are absent.

## Problem
The recurrence step has no correct ledger item, and the cadence question is mixed with the period and step questions. Three documents carry wrong ids for the same decision (`NC-005` in the ledger and in two pages, `UNK-001` in a config comment).

## Reason for Change
The curated Memory design pages must cite a correct ledger id; a wrong reference sends a maintainer to an unrelated decision.

## Implementation Intent
Edit only the ledger: retitle and rescope `SHARED-005` to the approved-periods statement plus two pointers, add one Needs Confirmation item per undecided question using the next free ids, and keep every value unassigned. Runtime behavior is unchanged.

## Requirements
- `REQ-001`: `SHARED-005` no longer cites `NC-005`; its title, summary, description and related field describe the approved periods and point to the two new items.
- `REQ-002`: Add a Needs Confirmation item for the recurrence-step value: status open, no value assigned, approver unknown, config and validator updates handed to the embedding/dedup contract owner after approval.
- `REQ-003`: Add a Needs Confirmation item for the retention execution cadence, recording the traced invocation (operator command path, no scheduler) and that whether a cadence is required and approved is undecided.
- `REQ-004`: Run the documentation gates for the changed file and record commands and exit codes; report unresolved decisions separately.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Rescope `SHARED-005`; add the recurrence-step and execution-cadence Needs Confirmation items after `NC-012` | Wrong reference and mixed questions in the ledger | REQ-001, REQ-002, REQ-003, REQ-004 / AC-001, AC-002, AC-003, AC-004 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` lines 174-192 (`SHARED-005` cites `NC-005`), 296-312 (`NC-005` is the audit stream question), 430-453 (`NC-012` is the last id, entry shape of 15 fields from line 220); `config/agent.toml` lines 148-149; `scripts/agent/services/db_maintenance_service.py` line 172; `scripts/agent/commands/db_session_ops.py` line 101 (checked in Step 3) | N/A: documentation or test row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/agent.toml` | Approved retention periods and `memory_episodic_retention_recurrence_step = 0` with the unapproved-candidate comment (line 148 cites the non-existent `UNK-001`) | REQ-002 |
| `scripts/db/episodic_retention.py` | `recurrence_step` policy field applied in the retention SQL (lines 59, 95) | REQ-002 |
| `scripts/agent/services/db_maintenance_service.py` | `run_retention` is the real maintenance invocation (line 172) | REQ-003 |
| `scripts/agent/commands/db_session_ops.py` | Operator command that calls `run_retention` (line 101) | REQ-003 |
| `scripts/agent/services/config_validators.py` | Validators a future approved value would be handed to | REQ-002 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | ADR-008 delegates retention periods and defaults to the Agent Memory specification | REQ-001 |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Line 121 is the source location of the new items and carries the wrong `NC-005` citation | REQ-002 |
| `docs/41_db/db_10_audit_store.md` | Owner of the real `NC-005` (audit stream granularity), which must stay untouched | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001): `SHARED-005` contains no `NC-005` reference; the real `NC-005` entry is unchanged.
- `AC-002` (REQ-002): The recurrence-step item has all fifteen fields, status open, no numeric value, Blocking `None`, and a Required Action naming the approval and the handoff.
- `AC-003` (REQ-003): The cadence item records the operator-command-only invocation and that no scheduler file exists; it assumes and creates no scheduler or service file.
- `AC-004` (REQ-004): `uv run python tools/run_validation_gates.py` exits 0 for the ledger change, with the commands and exit codes recorded; unresolved decisions are listed separately.

## Tests
- Documentation-only: no pytest change (REQ-001..REQ-003).
- REQ-004: `uv run python tools/run_validation_gates.py` (it selects the documentation checkers for the changed file).

## Documentation Impact
Yes, the ledger itself (`docs/00_index.md` Document References by Task lists it under governance). REQ-001 to REQ-003 drive the edit; no other page is edited by this Plan.

## Assumptions
- The next free ids are `NC-013` and `NC-014` (highest present id is `NC-012`); the ledger orders entries by ascending numeric id, so they follow `NC-012`.
- The source location of both new items is `agent_11_01_memory-overview-and-modes.md` section Known Limitations / Unresolved Issues, line 121, because that is where the recurrence step is already called undecided; the cadence question has no existing marker and is registered there as the closest statement of the retention behavior.
- `SHARED-005` stays in Part 1 as the Known Issue for approved retention configuration; only its scope narrows to the approved periods, so it is removed once the two pointers resolve, per its existing removal rule.
- Last Reviewed for the new items is 2026-12-08, Priority Medium, Assigned To maintainer, Blocking `None`, Related NC each other.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the documentation checkers accept a Needs Confirmation item whose source line has no literal marker | Checker behavior for an NC entry without a matching marker not read | Run the validation gates after the edit; if refused, add the marker text to the cited line in the owner Plan (memc005) | False |
| UNK-02 | Who corrects the stale `NC-005` citations in `agent_11_01` line 121 and `agent_08_01` line 214 and the `UNK-001` comment at `config/agent.toml` line 142 | These files are outside this Issue's single edit target | `agent_11_01` and `agent_08_01` go to the design-reconcile Plan (memc005); the config comment is a fallout amendment when `config/agent.toml` is next edited | False |
| UNK-03 | The recurrence-step value, its approver, and whether a scheduled cadence is required | No owner decision recorded in the repository | Maintainer decision recorded through the two new items; not resolvable by this Plan | False |
| UNK-04 | Whether `SHARED-003` and `SHARED-004` in the ledger are now stale | The vector-schema-mode change (session_vector_enabled) landed after this Plan was written, so `SHARED-003`'s statement that the `session` vec0 default is unconditional no longer holds; closing a Known Issue is the owner's verification step and is outside this Plan's single edit scope | The repository owner verifies INV-20 to INV-22 and removes or rewrites `SHARED-003` / `SHARED-004`; this Plan edits only `SHARED-005` and the two new items | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: documentation only; read by humans and by `tools/check_docs_*` | 61 | High (100% single author) | not applicable (rsynced) |

## Design
Decisions: keep `SHARED-005` (Known Issue) and add two Part 2 items rather than one combined item, because the Issue requires periods, step and cadence to be separate and each has a distinct approver decision; rejected alternative: one NC with three questions (cannot be closed independently). Consumer scan: not applicable (documentation, no symbol or schema change); references to the ledger ids were searched with `rg` over `docs/` and `config/` (hits listed in Reference Files). Predictable fallout: skill size - not a covered instruction file; pinned counts - `rg` over `tests/` for the ledger entry count found no pin to check at implementation time (re-run with the gates); tool inventory - no tool change; generated blocks - none in this file. Path A: single target file, no public interface, no schema.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Edit the ledger**
   - [ ] Rescope `SHARED-005`, add the recurrence-step and execution-cadence items (REQ-001, REQ-002, REQ-003; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: Validate**
   - [ ] Run `uv run python tools/run_validation_gates.py` after `git add -N` of changed files; record commands and exit codes (REQ-004; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`). No deploy step: no `scripts/` or `config/` change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Documentation gates | `uv run python tools/run_validation_gates.py` | Exit 0, no findings for the ledger |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Manual read | Compare the new entries with the 15-field list at line 220 | All fields present, ids ascending |

## Risks
- **Risk**: A new Needs Confirmation item without a literal marker in its cited source line is flagged by a checker → **Mitigation**: UNK-01: run the gates before archiving the implementation; if flagged, the marker is added by the Plan that owns that page
- **Risk**: Readers keep following the stale `NC-005` citations in other pages until they are corrected → **Mitigation**: UNK-02 hands the corrections to named Plans; the ledger no longer carries the wrong id
- **Risk**: Overlap with other Plans editing the same ledger (high churn, 61 commits in 30 days) → **Mitigation**: Run the post-freeze overlap report; entries are appended at distinct locations so the edits are compatible

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the ledger | Completed | — | 20261208-131940 |  |
| 2 | Validate | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-130814_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160241_memc003_retention-recurrence-ledger.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-105820
- **Evidence revision**: c1c915979e8c189a665328314b09bf60b15b8489
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (correct SHARED-005); ledger lines 174-192, 296-312 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (distinct approval item); config/agent.toml:148-149 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes (trace invocation); db_maintenance_service.py:172 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Acceptance Criteria; Testing Expectations | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 2 | AC-001, AC-002, AC-003, AC-004 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-130814 -->
