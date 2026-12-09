## Goal
Name the audit store's levels in the `audit_availability` rule, so the rule reads `ok` where it read `healthy` (`REQ-007`; AC-7).

## Scope
**Release unit**: N/A: not part of a release unit

- **In scope**: the `audit_availability` sentence of the READ-tool availability rule in `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.

## Assumptions
- This document is also edited by the open shellmcp005 procedures; re-read the passage before editing and merge individually.
- The mapping itself (`ok`, `degraded`, `unavailable`) is unchanged; only the input level names change.

## Design decisions
- Change the single word that names the store's healthy level and, where the sentence names the warning level, keep `warning`.

## Alternatives considered
N/A: a one-word edit.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`

### Procedure
1. In the `audit_availability` description, replace `the store it reports is `healthy`` with `the store it reports is `ok``; keep `degraded` for a store at `warning` and `unavailable` for `critical`.

### Method
Edit the one sentence.

### Details
N/A: one word.

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The sentence names the store's levels as `ok`, `warning`, and `critical` consistently with the code and the audit store document, and the checkers pass.

## Out of Scope
- The rest of the document and any code change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document per Implementation > Procedure | Pending | — | — |  |
| 2 | Run the documentation checkers: `uv run python tools/check_docs_consistency.py --domain mcp` and `uv run python tools/run_validation_gates.py` | Pending | — | — |  |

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
- **Requirement ID**: `REQ-007` (documents state the aligned vocabulary as current behavior)
- **Source issue**: issues/20261209-134122_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-135819_auditcap001_audit-capacity-vocabulary-alignment.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-144659
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
