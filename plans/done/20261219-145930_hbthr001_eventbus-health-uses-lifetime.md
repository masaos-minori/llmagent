## Goal
- Make `/health` decide `lock_wait_high` and `query_duration_high` from a windowed average of the two database histograms instead of the process-lifetime average, so the two capacity reasons reflect the current database state and clear after a quiet window, while the reason strings, response schema, 503 and readiness semantics, the threshold constants, and the `/metrics` exposition stay unchanged.

## Priority
Medium

## Scope
- **In-Scope**:
  - A windowed-average helper in `scripts/eventbus/route_helpers.py` that replaces `get_histogram_avg`, using only the `prometheus_client` public API plus in-process state.
  - In-process window state keyed by the collector object, bounded, and resettable per test.
  - Reason classification in `scripts/eventbus/health_route.py` switched to the windowed average, with the first-read rule.
  - Unit tests for the helper and for `/health` in both directions (burst-then-quiet, sustained above threshold), plus the regression run of the existing health tests.
  - An autouse function-scoped reset for the window state in `tests/eventbus/conftest.py`.
  - `docs/24_eventbus/eventbus_10_health_endpoint.md`: window definition, first-read rule, recovery behaviour, and the replaced lifetime behaviour stated as an operational change.
  - `docs/24_eventbus/eventbus_08_reference_api.md`: the generated route-helpers row regenerated for the replaced helper.
- **Out-of-Scope**:
  - The threshold constants `0.01` and `0.05` in `scripts/eventbus/health_route.py`.
  - Every other `/health` reason, the capacity guard (SHARED-006), the health tiers, and the deployment gate.
  - The `/metrics` exposition format, and any new metric exposing the windowed average (decision D3).
  - Making the window length a configuration setting (decision D1 uses the read interval, so no `config/eventbus.toml` or `scripts/eventbus/config.py` change).
  - The test-side fixes already Frozen by the testflaky002 Plan.
  - `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` INV-22: the capacity-only 503 semantics do not change.
  - `docs/00_index.md`: its Event Bus task-scope table has no health-endpoint row; the health document is reached through the Event Bus document guide, so the index is not edited.
- **Dependencies**: coordination only with the testflaky002 Plan, whose `tests/eventbus/conftest.py` fixture is Frozen but whose procedure is not yet executed; no ordering dependency, because this Plan adds its own autouse fixture that composes with it rather than editing that fixture.
  - **Depends on**: N/A: none

## Background
- `scripts/eventbus/route_helpers.py` defines three module-level collectors (`_db_lock_wait_time`, `_db_query_duration`, `_db_lock_contention`, lines 18-29) and `get_histogram_avg` (line 32), which sums the `_sum` and `_count` samples from `collect()` and returns `sum / count`: an average over every observation since registration, with no way to reset it.
- `scripts/eventbus/health_route.py` imports `get_histogram_avg` (line 30) and `get_counter_value` (line 28), calls them at lines 184-186, and adds `lock_wait_high` when the average exceeds `0.01` (line 192) and `query_duration_high` when it exceeds `0.05` (line 194). Both are capacity-only reasons: they produce HTTP 503 while `liveness` and `readiness` stay true (ADR-006 INV-22). The `metrics` block at lines 352-356 echoes the same values rounded to six digits.
- `docs/24_eventbus/eventbus_10_health_endpoint.md` is the canonical description of the health reasons; its Degraded Reasons table states the two reasons as "The average ... exceeds its threshold" (lines 58-59) and its Metric Semantics section (line 102) states only that the two measurements are independent. It is the document the window semantics must be recorded in.
- `docs/24_eventbus/eventbus_08_reference_api.md` holds the generated block (`AUTO-GENERATED: generate_reference_table.py eventbus-class-function-reference`, lines 45-150); the `route_helpers.py` `get_histogram_avg` row is line 139, inside that block, so a replaced public helper must be regenerated with the generator, not hand-edited.
- `tests/eventbus/conftest.py` has the `_ensure_route_helpers_metrics_registered` helper (lines 18-34) and three autouse function-scoped reset fixtures (`_reset_db_conn_state`, `_reset_auth_state`, `_fast_sse_poll`, lines 37, 55, 77). The metrics-reset fixture described by the testflaky002 Plan is not in the file: its procedure `implementations/20261219-120005_01_tests_eventbus_conftest.py.md` is written and unexecuted, so the fresh-collector fixture is a planned addition, not current code.
- `tests/eventbus/test_eventbus_route_helpers_metrics.py` unregisters every collector in its own fixture (line 116 loop) and calls the conftest helper mid-test, and `tests/eventbus/test_eventbus_health.py` asserts `metrics` values (lines 392-403) and the 0.0 graceful-degradation values (lines 424-426). No existing test drives `lock_wait_high` or `query_duration_high` from real observations; only `tests/deploy/test_setup_services_eventbus.py` uses the two strings as mock JSON text (lines 36, 53).

