## Goal
Modify: take the event `entities` from the filter result and remove `_redacted_entities`.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file and its companion tests.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/memory/extract.py`
### Procedure
1. Modify: take the event `entities` from the filter result and remove `_redacted_entities`.
### Method
It re-runs the raw patterns, so it would record a redaction that did not happen and miss masked secrets.
### Details
- `REQ-002`: `filter_pii` MUST apply `mask_secrets`, so every stored, embedded-from-event and injected memory text passes the shared rules, and MUST report whether and what it redacted.

### Companion test files
- `tests/agent/memory/test_memory_extract.py`
  - Procedure: Modify: add cases for masked secrets and preserved hashes in stored content, summary and entities.
  - Validation: `uv run pytest tests/agent/memory/test_memory_extract.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_memory_extract.py -q`.

## Completion criteria
- `REQ-002` / `AC-2` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124858 | 20261225-124858 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124858 | 20261225-124858 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124858 | 20261225-124858 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124858 | 20261225-124858 |  |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261224-211821_ltm009_memory-secret-redaction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095020_ltm009_memory-secret-redaction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123258
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`
