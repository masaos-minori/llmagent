## Goal
Add one regression test to `tests/test_production_isolation.py` that fails while the isolated copy of `git_mcp_server.toml` keeps its home-rooted entry and passes once the copy names the checkout root, so the CI failure `config key 'allowed_repo_paths[0]' must be a path that exists at config load` cannot return unnoticed (`REQ-003`).

## Scope
**Release unit**: isolate-git-roots

- In scope: `tests/test_production_isolation.py` only. Source: the frozen Plan `plans/20261213-135500_cimcp001_ci-git-config-root.md`.
- The test stays red until seq 02 lands; that is by design (the Plan's release unit).

## Assumptions
- The Plan is `Frozen`, has no blocking Unknown, and `tools/compute_plan_dependency_order.py` lists no dependency. `tools/check_evidence_freshness.py check` exited 0 (18 unchanged, 0 changed), so the Plan's claims were not re-verified in full; the two source ranges this document relies on were read again in this cycle (`_root` and `test_config_loader_paths_are_redirected` in this module, and `_build_isolated_root` in `tests/conftest.py`) and match the Plan.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan. The archived Plan `testhost001` also edits this module and `tests/conftest.py` but in other tests and functions, so it is compatible; whichever lands second re-reads both files first.
- `GitConfig.load` builds its `ConfigLoader()` at call time, so it reads the isolated copy through `LLMAGENT_CONFIG_DIR` set by `tests/conftest.py`; the home directory is expanded from `HOME` at call time, so a test can control it with `monkeypatch`.
- The shipped file keeps its example comments with `~/` text, so the test must read the entry as TOML data, not search the file text.

## Design decisions
- The test calls `GitConfig.load` for the end-to-end result and parses the isolated copy as TOML for the "no home-rooted entry" assertion; it does not import `mcp_servers.git.git_server`, because that import loads the config at import time and would fail at collection instead of inside the test.
- It lives in this module because the module already tests that the run is isolated from the host (`tests/test_production_isolation.py` `_root` reads the isolated root).

## Alternatives considered
N/A: the Plan's Design section fixes where and what.

## Implementation
### Target file
`tests/test_production_isolation.py`

### Procedure
1. Add a test function named `test_git_config_roots_do_not_depend_on_home` (new) after `test_config_loader_paths_are_redirected`.
2. In it, point `HOME` at an empty temporary directory with `monkeypatch.setenv`, so no `llmagent` directory exists under it.
3. Call `GitConfig.load()` (import `GitConfig` from `mcp_servers.git.git_models` inside the test or at module level as the module's other imports do) and assert its `allowed_repo_paths` equals a list holding the resolved checkout root (the directory two levels above `tests/test_production_isolation.py`).
4. Read the isolated copy `git_mcp_server.toml` under the isolated root (`_root()`) with `tomllib` and assert that no entry of its `allowed_repo_paths` starts with `~`.
5. Run the new test alone before seq 02 and record the failure text (the `ConfigFieldTypeError` for `allowed_repo_paths[0]`) in the Notes of row 1: that is the red evidence of `AC-2`.

### Method
One new test function; no fixture, no helper, no change to existing tests.

### Details
- Keep `from __future__ import annotations` and the module's `pytest` import style; add `tomllib` and `GitConfig` imports only if the module lacks them.
- A host that already has a `~/llmagent` makes the test pass without the rewrite only if `HOME` is not patched; patching `HOME` to an empty directory is what makes it host-independent, so the test must patch it and must not depend on the real home.
- The assertion on the loaded roots uses the resolved path form, because `_canonical_roots` stores canonical values.

## Compatibility considerations
N/A: a new test; no existing test changes.

## Security considerations
N/A: no secret or network access; the test reads files under the isolated temporary root only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_production_isolation.py -q -p no:randomly -k git_config_roots`: red before seq 02 (record the failure), green after it.
- `uv run pytest tests/test_production_isolation.py -q -p no:randomly`: every other test of the module passes both before and after.
- `uv run ruff format --check tests/test_production_isolation.py` and `uv run ruff check tests/test_production_isolation.py`; `uv run mypy --no-namespace-packages` covers `tools`, `scripts`, and `tests/eventbus` only, so no mypy run is needed for this file.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.

## Completion criteria
- The new test exists, fails on the unchanged `tests/conftest.py` with `HOME` pointing to an empty directory, and passes after seq 02.
- No other test or line of the module changes.

## Out of Scope
- The rewrite in `tests/conftest.py` (seq 02).
- Any change under `scripts/` or `config/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the regression test and record its red result | Completed | 20261213-140341 | 20261213-140358 | release unit isolate-git-roots Step 2 clean (structure, stale); release unit isolate-git-roots member 1 of 2 Files: tests/test_production_isolation.py (added test_git_config_roots_do_not_depend_on_home plus tomllib and GitConfig imports). Red evidence for AC-2 - 1 failed with ConfigFieldTypeError config key allowed_repo_paths[0] must be a path that exists at config load, on the unchanged tests/conftest.py |
| 2 | Run the static checks, the module tests, and gates per Validation plan | Completed | 20261213-140853 | — | stays In Progress until seq 02 makes the test green ruff, check_conftest_integrity, gates pass; new test red before and green after member 2 (60 passed with test_git_models.py); stays In Progress until the end-of-unit run, which waits for the decision on the sandbox copy in test_http_lifecycle_env_allowlist_integration.py (see member 2 Notes) Full suite at unit end - 19537 passed and 4 failed, all 4 baselined (legacy memory surface inventory), compare_test_baseline reports no new failure. diff-cover reports no lines with coverage information because the changes are under tests/ and --cov=scripts excludes them. Empty-HOME rerun of tests/mcp_servers and tests/agent - no allowed_repo_paths error (before about 137 findings); 4 shell tests still fail alone with the real HOME too, independent of this cause. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/done/20261213-134931_cimcp001_ci-git-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-135500_cimcp001_ci-git-config-root.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-140002
- **Related target files**: `tests/test_production_isolation.py`
