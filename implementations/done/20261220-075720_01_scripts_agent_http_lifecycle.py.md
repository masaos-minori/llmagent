## Goal

Make `verify_running_async` return the last health observation inside the rate-limit window
instead of an unconditional `True` (REQ-001, cache the observation result per server), and
update the method docstring wording (REQ-003, docstring describes the cached-result semantics).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/http_lifecycle.py` is modified by this document. The regression test is
  the Plan row 2 target and is covered by its own document
  (`implementations/20261220-075720_02_tests_agent_test_http_lifecycle.py.md`).

## Assumptions

- UNK-01 was resolved for planning by the recommended option (window returns the last
  observation); proceed on that basis, per the Plan.
- `self._last_health_check` membership semantics stay unchanged (Plan Risks mitigation); the
  existing characterization test that asserts only membership stays passing without test edits
  (Plan T-02).

## Design decisions

- Store the observation result in a new per-server dict `self._last_health_result` (new) in
  `__init__`, parallel to `self._last_health_check`; do not change the stored shape of
  `self._last_health_check`.
- Record the result at the two existing `_mark_health_checked` call sites in
  `verify_running_async` rather than changing the private helper's signature, so no existing
  direct caller of `_mark_health_checked` is affected.
- Window branch returns `self._last_health_result.get(server_key, True)`; the `True` default is
  a defensive fallback for the no-observation case (window entry requires a stamped
  observation, so it is unreachable in practice).

## Alternatives considered

- Extending `self._last_health_check` values to a (time, result) tuple: rejected — it changes a
  value shape that existing tests read, against the Plan's Risks mitigation.

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`

### Procedure
1. In `__init__`, initialize `self._last_health_result` (new) as `dict[str, bool]` next to
   `self._last_health_check`.
2. In `verify_running_async`, store the observation result into `self._last_health_result` on
   the success path and store `False` on the `httpx.HTTPError`/`OSError` path, keeping both
   `_mark_health_checked` calls.
3. Replace the unconditional window `return True` at line 129 with the cached result lookup.
4. Update the `verify_running_async` docstring to state that within `HEALTH_RECHECK_INTERVAL_SEC`
   the last cached observation is returned (REQ-003).
5. In `_clear_server_tracking_data`, remove the server key from `self._last_health_result`
   alongside the existing cleanup.

### Method
Direct dict writes at the two call sites; single-line change in the window branch; additive
cleanup line in `_clear_server_tracking_data`. No new imports, no signature changes.

### Details

- The cached-value semantics apply only inside the window; outside the window the behavior is
  unchanged (fresh observation).
- `self._last_health_result` is private; no public API or persistence impact.

## Compatibility considerations

- Characterization tests are unaffected: `test_verify_running_async_stamps_time_on_http_error`
  asserts membership of `self._last_health_check` only (Plan T-01/T-02); no existing test pins
  the unconditional-`True` window value.

## Security considerations

N/A: no trust boundary or input handling change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Static baseline (re-run at implementation): `uv run radon cc scripts/agent/http_lifecycle.py -s`
  (plan baseline: `verify_running_async` A (4)); `uv run vulture scripts/agent/http_lifecycle.py
  --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/http_lifecycle.py`.
- Tests: `uv run pytest tests/agent/test_http_lifecycle.py` (the row-2 document's new case plus
  existing cases).
- Gates: `uv run python tools/run_validation_gates.py`; diff coverage per `rules/toolchain.md`
  section 7 threshold 90 when the change lands.

## Completion criteria

- Within the window after a failed observation, `verify_running_async` returns `False`; after a
  success it returns `True`; the docstring states the cached-result semantics.
- The targeted test file passes with the new three-call sequence case.

## Out of Scope

- `HEALTH_RECHECK_INTERVAL_SEC` value; `poll_until_ready` path (Plan Out-of-Scope).
- Test file changes (covered by the row-2 document).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gate run passed (fast mode); radon baseline A(4) preserved; vulture clean; bandit clean; mypy/lint-imports clean. Step 5 N/A: task-scope rows match but no window-return claim to update in the mapped docs. |
| 2 | Run the validation sequence (`rules/toolchain.md`) including the targeted test file | Completed | — | — | Targeted run: select_cycle_tests escalated to filtered full suite (md doc paths); 20202 passed/1 skipped incl. test_http_lifecycle.py. Batch mode: end-of-batch coverage run and diff-cover pending at batch close. End-of-batch run: filtered full suite 20203 passed/1 skipped; diff-cover 100% on changed lines (>=90). |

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
- **Requirement ID**: `REQ-001` (cache observation result per server), `REQ-003` (docstring wording)
- **Source issue**: issues/20261219-215121_mcpcallrev001_stale-health-cache.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-235216_mcpcallrev001_stale-health-cache.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-075720
- **Related target files**: `scripts/agent/http_lifecycle.py`
