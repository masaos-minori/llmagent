## Goal

Give `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` its own capacity input, so the ready-state assertion at `tests/mcp_servers/mdq/test_mdq_health_endpoint.py:232` reads a level the test supplies instead of a level a host measurement recorded in the process-global sampler (REQ-002, REQ-003).

## Scope
**Release unit**: seam and pins

Frozen row 2 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`. One file is modified: this test file, and only the autouse fixture is added; no assertion changes. The host-independence pins belong to rows 1 and 3.

## Assumptions

- Step 3a re-verified the Plan's citations for this row: the helper patches only `mdq_server._cfg` (`tests/mcp_servers/mdq/test_mdq_health_endpoint.py:161`, patch at `:163`), `TestHealthEndpointReady` starts at `:173`, the asserted ready state is at `:232`. No Plan correction was needed; the report-only citation-drift findings are recorded in the Plan's Assumptions.
- The stand-in shape is the one defined in row 1's document (`implementations/20261220-153420_01_tests_mcp_servers_mdq_test_mdq_health.py.md`): no-op `refresh()`, test-owned tracker pinned to `ok` for store `mdq`. The Plan assigns the fixture to each of the three files, so the shape is repeated here rather than lifted into a shared helper module; a new shared helper would be an additional target file the frozen table does not list.
- A fresh tracker records the supplied level directly (`scripts/shared/capacity_metrics.py:237`), so pinning `ok` needs no revalidation samples.

## Design decisions

- Autouse per test with the module attribute restored after the test, so no capacity state crosses tests within an xdist worker (Plan Design, decision D1).
- The fixture overrides only the capacity input, matching the file's existing convention of supplying the startup result explicitly (`tests/mcp_servers/mdq/_startup.py:10`).

## Alternatives considered

- Keeping the file's current reliance on the import-time sampler: rejected, because the readiness assertion then depends on the host filesystem, which is the condition the Issue filed (REQ-002).

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_health_endpoint.py`

### Procedure
Add the autouse fixture `capacity_seam` (new) that replaces `mdq_server._capacity` for the duration of each test with the stand-in `_SeamSampler` (new): `refresh()` performs no measurement, `tracker` returns a test-owned `RevalidationTracker` pinned to `ok` for store `mdq` through `record("mdq", CapacityLevel.OK, True)`. Restore the module attribute after the test. No assertion is changed.

### Method
The endpoint handler reads `mdq_server._capacity` on each call (`scripts/mcp_servers/mdq/mdq_server.py:547`) and passes `_capacity.tracker` to `check_health` at `:549`, so patching the module attribute is the whole seam. The existing `_get_health` helper and `_startup` result stay as they are.

### Details
The stand-in needs only `refresh()` and `tracker`; no store path is read. Imports needed: `RevalidationTracker` and `CapacityLevel` from `shared.capacity_metrics`, and the store key literal `"mdq"` (`scripts/mcp_servers/mdq/mdq_capacity.py:34`); `pytest` and `mdq_server` are already imported.

## Compatibility considerations

The file keeps `pytest.mark.contract` (`tests/mcp_servers/mdq/test_mdq_health_endpoint.py:39`), so it stays inside the default selection the Plan's validation runs.

## Security considerations

The seam supplies the level instead of a filesystem measurement; `tests/conftest.py` still closes every `/opt/llm` path (REQ-005). No file is written and no port is bound.

## Rollback considerations

N/A: revert the commit (test-only change in one commit).

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_health_endpoint.py -p no:randomly` — green, with `ok` reported from the pinned level.
- Gates on this file: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` per `rules/toolchain.md` (REQ-007; AC-004).

## Completion criteria

The ready-state assertions in this file pass with the level supplied by the test, and no assertion was weakened (REQ-003, AC-003).

## Out of Scope

The three production mdq files, `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, the other two test files of the Plan, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse `capacity_seam` (new) fixture (REQ-002; Plan Phase 2) | Completed | — | — | `tests/mcp_servers/mdq/test_mdq_health_endpoint.py` cycle 2026-12-20: autouse seam added, no assertion changed; file green (21 passed); full selection green (20200 passed, 1 skipped); ruff format/check, mypy --no-namespace-packages, bandit clean |
| 2 | Run the file and the gates (REQ-003, REQ-006, REQ-007) | Completed | — | — | no docs change: `Documentation Impact` is None cycle 2026-12-20: autouse seam added, no assertion changed; file green (21 passed); full selection green (20200 passed, 1 skipped); ruff format/check, mypy --no-namespace-packages, bandit clean |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking and the seam holds under either branch | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the deterministic capacity seam), `REQ-003` (assertions unchanged)
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-153420
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health_endpoint.py`
