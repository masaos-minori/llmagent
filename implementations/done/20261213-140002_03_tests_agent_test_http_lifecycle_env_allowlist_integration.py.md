## Goal
In the test-owned sandbox of `tests/agent/test_http_lifecycle_env_allowlist_integration.py`, rewrite the home-rooted Git root of the copied `git_mcp_server.toml` to the checkout root, so the Git server child process it starts no longer fails on a host without `~/llmagent` (`REQ-001`).

## Scope
**Release unit**: isolate-git-roots

- In scope: `tests/agent/test_http_lifecycle_env_allowlist_integration.py` only. Source: the frozen Plan `plans/20261213-135500_cimcp001_ci-git-config-root.md`, amended on 2026-12-13 (class fallout) with this file as row 3.
- No file under `scripts/` or `config/` changes.

## Assumptions
- The Plan was amended in this cycle: code-implementation found that, after the seq 02 rewrite, the empty-`HOME` rerun still failed in this test with `config key 'allowed_repo_paths[0]' must be a path that exists at config load`, because the test copies the shipped config byte for byte into its own sandbox and the children it starts read that copy through `LLMAGENT_CONFIG_DIR`. The amendment is a fallout (it keeps an existing test working on a host without the directory) and was made without approval, to be reported afterward.
- The Plan is `Frozen` with no blocking Unknown; the evidence for this row was verified in this cycle: `_sandbox_config_dir` copies each file of the subprocess-reachable class and rewrites only the MDQ `db_path`; the module already defines `_CONFIG_DIR` (the shipped `config/` directory) from `_REPO_ROOT`.
- Overlap judgment: `tools/check_plan_target_overlaps.py` lists no overlap that names this Plan.
- The Git server child is one of the ten servers copied into the sandbox, so the rewrite applies to the copied `git_mcp_server.toml` only; the other nine files stay byte for byte.

## Design decisions
- The rewrite lives in `_sandbox_config_dir`, next to the existing MDQ `db_path` rewrite, because that function is the one place that builds the children's configuration.
- It replaces the quoted entry `"~/llmagent"` with the quoted checkout root (`_REPO_ROOT`), the same rule as in `tests/conftest.py`, and touches no other line.

## Alternatives considered
N/A: the Plan's Design section fixes the rule; reusing the `tests/conftest.py` isolated copy would change how this test builds its sandbox, which is out of scope.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_env_allowlist_integration.py`

### Procedure
1. Re-read `_sandbox_config_dir` before editing.
2. After the MDQ `db_path` rewrite and before `return sandbox`, read the copied `git_mcp_server.toml` in the sandbox, replace the text `"~/llmagent"` (with its quotes) by the quoted checkout root, and write it back.
3. Update the function docstring so it no longer says only the MDQ `db_path` is rewritten: it also names the Git root rewrite and the reason (a host without `~/llmagent`).
4. Leave every other statement and test unchanged.

### Method
One read-replace-write of a single copied file inside the existing function; the checkout root is already available as `_REPO_ROOT`.

### Details
- The children run with a minimal environment whose `HOME` is the parent's `HOME`, so on a host without `~/llmagent` the shipped entry cannot resolve; the rewrite removes that dependence without touching the child environment, which is what the test measures.
- Do not raise when the entry is absent; the empty-`HOME` rerun is the check.

## Compatibility considerations
N/A: test fixture only; the sandbox still names a real directory and the shipped file is not modified.

## Security considerations
N/A: no secret or network access; the production refusal of a missing allowed root in `scripts/mcp_servers/git/git_models.py` is not touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `HOME=<empty directory> uv run pytest tests/agent/test_http_lifecycle_env_allowlist_integration.py -q -p no:randomly`: passes, including `TestMinimalEnvironmentStartsEveryServer`.
- The same command with the real `HOME`: passes.
- `uv run ruff format --check` and `uv run ruff check` on the file.
- `uv run python tools/run_validation_gates.py` (fast mode): passes for the changed file.
- End of the release unit: the empty-`HOME` rerun of `tests/mcp_servers` and `tests/agent`, then the full suite once with the real `HOME` and `uv run python tools/compare_test_baseline.py`.

## Completion criteria
- The test passes with `HOME` pointing to an empty directory and with the real `HOME`.
- The empty-`HOME` rerun of `tests/mcp_servers` and `tests/agent` shows no `allowed_repo_paths` error.
- No other line of the module changes except the docstring named above.

## Out of Scope
- `tests/conftest.py` (seq 02) and the regression test (seq 01).
- The four shell tests that fail independently, and any change under `scripts/` or `config/`.
- Deploying to `/opt/llm`: no `scripts/` or `config/` change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the home-rooted Git root in the sandbox copy of `git_mcp_server.toml` and update the docstring | Completed | 20261213-141858 | 20261213-141941 | release unit isolate-git-roots Step 2 clean (structure, stale); member 3 of 3, added by a fallout amendment of the Plan Files: tests/agent/test_http_lifecycle_env_allowlist_integration.py (_sandbox_config_dir rewrites the home-rooted Git root of the sandbox copy and its docstring names it) |
| 2 | Run the module tests with an empty and the real HOME, the static checks, and gates per Validation plan | Completed | — | — | stays In Progress until the end-of-unit full suite passes Full suite at unit end - 19537 passed and 4 failed, all 4 baselined (legacy memory surface inventory), compare_test_baseline reports no new failure. diff-cover reports no lines with coverage information because the changes are under tests/ and --cov=scripts excludes them. Empty-HOME rerun of tests/mcp_servers and tests/agent - no allowed_repo_paths error (before about 137 findings); 4 shell tests still fail alone with the real HOME too, independent of this cause. |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261213-134931_cimcp001_ci-git-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261213-135500_cimcp001_ci-git-config-root.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-140002
- **Related target files**: `tests/agent/test_http_lifecycle_env_allowlist_integration.py`
