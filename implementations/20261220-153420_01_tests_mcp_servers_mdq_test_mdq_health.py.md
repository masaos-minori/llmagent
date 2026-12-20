## Goal

Give `tests/mcp_servers/mdq/test_mdq_health.py` its own capacity input, so the ready-state assertion reads a level the test supplies instead of a level a host measurement recorded in the process-global sampler (REQ-002, the seam; REQ-004, the host-independence pin).

## Scope
**Release unit**: seam and pins

Frozen row 1 of `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`. One file is modified: this test file. The three production mdq files are verify-only rows of the same Plan and get their own documents; nothing outside this file changes.

## Assumptions

- The Plan's cause decision (fixture gap, not a code regression) is recorded in the Plan's Background with the injection demonstration as evidence; this document implements only the test side.
- Step 3a re-verified the Plan's citations for this row against current source: `_get_health` patches only `mdq_server._cfg` (`tests/mcp_servers/mdq/test_mdq_health.py:62`), the ready assertion is at `:124`, the unchanged pin is at `:125`, and the health handler consults the module-level sampler at `scripts/mcp_servers/mdq/mdq_server.py:547` before passing `_capacity.tracker` at `:549`. No Plan correction was needed; the report-only citation-drift findings are recorded in the Plan's Assumptions.
- Step 3a correction in this cycle (2026-12-20): the freshness-window citation below was `mdq_capacity.py:71`, which is `def refresh`; the gate itself is the `self._last_sample is not None and now - self._last_sample <= _FRESHNESS_WINDOW_SECONDS` test at `scripts/mcp_servers/mdq/mdq_capacity.py:80-81`. Corrected citation, same claim.
- The pin is mutation-sensitive because a missing seam leaves a real sampler, and the patched host reading supplied by the pin is what that sampler would classify as `critical`; the pin stays red when the seam is removed.
- The patched reading is classified against the thresholds `config/mdq_mcp_server.toml:36-37` declares (warning 20000 MB, critical 5000 MB), which this Plan does not change (REQ-007), so the pin's host condition is defined against the configured pair, not against a test-supplied pair.

## Design decisions

- The seam is an autouse fixture restored after each test, matching the audit file's autouse convention, so xdist workers and the full selection see no cross-test capacity state (Plan Design, decision D1).
- The stand-in supplies a level rather than pinning the existing global tracker, because a no-op `refresh` cannot be silently re-measured inside the freshness window (`scripts/mcp_servers/mdq/mdq_capacity.py:80-81`).

## Alternatives considered

- A shared fixture in `tests/mcp_servers/conftest.py`: rejected for this row, because the Plan's frozen rows put the seam in each of the three files and a conftest fixture would widen the change to the other modules that share that conftest.
- Loosening the ready assertion to accept any level: forbidden by the Plan (REQ-003, REQ-007).

## Implementation
### Target file
`tests/mcp_servers/mdq/test_mdq_health.py`

### Procedure
1. Add the autouse fixture `capacity_seam` (new) that replaces `mdq_server._capacity` for the duration of each test with the stand-in `_SeamSampler` (new): `refresh()` performs no measurement, `tracker` returns a test-owned `RevalidationTracker` pinned to `ok` for store `mdq` through `record("mdq", CapacityLevel.OK, True)`. Restore the module attribute after the test.
2. Add the host-independence pin `test_host_disk_condition_does_not_change_the_ready_state` (new): with the seam in place, patch `shutil.disk_usage` to a reading below the configured critical gate, read `/health` through the existing `_get_health` helper, and assert the ready body still reports `ok` with `degraded_reasons == ()`, the same assertion shape as `tests/mcp_servers/mdq/test_mdq_health.py:124` and `:125`.

