## Goal
- Make the five test nodes with an identifiable test-side mechanism deterministic in the parallel full-suite run, and state a mechanism with an evidence label for each of the six nodes of the Issue, with `test_b04_concurrent_writes_no_corruption` reported `Not reproducible` unless a counted run fails it. Verifiable by five consecutive full `-n logical` runs that include integration tests, each closed by `compare_test_baseline.py` at exit 0 with `known failures: 0`.

## Priority
Low

## Scope
- **In-Scope**:
  - `test_notes_replace_is_idempotent`: stop the two tool calls reading the wall clock, and add a case whose two calls carry different stamps.
  - `test_the_default_stamp_is_the_shared_iso_format`: pin the insert-time and assertion-time clock reads to one fixed value.
  - `TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading`: make the gated store's state per test and remove the two-commits-in-0.5-s dependence.
  - `TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery` and `TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs`: widen the lease budget so a full-suite stall cannot expire the lease.
  - Characterization before each edit, and the five counted full runs after the last edit.
  - A stated mechanism and evidence label per node, recorded in this Plan's Execution Status notes and in the cycle report.
- **Out-of-Scope**:
  - Any change under `scripts/`, to `tools/set_step_status_batch.py`, `tools/compare_test_baseline.py`, `tools/run_tests_at_ref.py`, or `tools/known_test_failures_baseline.txt`.
  - Skipping, xfailing, deselecting or baselining any of the six nodes.
  - The four nodes of the earlier flaky issue, CI configuration, the `-n logical` worker-count decision, renaming or moving test modules.
  - `tests/conftest.py`, `docs/test_audit_report.md`, and `tests/integration/test_session_sqlite.py` (see Design and Documentation Impact).
- **Dependencies**: The classification options of `compare_test_baseline.py` (`--rerun-alone`, `--at-ref [REF]`, `--python`) are already implemented and archived; no open Plan or Issue blocks this Plan. `rules/toolchain.md` (serial mode for flaky investigation, `-n logical` for the full run) and the `--junitxml` plus `compare_test_baseline.py` row of `rules/tool-gates.md` are the governing rules.

## Background
- An earlier flaky issue filed four nodes that failed in a full-suite run and passed on a solo re-run. `docs/test_audit_report.md` records a flaky failure that could not be reproduced and was withdrawn, so a flaky work item needs confirmed reproducibility first.
- `tools/compare_test_baseline.py --rerun-alone` and `--at-ref` separate a flaky node from a regression without baselining it. A node that is not a deterministic defect cannot be baselined (the baseline requires an issue path as its reason), so it has to be fixed or stay reported as a new failure.
- The Issue records occurrences for six nodes between commits `ce64b426e` and `40a3d77dd` (2026-12-15), all labelled `passes alone`.

## Problem
- Four nodes have no confirmed cause: the audit_store capacity node (two occurrences), the dedup heartbeat node (one occurrence in an earlier session, not in a committed artifact), the lease-renewal dispatch node (two occurrences), and `test_b04_concurrent_writes_no_corruption` (no occurrence at all; its characterization run on 2026-12-15 passed serially).
- Two nodes read the wall clock twice and fail whenever the two reads straddle a second: `test_notes_replace_is_idempotent` (the batch tool stamps `Started` and `Completed` from `_ts()`) and `test_the_default_stamp_is_the_shared_iso_format` (`create_hold` stamps with `now_iso()`, the assertion calls `now_iso()` again).
- Corrections to the Issue found by verification (Step 2): the Issue prescribes a fixed `--date` for the batch node, but `tools/set_step_status_batch.py` has no `--date` option; it reads `SOURCE_DATE_EPOCH` or the record's `started`/`completed` fields. The Issue says `_GatedStore.threads` is never reset, but two tests reset it and the capacity node does not read it. The Issue text counts "four", "five" and "six" nodes in different places; the node list is six.

## Reason for Change
- A node that fails in the full run and passes alone makes the batch-closing gate exit 1 (`compare_test_baseline.py` reports a new failure) and cannot be baselined without a deterministic-defect issue. Without a stated mechanism the failures recur in CI and in every batch close, and the two confirmed mechanisms would stay session notes.

