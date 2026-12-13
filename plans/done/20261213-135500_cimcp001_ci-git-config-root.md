## Goal
- Make the Git MCP server's configuration load in the test run independent of a `~/llmagent` directory on the host, by pointing the isolated config copy that `tests/conftest.py` already builds at the checkout root, so the CI `test` job no longer fails with `config key 'allowed_repo_paths[0]' must be a path that exists at config load`.

## Priority
High

## Scope
- **In-Scope**: the home-rooted `allowed_repo_paths` entry of the isolated copy of `git_mcp_server.toml` built by `tests/conftest.py`; one regression test in the existing isolation test module; the empty-`HOME` rerun that classifies the remaining failures of the CI run.
- **Out-of-Scope**: any change under `scripts/` or `config/` (the production refusal of a non-existent allowed root and the shipped `allowed_repo_paths` value stay as they are); the `ruff format` failure of two other test files in the `lint` job; the legacy memory surface inventory failures (baselined); any `.github/workflows/ci.yml` change; deploying to `/opt/llm`; fixing a remaining failure that proves independent of this cause (it goes to its own issue).
- **Dependencies**: `N/A: none`. The Plan `testhost001` also edits `tests/conftest.py` (the session fingerprint guard) and `tests/test_production_isolation.py`; the two changes touch different functions and tests, so this is a sequencing-only note: whichever lands second re-reads both files before editing.

## Background
- Issue evidence (confirmed in the CI log of run 49067118598, `Run tests` step): 118 failure and error lines carry `ConfigFieldTypeError: config key 'allowed_repo_paths[0]' must be a path that exists at config load`. The chain is a test module -> `scripts/mcp_servers/git/git_server.py:89` (`_cfg = GitConfig.load()` at import) -> `scripts/mcp_servers/git/git_models.py:51-83` (`_canonical_roots`, which refuses an entry for which `os.path.exists` is false) (checked in Step 2).
- `config/git_mcp_server.toml:12` ships `allowed_repo_paths = ["~/llmagent"]`; the existence check dates from the commit `e1190b048` (checked in Step 2).
- `tests/conftest.py:64-84` (`_build_isolated_root`) already copies `config/` into a temporary root and rewrites the writable-state paths under `/opt/llm` (`tests/conftest.py:49-51`), and `tests/conftest.py:190` points `LLMAGENT_CONFIG_DIR` at that copy, so `GitConfig.load()` in a test reads the copy. The copy keeps `~/llmagent` unchanged, which is the only host-dependent value of the Git config (checked in Step 2).
- Reproduced in this cycle on the development host with `HOME` pointing to an empty directory: `uv run pytest tests/mcp_servers -n logical -q -p no:randomly` gives 34 failed, 4598 passed, 4 skipped, 103 errors (about 137 findings in 15 modules, all under `tests/mcp_servers/`). With the real `HOME` the same tests pass (73 of 73 in the targeted run of the Issue) (checked in Step 2).
- On the development host `~/llmagent` resolves to the checkout itself (`readlink -f ~/llmagent` is the repository root), so rewriting the entry to the checkout root keeps the behavior this host has today (checked in Step 2).
- `tests/mcp_servers/git/test_git_models.py:278-292` (`TestGitConfigLoad`) loads the shipped config through `GitConfig.load()` and asserts only on `protected_branches`, `allowed_remote_urls`, and the two windows; none asserts the allowed roots (checked in Step 3). The tests that assert the home expansion build their own `HOME` and call `from_dict` directly (`tests/mcp_servers/git/test_git_models.py:34-45`), so they do not read the isolated copy.

## Problem
Every test module that imports `mcp_servers.git.git_server` loads the Git config at import time, and on a host with no `~/llmagent` (the GitHub Actions runner checks out to `/home/runner/work/llmagent/llmagent`) that import raises, so collection or setup fails for about 137 tests. The CI `test` job is red on every push and hides new regressions.