## Problem
Because the averages are cumulative over the whole process lifetime:
- A transient lock-contention burst permanently raises the average; under low traffic new samples never dilute it, so `/health` can report `lock_wait_high` or `query_duration_high` (503) for hours after the database is healthy again.
- Conversely, a long healthy history dilutes fresh degradation and delays detection of an ongoing contention problem.
- Prometheus histograms are designed for windowed consumption; computing an in-process lifetime average inside the endpoint inverts that contract.
- Citation drift: the Issue cites the testflaky002 Plan as `plans/20261219-092618_testflaky002_parallel-run-flakes.md`; that document is now archived at `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md`. The reference is read through the archived document; no re-analysis is needed (shift-only). The Issue's statement that the test-side fix is "already Frozen and implemented" is correct only for the Frozen design: the procedure is unexecuted, so `tests/eventbus/conftest.py` has no metrics-reset fixture yet (checked in Step 2).

## Reason for Change
`/health` is the operational signal for core infrastructure. A 503 that persists after the database recovered, and a 503 that arrives late during real contention, both mislead monitoring and incident decisions. The test-side symptom is already handled by the Frozen testflaky002 Plan; the production design decision is the open item this Plan closes.

## Implementation Intent
Adopt the rate-based window: keep the last `(_sum, _count)` snapshot per histogram in in-process state inside `scripts/eventbus/route_helpers.py`, and derive `delta_sum / delta_count` between successive `/health` reads. The window is the interval between successive reads, so no window-length constant and no configuration key is introduced. Do not build an explicit sample buffer (decision D1 alternatives), do not change the `/metrics` exposition, do not change the thresholds, and keep the window state confined to `scripts/eventbus/`.