## Implementation Intent
- Characterize first, then change only the test-side mechanism, keeping each assertion equivalent.
- Clock-straddle nodes (two): remove the second wall-clock read. Pin the clock instead of widening a tolerance.
- Contention nodes (three): replace a budget that a full-suite stall can exceed with a budget it cannot, or with a deterministic signal. A timing assertion is not converted into a fixed sleep.
- The session node is left unchanged unless a counted run fails it; the counted runs execute it.

## Requirements
- `REQ-001`: Record, per node, the characterization result (`--rerun-alone` and `--at-ref HEAD` labels) and a stated mechanism with a `skills/DESIGN.md` evidence label; a node with no identified cause keeps `Needs confirmation`, a node that never fails in the counted runs is reported `Not reproducible` with the run count.
- `REQ-002`: `test_notes_replace_is_idempotent` MUST NOT depend on the wall clock: both calls carry the same explicit stamps, and a case with different stamps in the two calls proves the notes cell is unchanged while the stamps differ.
- `REQ-003`: `test_the_default_stamp_is_the_shared_iso_format` MUST NOT depend on the wall clock: the stamp `create_hold` writes by default and the expected value come from one pinned clock.
- `REQ-004`: The gated store used by `TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading` MUST own its `started`, `gate` and `threads` state per test, a regression test MUST pin the entry state, and the node MUST NOT require two commits within one `request_timeout_seconds=0.5` window.
- `REQ-005`: `TestOwnerConditionalLease::test_heartbeat_blocks_stale_recovery` MUST tolerate a scheduling stall longer than the current 1 s lease while keeping its assertion (`in_progress` after the original lease window).
- `REQ-006`: `TestLeaseHeartbeat::test_lease_renewed_while_the_handler_runs` MUST tolerate an event-loop stall longer than the current 0.7 s margin while keeping its assertion (`renew` precedes `handler-end`).
- `REQ-007`: `test_b04_concurrent_writes_no_corruption` is executed by every counted run and is not modified unless a counted run fails it.
- `REQ-008`: None of the six nodes is skipped, xfailed, deselected, or entered in `tools/known_test_failures_baseline.txt`, and nothing under `scripts/` changes.
- `REQ-009`: Five consecutive full `-n logical` runs that include integration tests each close at `compare_test_baseline.py` exit 0 with `known failures: 0`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Problem (batch node) corrected: no --date option; tools/set_step_status_batch.py:52-57 | `tests/tools/test_set_step_status_batch.py` | 1, 6 | AC-2 | `tests/tools/test_set_step_status_batch.py` | Confirmed by repository evidence |
| REQ-001 | Issue Acceptance Criteria, Implementation Intent (characterization and mechanism labels) | `tests/tools/test_set_step_status_batch.py` | 1, 6 | AC-2 | `tests/tools/test_set_step_status_batch.py` | Explicit in issue |
| REQ-003 | Issue Problem (retention node); tests/audit_store/test_retention.py:578 | `tests/audit_store/test_retention.py` | 2, 6 | AC-3 | `tests/audit_store/test_retention.py` | Confirmed by repository evidence |
| REQ-001 | Issue Acceptance Criteria, Implementation Intent (characterization and mechanism labels) | `tests/audit_store/test_retention.py` | 2, 6 | AC-3 | `tests/audit_store/test_retention.py` | Explicit in issue |
| REQ-004 | Issue Required Changes (gated store state); tests/audit_store/test_writer_server.py:245-270, :676 | `tests/audit_store/test_writer_server.py` | 3, 6 | AC-4 | `tests/audit_store/test_writer_server.py` | Derived from confirmed evidence |
| REQ-001 | Issue Acceptance Criteria, Implementation Intent (characterization and mechanism labels) | `tests/audit_store/test_writer_server.py` | 3, 6 | AC-4 | `tests/audit_store/test_writer_server.py` | Explicit in issue |
| REQ-005 | Issue Problem (dedup node); scripts/shared/mcp_dedup_claim.py:236-262 | `tests/shared/test_mcp_dedup_concurrency.py` | 4, 6 | AC-5 | `tests/shared/test_mcp_dedup_concurrency.py` | Needs confirmation |
| REQ-001 | Issue Acceptance Criteria, Implementation Intent (characterization and mechanism labels) | `tests/shared/test_mcp_dedup_concurrency.py` | 4, 6 | AC-5 | `tests/shared/test_mcp_dedup_concurrency.py` | Explicit in issue |
| REQ-006 | Issue Problem (lease-renewal node); scripts/mcp_servers/dedup_gate.py:397-450 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 5, 6 | AC-6 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Derived from confirmed evidence |
| REQ-001 | Issue Acceptance Criteria, Implementation Intent (characterization and mechanism labels) | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 5, 6 | AC-6 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Explicit in issue |
| REQ-007 | Issue Problem (session node), Constraints (integration-included runs) | N/A: verification only, no file row | 6 | AC-7 | five counted full runs (`tests/integration/test_session_sqlite.py` executed) | Needs confirmation |
| REQ-008 | Issue Constraints | N/A: verification only, no file row | 6 | AC-7 | git diff --stat check and unchanged tools/known_test_failures_baseline.txt | Explicit in issue |
| REQ-009 | Issue Acceptance Criteria (five consecutive runs, exit 0) | N/A: verification only, no file row | 6 | AC-8 | five counted runs with compare_test_baseline.py | Explicit in issue |
| `tests/tools/test_set_step_status_batch.py` | Pin the stamps of both calls in `test_notes_replace_is_idempotent`; add a case with two different stamps | The node calls `_run(record, tmp_path)` twice with no `started`/`completed`, so the tool stamps both from `_ts()` (`tools/set_step_status_batch.py:52-57`, `:80-86`); the recorded failure differs by one second | `REQ-002`, `REQ-001`; AC-2 | `tests/tools/test_set_step_status_batch.py:60-67`; `tools/set_step_status_batch.py:51-57` and `:79-86` (`Completed` stamps `started` and `completed` from `now`); the tool has no `--date` option (`rg -- "--date"` finds none) (checked in Step 2) | itself | Verified |
| `tests/audit_store/test_retention.py` | Pin `now_iso` for `test_the_default_stamp_is_the_shared_iso_format` | The assertion reads `now_iso()` after `create_hold` read it at insert time; a second boundary between them fails the equality | `REQ-003`, `REQ-001`; AC-3 | `tests/audit_store/test_retention.py:573-579`; `scripts/audit_store/retention.py:182` (`created_at or now_iso()`); `scripts/shared/json_utils.py:45-51` (second-resolution format) (checked in Step 2) | itself | Verified |
| `tests/audit_store/test_writer_server.py` | Make `_GatedStore`/`_FirstGateStore` state per test; add the entry-state regression test; remove the two-commits-in-0.5-s dependence in the capacity node | Class-level `started`, `gate`, `threads` are shared by every test of a worker; the node releases the gate and then sends the second append under `request_timeout_seconds=0.5`, behind the released first job | `REQ-004`, `REQ-001`; AC-4 | `tests/audit_store/test_writer_server.py:245-270` (class-level state), `:279-382` and `:1188-1242` (other users), `:649-688` (the node, failing assert at `:676`), `scripts/audit_store/writer_server.py:504-506` and `:540-542` (`asyncio.wait_for` with the request timeout) (checked in Step 2) | itself | Verified |
| `tests/shared/test_mcp_dedup_concurrency.py` | Give `test_heartbeat_blocks_stale_recovery` a lease the loop cannot outlast under a stall | The loop renews every 0.2 s against `SHORT_LEASE_SECONDS = 1`; `renew_lease` raises `DedupLeaseConflict` when `lease_expires_epoch <= now`, so a stall longer than 1 s between renewals fails the node | `REQ-005`, `REQ-001`; AC-5 | `tests/shared/test_mcp_dedup_concurrency.py:43-44` and `:204-224`; `scripts/shared/mcp_dedup_claim.py:236-262` (`lease_expires_epoch > ?` in the renewal update) (checked in Step 2) | itself | Verified |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Raise the lease budget of the `TestLeaseHeartbeat` class so the first renewal has more than 0.7 s of margin | The renewal loop runs every `lease_seconds / 2` = 0.5 s and the handler lasts `1.2 * LEASE_SECONDS` = 1.2 s, so a loop stall longer than 0.7 s puts `handler-end` before the first `renew` | `REQ-006`, `REQ-001`; AC-6 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py:150` (`LEASE_SECONDS = 1`), `:190-210`; `scripts/mcp_servers/dedup_gate.py:397-450` (renewal every `store.lease_seconds / 2`) (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/integration/test_session_sqlite.py` | Holds `test_b04_concurrent_writes_no_corruption` at line 141; it is executed by the counted runs and modified only if one fails it | `REQ-007` |
| `tools/set_step_status_batch.py` | Defines the stamp source (`_ts()`, `SOURCE_DATE_EPOCH`) and the `started`/`completed` record overrides the fix uses; it MUST NOT change | `REQ-002` |
| `scripts/audit_store/retention.py` | `create_hold` reads `now_iso` from its own namespace; the patch target of the retention node | `REQ-003` |
| `scripts/audit_store/writer_server.py` | Request timeout and queue behavior the capacity node depends on | `REQ-004` |
| `scripts/shared/mcp_dedup_claim.py` | `renew_lease` semantics (`lease_expires_epoch > now`) behind the dedup node | `REQ-005` |
| `scripts/mcp_servers/dedup_gate.py` | Renewal interval (`lease_seconds / 2`) behind the dispatch node | `REQ-006` |
| `tools/compare_test_baseline.py` | `--rerun-alone`, `--at-ref`, `--python` classification used for characterization and the exit-0 gate; it MUST NOT change | `REQ-001`, `REQ-009` |
| `tools/known_test_failures_baseline.txt` | Must stay unchanged | `REQ-008` |
| `rules/toolchain.md` | Serial mode for flaky investigation, `-n logical` for the full run, the full-suite marker expression | `REQ-001`, `REQ-009` |