## Reason for Change
CI has been red on `master` for every push since the failure first appeared in the run for `c6e9b0507`, so a regression introduced by a later commit cannot be seen from the job status. The cause is a host-dependent test input, not a product defect, so it is cheap to remove and the cost of leaving it grows with every push.

## Implementation Intent
Extend the existing isolation in `tests/conftest.py`: when it copies `config/`, also rewrite the home-rooted checkout entry of the copied `git_mcp_server.toml` to the checkout root, in the same function and by the same rewrite-the-copy approach that already isolates the `/opt/llm` state paths. A regression test in the existing isolation module loads the config with `HOME` pointing to an empty directory and asserts the allowed roots are the checkout root. No production file changes: the refusal of a non-existent allowed root stays, and the shipped value stays. The remaining failures of the CI run are classified by rerunning with an empty `HOME`, not assumed to share this cause.

## Requirements
- `REQ-001`: the isolated copy of `git_mcp_server.toml` holds no home-rooted entry in `allowed_repo_paths`; the entry that names the checkout on a development host names the checkout root instead, so `GitConfig.load()` in a test succeeds whatever `HOME` is.
- `REQ-002`: no file under `scripts/` or `config/` changes, so the production refusal of a missing or non-canonical allowed root and the shipped value are unchanged.
- `REQ-003`: a regression test fails when the rewrite is absent and `HOME` has no `llmagent` directory, and passes when it is present.
- `REQ-004`: the findings of an empty-`HOME` rerun of the CI failure set after the fix are recorded; each is either gone or classified (same root cause, load-dependent flake, or independent) with a follow-up issue named for the independent ones.

## Implementation Target Files
**Freeze status**: Frozen (both rows `Verified` per Initial validation; the overlap check lists candidates only)
Amended 2026-12-13 (fallout): added tests/agent/test_http_lifecycle_env_allowlist_integration.py — The test copies the shipped config byte for byte into its own sandbox, so the Git config of the children it starts keeps the home-rooted entry and the children fail on a host without the directory

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/test_production_isolation.py` | Modify (add one test) | The existing module tests the isolation of the test run from the host; the regression test for the Git roots belongs there and is written first so it is red before the rewrite exists | REQ-003 / AC-2 | The module reads the isolated root through `LLMAGENT_CONFIG_DIR` (`tests/test_production_isolation.py:28-30`) and already tests a config redirect (`tests/test_production_isolation.py:38`) (checked in Step 3) | `tests/test_production_isolation.py` | Verified |
| `tests/conftest.py` | Modify | `_build_isolated_root` copies `config/` (`tests/conftest.py:68`) and rewrites state paths but leaves the home-rooted Git root; the rewrite of that one entry is added there | REQ-001, REQ-002 / AC-1, AC-3 | `tests/conftest.py:64-84` builds the copy and `tests/conftest.py:190` points `LLMAGENT_CONFIG_DIR` at it (checked in Step 3); the entry to rewrite is `config/git_mcp_server.toml:12` (checked in Step 2) | `tests/test_production_isolation.py`, `tests/mcp_servers/git/test_git_models.py` | Verified |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify (sandbox config builder rewrites the home-rooted Git root) | The test copies the shipped config byte for byte into its own sandbox, so the Git config of the children it starts keeps the home-rooted entry and the children fail on a host without the directory | REQ-001 / AC-1, AC-4 | tests/agent/test_http_lifecycle_env_allowlist_integration.py copies every config file byte for byte except the MDQ db_path (checked in code-implementation Step 3, empty-HOME rerun: this test still fails with allowed_repo_paths[0]) | `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `config/git_mcp_server.toml` | The shipped value that the isolated copy must rewrite (`config/git_mcp_server.toml:12`); it is not modified | REQ-001, REQ-002 |
| `scripts/mcp_servers/git/git_models.py` | The existence check (`scripts/mcp_servers/git/git_models.py:51-83`) and `GitConfig.load` (`scripts/mcp_servers/git/git_models.py:209`) that the regression test calls; the check stays as it is | REQ-002, REQ-003 |
| `tests/mcp_servers/git/test_git_models.py` | `TestGitConfigLoad` (`tests/mcp_servers/git/test_git_models.py:278-292`) loads the shipped config; it must keep passing after the rewrite | REQ-001 |

