## Goal
Modify `on_user_prompt`: mask the query before `_embed_client.fetch`; the text search keeps the original query.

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
`scripts/agent/memory/injection.py`
### Procedure
1. Modify `on_user_prompt`: mask the query before `_embed_client.fetch`; the text search keeps the original query.
### Method
The raw query is sent to the embedding endpoint.
### Details
- `REQ-004`: the retrieval query MUST be masked by `mask_secrets` before it is sent to the embedding endpoint.

### Companion test files
- `tests/agent/memory/test_injection.py`
  - Procedure: Modify: add a case asserting the embedding call receives the masked query.
  - Validation: `uv run pytest tests/agent/memory/test_injection.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/memory/test_injection.py -q`.

## Completion criteria
- `REQ-004` / `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124902 | 20261225-124902 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124902 | 20261225-124902 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124902 | 20261225-124902 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124902 | 20261225-124902 |  |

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
- **Source issue**: issues/20261224-211821_ltm009_memory-secret-redaction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095020_ltm009_memory-secret-redaction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123258
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_injection.py`