## Acceptance Criteria
- AC-1 (`REQ-001`): Each of the six nodes has a recorded characterization (`--rerun-alone`, `--at-ref HEAD`), a mechanism sentence and an evidence label; the batch and retention nodes are `Explicit in code`, the three contention nodes `Strongly implied by code` or `Needs confirmation`, the session node `Not reproducible` with the run count.
- AC-2 (`REQ-002`): `test_notes_replace_is_idempotent` passes with both calls pinned, and a new case runs the two calls with stamps one second apart and asserts the notes cell is identical while the `Started`/`Completed` cells follow the given stamps. The tool's default clock behavior is unchanged.
- AC-3 (`REQ-003`): `test_the_default_stamp_is_the_shared_iso_format` passes with `now_iso` pinned in `audit_store.retention`, and the stored stamp equals the pinned value.
- AC-4 (`REQ-004`): No test of `tests/audit_store/test_writer_server.py` reads or writes gate state that survives the test; a regression test asserts a freshly built gated store starts with `started` unset, `gate` unset and `threads` empty; the capacity node waits for the released first job to finish before the second append.
- AC-5 (`REQ-005`): The dedup node runs with a lease at least 2 s and a loop that outlasts it, and still asserts `in_progress`.
- AC-6 (`REQ-006`): The dispatch node still asserts `events.index("renew") < events.index("handler-end")` with a lease of at least 2 s.
- AC-7 (`REQ-007`, `REQ-008`): `git diff --stat` shows no change under `scripts/`, `tools/`, or to `tests/integration/test_session_sqlite.py`; `tools/known_test_failures_baseline.txt` is unchanged; no skip, xfail or deselect marker is added.
- AC-8 (`REQ-009`): Five consecutive runs of `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not production_paths_allowed and not repo_scan" --junitxml=<path> -q -p no:randomly` each end with `uv run python tools/compare_test_baseline.py <path>` at exit 0 and `known failures: 0`.