## Acceptance Criteria
- `AC-1` (REQ-001): `GitConfig.load()` under the test isolation succeeds with `HOME` pointing to an empty directory, and the loaded `allowed_repo_paths` equals the checkout root.
- `AC-2` (REQ-003): the new regression test fails on the unchanged `tests/conftest.py` with `HOME` set to an empty directory (red) and passes after the change (green); both runs are recorded in the procedure Notes.
- `AC-3` (REQ-001, REQ-002): `git diff --stat` for the change lists only the two target files, and the existing tests that assert the refusal of a missing, relative, or duplicate allowed root (`tests/mcp_servers/git/test_git_models.py`) pass unchanged.
- `AC-4` (REQ-004): `uv run pytest tests/mcp_servers tests/agent -n logical -q -p no:randomly` with `HOME` pointing to an empty directory reports no `ConfigFieldTypeError` for `allowed_repo_paths`; each remaining failure is listed with its classification.

## Tests
- `tests/test_production_isolation.py` (one new test, `REQ-003`): with `HOME` monkeypatched to an empty temporary directory, `GitConfig.load()` returns without raising, and its `allowed_repo_paths` equals the resolved checkout root; the isolated copy of `git_mcp_server.toml` contains no `~/` entry. It is written first and must be red before the `tests/conftest.py` change.
- Existing `tests/mcp_servers/git/test_git_models.py` and the rest of `tests/test_production_isolation.py` run unchanged as regression guards (`REQ-001`, `REQ-002`).
- Empty-`HOME` rerun of `tests/mcp_servers` and `tests/agent` (`REQ-004`), then the full suite once with the real `HOME`.

## Documentation Impact
N/A: the change is a test fixture; no `docs/*.md` statement describes the test isolation of the Git config.

