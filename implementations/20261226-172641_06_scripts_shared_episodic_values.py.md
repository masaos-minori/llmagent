## Goal
- Declare the stateful event types (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit
- The target file only.

## Assumptions
- This document starts only after the ADR-008 DD-23 amendment is approved; it is not approved now.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/shared/episodic_values.py`
### Procedure
Add the tuple `STATEFUL_EVENT_TYPES` (new).
### Method
One constant next to `EXPIRING_RESOLUTION_STATES`.
### Details
It holds `failure` only.

## Compatibility considerations
N/A: covered by the Plan Design section

## Security considerations
N/A: no security check changes

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/db/test_episodic_retention.py`

## Completion criteria
- Retention imports the constant.

## Out of Scope
- Retention scheduling, the importance threshold, a writer for the `verified` state.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-23 amendment (memlife001 REQ-006) |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-23 amendment (memlife001 REQ-006) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-23 amendment (memlife001 REQ-006) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-23 amendment (memlife001 REQ-006) |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261226-152532_memlife001_memory-state-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160142_memlife001_memory-state-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-172641
- **Related target files**: `scripts/shared/episodic_values.py`
