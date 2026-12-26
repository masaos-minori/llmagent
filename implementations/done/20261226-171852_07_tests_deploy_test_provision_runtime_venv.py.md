## Goal
Test the provisioning script without network access (`REQ-005`: provisioning).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test module.

## Assumptions
- The test interpreter can create a venv without pip.

## Design decisions
- A stub `uv` logs each call with `UV_*` values, answers `python find` with a link under `<root>/python`, creates a real empty venv for `sync` (plus a fake distribution when asked), and prints a requirement list for `export`.

## Alternatives considered
N/A: stubbed script tests, as for the build script.

## Implementation
### Target file
`tests/deploy/test_provision_runtime_venv.py` (new)

### Procedure
1. Test the success path: calls in order, sync flags, locations, permissions.
2. Test a version mismatch, an extra distribution, and a `python find` result outside the root: non-zero with a message.

### Method
- A temporary `SOURCE_ROOT` with its own `.python-version`.

### Details
N/A: three or four tests.

## Compatibility considerations
N/A: test code.

## Security considerations
N/A: test code.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/deploy/test_provision_runtime_venv.py -q`.

## Completion criteria
- Every case passes.

## Out of Scope
- A real sync.

- `deploy/deploy.sh`, the service scripts, `/opt/llm`, `CommandValidator`, `config/agent.toml`, and the onefile builds (Plan Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the tests | Completed | 20261226-173338 | 20261226-173338 |  |
| 2 | Run the tests | Completed | 20261226-173338 | 20261226-173338 |  |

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
- **Requirement ID**: `REQ-005` (provisioning)
- **Source issue**: issues/20261226-134901_binmod002_launcher-stub-runtime-venv.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-171713_binmod002_launcher-stub-runtime-venv.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-171852
- **Related target files**: `tests/deploy/test_provision_runtime_venv.py`