## Assumptions
- The checkout root is a valid stand-in for `~/llmagent` in tests, because on the development host both name the same directory (`readlink -f ~/llmagent` is the repository root) and the tests that read the isolated copy do not assert the allowed roots.
- The rewrite targets the entry text `"~/llmagent"` exactly; the shipped file has that single home-rooted entry (`config/git_mcp_server.toml:12`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Why the CI error first appears in the run for `c6e9b0507` although the existence check dates from `e1190b048`, and `c6e9b0507` does not touch the Git config | The earlier runs show 0 matching lines; no test creating `~/llmagent` was found by `rg` in `tests/` and `scripts/` | Not needed for the fix: the isolated copy removes the host dependence whatever the onset was. Record the onset commit range in the procedure Notes if the empty-`HOME` rerun of Phase 3 makes it visible | False |
| UNK-02 | Whether the roughly 7 CI failures outside the `allowed_repo_paths` error (the legacy memory surface tests, `assert 1001 != 1001`, the forced-kill assertion, the `nonzero_exit` versus `timeout` assertion) share this cause | A rerun after the fix | Phase 3 reruns with an empty `HOME`, then classifies each remaining failure; an independent one gets its own issue | False |
| UNK-03 | Whether the CI `test` job is green after the change is pushed | The result of a CI run, which exists only after the change is committed and pushed (the user's decision) | Read the run log after the push, as the Issue's acceptance criterion requires; not an implementation-phase step | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/test_production_isolation.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `tests/conftest.py` | Modify | Medium | N/A | N/A | not applicable (rsynced) |
| `tests/agent/test_http_lifecycle_env_allowlist_integration.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Where: `_build_isolated_root` in `tests/conftest.py`, right after it copies `config/` and rewrites the state paths. It is the one place that already turns the shipped config into a host-independent copy, and `LLMAGENT_CONFIG_DIR` makes every `ConfigLoader()` read that copy, so no test module needs its own fixture.
- What: in the copied `git_mcp_server.toml`, replace the entry `"~/llmagent"` by the checkout root path (`repo`, which the function already computes). Nothing else in the file changes.
- Why not the alternatives: patching `HOME` in a fixture would not help an import-time load that happens during collection; relaxing the existence check in `scripts/` would weaken a security-sensitive refusal and is out of scope; creating `~/llmagent` on the runner would hide the dependence in CI configuration instead of removing it.
- Validation guard: `tools/check_conftest_integrity.py` is a pre-commit hook over `tests/conftest.py`; the change adds no autouse fixture, so `REQUIRED_AUTOUSE_FIXTURES` is unaffected, and the gate run confirms it.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Red regression test** (row 1; release unit 1)
   - [ ] Add the test to `tests/test_production_isolation.py` that loads the Git config with `HOME` pointing to an empty directory and asserts the roots equal the checkout root and the copy holds no `~/` entry; run it and record the failure (`REQ-003`; `tests/test_production_isolation.py`)
2. **Phase 2: Rewrite the Git root in the isolated copy** (row 2; release unit 1)
   - [ ] In `_build_isolated_root`, rewrite the `"~/llmagent"` entry of the copied `git_mcp_server.toml` to the checkout root; run the Phase 1 test (green) and `tests/mcp_servers/git/test_git_models.py` (`REQ-001`, `REQ-002`; `tests/conftest.py`)
   - [ ] Modify (sandbox config builder rewrites the home-rooted Git root) (REQ-001; `tests/agent/test_http_lifecycle_env_allowlist_integration.py`) — amendment 2026-12-13
3. **Phase 3: Verification and classification** (no file row)
   - [ ] Rerun `tests/mcp_servers` and `tests/agent` with `HOME` pointing to an empty directory, record the result, classify every remaining failure, and run the full suite once with the real `HOME` and the validation gates (`REQ-004`)

No deploy step: no `scripts/` or `config/` file changes (`skills/deploy` hand-off not needed).

### Release units
**Unit**: isolate-git-roots | **Phases**: 1, 2 | **Reason**: the Phase 1 test is red by design until the Phase 2 rewrite exists, so Phase 1 cannot be validated alone: the suite stays red until both phases land.

## Validation plan
Baseline (Step 5): no Python target under `scripts/` or `tools/`, so `radon`, `vulture`, `bandit`, and the diff-cover baseline are `N/A: no Python target under scripts/ or tools/` (`tests/` is outside `--cov=scripts`, so diff-cover reports no lines). The failure baseline is the empty-`HOME` run of Step 2: 34 failed, 4598 passed, 4 skipped, 103 errors in `tests/mcp_servers`.

| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/test_production_isolation.py` | Unit (new regression test, red then green) | `uv run pytest tests/test_production_isolation.py -q -p no:randomly` | red before Phase 2, green after; the rest of the module passes (AC-2) |
| `tests/conftest.py` | Unit + integration (empty `HOME` rerun) | `HOME=<empty dir> uv run pytest tests/mcp_servers tests/agent -n logical -q -p no:randomly` | no `allowed_repo_paths` `ConfigFieldTypeError`; each remaining failure classified (AC-1, AC-4) |
| `tests/mcp_servers/git/test_git_models.py` | Regression guard | `uv run pytest tests/mcp_servers/git/test_git_models.py -q` | passes unchanged, including the refusal tests (AC-3) |
| Both targets | Static checks and gates | `uv run ruff format --check tests/conftest.py tests/test_production_isolation.py`; `uv run ruff check tests/conftest.py tests/test_production_isolation.py`; `uv run python tools/check_conftest_integrity.py`; `uv run python tools/run_validation_gates.py` | no findings, gates pass (AC-3) |
| Whole suite | Full run once | `uv run pytest -n logical -m "not repo_scan" -q`, then `uv run python tools/compare_test_baseline.py <junit xml>` | no failure outside the known baseline and the load-dependent flakes (AC-4) |

## Risks
- **Risk**: the checkout root differs from the real `~/llmagent` on some host, so a test that relies on the real home entry behaves differently → **Mitigation**: the tests that read the isolated copy do not assert the roots (checked in Step 3), and the empty-`HOME` and real-`HOME` runs of Phase 3 both pass the Git tests.
- **Risk**: the entry text in `config/git_mcp_server.toml` changes later, so the rewrite silently stops matching → **Mitigation**: the regression test asserts the copy holds no `~/` entry and that the loaded roots equal the checkout root, so a changed entry fails the test instead of passing silently.
- **Risk**: the remaining failures outside this cause keep CI red after the fix, so the Issue's CI criterion is not met by this change alone (UNK-02) → **Mitigation**: Phase 3 classifies each one and names a follow-up issue for each independent failure; the CI criterion is checked after the push (UNK-03).
- **Risk**: the Plan `testhost001` edits `tests/conftest.py` and `tests/test_production_isolation.py` too → **Mitigation**: the changes are in different functions and tests; the second to land re-reads both files before editing.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the red regression test to `tests/test_production_isolation.py` | Completed | — | 20261213-143024 | release unit isolate-git-roots |
| 2 | Rewrite the Git root in the isolated copy in `tests/conftest.py` | Completed | — | 20261213-143024 | release unit isolate-git-roots |
| 3 | Empty-`HOME` rerun, classification, full suite, and gates | Completed | — | — | record commands and exit codes Empty-HOME rerun of tests/mcp_servers and tests/agent shows no allowed_repo_paths error; full suite 19537 passed and 4 failed, all baselined; gates pass. Four shell tests fail independently (own issue) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261213-140002_01_tests_test_production_isolation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261213-140002_02_tests_conftest.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261213-140002_03_tests_agent_test_http_lifecycle_env_allowlist_integration.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261213-134931_cimcp001_ci-git-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261213-135500
- **Evidence revision**: 39d80ec7caca0d47f486439630f13a219c95f52a
- **Related target files**: `tests/test_production_isolation.py`, `tests/conftest.py`, `tests/agent/test_http_lifecycle_env_allowlist_integration.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (make the failing tests host-independent); `ConfigFieldTypeError` for `allowed_repo_paths[0]` in the CI log of run 49067118598 (Step 2) | `tests/conftest.py` | 2 | AC-1, AC-3 | `tests/test_production_isolation.py`, `tests/mcp_servers/git/test_git_models.py` | Confirmed by repository evidence |
| REQ-002 | Constraints (production refusal must keep working); `scripts/mcp_servers/git/git_models.py:51-83` (Step 2) | `tests/conftest.py` | 2 | AC-1, AC-3 | `tests/mcp_servers/git/test_git_models.py` | Explicit in issue |
| REQ-003 | Testing Expectations (regression test with a host that has no `~/llmagent`) | `tests/test_production_isolation.py` | 1 | AC-2 | `tests/test_production_isolation.py` | Explicit in issue |
| REQ-004 | Required Changes (classify the remaining failures); the empty-`HOME` reproduction of Step 2 | N/A: verification only, no file row | 3 | AC-4 | empty-`HOME` rerun of `tests/mcp_servers` and `tests/agent` | Derived from confirmed evidence |
| REQ-001 | Amendment 2026-12-13: The test copies the shipped config byte for byte into its own sandbox, so the Git config of the children it starts keeps the home-rooted entry and the children fail on a host without the directory | tests/agent/test_http_lifecycle_env_allowlist_integration.py | Phase 2 | AC-1, AC-4 | tests/agent/test_http_lifecycle_env_allowlist_integration.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261213-140002 -->
