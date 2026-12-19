## Goal

Construct the capacity monitor once from `AgentConfig.capacity` and `DbConfig` and expose its tracker on the Agent context (`REQ-006`, one shared tracker for the owning process).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `scripts/agent/context.py` context construction and one exposed attribute.
- Out of scope: the gates receiving the tracker (rows 11 to 16); the monitor module itself (row 9).

## Assumptions
- `AgentConfig.capacity` stays an all-`None` `CapacityThresholds` until row 1 lands; a constructed monitor records no level in that state (safe pre-Phase-1 behavior).

## Design decisions

- Build the monitor exactly once during context assembly (after `cfg` exists on the context) and store it in one attribute; every gate call site reaches the same `RevalidationTracker` through it, so freshness state is process-wide (Decision D1's premise).
- Construction is inert: the constructor only builds the collector (`CapacityMonitor` never samples until `refresh` is called), so context construction gains no I/O.

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/context.py`

### Procedure
1. Import the monitor module (row 9's file) and, in the context assembly where `cfg` (`AgentConfig`, whose `capacity: CapacityThresholds` is built at `scripts/agent/config_builders.py:220`) is attached, construct `CapacityMonitor(cfg.db, cfg.capacity)` once.
2. Expose it on the context (an attribute named for the capacity monitor) with the tracker reachable for the gate rows; keep the `AgentContext` dataclass shape consistent with how the other lazily-injected services are stored here.

### Method
Follow the file's existing access-pattern docstring ("DI hub; composes all of the above"): a composed attribute, constructed once, read by the rows that pass `capacity=...` into the gates.

### Details
- `AgentConfig.capacity` defaults to an all-`None` `CapacityThresholds` (`scripts/agent/config_dataclasses.py:471`); after row 1 ships, it carries the configured pairs, and the monitor's levels classify against them. An all-`None` thresholds object keeps every level None (unconfigured), which is the safe pre-Phase-1 behavior.

## Compatibility considerations

Existing Agent tests construct contexts without capacity wiring; a constructed monitor never samples on construction, so context-only tests are unaffected (`Assumptions` row of the Plan: gates act only on recorded `critical`).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 18's wiring tests prove the tracker object reaching the gates is the monitor's tracker.
- Phase 3 gate: `uv run pytest tests/agent/test_capacity_monitor.py tests/agent/test_session_persister.py -q`.

## Completion criteria

- One monitor instance exists per Agent process context, its `tracker` is the object the gate rows pass, and no measurement happens before `refresh`.

## Out of Scope

- Startup sampling and report display (rows 11 and 17); monitor internals (row 9).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Construct and expose the monitor on the context (`REQ-006`) | Completed | 2026-12-19 | 2026-12-19 | `ctx.capacity_monitor` built once in `AgentContext.__init__` (inert), docstring access-pattern line added. Fallout recorded here: stale UNK-01 comments corrected in `scripts/agent/config_dataclasses.py` and `scripts/db/config.py`; `registry/manifests/agent_api.yaml` + `docs/23_agent/agent_13_reference-api-generated.md` regenerated (row 9's new module made the manifest stale) |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; check_docstrings no new violations; lint-imports 10 kept; module-size ALL OK; reference-table check no drift; tests/agent 5813 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-006` (monitor constructed once from the Agent's typed configuration)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/context.py`