### Method
Patch the module attribute at call time, not the config: the health handler reads `mdq_server._capacity` on each call (`scripts/mcp_servers/mdq/mdq_server.py:547`, `:549`), so `patch.object(mdq_server, "_capacity", seam)` is the whole seam. Keep the existing `_get_health` helper and the existing `_startup` explicit startup result; the fixture overrides only the capacity input so a failure still names the input under test (`tests/mcp_servers/mdq/_startup.py:10`).

### Details
- The stand-in needs only the two members the read path uses: `refresh()` and `tracker`; no `CapacityCollector` construction, so no store path is read.
- A fresh tracker records the supplied level directly (`scripts/shared/capacity_metrics.py:237`), so the pin's `ok` level needs no revalidation samples; the tracker must be built per test, not reused.
- The existing degraded and unavailable tests in this file stay unchanged: they pin dependency failures through the supplied startup result and do not read a measured level (REQ-003).
- Imports needed for the fixture: `RevalidationTracker` and `CapacityLevel` from `shared.capacity_metrics`, `shutil` for the pin, and the store key literal `"mdq"` (`scripts/mcp_servers/mdq/mdq_capacity.py:34`); `mdq_server` is already imported.

## Compatibility considerations

The file keeps `pytest.mark.contract` (`tests/mcp_servers/mdq/test_mdq_health.py:30`), so it stays inside the default selection the Plan's validation runs. `tests/mcp_servers/mdq/test_mdq_capacity_wiring.py` is the production-measurement control and must stay green: it asserts classification from real measurements and the handler convention against its own sampler construction, so the seam must not contradict it.

## Security considerations

The seam supplies the level instead of a filesystem measurement, and `tests/conftest.py` still closes every `/opt/llm` path (REQ-005); the pin patches only a function, writes no file, and binds no port.

## Rollback considerations

N/A: revert the commit (test-only change in one commit).

## Validation plan

- `uv run pytest tests/mcp_servers/mdq/test_mdq_health.py -p no:randomly` — green, and red when the seam fixture is removed while the patched host reading is supplied.
- `uv run pytest tests/mcp_servers/mdq/test_mdq_capacity_wiring.py -p no:randomly` — control stays green.
- Gates on this file: `uv run ruff format --check` and `uv run ruff check`, `uv run mypy --no-namespace-packages`, `uv run bandit` per `rules/toolchain.md` (REQ-007; AC-004).

## Completion criteria

The ready-state assertions in this file pass with the level supplied by the test, and the added pin fails when the seam is absent, which confirms the asserted result no longer depends on the host measurement (REQ-004, AC-002).

## Out of Scope

The three production mdq files, `config/mdq_mcp_server.toml` thresholds, the known-failures baseline, the other two test files of the Plan, and the eventbus health flakiness filed as `ebhealth001`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the autouse `capacity_seam` (new) fixture and the host-independence pin (REQ-002, REQ-004; Plan Phase 2 and Phase 3) | Completed | — | — | `tests/mcp_servers/mdq/test_mdq_health.py` cycle 2026-12-20: fixture and pin added; file green with seam, pin red when seam removed (mutation check); wiring control green; ruff format/check, mypy --no-namespace-packages, bandit pass |
| 2 | Run the file and the wiring control, then the gates (REQ-003, REQ-006, REQ-007) | Completed | — | — | no docs change: `Documentation Impact` is None cycle 2026-12-20: fixture and pin added; file green with seam, pin red when seam removed (mutation check); wiring control green; ruff format/check, mypy --no-namespace-packages, bandit pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker; UNK-01 and UNK-02 are non-blocking and the fix holds under either branch | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no separate Unknown or Risk issue filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (the deterministic capacity seam), `REQ-003` (assertions unchanged), `REQ-004` (the host-independence pin)
- **Source issue**: `issues/20261220-110343_mdqcap001_mdq-capacity-test-failures.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261220-150331_mdqcap001_mdq-tests-read-the-process-global-capacity-tracker.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-153420
- **Related target files**: `tests/mcp_servers/mdq/test_mdq_health.py`
