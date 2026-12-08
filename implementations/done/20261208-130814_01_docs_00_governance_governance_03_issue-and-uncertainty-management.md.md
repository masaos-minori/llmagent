## Goal

Rescope `SHARED-005` so it no longer cites the audit `NC-005`, and add two Needs Confirmation items, `NC-013` (recurrence-step value) and `NC-014` (retention execution cadence), without assigning any value (`REQ-001` to `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

Only the ledger file: the `SHARED-005` entry and two new entries after `NC-012`. The real `NC-005` (audit stream granularity), `SHARED-003` and `SHARED-004` are not edited. Other pages that cite the wrong id are handed over (Assumptions).

## Assumptions

- The next free ids are `NC-013` and `NC-014` (highest present is `NC-012`); entries are ordered by ascending id inside Part 2.
- Both new items use Source File `agent_11_01_memory-overview-and-modes.md`, Section `Known Limitations / Unresolved Issues`, Line Number 121 (where the recurrence step is already called undecided); Last Reviewed 2026-12-08, Priority Medium, Assigned To maintainer, Blocking `None`, Related NC each other, Status open.
- Evidence for the cadence item (verified 2026-12-08): the only maintenance invocation is the operator command path `scripts/agent/commands/db_session_ops.py` calling `scripts/agent/services/db_maintenance_service.py` `run_retention`; no scheduler exists and `scripts/agent/services/retention_scheduler.py` and `memory_services.py` are absent.
- Evidence for the recurrence-step item: `memory_episodic_retention_recurrence_step = 0` (`config/agent.toml`, with a comment citing a non-existent `UNK-001`) is applied by `scripts/db/episodic_retention.py`; the candidate value is unapproved.
- `SHARED-003` text about the unconditional `vec0` default is now stale because the vector-schema-mode change landed; closing or rewriting it is the owner's verification step and is outside this procedure (Plan UNK-04).
- Handed over, not edited here: the `NC-005` citations in `agent_11_01_memory-overview-and-modes.md` and `agent_08_01_configuration-loading-agent-config.md` (design-reconcile Plan and documentation-gate Plan) and the `UNK-001` comment in `config/agent.toml`.
- Whether the documentation checkers accept an NC item whose source line has no literal marker is checked by running the gates; if one is refused, the marker is added by the Plan that owns that page, not guessed here.

## Design decisions

- Keep `SHARED-005` (Known Issue) for the approved periods and replace `NC-005` with `NC-013` and `NC-014` in its Title, Summary, Current Description, Related, Impact and Recommended Action; title becomes `Episodic retention recurrence step and execution cadence are not decided`.
- Two separate NC items so each decision can close independently.

## Alternatives considered

One combined NC item with three questions was rejected: it cannot be closed independently.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Edit `SHARED-005`: Title, Related, Summary, Current Description, Impact and Recommended Action name the approved periods (read from `config/agent.toml`), the pending recurrence step (`NC-013`) and the pending cadence (`NC-014`); remove every `NC-005` mention.
- Add `#### NC-013` and `#### NC-014` after `NC-012` with the fifteen fields of Part 2 (ID, Source File, Section, Line Number, Question, Evidence, Impact, Required Action, Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, Blocking).
- `NC-013` Required Action: the maintainer approves a value and approver; config and validator updates after approval go to the embedding/dedup contract owner. `NC-014` Required Action: the maintainer decides whether a scheduled retention cadence is required and who approves it.

### Method
- Copy the field layout of `NC-012` exactly (bold field names, blank-line-free list).

### Details
- Assign no numeric value and create no scheduler or service file.
- After editing, run `uv run python tools/check_needs_confirmation_inventory.py` and `uv run python tools/check_docs_consistency.py --domain governance` if the domain exists.

## Compatibility considerations

Documentation only; runtime behavior is unchanged.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` of changed files.
- Read the new entries against the 15-field list and confirm ascending ids.

## Completion criteria

- `SHARED-005` contains no `NC-005`; the real `NC-005` entry is unchanged.
- `NC-013` and `NC-014` have all fifteen fields, status open and no value; the gates pass.

## Out of Scope

- Choosing a recurrence-step value or approving a cadence.
- Editing `SHARED-003`, `SHARED-004` or other pages.
- Config, validator or scheduler changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261208-131940 | 20261208-131940 | Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md; documentation-only, replaced by run_validation_gates.py (all gates Pass) |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261208-131940 | 20261208-131940 | Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md; documentation-only, replaced by run_validation_gates.py (all gates Pass) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` (rescope SHARED-005, add the recurrence-step and cadence items, run the gates)
- **Source issue**: issues/20261207-160241_memc003_retention-recurrence-ledger.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105820_memc003_retention-recurrence-ledger.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261208-130814
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