## Tests
- Targeted serial runs (`-p no:randomly`, no `-n`) of each of the six nodes before and after its edit (`REQ-001`..`REQ-007`).
- New regression tests: the two-stamp case in `tests/tools/test_set_step_status_batch.py` (`REQ-002`) and the gated-store entry-state test in `tests/audit_store/test_writer_server.py` (`REQ-004`).
- The five counted full runs with `--junitxml` and `compare_test_baseline.py` (`REQ-009`, `REQ-007`).
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py` because the writer-server change introduces a fixture or factory (`REQ-004`).
- Ruff and mypy over the five changed test files.

## Documentation Impact
N/A: the only flaky-related text in `docs/test_audit_report.md` records a withdrawn failure that is not one of these six nodes, and the Issue allows an update only when a mechanism is confirmed for that record. No `tools/TOOL_DESCRIPTIONS.md` change: no tool changes. The reproduction command, run count, labels and mechanisms (`REQ-001`) are recorded in this Plan's Execution Status notes.

## Assumptions
- The batch node is fixed through the record's `started` and `completed` fields rather than `SOURCE_DATE_EPOCH`, because a record field needs no environment mutation and keeps the tool's default path untouched (judgment call; the Issue's `--date` does not exist).
- The two clock nodes are `Explicit in code` and need no reproduction before the fix; the characterization for them records the `--rerun-alone` label only.
- The five-run criterion (`REQ-009`) is evaluated after the last edit, as one fresh series, because earlier runs executed the unfixed nodes.
- `-p no:randomly` is used in the counted runs, matching the recorded command, so the order is fixed and a failure is attributable.
- The writer-server fix stays inside `tests/audit_store/test_writer_server.py`: the class-level state is module-local and `tests/conftest.py` is not involved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the audit_store capacity node's cause carried state or the 0.5 s timeout under contention? | No reproduction at will; two occurrences, both `passes alone` | Characterize by running the module under load before the edit; the fix removes both candidates, so the mechanism label may stay `Needs confirmation` | False |
| UNK-02 | Does `test_b04_concurrent_writes_no_corruption` fail at all? | No occurrence; it was never in a recorded full-suite command | Execute it in the five counted runs; report `Not reproducible` with the run count, or open a follow-up if it fails | False |
| UNK-03 | Is the dedup heartbeat node's single earlier failure the lease-expiry mechanism? | The failure is a session record, not a committed artifact | The widened lease removes the candidate; label `Strongly implied by code` | False |
| UNK-04 | Which load-generation method reproduces the contention nodes on this host? | No recorded reproduction recipe | The implementation procedure chooses a method (for example a parallel CPU-bound process next to a serial node run) and records it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/tools/test_set_step_status_batch.py` | Modify | Low | 1 | N/A | not applicable (rsynced) |
| `tests/audit_store/test_retention.py` | Modify | Low | 1 | N/A | not applicable (rsynced) |
| `tests/audit_store/test_writer_server.py` | Modify | Medium | 8 | N/A | not applicable (rsynced) |
| `tests/shared/test_mcp_dedup_concurrency.py` | Modify | Low | 1 | N/A | not applicable (rsynced) |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Modify | Low | 3 | N/A | not applicable (rsynced) |

