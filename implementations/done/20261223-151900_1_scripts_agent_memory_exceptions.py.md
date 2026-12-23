## Goal
The three unused exception classes no longer exist (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/memory/exceptions.py`.
- Out of scope: The other three exceptions.

## Assumptions
- The three classes appear only in their definition, the manifest, and the generated reference (Plan consumer scan).

## Design decisions
- Delete the three unused exception classes and regenerate the derived files.

## Alternatives considered
N/A: deletion is the only option in the Plan.

## Implementation
### Target file
`scripts/agent/memory/exceptions.py`

### Procedure
Delete `EmbeddingTransportError`, `EmbeddingProtocolError`, and `ExtractionError`.

### Method
Edit the file.

### Details
Keep `MemorySchemaError`, `MemoryStorageError`, and `InjectionValidationError` untouched. `rg -n "EmbeddingTransportError|EmbeddingProtocolError|ExtractionError\b" scripts tests docs registry tools` prints nothing after row 2 and 3 regenerate.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/exceptions.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the three names no longer appear.

## Out of Scope
- The other three exceptions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153758 | 20261223-153758 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153758 | 20261223-153758 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153758 | 20261223-153758 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-003117_memref003_unused-memory-exceptions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015221_memref003_unused-memory-exceptions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-151900
- **Related target files**: `scripts/agent/memory/exceptions.py`
