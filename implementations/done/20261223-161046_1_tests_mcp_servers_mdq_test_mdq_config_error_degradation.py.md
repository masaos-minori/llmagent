## Goal
The test reads the probe result by field name through the public function (REQ-001).

## Scope
**Release unit**: probe-type
- In scope: `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`.
- Out of scope: Other tests of the module.

## Assumptions
- The dataclass keeps the field names of the current unpacking, so values are read by name everywhere.
- `details` stays a mutable dictionary that `check_health` extends, as today; freezing prevents only reassignment.
- `HealthProbe` has no importer outside `health_check.py` and `_collect_dependencies` only `mdq_server.py` and one test import it (`rg`).

## Design decisions
- Return a frozen dataclass from a public probe function and add one helper that turns it into the posture, so the seven-value list is kept in one place.

## Alternatives considered
N/A: the Plan records no alternative beyond keeping the tuple, which is the defect.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`

### Procedure
Import `probe_dependencies` (new) instead of `_collect_dependencies` and read `deps` from the result.

### Method
Edit the file.

### Details
In `test_health_reports_no_config_dependency` replace the seven-name unpacking with `probe = probe_dependencies(startup)` and assert on `probe.deps`; the two assertions keep their expected values.

## Compatibility considerations
Test only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_config_error_degradation.py -q -p no:randomly`: pass after row 2 lands.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-3`: no private name and no positional unpacking remain.

## Out of Scope
- Other tests of the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161248 | 20261223-161248 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161248 | 20261223-161248 | Implemented; tests pass |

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
- **Source issue**: issues/20261223-004354_srvref009_mdq-health-probe-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024709_srvref009_mdq-health-probe-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161046
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_config_error_degradation.py`
