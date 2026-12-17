## Goal
Give `_GatedStore` and `_FirstGateStore` state that is owned per test (`REQ-004`), remove the node's dependence on two commits inside one 0.5 s window, and record characterization and mechanism (`REQ-001`) for `TestCapacityState::test_the_counters_and_the_commit_time_reach_the_published_reading`.

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `tests/audit_store/test_writer_server.py` only; `scripts/audit_store/writer_server.py` MUST NOT change; `tests/conftest.py` is not touched.

## Assumptions
- Mechanism candidates (Plan UNK-01, non-blocking): (a) class-level `started`/`gate`/`threads` shared across tests of a worker (`tests/audit_store/test_writer_server.py:245-270`, `Explicit in code`; whether it caused the failure is `Needs confirmation`); (b) after `gate.set()` the worker must finish job 1 and then job 2 inside the second request's 0.5 s `asyncio.wait_for` (`scripts/audit_store/writer_server.py:504-506`, `:540-542`; `Strongly implied by code`). The failing assertion is `assert reply["ok"] is True` at `:676`. The fix removes both candidates, so the label may stay `Needs confirmation`.
- `store_factory` is called with the store path and returns a store object (`scripts/audit_store/writer_server.py:211`), so a class works as the factory; a subclass created per test is a valid factory.
- `threads` is read by `test_only_the_worker_thread_touches_the_store` (`:368-382`) and `test_one_worker_owns_both_connections` (`:1222-1242`); the capacity node does not read it.

## Design decisions
- Keep `_GatedStore`/`_FirstGateStore` as class definitions but remove their shared state: declare `started`, `gate`, `threads` and `finished` as annotations only, and build state with a helper `_fresh_gated(base)` (new) that returns `type("Gated", (base,), {"started": threading.Event(), "gate": threading.Event(), "threads": set(), "finished": threading.Event()})`. The existing `type(self).x` access then resolves to the per-test subclass.
- Expose it through two fixtures, `gated_store` (new) and `first_gate_store` (new), each returning a fresh class for the test.
- Add `finished` (new): `_GatedStore.append` sets it after `super().append` returns.

## Alternatives considered
- Resetting the shared attributes at test exit: still shared across threads that outlive a test; rejected.
- Raising `request_timeout_seconds` for the node: the first append must still time out, so the value cannot grow; rejected.

## Implementation
### Target file
`tests/audit_store/test_writer_server.py`

### Procedure
1. Characterize: run the node serially, then `--rerun-alone`; then run `tests/audit_store/test_writer_server.py` with `-n logical` while a CPU-bound process runs in parallel (method chosen here, Plan UNK-04); record the label, the load method and the count of failures.
2. Edit `_GatedStore` (`:245-260`) and `_FirstGateStore` (`:263-270`): drop the shared values, add `finished`, set it after the commit.
3. Add `_fresh_gated` (new), `gated_store` (new) and `first_gate_store` (new); update every user: `:279-308`, `:316-334`, `:343-362` (`_FirstGateStore`), `:368-382`, `:653-688` (the node), `:717-753`, `:1188-1218`, `:1222-1242`.
4. In each user replace `_GatedStore.`/`_FirstGateStore.` attribute access and `store_factory=` with the fixture's class.

### Method
- Fixture signature: `def gated_store() -> type[_GatedStore]` returning `_fresh_gated(_GatedStore)`; `first_gate_store` (new) likewise with `_FirstGateStore`.
- Capacity node: after `gated.gate.set()` add `await asyncio.get_running_loop().run_in_executor(None, gated.finished.wait, 5)` before the second `_call`, so only one commit remains inside the 0.5 s window.
- The `finally` blocks keep `gate.set()` on the fixture class.

### Details
- Regression test `test_a_fresh_gated_store_starts_in_the_entry_state` (new): take `gated_store` (new); assert `not started.is_set()`, `not gate.is_set()`, `not finished.is_set()`, `threads == set()`; set all of them; build a second fresh class by calling `_fresh_gated(_GatedStore)` and assert it is unaffected and shares no object with the first (`is not` for each attribute).
- Equality `_GatedStore.threads == _TrackingMaintenance.threads` (`:1240`) becomes `gated.threads == _TrackingMaintenance.threads`.
- `_TrackingMaintenance.threads` (`:760`) is a separate class-level set that is cleared at test entry; leave it unchanged (not part of the Plan).

## Compatibility considerations
N/A: test-only; the module's other tests keep their assertions.

## Security considerations
N/A: test-only change; no runtime, credential or trust-boundary effect.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_writer_server.py -p no:randomly -q`, then the same with `-n logical`.
- `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_conftest_integrity.py` (fixtures were added).
- `uv run ruff format`, `uv run ruff check`, `uv run mypy` on the file.
- `rg -n "_GatedStore\.(started|gate|threads)|_FirstGateStore\.(started|gate|threads)" tests/audit_store/test_writer_server.py` finds no access of shared state.

## Completion criteria
- No test reads or writes gate state that survives the test.
- The entry-state regression test passes.
- The capacity node waits for the released first job before the second append and keeps `request_timeout_seconds=0.5`.
- `scripts/audit_store/writer_server.py` is unchanged.

## Out of Scope
- `_TrackingMaintenance` state, `tests/conftest.py`, other nodes of the module, the five-run series.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Characterize the capacity node serially and under load; record the label and the load method | Completed | 20261217-111727 | 20261217-111727 |  |
| 2 | Replace class-level gate state with a per-test gated store class and update all users | Completed | 20261217-111727 | 20261217-111727 | full suite 19954 tests, 4 failed (pre-existing at HEAD: 3 firejail integration, test_rag_mcp_package_removed; none of the six flaky nodes); docs N/A (test-only) |
| 3 | Add the entry-state regression test and the first-job-finished wait in the capacity node | Completed | 20261217-111727 | 20261217-111727 |  |
| 4 | Run the targeted validation commands, taxonomy and conftest checks, and ruff/mypy on the file | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-004`, `REQ-001`
- **Source issue**: issues/done/20261215-064740_flaky001_flaky-full-suite-nodes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-100628_flaky001_flaky-full-suite-nodes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-102731
- **Related target files**: `tests/audit_store/test_writer_server.py`
