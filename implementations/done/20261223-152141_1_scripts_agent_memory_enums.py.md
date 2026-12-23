## Goal
`RetrievalMode` no longer exists (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/memory/enums.py`.
- Out of scope: The other enums and `/stats` label wording.

## Assumptions
- The owner decision (delete the enum) was adopted under the standing instruction recorded in the Plan Design; typing the mode strings was rejected because the two producers use different vocabularies.

## Design decisions
- Delete the unused enum and its docstring pointer; regenerate the derived files.

## Alternatives considered
N/A: the Plan Design recorded the rejected typed-mode option.

## Implementation
### Target file
`scripts/agent/memory/enums.py`

### Procedure
Delete the `RetrievalMode` class.

### Method
Edit the file.

### Details
Keep `EventType`, `ResolutionState`, `RelationType`, and `DedupPolicy`. Drop imports that become unused (`StrEnum` stays: the other enums use it).

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/enums.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: `rg -n RetrievalMode scripts tests` prints nothing.

## Out of Scope
- The other enums and `/stats` label wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153802 | 20261223-153802 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153802 | 20261223-153802 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153802 | 20261223-153802 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-003120_memref006_unused-retrieval-mode-enum.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015226_memref006_unused-retrieval-mode-enum.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152141
- **Related target files**: `scripts/agent/memory/enums.py`
