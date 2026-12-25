## Goal
Modify `_build_memory_services`: resolve the identity and pass it with the recall list; log it.

## Scope
**Release unit**: scoping

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`scripts/agent/factory.py`
### Procedure
1. Modify `_build_memory_services`: resolve the identity and pass it with the recall list; log it.
### Method
`repository` is left empty.
### Details
- `REQ-001`: the identity MUST be resolved once: `remote:<host>/<path>` from the `origin` URL without credentials; otherwise `path:<directory of the common Git directory's repository>`; outside Git `path:<working directory>`. Stored values MUST never contain URL user information.
- `REQ-002`: when an `origin` identity exists, the path identity MUST also be recalled, so rows stored before the remote was added stay visible. New rows use the primary identity.
- `REQ-004`: rows with an empty repository MUST stay recallable in every repository while `memory_recall_unscoped` is true (the default) and MUST be excluded when it is false. No stored row is changed or deleted.

### Companion test files
- `tests/agent/test_agent_factory.py`
  - Procedure: Modify the memory construction cases: identity patched and asserted.
  - Validation: `uv run pytest tests/agent/test_agent_factory.py -q`

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_agent_factory.py -q`.

## Completion criteria
- `REQ-001`, `REQ-002`, `REQ-004` / `AC-1`, `AC-4` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-130529 | 20261225-130529 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-130529 | 20261225-130529 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-130529 | 20261225-130529 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-130529 | 20261225-130529 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-004
- **Source issue**: issues/20261224-211820_ltm008_memory-repository-scoping.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-100148_ltm008_memory-repository-scoping.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123437
- **Related target files**: `scripts/agent/factory.py`, `tests/agent/test_agent_factory.py`
