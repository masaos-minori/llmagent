## Goal
Wire the module set into the command line (`REQ-004`: one tool for the deploy scripts).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the parser and dispatch.

## Assumptions
- The staging layout is that of `deploy/build_modules.sh` and `deploy/build_launcher_stub.sh`.

## Design decisions
- `--modules` selects the module form of `check`, `swap`, and `rollback`, with `--root`; `--bin-dir` stays required for the onefile form.

## Alternatives considered
N/A: decided in the Plan Design.

## Implementation
### Target file
`tools/manage_binaries.py`

### Procedure
1. Add the options and the usage lines.
2. Dispatch to the module functions.
3. Add the module set to `record-revision` and skip program names that are stub links in the binary list.

### Method
- Follow the style of `tools/manage_binaries.py`; standard library only.

### Details
- A missing option of either form is a usage error (exit 2).

## Compatibility considerations
- The onefile subcommands keep their behavior.

## Security considerations
N/A: see the Plan.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_manage_binaries.py tests/tools/test_module_set.py -q`.

## Completion criteria
- Both test modules pass and the size gate reports no violation.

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
- **Requirement ID**: `REQ-004` (command line and revision record)
- **Source issue**: issues/20261226-134902_binmod003_manage-module-artifacts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-173542_binmod003_manage-module-artifacts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-173647
- **Related target files**: `tools/manage_binaries.py`