## Design
- Path B (five target rows). No module is imported by another file: the five targets are leaf test modules, so the architecture and dependency analyses found no importer and no import-contract impact (checked in Step 3). Churn (30d) is from `git log --since=30.days`. No port, lock or dependency upgrade is involved.
- Batch node: pass `started` and `completed` in both records; add a sibling case that runs the two calls with stamps one second apart and compares only the notes cell, so the assertion cannot silently return to wall-clock dependence.
- Retention node: patch `now_iso` in `audit_store.retention` (the namespace `create_hold` reads) with `monkeypatch` to a fixed `YYYY-MM-DDTHH:MM:SSZ` value and assert the stored stamp equals it; the node then checks that the default is the shared stamp function.
- Writer-server node: build the gated store class per test (a factory returning a subclass that owns its own `threading.Event` pair and thread set), update the other users of `_GatedStore`/`_FirstGateStore` in the module, and have the capacity node wait on an instance-owned "first job finished" signal after `gate.set()` before sending the second append. The first append must still time out, so `request_timeout_seconds=0.5` stays.
- Dedup node: use the module's existing `LEASE_SECONDS = 2` for this node and keep the loop at lease plus 0.6 s; the stall tolerance rises from 1 s to 2 s at the cost of about 1 s of runtime.
- Dispatch node: set `TestLeaseHeartbeat.LEASE_SECONDS` to 2, so the handler lasts 2.4 s and the first renewal at 1.0 s has 1.4 s of margin; the two other users of the constant scale with it (`1.4 * LEASE_SECONDS` in `test_lost_lease_surfaces_without_redispatch`).
- Predictable fallout check: module size gate applies to `scripts/` and `tools/` only, so `not affected`; no skill or instruction file changes (`not affected`); no pinned count or tool inventory (`tests/` search found no assertion on the node counts of these modules); no generated block (`not affected`). Consumer scan: no symbol is removed or renamed outside the module's own tests (`_GatedStore` is referenced only in `tests/audit_store/test_writer_server.py`).
- Persisted schema check: not applicable (no DDL).

