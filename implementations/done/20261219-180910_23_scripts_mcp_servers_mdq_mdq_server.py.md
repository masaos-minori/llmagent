## Goal

Construct the capacity sampler at server startup and pass its tracker to `index_paths`, `refresh_index`, and `check_health` (`REQ-011`, guarded mdq writes and a level-carrying health body).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: sampler construction at startup and the three call sites in `scripts/mcp_servers/mdq/mdq_server.py`.
- Out of scope: the sampler module (row 22); the service gate internals (`scripts/mcp_servers/mdq/mdq_service.py` `_capacity_refuses_write`, line 158, unchanged); the health docstrings (row 24).

## Assumptions
- The service `capacity` keywords already exist with `None` defaults (`scripts/mcp_servers/mdq/mdq_service.py`); this row supplies the tracker.

## Design decisions

- Construct the sampler once at startup (where `StartupConfig`/`_cfg` is already the shared server state), not at module import, so import-path tests never touch measurement (Plan `Risks` mitigation).
- Freshness: call `refresh` before a guarded write entry and before composing a health body (Decision D1's server variant — the asyncio server is long-lived, so re-measurement matters here).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/mcp_servers/mdq/mdq_server.py`

### Procedure
1. After startup config resolution, construct `MdqCapacitySampler(_cfg)` once and keep it as server state.
2. At the index handler (`scripts/mcp_servers/mdq/mdq_server.py:282`) and the refresh handler (`scripts/mcp_servers/mdq/mdq_server.py:290`): call `sampler.refresh()` before the call, then pass `capacity=sampler.tracker` into `_service.index_paths(req, capacity=...)` / `_service.refresh_index(req, capacity=...)` (optional keywords, `scripts/mcp_servers/mdq/mdq_service.py:381,413`).
3. At the health handler (`scripts/mcp_servers/mdq/mdq_server.py:532`): refresh freshness, then pass `capacity=sampler.tracker` into `check_health` (keyword at `scripts/mcp_servers/mdq/health_check.py:400`).

### Method
Three call-site edits plus one construction; refusal behavior stays where it already is (`mdq_service._capacity_refuses_write`, `scripts/mcp_servers/mdq/mdq_service.py:158-179`): critical refuses the write path while `dry_run` stays available (the mdq AC-4 contract).

### Details
N/A: the sampler is constructed from the same startup result the rest of the server reads (`scripts/mcp_servers/mdq/startup_config.py:48`); no new config reads.

## Compatibility considerations

Existing server tests that call handlers without capacity keep passing while the service keywords default to `None`; tests that construct `_cfg` fixtures need the capacity values present only for row 25's new cases (Plan `Assumptions`).

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Row 25's server wiring tests: tracker reaches both write handlers, critical refuses while `dry_run` stays available, the `/health` body carries the level (`AC-3` live half in Phase 8).

## Completion criteria

- Every mdq guarded write and the health body run through the sampler's tracker, and the live `/health` body reports a recorded `mdq` level (`AC-2`, `AC-3`).

## Out of Scope

- Sampler internals (row 22); the docstring text in `health_check.py` (row 24); governance/docs text (rows 27 to 31).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Construct the sampler at startup and wire the three call sites (`REQ-011`) | Completed | 2026-12-19 | 2026-12-19 | `MdqCapacitySampler(_cfg)` constructed once as module-level `_capacity` next to `_cfg`/`_service` (no measurement at construction); `_capacity.refresh()` then `capacity=_capacity.tracker` at `_handle_index_paths`, `_handle_refresh_index`, and the `/health` handler's `check_health(...)` call |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests landed in row 25's file; existing mdq tests re-run, not edited |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check/format and mypy clean on `mdq_server.py`; whole `tests/mcp_servers/` tree: 4810 passed, 4 skipped (no import-path test broke; the sampler never raises at construction) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | row 24 holds the docstring text |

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
- **Requirement ID**: `REQ-011` (mdq server passes the tracker to its write gates and health)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/mcp_servers/mdq/mdq_server.py`
