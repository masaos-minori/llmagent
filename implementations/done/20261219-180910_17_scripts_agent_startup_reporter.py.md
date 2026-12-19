## Goal

Show the recorded `session` and `workflow` capacity levels in the Agent startup readiness display (`REQ-008`, startup report names the levels after startup sampling).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the readiness composition in `scripts/agent/startup_reporter.py` and its call path from `scripts/agent/startup.py`.
- Out of scope: the monitor's `report_lines` text builder (row 9); the HTTP MCP-server health path (not capacity code — Plan Decision D4).

## Assumptions
- Startup-report shape pins in existing tests may need a line update at the phase gate; revalidate as fallout if a pin breaks (Plan `Risks`).

## Design decisions

- Decision D4: the Agent has no HTTP readiness endpoint, so the verified levels are reported in the startup display; the reporter reads them from the context monitor after the startup `refresh`, never re-measuring itself.
- Report the level even when it is `None` (unconfigured or unrecorded), stated as such: a silent absence would look like activation (Plan `Risks`).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/startup_reporter.py`

### Procedure
1. Add a readiness line (or lines) composed from the monitor's `report_lines` output, alongside the existing readiness composition (`scripts/agent/startup_reporter.py:30`).
2. In the startup flow (`scripts/agent/startup.py`), call the monitor's `refresh` once before composing the report so the displayed levels are recorded values, and pass the monitor (or its lines) into the reporter.

### Method
Display-only composition: the reporter receives the level strings; it performs no measurement and no tracker access beyond reading levels.

### Details
N/A: no new vocabulary — the level strings come from `CapacityLevel` names recorded by the monitor (row 9).

## Compatibility considerations

This is the Agent-side half of `AC-3` (the live-service half is the MDQ `/health`, row 23); startup report tests that assert report shape may need a line update at the phase gate (revalidate as fallout if pinned).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's test: after startup sampling the report text names both stores with their recorded levels.

## Completion criteria

- Running the Agent startup prints a `session` and `workflow` capacity line carrying the recorded level or an explicit unrecorded statement (`AC-3`).

## Out of Scope

- Adding a readiness endpoint (rejected for the CLI process, Decision D4); the db_08 docs correction (row 27).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Compose the capacity readiness lines and hook the startup refresh (`REQ-008`) | Completed | 2026-12-19 | 2026-12-19 | `report_readiness` appends `ctx.capacity_monitor.report_lines()`; `startup.py` calls `capacity_monitor.refresh()` before reporting readiness |
| 2 | Add or update tests per Validation plan | N/A | — | — | report assertion is row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent -k startup` 490 passed (no report-shape pins broke) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | row 27 corrects the db_08 claim |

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
- **Requirement ID**: `REQ-008` (startup report names the recorded capacity levels)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/startup_reporter.py`
