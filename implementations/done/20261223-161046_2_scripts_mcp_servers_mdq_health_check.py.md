## Goal
The probe result is a named frozen dataclass and one helper builds the posture from it (REQ-001, REQ-002, REQ-003).

## Scope
**Release unit**: probe-type
- In scope: `scripts/mcp_servers/mdq/health_check.py`.
- Out of scope: What the probe checks, the `/health` body, and `build_mdq_posture`.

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
`scripts/mcp_servers/mdq/health_check.py`

### Procedure
Replace the `HealthProbe` tuple alias with a frozen dataclass, rename `_collect_dependencies` to `probe_dependencies` (new), and add `build_posture_from_probe` (new).

### Method
Edit the file.

### Details
- `@dataclass(frozen=True) class HealthProbe` with fields `deps: dict[str, str]`, `details: dict[str, object]`, `startup: StartupConfig`, `db_file_present: bool`, `schema_error: tuple[str, str] | None`, `schema_checked: bool`, `index_stats: Mapping[str, object] | None`; replace the comment above the alias with a class docstring; add `from dataclasses import dataclass`.
- Rename the function to `probe_dependencies` (new) and return `HealthProbe(...)` with keyword arguments in both return statements; update its docstring (it no longer returns a seven-value tuple).
- `def build_posture_from_probe(probe: HealthProbe) -> SecurityPosture` returns `build_mdq_posture(probe.startup, probe.db_file_present, probe.schema_error, probe.schema_checked, probe.index_stats)`.
- In `check_health` replace the unpacking and the `build_mdq_posture(...)` call with `probe = probe_dependencies(startup)`, `details = probe.details`, `posture = build_posture_from_probe(probe)`, and use `probe.deps` for the response; `details.update(...)` stays.
- `build_mdq_posture` is then called once in this file, inside the helper.

## Compatibility considerations
Health body and posture fingerprint are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `rg -n '_collect_dependencies' scripts tests` returns nothing once all rows land.
- `uv run mypy scripts/mcp_servers/mdq/health_check.py`: no issue.
- `uv run python tools/check_module_size.py`: ok.
- `uv run pytest tests/mcp_servers/mdq tests/shared -q -p no:randomly -n logical`: pass with no health expectation changed.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`, `AC-3`: named fields, one posture call site, unchanged health body.

## Out of Scope
- What the probe checks, the `/health` body, and `build_mdq_posture`.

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261223-004354_srvref009_mdq-health-probe-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-024709_srvref009_mdq-health-probe-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-161046
- **Related target files**: `scripts/mcp_servers/mdq/health_check.py`
