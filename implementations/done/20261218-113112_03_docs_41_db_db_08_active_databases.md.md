## Goal

Rewrite the `rag` capacity-behavior bullet in `docs/41_db/db_08_active_databases.md` so the refusal is stated as conditional, with both dormancy conditions named (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; the Capacity behavior bullet at `:47` states "a critical level adds the capacity reason code, and critical refuses the ingestion write at the batch entry (`scripts/rag/ingestion/ingester.py`)" followed by "This store has no capacity reporting path in the code today ..." — exactly the unconditional reading the Issue reports.
- The other stores' bullets (`agent`, `workflow`, `audit`, `mdq`, `:59`, `:70`, `:105` area) describe guards their processes do wire; they stay untouched.
- SHARED-006 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` already records the threshold half ("With no configured pair a store reports no level, so the invariant cannot fire in production"); this page adds the second condition (no tracker). The governance file is the owner's and is not edited (plan Documentation Impact: the second condition is reported to the owner for the register).

## Design decisions
- Rewrite the refusal clause as conditional: the critical level refuses the ingestion write at the batch entry only when a revalidation tracker is handed to the entry point and thresholds are configured; the deployed ingester constructs no tracker today, and this store's threshold keys are unconfigured, so the refusal is dormant — approving the thresholds alone would not activate it (the plan's main verification finding, made readable here).
- Keep the existing "no capacity reporting path" sentence and the policy-owner sentence (the copies serve validation only).
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Recording the dormancy only in the governance register: rejected — an operator reads this page for per-store capacity behavior; the unconditional sentence is the defect the Issue names.

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
- Rewrite the refusal clause of the Capacity behavior bullet (`:47`, re-anchor by bullet text) per Design decisions; leave the rest of the bullet and all other store sections unchanged.

### Method
- Plan Phase 3.

### Details
- The wording points the reader to the owner configuration file and the register entry for the threshold decision, without stating any number.

## Compatibility considerations
- AC-3 readback: the page reads as conditional and intent-level; docs gates pass. No other open procedure edits `db_08_active_databases.md`.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/41_db/db_08_active_databases.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/41_db/db_08_active_databases.md` | Pass (AC-3) |

## Completion criteria
- The `rag` capacity behavior reads as conditional on both a handed tracker and configured thresholds, and the page says the deployed ingester supplies no tracker today (REQ-003, AC-3).

## Out of Scope
- The docstrings (seq 01); the owner comment (seq 02); the config reference (seq 04); the tests (seq 05); the governance register and every threshold value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-003` (docs: conditional capacity behavior)
- **Source issue**: issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180311_ingestrev006_capacity-guard-inactive-production.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-113112
- **Related target files**: `docs/41_db/db_08_active_databases.md`