## Implementation steps
1. **Phase 1: Batch tool test**
   - [ ] Record the characterization of `test_notes_replace_is_idempotent` serially and with `--rerun-alone` (`REQ-001`; `tests/tools/test_set_step_status_batch.py`)
   - [ ] Pin `started` and `completed` in both records and add the two-stamp case (`REQ-002`; `tests/tools/test_set_step_status_batch.py`)
2. **Phase 2: Retention test**
   - [ ] Record the characterization of `test_the_default_stamp_is_the_shared_iso_format` (`REQ-001`; `tests/audit_store/test_retention.py`)
   - [ ] Pin `now_iso` in `audit_store.retention` for the node (`REQ-003`; `tests/audit_store/test_retention.py`)
3. **Phase 3: Writer-server capacity test**
   - [ ] Record the characterization and, under load, a reproduction attempt of the capacity node (`REQ-001`; `tests/audit_store/test_writer_server.py`)
   - [ ] Make the gated store state per test and update every user of `_GatedStore` and `_FirstGateStore` (`REQ-004`; `tests/audit_store/test_writer_server.py`)
   - [ ] Add the entry-state regression test and the first-job-finished wait (`REQ-004`; `tests/audit_store/test_writer_server.py`)
4. **Phase 4: Dedup heartbeat test**
   - [ ] Record the characterization of `test_heartbeat_blocks_stale_recovery` (`REQ-001`; `tests/shared/test_mcp_dedup_concurrency.py`)
   - [ ] Use the 2 s lease for the node (`REQ-005`; `tests/shared/test_mcp_dedup_concurrency.py`)
5. **Phase 5: Dispatch lease-renewal test**
   - [ ] Record the characterization of `test_lease_renewed_while_the_handler_runs` (`REQ-001`; `tests/mcp_servers/test_mcp_dispatch_concurrency.py`)
   - [ ] Raise `TestLeaseHeartbeat.LEASE_SECONDS` to 2 and confirm the sibling tests of the class still pass (`REQ-006`; `tests/mcp_servers/test_mcp_dispatch_concurrency.py`)
6. **Phase 6: Verification and hand-off**
   - [ ] Run the six nodes serially, then the five counted full runs with `compare_test_baseline.py`, and record the run count, labels and mechanisms in the Execution Status notes (`REQ-001`, `REQ-007`, `REQ-008`, `REQ-009`; `tests/tools/test_set_step_status_batch.py`, `tests/audit_store/test_retention.py`, `tests/audit_store/test_writer_server.py`, `tests/shared/test_mcp_dedup_concurrency.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py`)
   - [ ] Run `check_test_taxonomy.py`, `check_conftest_integrity.py`, ruff and mypy over the five files, and confirm `git diff --stat` shows no `scripts/`, `tools/` or baseline change (`REQ-004`, `REQ-008`; `tests/audit_store/test_writer_server.py`)
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `tests/` sync; the change MUST be committed and pushed first, and deploying is the user's decision (`REQ-009`; `tests/tools/test_set_step_status_batch.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_set_step_status_batch.py` | Unit, serial | `uv run pytest tests/tools/test_set_step_status_batch.py -p no:randomly -q` | All pass, including the two-stamp case |
| `tests/audit_store/test_retention.py` | Unit, serial | `uv run pytest tests/audit_store/test_retention.py -p no:randomly -q` | All pass with `now_iso` pinned |
| `tests/audit_store/test_writer_server.py` | Unit, serial and `-n logical` | `uv run pytest tests/audit_store/test_writer_server.py -p no:randomly -q`, then the same with `-n logical` | All pass, including the entry-state test |
| `tests/shared/test_mcp_dedup_concurrency.py` | Unit, serial | `uv run pytest tests/shared/test_mcp_dedup_concurrency.py -p no:randomly -q` | All pass |
| `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | Unit, serial | `uv run pytest tests/mcp_servers/test_mcp_dispatch_concurrency.py -p no:randomly -q` | All pass |
| `tests/integration/test_session_sqlite.py` | Integration, counted runs | included in the full command below | Executed and passing in every counted run |
| Full suite | Integration-included, parallel | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not production_paths_allowed and not repo_scan" --junitxml=<path> -q -p no:randomly`, five consecutive times, then `uv run python tools/compare_test_baseline.py <path>` | Exit 0 and `known failures: 0` in each run |
| Five changed test files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the files; `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_conftest_integrity.py` | No findings |

