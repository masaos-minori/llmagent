## Goal
The import-time posture is built from the probe through the helper (REQ-002, REQ-003).

## Scope
**Release unit**: probe-type
- In scope: `scripts/mcp_servers/mdq/mdq_server.py`.
- Out of scope: Gate, routes and auth statements.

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
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
Replace the seven-name unpacking with `build_posture_from_probe(probe_dependencies(_cfg))` and drop the unused import.

### Method
Edit the file.

### Details
- Import `build_posture_from_probe, check_health, probe_dependencies` from `mcp_servers.mdq.health_check`; delete the import of `build_mdq_posture` from `mdq_security_validation` if nothing else in the module uses it (check with `rg -n build_mdq_posture scripts/mcp_servers/mdq/mdq_server.py`).
- `_security_posture: SecurityPosture = build_posture_from_probe(probe_dependencies(_cfg))`; the seven unpacked names `_deps … _index_stats` are used nowhere else and are deleted.
- The comment above names `probe_dependencies()` instead of `_collect_dependencies()`.

## Compatibility considerations
The posture is built from the same probe as before.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq tests/shared -q -p no:randomly -n logical`: pass with no health expectation changed.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: no tuple unpacking and no private import.

## Out of Scope
- Gate, routes and auth statements.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-161248 | 20261223-161248 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-161248 | 20261223-161248 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-161248 | 20261223-161248 | Implemented; tests pass |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-004354_srvref009_mdq-health-probe-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024709_srvref009_mdq-health-probe-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161046
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`
