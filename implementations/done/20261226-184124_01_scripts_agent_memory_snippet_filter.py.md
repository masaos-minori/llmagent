## Goal
- Fallibility frame and provenance label (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: not part of a release unit
- One file plus listed companions.

## Assumptions
- Plan claims verified against current source.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: fixed by the Plan.

## Implementation
### Target file
`scripts/agent/memory/snippet_filter.py`
### Procedure
Reword `MEMORY_BLOCK_FRAMING`; make the label helper take date, type, and role.
### Method
Edit in place.
### Details
N/A: stated in Procedure.

### Companion test files
- `tests/agent/memory/test_snippet_filter.py`
  - Procedure: Framing and label tests.
  - Validation: `uv run pytest tests/agent/memory/test_snippet_filter.py`
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Framing and label assertions.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py`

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-184218 | 20261226-184218 | implemented and validated |
| 2 | Add or update tests per Validation plan | Completed | 20261226-184218 | 20261226-184218 | implemented and validated |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-184218 | 20261226-184218 | implemented and validated |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261226-184218 | 20261226-184218 | implemented and validated |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261226-152535_mempoison001_memory-poisoning-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-160458_mempoison001_memory-poisoning-removal.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-184124
- **Related target files**: `scripts/agent/memory/snippet_filter.py`, `tests/agent/memory/test_snippet_filter.py`, `tests/agent/memory/test_memory_injection_security.py`