## Risks
- **Risk**: A widened lease lengthens `test_heartbeat_blocks_stale_recovery` by about 1 s and the `TestLeaseHeartbeat` class by about 3 s → **Mitigation**: the cost is measured in the targeted runs and accepted; both are far below the suite's slowest nodes.
- **Risk**: Moving the gate state to a per-test factory breaks another user of `_GatedStore` (`threads` is compared across classes at `tests/audit_store/test_writer_server.py:1240`) → **Mitigation**: update every user in the same phase and run the whole module serially and with `-n logical` before the phase closes.
- **Risk**: The three contention nodes are not reproducible, so a passing series proves little → **Mitigation**: the series is evidence against the stated criterion only; labels stay `Strongly implied by code` or `Needs confirmation`, and the nodes stay open for a second look if one fails again.
- **Risk**: Five full runs take about 25 minutes and a failure in an unrelated node ends a series → **Mitigation**: classify that node with `--rerun-alone` and `--at-ref HEAD`, report it separately, and restart only the series count.
- **Risk**: Pinning `now_iso` makes the retention node check delegation, not the format → **Mitigation**: other tests of the module already pin `created_at` explicitly, and `shared.json_utils.now_iso` has its own format test; the node's name keeps its meaning (the default stamp is the shared function's).
- **Risk**: A change under `tests/` is synced by `deploy.sh` → **Mitigation**: the deploy hand-off is a separate user decision after commit and push (`skills/deploy/SKILL.md`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Batch tool test: characterize, pin stamps, add the two-stamp case | Pending | — | — | |
| 2 | Retention test: characterize, pin `now_iso` | Pending | — | — | |
| 3 | Writer-server capacity test: per-test gated store, regression test, first-job wait | Pending | — | — | |
| 4 | Dedup heartbeat test: 2 s lease | Pending | — | — | |
| 5 | Dispatch lease-renewal test: `LEASE_SECONDS` 2 | Pending | — | — | |
| 6 | Verification: five counted runs, static gates, deploy hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-100628
- **Evidence revision**: 377f13fd739dfc2f0e57f2fb5a521d7c2c6914d7
- **Related target files**: `tests/tools/test_set_step_status_batch.py`, `tests/audit_store/test_retention.py`, `tests/audit_store/test_writer_server.py`, `tests/shared/test_mcp_dedup_concurrency.py`, `tests/mcp_servers/test_mcp_dispatch_concurrency.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 |  | `tests/tools/test_set_step_status_batch.py` | 1, 6 | AC-2 | `tests/tools/test_set_step_status_batch.py` |  |
| REQ-001 |  | `tests/tools/test_set_step_status_batch.py` | 1, 6 | AC-2 | `tests/tools/test_set_step_status_batch.py` |  |
| REQ-003 |  | `tests/audit_store/test_retention.py` | 2, 6 | AC-3 | `tests/audit_store/test_retention.py` |  |
| REQ-001 |  | `tests/audit_store/test_retention.py` | 2, 6 | AC-3 | `tests/audit_store/test_retention.py` |  |
| REQ-004 |  | `tests/audit_store/test_writer_server.py` | 3, 6 | AC-4 | `tests/audit_store/test_writer_server.py` |  |
| REQ-001 |  | `tests/audit_store/test_writer_server.py` | 3, 6 | AC-4 | `tests/audit_store/test_writer_server.py` |  |
| REQ-005 |  | `tests/shared/test_mcp_dedup_concurrency.py` | 4, 6 | AC-5 | `tests/shared/test_mcp_dedup_concurrency.py` |  |
| REQ-001 |  | `tests/shared/test_mcp_dedup_concurrency.py` | 4, 6 | AC-5 | `tests/shared/test_mcp_dedup_concurrency.py` |  |
| REQ-006 |  | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 5, 6 | AC-6 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` |  |
| REQ-001 |  | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` | 5, 6 | AC-6 | `tests/mcp_servers/test_mcp_dispatch_concurrency.py` |  |
| REQ-007 |  | N/A: verification only, no file row | 6 | AC-7 |  |  |
| REQ-008 |  | N/A: verification only, no file row | 6 | AC-7 |  |  |
| REQ-009 |  | N/A: verification only, no file row | 6 | AC-8 |  |  |
