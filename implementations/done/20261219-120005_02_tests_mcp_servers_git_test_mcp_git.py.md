## Goal
Add `settings` to the hypothesis import and decorate `test_check_repo_path_equivalence` with `@settings(deadline=None, derandomize=True)`, removing the load-sensitive scheduling guards that made this property test flake under parallel load while keeping the property, strategies, and assertion identical (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- `from hypothesis import given` sits at line 23 and `from hypothesis import strategies as st` at line 24; the test is decorated only with `@given(st.text(), st.lists(st.text(), min_size=1))` at line 129 above its `def` at line 130 (re-confirmed 2026-12-19).
- `settings.default` in hypothesis 6.155.2 reports `deadline 0:00:00.200000` with an empty suppress_health_check (so the too_slow health check is enforced) and max_examples 100; the decorator changes only `deadline` and `derandomize`, leaving max_examples at the default.

- The Plan's Evidence revision `988211d88` was re-verified 2026-12-19: all 13 evidence files are unchanged since that revision, and every cited line number in this document was re-confirmed at HEAD the same day.
- `prometheus_client` auto-registers a collector into the default `REGISTRY` when the `Histogram`/`Counter` is constructed, so the reset flow unregisters the old collectors first, then constructs the fresh ones; calling `REGISTRY.register` on a just-constructed collector would raise `ValueError` (duplicate metric name).
- `Histogram.clear()` does not remove samples in the pinned prometheus-client (Plan Step 2 scratch probe), so resetting means fresh objects, not clearing.

## Design decisions
- Place `@settings` after `@given` in the decorator stack (Hypothesis applies `settings` from the innermost wrapper; this is the documented composition order) and import `settings` on its own `from hypothesis import` line next to the existing `given` import line, matching the file's import style.

- Reset with fresh collectors, not clearing or threshold patching: each fresh `Histogram`/`Counter` is constructed with the same metric name and documentation strings as the module-level originals, and the fresh objects are bound into both `eventbus.route_helpers` and `eventbus.health_route` because `health_route.py` imported the three names directly (lines 23-25) and `run_with_db_lock` resolves `route_helpers` module globals at call time.
- Only scheduling guards change in the property test: `deadline=None` and `derandomize=True` replace Hypothesis's per-example wall-clock deadline and random draw; the `@given` strategies, property body, and assertion stay byte-identical (`REQ-005`).

## Alternatives considered
N/A: the rejected alternatives (same-object `Histogram.clear()`, rebinding only `route_helpers`, session- or module-scoped reset, wiping the whole registry, patching the health thresholds) are recorded in the Plan's Design section.

## Implementation
### Target file
`tests/mcp_servers/git/test_mcp_git.py`

### Procedure
1. Change the import at line 23 to import `settings` alongside `given` (see Details).
2. Add the `@settings(deadline=None, derandomize=True)` decorator after the `@given` line at line 129; keep the strategies, the test body, and its assertion unchanged, and add no settings to any other test in the file (`REQ-003`).
3. Run `uv run pytest tests/mcp_servers/git/test_mcp_git.py -q` at least three times: all pass, and the generated example sequence is the same every run under `derandomize=True` (AC-4 determinism probe, scratch check).

### Method
One import edit and one decorator addition in an existing test file; no body or assertion changes.

### Details
```
# Before:
from hypothesis import given
# After:
from hypothesis import given, settings
```
```
# Before:
@given(st.text(), st.lists(st.text(), min_size=1))
def test_check_repo_path_equivalence(target: str, allowed_repos: list[str]) -> None:
# After:
@given(st.text(), st.lists(st.text(), min_size=1))
@settings(deadline=None, derandomize=True)
def test_check_repo_path_equivalence(target: str, allowed_repos: list[str]) -> None:
```

## Compatibility considerations
`derandomize=True` fixes the example sequence (Plan Risk record: accepted trade-off); `deadline=None` removes only the per-example wall-clock guard, never an assertion (`REQ-005`).

## Security considerations
N/A: test-fixture wording only; no production code, secret, or `/opt/llm` path is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_mcp_git.py -q` exit 0, repeated at least three times with the same example sequence (AC-4).
- `rg -n "@settings" tests/mcp_servers/git/test_mcp_git.py` shows exactly one `@settings` line, `deadline=None, derandomize=True` (AC-4, `REQ-003`).
- `uv run ruff format --check`, `uv run ruff check`, and `uv run mypy` report no findings on this file (AC-4).
- `git diff tests/mcp_servers/git/test_mcp_git.py` shows only the import line and the decorator addition (AC-4).
- The AC-2 mutation probe (falsify a scratch copy) and the ten-run AC-1 loop are Plan step 3, run after both target documents' step 1; they are not this document's gate.

## Completion criteria
`settings` is imported, the single decorator is in place, the module passes repeatedly with a fixed example sequence, and the static checks report no findings on this file.

## Out of Scope

Every file except this document's Target file; `scripts/eventbus/route_helpers.py` and `scripts/eventbus/health_route.py` (read-only evidence, `REQ-005`); the assertions of the four flaky tests; every other test; `tools/known_test_failures_baseline.txt`; CI configuration; the health endpoint's since-process-start averaging design (Plan UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the import and the `@settings` decorator per Implementation > Details | Completed | 20261219-142252 | 20261219-142531 | `REQ-003` Files: tests/mcp_servers/git/test_mcp_git.py Import line 23 and the @settings decorator (line 130, after @given) added; body and assertion untouched (2-line diff) |
| 2 | Re-run the git module at least three times and run the static checks | Completed | — | 20261219-142531 | pytest tests/mcp_servers/git/test_mcp_git.py -q three times: 46 passed each run. AC-4 determinism probe: settings introspection reports deadline=None, derandomize=True, max_examples=100; two runs with isolated HYPOTHESIS_STORAGE_DIRECTORY give identical hypothesis statistics (100 passing, 16 invalid) apart from wall-clock lines. ruff format/check clean. mypy on this file reports the 9 findings that already exist at HEAD (verified against a HEAD copy; identical set, line numbers shifted by 1) and tests/mcp_servers is outside mypy files=[scripts/, tests/eventbus, tools] |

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
- **Requirement ID**: `REQ-003` (Hypothesis settings on the property test)
- **Source issue**: issues/20261218-151610_testflaky002_parallel-run-flakes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-092618_testflaky002_parallel-run-flakes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-120005
- **Related target files**: `tests/mcp_servers/git/test_mcp_git.py`
