## Goal
Record the stub's build info (`REQ-005`: freshness of the stub).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one call after the rename.

## Assumptions
- The staging layout is that of `deploy/build_modules.sh` and `deploy/build_launcher_stub.sh`.

## Design decisions
- `python3 tools/manage_binaries.py write-info --binary <stage>/llmagent-stub --module launcher_stub --repo <repo>`.

## Alternatives considered
N/A: decided in the Plan Design.

## Implementation
### Target file
`deploy/build_launcher_stub.sh`

### Procedure
1. Add the call after the rename.

### Method
- Follow the style of `tools/manage_binaries.py`; standard library only.

### Details
N/A: one line.

## Compatibility considerations
- The onefile subcommands keep their behavior.

## Security considerations
N/A: see the Plan.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy/test_launcher_stub.py -q`.

## Completion criteria
- The info file is written.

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
- **Requirement ID**: `REQ-005` (stub build info)
- **Source issue**: issues/20261226-134902_binmod003_manage-module-artifacts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-173542_binmod003_manage-module-artifacts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173647
- **Related target files**: `deploy/build_launcher_stub.sh`