## Requirements
- `REQ-001`: `scripts/eventbus/route_helpers.py` exposes one public windowed-average helper that replaces `get_histogram_avg` and uses only the `prometheus_client` public API plus in-process state; no new external dependency.
- `REQ-002`: Window state is keyed by the collector object, so a freshly registered collector has no baseline, and the state is bounded: it holds one snapshot per live collector and never a history of observations.
- `REQ-003`: First-read rule: a read with no baseline records the baseline and adds no window-based degraded reason; the `metrics` fields report `0.0` when no window data exists (no baseline, or a window with no observations).
- `REQ-004`: `scripts/eventbus/health_route.py` classifies `lock_wait_high` and `query_duration_high` from the windowed average; the `0.01` and `0.05` constants stay byte-identical.
- `REQ-005`: Response schema stays stable: same `metrics` keys and value types, same reason strings, same 503 status, same `liveness` and `readiness` semantics, and the existing graceful-degradation behaviour (helper exception path yields `0.0` and no reason).
- `REQ-006`: The window state is resettable per test by an autouse function-scoped fixture in `tests/eventbus/conftest.py`, in the same style as the existing autouse reset fixtures, and composes with the testflaky002 planned fresh-collector fixture without editing that procedure.
- `REQ-007`: `/health` stays cheap and lock-free for these reasons: in-process metric reads only, no additional database access, and no lock or mutex around the window state.
- `REQ-008`: Unit tests cover both directions: a burst followed by a quiet window reports healthy, and sustained above-threshold observations are reported within one window.
- `REQ-009`: `docs/24_eventbus/eventbus_10_health_endpoint.md` states the window definition, the first-read rule, the recovery behaviour, and the replaced lifetime behaviour as an operational change, as active prose in an existing section (no `Migration Notes` section, which `tools/check_docs_quality.py` rejects in active sections).
- `REQ-010`: The `/metrics` exposition is unchanged: the window state is not read by the metrics handler, and the three collectors keep their cumulative output.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Replace `get_histogram_avg` with a public windowed-average helper, add the collector-keyed snapshot state and a `reset_window_state()` function. | The lifetime average is the defect; the helper is the only place that reads the histogram samples, and the window state must live in the same module as the collectors. | `REQ-001`, `REQ-002`, `REQ-003`, `AC-001`, `AC-002` | `scripts/eventbus/route_helpers.py` lines 18-29 (module-level collectors), line 32 (`get_histogram_avg`, `sum / count` from `collect()`), `time` already imported at line 5 (the row said line 4; corrected in the procedure cycle); file 6281 B against the 32768 B gate (checked in Steps 2 and 3) | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Verified |
| `scripts/eventbus/health_route.py` | Read the windowed average for the two capacity reasons and apply the first-read rule; keep the `metrics` block keys and the thresholds. | The reason classification is the runtime-facing contract that changes semantics while staying schema-stable. | `REQ-004`, `REQ-005`, `AC-003`, `AC-004`, `AC-005` | `scripts/eventbus/health_route.py` line 30 (import), lines 184-186 (helper calls), lines 192 and 194 (`> 0.01`, `> 0.05`), lines 352-356 (`metrics` block), lines 170-181 (`degraded_reasons` assembly) (checked in Step 2) | `tests/eventbus/test_eventbus_health.py` | Verified |
| `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Add unit tests for the windowed helper: first read establishes the baseline and returns no window value, a second read returns the delta average, an empty window returns no value, and the exception path still yields `0.0`. | The helper contract (`REQ-001` to `REQ-003`) has no current test; this file is the existing home of the route-helpers metric tests and its fixture flow must keep working. | `REQ-008`, `AC-001`, `AC-006` | Fixture that unregisters every collector at line 116 and calls `_ensure_route_helpers_metrics_registered()` mid-test (lines 129, 143, 161, 214); existing tests observe samples through `_run_with_lock` (lines 129-143) (checked in Step 2) | itself | Verified |
| `tests/eventbus/test_eventbus_health.py` | Add end-to-end tests for both directions: burst-then-quiet returns 200 without the two reasons within one window, and sustained above-threshold observations return 503 with the matching reason within one window. | The Issue's Acceptance Criteria are behaviour-level and must be proven through the endpoint, not only through the helper. | `REQ-008`, `AC-004`, `AC-005` | `tests/eventbus/test_eventbus_health.py` line 392 (`test_health_endpoint_metrics_accessible` asserts the `metrics` keys), lines 405-426 (graceful degradation asserts `0.0`), line 486 (`test_new_degraded_reasons_do_not_change_liveness_or_readiness`) (checked in Step 2) | itself | Verified |
| `tests/eventbus/conftest.py` | Add an autouse function-scoped fixture that calls `reset_window_state()` before each test, keeping the existing helper and the three fixtures unchanged. | Without a per-test window reset, the first read after a prior test's samples can classify from another test's window, which reintroduces the flake the testflaky002 Plan fixed. | `REQ-006`, `AC-007` | `tests/eventbus/conftest.py` lines 18-34 (helper), lines 37, 55, 77 (three autouse fixtures); no metrics-reset fixture exists today; the precedent comment names `tests/mcp_servers/mdq/conftest.py::_reset_mdq_state_for_testing()` (checked in Step 2) | itself; `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Verified |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | State the window definition, the first-read rule, and the recovery behaviour, and state that the two reasons are now window-based; update the two Degraded Reasons rows. | This document is the canonical description of the health reasons, and the Issue requires the window semantics documented. | `REQ-009`, `AC-008` | Lines 14-20 canonical claim, lines 58-59 (the two reason rows), line 102 (Metric Semantics section), 9927 B against the 65536 B `check_docs_structure.py` limit (checked in Steps 2 and 3) | `tests/tools/test_check_docs_quality.py` (checker gate, no test pinning this file) | Verified |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Regenerate the guarded `eventbus-class-function-reference` block so the `route_helpers.py` row reflects the replaced helper. | The `get_histogram_avg` row is inside a generated block; hand-editing it fails the generated-block gate. | `REQ-001`, `REQ-009`, `AC-008` | Lines 45-150 (`AUTO-GENERATED: generate_reference_table.py eventbus-class-function-reference`), line 139 (`route_helpers.py` `get_histogram_avg` row), 18242 B against the same limit (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |
| `registry/manifests/eventbus_api.yaml` | Regenerate the committed eventbus manifest entry for the replaced helper with `generate_reference_table.py --type eventbus --manifests`; the doc block is re-rendered from the regenerated manifest, not hand-edited. | The committed manifest is the source the guarded block is rendered from, and `--check` exits 1 when a committed manifest drifts from live sources, so the manifest itself is a change target, not the doc row alone. | `REQ-001`, `REQ-009`, `AC-009` | Lines 477-479 (`file: scripts/eventbus/route_helpers.py`, `kind: function`, `name: get_histogram_avg`, `signature: def get_histogram_avg(hist) -> float`); `rules/tool-gates.md` row for generated-reference domains; `tools/TOOL_DESCRIPTIONS.md` line for `generate_reference_table.py` (`--manifests` writes `registry/manifests/*.yaml` then re-renders the blocks) (checked in Step 3) | `tests/tools/test_generate_reference_table.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | INV-22 and Decision Detail 20 hold the capacity-signal-list wording and the cited test `tests/eventbus/test_eventbus_health.py::TestCapacityRetentionSignals`; read to confirm no ADR wording changes because the 503 semantics stay the same. | `REQ-005`, Out-of-Scope |
| `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md` | The Frozen plan whose `tests/eventbus/conftest.py` fixture semantics this Plan must not reintroduce a flake against; read through the archived path. | `REQ-006`, Dependencies |
| `implementations/20261219-120005_01_tests_eventbus_conftest.py.md` | The unexecuted procedure for that fixture: its steps keep the helper and the existing fixtures unchanged, so this Plan's fixture must be additive and independent. | `REQ-006` |
| `tests/deploy/test_setup_services_eventbus.py` | Uses `lock_wait_high` as mock JSON text only (lines 36, 53); read to confirm the plan does not need to touch it. | `REQ-005` |
| `scripts/eventbus/config.py`, `config/eventbus.toml` | Read to confirm no window or threshold configuration exists (`0.01` and `0.05` are literals in `health_route.py`, not config keys), so no configuration reference doc row is needed. | Out-of-Scope, `REQ-004` |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | Read for the threshold-wording convention: signal thresholds are configuration, the two average thresholds are not, so the window rule belongs in the health document only. | `REQ-009` |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Line 39 already maps the health endpoint document; this is how the health doc is reached without a `docs/00_index.md` row. | `REQ-009`, Out-of-Scope |

## Acceptance Criteria
- `AC-001`: A unit test proves the helper returns no window value on the first read and the delta average on the second read (`REQ-001`, `REQ-003`).
- `AC-002`: A unit test proves an empty window returns no window value and that the exception path still returns `0.0` (`REQ-001`, `REQ-003`, `REQ-005`).
- `AC-003`: A test records a contention burst, advances past one window with quiet traffic, then samples `/health` and expects HTTP 200 without `lock_wait_high` or `query_duration_high` (`REQ-008`).
- `AC-004`: A test with sustained above-threshold observations expects HTTP 503 with the matching reason within one window (`REQ-008`).
- `AC-005`: All existing `tests/eventbus/` health tests pass unchanged, including the `metrics` key and `0.0` degradation assertions (`REQ-005`).
- `AC-006`: `uv run pytest tests/eventbus -q` and `uv run pytest tests/eventbus -n logical -q` pass, with `tests/eventbus/test_eventbus_route_helpers_metrics.py` and `tests/eventbus/test_eventbus_health.py` green in both modes, so the reset fixture does not reintroduce order dependence (`REQ-006`, `REQ-008`).
- `AC-007`: `uv run lint-imports`, `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy` report no findings on the changed `scripts/` files (`REQ-001`, `REQ-002`).
- `AC-008`: The health documentation states the window definition, the first-read rule, and the recovery behaviour, and the generated reference row matches the regenerated block (`REQ-009`).
- `AC-009`: `uv run python tools/generate_reference_table.py --check` reports no drift for the eventbus domain after regeneration (`REQ-001`, `REQ-009`).
- `AC-010`: New-line diff coverage reaches the `rules/toolchain.md` section 7 threshold of 90 percent, measured from the recorded baseline (`REQ-008`).
- `AC-011`: The two window reasons are decided from in-process state only: no database access, no lock, and no mutex appears in the changed path, and the health read cost stays in the same order as today (`REQ-007`).
- `AC-012`: The `/metrics` exposition is unchanged: the existing metrics tests still see cumulative `_sum`, `_count`, and counter values, and the metrics handler reads no window state (`REQ-010`).

## Tests
- `T-001` (`REQ-001`, `REQ-003`, `AC-001`, `AC-002`): helper unit tests in `tests/eventbus/test_eventbus_route_helpers_metrics.py` — first read, second read, empty window, exception path, and `reset_window_state()`.
- `T-002` (`REQ-008`, `AC-003`): end-to-end burst-then-quiet test in `tests/eventbus/test_eventbus_health.py`; observations are injected with fixed values so the window result is deterministic, not timing dependent.
- `T-003` (`REQ-008`, `AC-004`): sustained above-threshold test in the same file, asserting the matching reason and the readiness-true behaviour.
- `T-004` (`REQ-006`, `AC-006`): the two anchor test modules run in both serial and `-n logical` modes with the new autouse fixture, plus the registration-interop check against the mid-test helper calls.
- `T-005` (`REQ-005`, `AC-005`, `AC-007`, `AC-009`, `AC-010`): gates for the changed files, `lint-imports`, the generated-block check, and the section 7 coverage run with `diff-cover --fail-under=90`.
- `T-006` (`REQ-007`, `REQ-010`, `AC-011`, `AC-012`): read-path check on the changed helper and endpoint — the window branch calls no `run_with_db_lock` or database call and no lock object, and the existing metrics-exposition tests in `tests/eventbus/test_eventbus_route_helpers_metrics.py` still report cumulative values after the change.

## Documentation Impact
- `docs/24_eventbus/eventbus_10_health_endpoint.md`: the canonical health-reasons document; window definition, first-read rule, recovery behaviour, and the replaced lifetime behaviour as an operational change (`REQ-009`). Written as active prose in the Metric Semantics section plus the two Degraded Reasons rows; no `Migration Notes` section.
- `docs/24_eventbus/eventbus_08_reference_api.md`: regenerated block row for the helper (`REQ-001`, `REQ-009`). The block is rendered from `registry/manifests/eventbus_api.yaml`, so that committed manifest is regenerated in the same change; hand-editing either is not allowed.
- No other document: `docs/00_index.md` has no Event Bus task-scope row for the health endpoint, and the health document is already reachable through `docs/24_eventbus/eventbus_00_document-guide.md` (line 39), so the index mapping does not change. `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` is unchanged because the capacity-only 503 semantics do not change.
- `rules/` instruction files are not changed: no gate, scope, or tool behaviour changes, so no `rules/tool-gates.md` or `rules/toolchain.md` row is affected.

## Assumptions
- The window is the interval between successive `/health` reads; the plan does not fix a window length, so monitoring cadence defines the practical window (decision D1).
- The testflaky002 fixture remains unplanned-in-code at implementation time; this Plan's fixture is additive and does not depend on it, and its behaviour is correct both before and after that procedure is executed.
- Window state is touched only by the `/health` handler, so no lock is needed; concurrent reads share the same baseline progression (`REQ-007`).
- The two `metrics` fields keep reporting the value the endpoint uses for classification; their semantics change from lifetime to window while the keys and types stay.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Window length: the Issue leaves it open; decision D1 recommends the read interval with no window-length constant or configuration key. | No owner decision recorded; no existing window configuration in `config/eventbus.toml` or `scripts/eventbus/config.py` (checked in Step 3). | Advance with the recommended option; escalate only if the owner requires a fixed window, which would add `scripts/eventbus/config.py` and `config/eventbus.toml` rows. | False |
| UNK-02 | First-read behaviour: report healthy, or defer one read; decision D2 recommends establishing the baseline at the first read and reporting healthy. | No recorded rule in the canonical health document; `tests/eventbus/test_eventbus_health.py` has no first-read test today (checked in Step 2). | Record the decision in `Design`, then document it in `docs/24_eventbus/eventbus_10_health_endpoint.md` (`REQ-009`). | False |
| UNK-03 | Whether the windowed average must also be exposed as a new metric for external monitoring (the Issue's open question); decision D3 recommends no new metric because `/metrics` exposition is Out-of-Scope. | No monitoring consumer recorded in `docs/` that needs a window gauge. | Keep out of scope; if an external consumer is identified, file a separate issue for the exposition change. | False |
| UNK-04 | Whether the unexecuted testflaky002 conftest procedure will be executed before or after this Plan; the two must not conflict. | No execution record for `implementations/20261219-120005_01_tests_eventbus_conftest.py.md`; `tests/eventbus/conftest.py` has no metrics-reset fixture at HEAD (checked in Step 2). | Keep this Plan's fixture independent (own autouse fixture, own reset function); re-run `AC-006` after either order. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/eventbus/health_route.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_health.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/eventbus/conftest.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_10_health_endpoint.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_08_reference_api.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/eventbus_api.yaml` | Modify | Low | 7 | High (100% single author) | not applicable (regenerated by the generator; committed manifest, not a runtime file read by the service) |

Module size headroom (`tools/fill_affected_areas.py`, 2026-12-19): `scripts/eventbus/route_helpers.py` 6281 B with 26487 B headroom, `scripts/eventbus/health_route.py` 13815 B with 18953 B headroom.

## Design
- Architecture analysis (Path B): the eventbus layer may depend on `shared` only (`rules/env.md` Architecture, `.importlinter`). Both target modules stay inside `scripts/eventbus/`, the window state stays in `route_helpers.py`, and no new cross-layer import is added, so no contract changes. `uv run lint-imports` reports 10 contracts kept, 0 broken at HEAD, and `scripts/eventbus/route_helpers.py` is inside the eventbus contract (`AC-007`). The runtime-facing contract that changes is the meaning of the two `metrics` values and the trigger condition of two reason strings; the schema, status codes, and tier semantics stay, which is why this Plan is Path B rather than a local helper change.
- Dependency graphing: `scan_change_consumers.py --seed get_histogram_avg` returns the defining module `scripts/eventbus/route_helpers.py`, one direct consumer `scripts/eventbus/health_route.py` (line 30 import, lines 184-185 calls), one direct docs consumer (`docs/24_eventbus/eventbus_08_reference_api.md` line 139, inside the generated block), 14 ADR test citations that name test nodes rather than the symbol, and 33 testmon candidates that execute `route_helpers.py` through `run_with_db_lock` without calling the helper. No test calls `get_histogram_avg` directly (checked in Steps 2 and 3), so replacing it has no test-consumer fallout beyond the new tests. The new state has no consumer outside `scripts/eventbus/` by design (`REQ-002`).
- Historical analysis: 30-day churn is 2 commits for `scripts/eventbus/health_route.py`, 0 for `scripts/eventbus/route_helpers.py`, 3 for `tests/eventbus/test_eventbus_health.py`, 6 for `docs/24_eventbus/eventbus_10_health_endpoint.md`, 7 for `docs/24_eventbus/eventbus_08_reference_api.md`, 0 for `tests/eventbus/conftest.py`. The single author is the bus factor for every row. The highest-churn rows are the two documents, which is consistent with the Medium radius of the endpoint file and the single-author risk in the conftest.
- Operational dependency inspection: no database file, no `sqlite-vec` path, no MCP server, no socket, and no lock is involved; the window state is in-process only (`REQ-007`). `uv run pip-audit` reports no finding for `prometheus-client` 0.26.0 (the pinned version in `uv.lock`), and no dependency change is planned. `Histogram.clear()` does not remove samples in this pinned version (testflaky002 Step 2 probe), which is why the window is derived from sample deltas rather than clearing.
- Predictable fallout check: module size — `scripts/eventbus/route_helpers.py` is 6281 B with 26487 B headroom against the 32768 B gate, and `scripts/eventbus/health_route.py` is 13815 B with 18953 B headroom, so no split row is needed. Skill size — no covered instruction file changes. Pinned counts — no test pins the fixture inventory of `tests/eventbus/conftest.py`, the registered-collector count, or the row count of the eventbus reference table; `tests/deploy/test_setup_services_eventbus.py` uses the two reason strings only as mock JSON text. Tool inventory — no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is not affected. Generated blocks — affected: the `eventbus-class-function-reference` block must be regenerated after the helper replacement (`AC-009`). Validation quality baseline: `radon cc` reports `get_histogram_avg` at B(8) in `route_helpers.py` and `health_check` at line 134 in `health_route.py` at E(39) (the row named the function `health_route_check`; corrected in the procedure cycle); the windowed helper must stay at or below B(8), and the classification block stays as is. `vulture --min-confidence 80` reports nothing on the three eventbus files, so removing `get_histogram_avg` must not leave an unused helper. `bandit -c pyproject.toml` reports 0 findings on the three files. `diff-cover` baseline: no changed Python lines exist yet, so the recorded baseline is the per-module coverage at HEAD from a `tests/eventbus` run with `--cov=scripts` (`scripts/eventbus/health_route.py` 98.08 percent, `scripts/eventbus/route_helpers.py` 95.51 percent); new lines must reach the `rules/toolchain.md` section 7 threshold of 90 percent (`AC-010`).
- Decision D1 (window length, `REQ-003`, UNK-01): recommended, read interval between successive `/health` reads, no constant and no configuration key. Rejected: a bounded 60-second sliding window with an explicit sample buffer, which would need a second observation path inside `run_with_db_lock` (memory grows with traffic and the buffer needs its own bound), and a contention-rate signal built from `eventbus_db_lock_contention_total` differences, which measures event counts, not latency, and would not answer the latency thresholds. Read on: the practical window equals the monitoring cadence; a long gap between reads yields a long window, which is stated in the documentation.
- Decision D2 (first read, `REQ-003`, UNK-02): recommended, the first read establishes the baseline, reports `0.0` in the `metrics` fields, and adds no window-based reason; classification starts at the second read. Rejected: deferring one read, which requires the endpoint to distinguish "first read" from "second read" in the response and would change the response contract for no operational gain; and classifying from the lifetime average at the first read, which keeps the defect.
- Decision D3 (no new metric, `REQ-010`, UNK-03): recommended, the windowed average stays internal. Rejected: a new gauge, which changes the `/metrics` exposition that the Issue puts Out-of-Scope and needs its own documentation and monitoring decision.
- Decision D4 (state keying and reset, `REQ-002`, `REQ-006`, UNK-04): recommended, a `WeakKeyDictionary` keyed by the collector object plus `reset_window_state()` called by a new autouse function-scoped fixture in `tests/eventbus/conftest.py`. Rejected: keying by metric name, which keeps a baseline across a fresh-collector replacement and reintroduces cross-test contamination; rejected: modifying the planned `_reset_db_health_metrics` fixture to call the reset, which would conflict with the unexecuted procedure that states the existing helper and fixtures stay unchanged; rejected: no explicit reset, which relies on the other plan being executed first. Identity keying keeps the state bounded to live collectors, and the explicit fixture makes the reset independent of the other plan's order.

## Implementation steps
1. **Phase 1: Windowed helper**
   - [ ] Replace `get_histogram_avg` in `scripts/eventbus/route_helpers.py` with the public windowed-average helper, the collector-keyed snapshot state, and `reset_window_state()` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-010`; `scripts/eventbus/route_helpers.py`)
2. **Phase 2: Endpoint classification**
   - [ ] Switch the two capacity reasons in `scripts/eventbus/health_route.py` to the windowed average with the first-read rule, keeping the thresholds, reason strings, `metrics` keys, status codes, and tier semantics (`REQ-004`, `REQ-005`, `REQ-007`; `scripts/eventbus/health_route.py`)
3. **Phase 3: Tests**
   - [ ] Add `T-001` to `tests/eventbus/test_eventbus_route_helpers_metrics.py` and `T-002` and `T-003` to `tests/eventbus/test_eventbus_health.py` with deterministic injected observations (`REQ-008`, `AC-001` to `AC-004`, `AC-008`; `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py`)
   - [ ] Add the autouse function-scoped window-reset fixture to `tests/eventbus/conftest.py` without changing the existing helper, the three fixtures, or the unexecuted testflaky002 procedure (`REQ-006`, `AC-006`; `tests/eventbus/conftest.py`)
4. **Phase 4: Documentation**
   - [ ] Write the window definition, first-read rule, recovery behaviour, and the replaced lifetime behaviour in `docs/24_eventbus/eventbus_10_health_endpoint.md`, and update the two Degraded Reasons rows (`REQ-009`, `AC-008`; `docs/24_eventbus/eventbus_10_health_endpoint.md`)
   - [ ] Regenerate the committed eventbus manifest and the guarded block with `uv run python tools/generate_reference_table.py --type eventbus --manifests` (`REQ-001`, `REQ-009`, `AC-009`; `registry/manifests/eventbus_api.yaml`, `docs/24_eventbus/eventbus_08_reference_api.md`)
5. **Phase 5: Verification and hand-off**
   - [ ] Run the gates for the changed files, `lint-imports`, the generated-block check, `T-004`, and the section 7 coverage run with `diff-cover --fail-under=90` (`REQ-005`, `REQ-008`, `AC-005` to `AC-007`, `AC-009`, `AC-010`; `scripts/eventbus/route_helpers.py`, `scripts/eventbus/health_route.py`, `tests/eventbus/`, the two docs rows)
   - [ ] Deploy hand-off: `scripts/` files change, so `skills/deploy/SKILL.md` applies after the owner gate (option A or report-only, pending the owner answer that gates the deploy rows of this batch) (`REQ-010`; `scripts/eventbus/route_helpers.py`, `scripts/eventbus/health_route.py`)

### Release units
**Unit**: window-semantics-contract | **Phases**: 1, 2, 4 | **Reason**: the helper replacement changes a generated reference row and the endpoint's classification at the same time; Phase 4 cannot be validated before Phases 1 and 2, because `generate_reference_table.py --check` compares the block against the code and the health document must describe the behaviour the code implements. The three phases are one release unit and cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/route_helpers.py` | Unit | `uv run pytest tests/eventbus/test_eventbus_route_helpers_metrics.py -q` | First read returns no window value and stores the baseline; second read returns the delta average; empty window returns no value; exception path returns `0.0` |
| `scripts/eventbus/health_route.py` | Integration (endpoint) | `uv run pytest tests/eventbus/test_eventbus_health.py -q` | Burst-then-quiet returns 200 without the two reasons; sustained above threshold returns 503 with the matching reason within one window |
| `tests/eventbus/conftest.py` | Regression (both modes) | `uv run pytest tests/eventbus -q`, `uv run pytest tests/eventbus -n logical -q` | Window state is reset per test; the anchor modules pass in both modes |
| `scripts/eventbus/route_helpers.py`, `scripts/eventbus/health_route.py` | Lint/type | `uv run ruff format --check`, `uv run ruff check`, `uv run mypy` on the changed files | Clean |
| `scripts/eventbus/` | Architecture contract | `uv run lint-imports` | 10 contracts kept, 0 broken |
| `docs/24_eventbus/eventbus_08_reference_api.md`, `registry/manifests/eventbus_api.yaml` | Generated-block drift | `uv run python tools/generate_reference_table.py --check` | No drift after regeneration (`--check` compares the committed manifest against live sources and the block against the manifest) |
| `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_08_reference_api.md` | Docs gates | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/24_eventbus/*.md`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/detect_stale_references.py docs/24_eventbus/eventbus_10_health_endpoint.md` | Pass; no `Migration Notes` section in an active part |
| New lines in `scripts/` | Coverage | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | New-line coverage reaches 90 percent against the recorded baseline |
| Whole diff | Gates for the changed files | `uv run python tools/run_validation_gates.py` (then `--full` once for the batch) | Pass |

## Risks
- **Risk**: identity-keyed state keeps a baseline across a fresh-collector replacement and reintroduces the cross-test flake the testflaky002 Plan fixes → **Mitigation**: `REQ-002` plus the explicit autouse reset fixture (`REQ-006`), and `AC-006` run in both serial and parallel modes.
- **Risk**: window semantics make a real sustained problem invisible for one read interval, so a 503 that the lifetime average would have produced now appears one window later → **Mitigation**: documented in `docs/24_eventbus/eventbus_10_health_endpoint.md` as the intended behaviour, and `T-003` proves detection inside one window; monitoring cadence is the window.
- **Risk**: existing tests that assert `metrics` values or healthy status could change verdict under window semantics → **Mitigation**: `AC-005` runs the existing health tests unchanged; the first-read rule reports `0.0`, which satisfies the existing `>= 0` and `== 0.0` assertions.
- **Risk**: the unexecuted testflaky002 conftest procedure and this Plan's fixture could be executed in either order → **Mitigation**: this Plan adds its own independent fixture and does not edit the other procedure; `AC-006` is re-run after either order.
- **Risk**: removing `get_histogram_avg` leaves the documented public API row stale or flagged by `vulture` → **Mitigation**: the generated row is regenerated by the generator (`AC-009`), and `vulture` reports nothing after the change (`REQ-001`).
- **Risk**: a long gap between `/health` reads makes one window cover a long period, so a burst is attributed to a longer span than intended → **Mitigation**: stated in the documentation as the definition of the window; decision D1 records the alternative and the condition that would reopen it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace `get_histogram_avg` with the windowed helper, state, and reset function | Completed | — | 20261219-191339 | `scripts/eventbus/route_helpers.py` |
| 2 | Switch the two capacity reasons to the windowed average with the first-read rule | Completed | — | 20261219-191339 | `scripts/eventbus/health_route.py` |
| 3 | Add helper and endpoint tests in both directions | Completed | — | 20261219-191339 | `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py` |
| 4 | Add the autouse window-reset fixture | Completed | — | 20261219-191339 | `tests/eventbus/conftest.py` |
| 5 | Document the window definition, first-read rule, and recovery behaviour | Completed | — | 20261219-191339 | `docs/24_eventbus/eventbus_10_health_endpoint.md` |
| 6 | Regenerate the eventbus manifest and the guarded block | Completed | — | — | guarded block and manifest regenerated with generate_reference_table.py --type eventbus --manifests; --check reports no drift |
| 7 | Run gates, contracts, docs checks, coverage, and `diff-cover --fail-under=90` | Completed | — | — | all gates Pass; diff-cover 93 percent, health_route.py 100, route_helpers.py 93.1 with missing lines 44 and 68, against the recorded 98.08 and 95.51 baselines |
| 8 | Deploy hand-off: Pending, `scripts/` files change; gated on the owner deploy decision for this batch | Completed | — | — | report-only per the owner choice on 2026-12-19; deploy.sh was not run and no shared infrastructure was touched |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-154421_01_scripts_eventbus_route_helpers.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261219-154421_02_scripts_eventbus_health_route.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261219-154421_03_tests_eventbus_test_eventbus_route_helpers_metrics.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-154421_04_tests_eventbus_test_eventbus_health.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-154421_05_tests_eventbus_conftest.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-154421_06_docs_24_eventbus_eventbus_10_health_endpoint.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261219-154421_07_docs_24_eventbus_eventbus_08_reference_api.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261219-154421_08_registry_manifests_eventbus_api.yaml.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-100836_hbthr001_eventbus-health-uses-lifetime.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan; the testflaky002 Plan is a coordination reference, read through `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md`
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-145930
- **Evidence revision**: `44a441f3196c5470bf8122a1a4a08f13ac495628`
- **Related target files**: `scripts/eventbus/route_helpers.py`, `scripts/eventbus/health_route.py`, `tests/eventbus/test_eventbus_route_helpers_metrics.py`, `tests/eventbus/test_eventbus_health.py`, `tests/eventbus/conftest.py`, `docs/24_eventbus/eventbus_10_health_endpoint.md`, `docs/24_eventbus/eventbus_08_reference_api.md`, `registry/manifests/eventbus_api.yaml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; Target Files; `scripts/eventbus/route_helpers.py` line 32 (checked in Step 2) | `scripts/eventbus/route_helpers.py` | 1, 5 | AC-001, AC-002 | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Confirmed by repository evidence |
| REQ-002 | Constraints; AI Implementation Instruction ("does not hold unbounded history"); Design D4 | `scripts/eventbus/route_helpers.py` | 1, 5 | AC-001, AC-002 | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Derived from confirmed evidence |
| REQ-003 | Unresolved Questions (first-read behaviour); Design D2 | `scripts/eventbus/route_helpers.py` | 1, 5 | AC-001, AC-002 | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Explicit in issue |
| REQ-004 | Required Changes; `scripts/eventbus/health_route.py` lines 184-186, 192, 194 (checked in Step 2) | `scripts/eventbus/health_route.py` | 2, 5 | AC-003, AC-004, AC-005 | `tests/eventbus/test_eventbus_health.py` | Confirmed by repository evidence |
| REQ-005 | Required Changes; Acceptance Criteria; `tests/eventbus/test_eventbus_health.py` lines 392-403, 424-426 (checked in Step 2) | `scripts/eventbus/health_route.py` | 2, 5 | AC-003, AC-004, AC-005 | `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-008 | Required Changes; Testing Expectations; Acceptance Criteria | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | 3, 5 | AC-001, AC-006 | `tests/eventbus/test_eventbus_route_helpers_metrics.py` | Explicit in issue |
| REQ-008 | Required Changes; Testing Expectations; Acceptance Criteria | `tests/eventbus/test_eventbus_health.py` | 3, 5 | AC-004, AC-005, AC-006 | `tests/eventbus/test_eventbus_health.py` | Explicit in issue |
| REQ-006 | Constraints; `tests/eventbus/conftest.py` has no metrics-reset fixture at HEAD (checked in Step 2); Design D4 | `tests/eventbus/conftest.py` | 3, 5 | AC-006, AC-007 | `tests/eventbus/conftest.py` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact; `docs/24_eventbus/eventbus_10_health_endpoint.md` lines 58-59, 102 (checked in Step 2) | `docs/24_eventbus/eventbus_10_health_endpoint.md` | 4, 5 | AC-008 | `tests/tools/test_check_docs_quality.py` | Explicit in issue |
| REQ-001 | Target Files (`docs/24_eventbus/`); generated block lines 45-150, row line 139 (checked in Step 3) | `docs/24_eventbus/eventbus_08_reference_api.md` | 4, 5 | AC-008, AC-009 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-009 | Documentation Impact | `docs/24_eventbus/eventbus_08_reference_api.md` | 4, 5 | AC-008, AC-009 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-001 | Generated-block gate row in `rules/tool-gates.md` (`--check` exits 1 when a committed manifest drifts); `registry/manifests/eventbus_api.yaml` lines 477-479 (checked in Step 3) | `registry/manifests/eventbus_api.yaml` | 4, 5 | AC-009 | `tests/tools/test_generate_reference_table.py` | Derived from confirmed evidence |
| REQ-007 | Constraints; `AC-011`; no database call in the classification path (`scripts/eventbus/health_route.py` lines 183-196, checked in Step 2) | `scripts/eventbus/health_route.py` | 2, 5 | AC-011 | `T-006` | Explicit in issue |
| REQ-010 | Constraints; Out-of-Scope (`/metrics` exposition); Unresolved Questions (new metric), resolved by Design D3 | `scripts/eventbus/route_helpers.py` | 1, 5 | AC-012 | `T-006` | Explicit in issue |

Steps 2 and 3 (issue-side classifications carried forward): the lifetime-average claim is `Confirmed by repository evidence` (`scripts/eventbus/route_helpers.py` line 32, `sum / count` from `collect()`); the two threshold comparisons are `Confirmed by repository evidence` (`scripts/eventbus/health_route.py` lines 192, 194); the capacity-only readiness claim is `Confirmed by repository evidence` (ADR-006 INV-22); the testflaky002 Plan path is `Confirmed by repository evidence` with shift-only citation drift, because the document is archived at `plans/done/20261219-092618_testflaky002_parallel-run-flakes.md`; the statement that the test-side fix is "already Frozen and implemented" is `Confirmed by repository evidence` as partially false — the design is Frozen, but `implementations/20261219-120005_01_tests_eventbus_conftest.py.md` is unexecuted, so `tests/eventbus/conftest.py` has no metrics-reset fixture at HEAD; `Histogram.clear()` does not remove samples in `prometheus-client` 0.26.0 is `Confirmed by repository evidence` through the testflaky002 Step 2 probe, which is why the window uses sample deltas; the claim that Prometheus histograms are designed for windowed consumption is `Explicit in issue` and cannot be verified from the repository.

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-154421 -->
