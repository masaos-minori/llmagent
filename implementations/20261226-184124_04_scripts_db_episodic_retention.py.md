## Goal
- Shared chain delete (REQ-004).

## Scope
**Release unit**: operator-delete
- One file plus listed companions.

## Assumptions
- Plan claims verified against current source.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: fixed by the Plan.

## Implementation
### Target file
`scripts/db/episodic_retention.py`
### Procedure
GATED: extract the canonical, FTS, and vector delete into a shared function.
### Method
Edit in place.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/db/test_episodic_retention.py`
  - Procedure: Shared delete test.
  - Validation: `uv run pytest tests/db/test_episodic_retention.py`

## Compatibility considerations
N/A: no public contract change beyond the Plan.

## Security considerations
N/A: covered by the Plan's Design.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- targeted pytest of the mirrored test modules, ruff, mypy.

## Completion criteria
- The Procedure is applied and the validation passes.

## Out of Scope
- Anything outside the Plan's Scope.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-24 / INV-21 amendment (mempoison001 REQ-005) |
| 2 | Add or update tests per Validation plan | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-24 / INV-21 amendment (mempoison001 REQ-005) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-24 / INV-21 amendment (mempoison001 REQ-005) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Gated: docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md phase all - awaiting maintainer approval of the ADR-008 DD-24 / INV-21 amendment (mempoison001 REQ-005) |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261226-152535_mempoison001_memory-poisoning-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160458_mempoison001_memory-poisoning-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-184124
- **Related target files**: `scripts/db/episodic_retention.py`, `tests/db/test_episodic_retention.py`
