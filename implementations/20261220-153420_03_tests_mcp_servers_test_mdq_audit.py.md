## Goal

Give `tests/mcp_servers/test_mdq_audit.py` its own capacity input, so the audit write-count assertions read a level the test supplies instead of a level a host measurement recorded in the process-global sampler, and add the pin that proves the asserted result no longer changes when the host would classify `critical` (REQ-002, REQ-004).

## Scope
**Release unit**: seam and pins

Frozen row 3 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`. One file is modified: this test file. The existing fixtures (`audit` at `tests/mcp_servers/test_mdq_audit.py:36`, `service` at `:54`, `client` at `:74`) and every existing assertion stay unchanged.

## Assumptions

- Step 3a re-verified the Plan's citations for this row against current source: the assertions are at `tests/mcp_servers/test_mdq_audit.py:148` and `:171`, the handler reads `mdq_server._capacity` at `scripts/mcp_servers/mdq/mdq_server.py:290` and `:302`, and the write guard `scripts/mcp_servers/mdq/mdq_service.py:158-176` refuses at `:173`, before the lock is acquired. No Plan correction was needed; the report-only citation-drift findings are recorded in the Plan's Assumptions.
- The reported `KeyError: 'indexed_count'` is the refusal shape: a `critical` level refuses the write before the audit detail is built, so the persisted detail carries the error shape without the counts. This is the behavior `f57033105` intended, and this row does not change the guard.
- The stand-in shape is the one defined in row 1's document (`implementations/20261220-153420_01_tests_mcp_servers_mdq_test_mdq_health.py.md`), repeated here because the Plan's frozen rows assign the fixture to each file.
- The pin stays red when the seam is removed, because a real sampler would classify the patched host reading as `critical` against the thresholds `config/mdq_mcp_server.toml:36-37` declares, which this Plan does not change (REQ-007).

## Design decisions

- Autouse per test with the module attribute restored after the test, matching this file's existing autouse `audit` fixture convention (`tests/mcp_servers/test_mdq_audit.py:36`), so no capacity state crosses tests within an xdist worker (Plan Design, decision D1).
- The pin asserts the write completes with its counts under the pinned `ok` level while the supplied host condition would classify `critical`, which is the failure mode the Issue recorded.

## Alternatives considered

- Adding the pin to the baseline or marking it `xfail`: forbidden by the Plan (REQ-007).
- Asserting the refusal path instead of the counts: rejected, because the file's contract is the audit detail shape, and the refusal path is already the production behavior the guard documents.

## Implementation
### Target file
`tests/mcp_servers/test_mdq_audit.py`

### Procedure
1. Add the autouse fixture `capacity_seam` (new) that replaces `mdq_server._capacity` for the duration of each test with the stand-in `_SeamSampler` (new): `refresh()` performs no measurement, `tracker` returns a test-owned `RevalidationTracker` pinned to `ok` for store `mdq` through `record("mdq", CapacityLevel.OK, True)`. Restore the module attribute after the test.
2. Add the host-independence pin `test_host_disk_condition_does_not_change_the_write_counts` (new) in `TestIndexPathsAudit`: with the seam in place, patch `shutil.disk_usage` to a reading below the configured critical gate, post `index_paths` through the existing `client` fixture, and assert the response is 200 and the persisted `details_json` carries `indexed_count`, `skipped_count`, `failed_count` as the existing assertions read them.

### Method
Patch the module attribute at call time: the handlers consult `mdq_server._capacity` per request (`scripts/mcp_servers/mdq/mdq_server.py:290`, `:302`), so the seam is the only capacity input the guarded write sees. Keep the existing `audit` fixture ordering, the `service` fixture, and the `_only_record(persisted_records)` reading; the pin adds no new assertion style, only the supplied host condition.

### Details
Imports needed for the fixture: `RevalidationTracker` and `CapacityLevel` from `shared.capacity_metrics`, and `shutil` for the pin; the store key literal `"mdq"` (`scripts/mcp_servers/mdq/mdq_capacity.py:34`). A fresh tracker records the supplied level directly (`scripts/shared/capacity_metrics.py:237`). The file has no `pytestmark`, so it stays in the default selection through the marker filter.

## Compatibility considerations

The audit-detail contract this file asserts is unchanged; the guard and the error-code vocabulary are not touched, so no doc contract changes (`Documentation Impact` is None in the Plan).

## Security considerations

The seam supplies the level instead of a filesystem measurement; `tests/conftest.py` still closes every `/opt/llm` path (REQ-005). The pin patches only a function, writes no file, and binds no port.

## Rollback considerations

N/A: revert the commit (test-only change in one commit).

## Validation plan

- `uv run pytest tests/mcp_servers/test_mdq_audit.py -p no:randomly` — green, and the pin is red when the seam fixture is removed while the patched host reading is supplied.
- Gates on this file: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` per `rules/toolchain.md` (REQ-007; AC-004).

## Completion criteria

The write-count assertions pass with the level supplied by the test, and the added pin fails when the seam is absent, which confirms the asserted result no longer depends on the host measurement (REQ-004, AC-002).

## Out of Scope

The three production mdq files, `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, the other two test files of the Plan, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse `capacity_seam` (new) fixture and the host-independence pin (REQ-002, REQ-004; Plan Phase 2 and Phase 3) | Completed | — | — | `tests/mcp_servers/test_mdq_audit.py` cycle 2026-12-20: seam and pin added; file green (17 passed), pin red when the seam is removed (mutation check shows the refusal shape); ruff format/check, bandit clean; mypy on this file reports its pre-existing object-index pattern (21 at baseline, 24 with the pin) and tests/mcp_servers is outside the mypy gate scope (files = scripts/, tests/eventbus, tools), which is clean at 713 source files |
| 2 | Run the file and the gates (REQ-003, REQ-006, REQ-007) | Completed | — | — | no docs change: `Documentation Impact` is None cycle 2026-12-20: seam and pin added; file green (17 passed), pin red when the seam is removed (mutation check shows the refusal shape); ruff format/check, bandit clean; mypy on this file reports its pre-existing object-index pattern (21 at baseline, 24 with the pin) and tests/mcp_servers is outside the mypy gate scope (files = scripts/, tests/eventbus, tools), which is clean at 713 source files |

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
- **Requirement ID**: `REQ-002` (the deterministic capacity seam), `REQ-004` (the host-independence pin)
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-153420
- **Related target files**: `tests/mcp_servers/test_mdq_audit.py`
