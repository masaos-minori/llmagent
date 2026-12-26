## Goal
Test the module set (`REQ-001` to `REQ-004`: freshness, switch, rollback, record).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module.

## Assumptions
- The staging layout is that of `deploy/build_modules.sh` and `deploy/build_launcher_stub.sh`.

## Design decisions
- A temporary repository with two packages, a stage with fake ELF modules, and a temporary root.

## Alternatives considered
N/A: decided in the Plan Design.

## Implementation
### Target file
`tests/tools/test_module_set.py` (new)

### Procedure
1. Freshness: only the changed package is stale; missing module and checksum mismatch fail.
2. Swap: first swap saves `bin`, links the names, sets `current`; a second keeps `previous` byte-identical; an incomplete stage changes nothing; an injected link failure restores the state; old sets are pruned.
3. Rollback to the previous set and to the onefile files.
4. The revision record.

### Method
- Follow the style of `tools/manage_binaries.py`; standard library only.

### Details
N/A: unit tests.

## Compatibility considerations
- The onefile subcommands keep their behavior.

## Security considerations
N/A: see the Plan.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_module_set.py -q`.

## Completion criteria
- Every case passes.

## Out of Scope
- `deploy/deploy.sh`, the service scripts, and `/opt/llm`.

- `deploy/deploy.sh`, the service scripts, and `/opt/llm` (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the change | Completed | 20261226-175454 | 20261226-175454 |  |
| 2 | Validate | Completed | 20261226-175454 | 20261226-175454 |  |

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
- **Requirement ID**: `REQ-001` to `REQ-004` (module set)
- **Source issue**: issues/20261226-134902_binmod003_manage-module-artifacts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-173542_binmod003_manage-module-artifacts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173647
- **Related target files**: `tests/tools/test_module_set.py`
