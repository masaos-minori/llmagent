## Goal

Create the mdq server wiring tests: the tracker reaches both write handlers, critical refuses a write while `dry_run` stays available, and the health body reports the level (`REQ-012`, the per-store proof for `mdq.sqlite`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the new test file `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`.
- Out of scope: the sampler and server rows (22, 23); the existing posture/config mdq tests (re-run, not edited).

## Assumptions
- Existing mdq test fixtures provide server state and temp stores; recorded levels come from the sampler against real thresholds except where a case forces a critical pair.

## Design decisions

- Drive the wiring through the server's handler layer with a `StartupConfig`-shaped fixture carrying the configured pairs and a temp `mdq` store, so assertions prove the production construction path (row 23) rather than a synthetic tracker hand-off (AC-2's "owning process" shape; existing mdq tests supply synthetic trackers only).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` (new)

### Procedure
1. Write-write gate cases: with a recorded critical level, the `index_paths` write path is refused and `dry_run` mode still completes (mdq AC-4 contract); with an ok level both handlers complete.
2. Health case: after a sampler refresh against the temp store, the `check_health` body's corpus capability carries the recorded level mapping (critical maps to `degraded` with the capacity reason code, `scripts/mcp_servers/mdq/health_check.py:95-115`), and an ok level keeps `ok`.
3. Construction case: assert the tracker the handlers hold is the sampler's tracker built from configured thresholds (Plan `Risks`: a silent failure to sample must not look like activation).

### Method
Reuse the existing mdq test fixture helpers in `tests/mcp_servers/mdq/` for server state and temp stores; levels come from the sampler recording against real thresholds, not from stubbed trackers, except where a case needs a forced critical pair (tiny warning/critical values against the temp file).

### Details
- The Phase 5 gate runs the whole `tests/mcp_servers/` tree (Plan Validation plan) to keep `test_posture_gate_start_path.py` and neighbours green (Plan `Risks`).

## Compatibility considerations
N/A: additive or text-only change; the re-runs in the Validation plan cover existing behavior.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py tests/mcp_servers/mdq/test_mdq_health_posture.py tests/mcp_servers/mdq/test_mdq_config.py -q` — all pass (AC-2, AC-3 test half).

## Completion criteria

- A test shows the mdq process passes its tracker to its write gates and health read, refuses at critical while `dry_run` stays available, and reports a recorded level in the health body (`AC-2`, `AC-3`).

## Out of Scope

- Sampler internals (row 22); the integration entry-point case (row 26); the live `/health` check (Plan Phase 8, row 23's completion).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the wiring test cases (`REQ-012`) | Completed | 2026-12-19 | 2026-12-19 | `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` (11 cases): `TestWriteHandlerGate` (critical refuses both write handlers, `dry_run` stays available at critical, ok admits both; tracker identity pinned through `call_args.kwargs` spies on `_service`), `TestHealthBody` (critical maps to `degraded` + capacity reason code, ok stays `ok`, the `/health` handler refreshes then passes the sampler's tracker), `TestSamplerConstruction` (server state holds the sampler, construction records no level, only `mdq` measured, freshness window via monkeypatched `time`, report-only failure keeps the last level and logs) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff check/format clean; targeted run 11 passed; whole `tests/mcp_servers/` tree: 4810 passed, 4 skipped |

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
- **Requirement ID**: `REQ-012` (per-store tracker wiring proof for mdq)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py`
