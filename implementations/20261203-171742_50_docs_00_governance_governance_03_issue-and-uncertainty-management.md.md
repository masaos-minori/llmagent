## Goal

Update the `SHARED-006` ledger entry with the owners, specifications, and evidence this Plan produces, and register the `Needs confirmation` markers for the unconfirmed default values (REQ-003, REQ-011, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Assumptions
- `SHARED-006` stays `open`: it is closed only when the CI evidence for AC-3 exists and the maintainer confirms the numeric defaults, so this change records progress, not closure.
- The unconfirmed numeric defaults remain unconfirmed (UNK-01); the entry registers the markers rather than resolving them.

## Design decisions
- Every `Needs confirmation` marker introduced by the configuration files and the code is registered here, because `tools/check_needs_confirmation_inventory.py` enforces that each marker has an inventory entry.
- The evidence field cites the integration test only after it exists and passes, so the entry does not claim evidence that has not run.

## Alternatives considered
- N/A: the governance document is the inventory; no other file owns the ledger entry.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
- Update `SHARED-006` with the per-store owners, the monitoring specification pointer, and the CI evidence pointer.
- Add one inventory entry per `Needs confirmation` marker for the unconfirmed default values.
### Method
- Keep the existing entry fields; change only Summary, Current Description, and the evidence pointer, and add the new marker entries in the inventory section.
### Details
- No entry is marked resolved, so no inline marker is removed from a source document.

## Compatibility considerations
- The inventory checker reports any marker without an entry, so this document must be changed in the same commit as the files that carry the markers.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_needs_confirmation_inventory.py`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- `SHARED-006` records the owners, specifications, and evidence, and every `Needs confirmation` marker this Plan introduces has an entry (AC-5).

## Out of Scope
- The ADR index row, the generated manifests, and the confirmation decision itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation only; entry stays open |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Pending | — | — | `run_validation_gates.py`, `check_needs_confirmation_inventory.py` |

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
- **Requirement ID**: `REQ-003`, `REQ-011`, `AC-5`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
