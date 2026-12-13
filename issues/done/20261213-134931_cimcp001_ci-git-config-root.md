# Make the Git MCP server config load independent of the host checkout path so CI tests stop failing

## Priority
High

## Summary
Since CI run 49067118598 on `master` (commit `3521c9bd6`), the `test` job reports 43 failed tests and 91 errors (the test taxonomy report counts 125 failures), almost all under `tests/mcp_servers/`. The dominant cause is that importing the Git MCP server loads the real `config/git_mcp_server.toml`, whose `allowed_repo_paths = ["~/llmagent"]` entry must exist on disk, and the CI runner has no `~/llmagent`. The outcome is a green `test` job: the tests either no longer depend on a path of the developer host, or the config load is isolated from it.

## Background
- Evidence (confirmed, CI log of run 49067118598, `Run tests` step): 118 failure/error lines carry `shared.config_field_types.ConfigFieldTypeError: config key 'allowed_repo_paths[0]' must be a path that exists at config load`. The traceback chain is `tests/mcp_servers/git/*` -> `scripts/mcp_servers/git/git_server.py` (`_cfg = GitConfig.load()` at import) -> `scripts/mcp_servers/git/git_models.py` (`from_dict` -> `_canonical_roots`, which refuses an entry for which `os.path.exists` is false).
- Evidence (confirmed, repository): `config/git_mcp_server.toml` sets `allowed_repo_paths = ["~/llmagent"]`; the existence check in `_canonical_roots` was introduced by commit `e1190b048` (2026-12-11).
- Evidence (confirmed, CI history): the same error appears in 248 log lines of each of the runs for `c6e9b0507`, `5500478af`, and `3521c9bd6`, and in 0 lines of the runs for `a0fe39b21` and every earlier sampled commit back to `21c173e10`. The first run with the error is therefore the run for `c6e9b0507` (`feat(audit_store): acknowledge a persisted duplicate ...`). That commit changes `scripts/audit_store/*`, `tests/audit_store/*`, `tests/mcp_servers/test_audit_redaction.py`, docs, and work items; it does not touch the Git config or `git_models.py`.
- Evidence (confirmed, local run): the same tests pass on the developer host, where `~/llmagent` exists (targeted run of `tests/mcp_servers/git/test_tools_endpoint.py`, `tests/mcp_servers/test_route_inventory.py`, `tests/mcp_servers/test_config_isolation_import.py`: 73 passed). The failure is therefore specific to a host without that directory.
- The `lint` job is also red in the same runs, for a different reason (`ruff format` reports two other test files); that is tracked separately and is out of scope here.

## Problem
- A fresh checkout on a host without `~/llmagent` (the GitHub Actions runner checks out to `/home/runner/work/llmagent/llmagent`) cannot import `mcp_servers.git.git_server`, so every test that imports it fails at collection or setup. This hides real regressions behind the red job, and every push to `master` is red.
- The remaining failures (about 7 of 125) are not explained by this cause alone and are not confirmed to be related: the legacy memory surface inventory tests (5 failures in `tests/tools/test_legacy_memory_surface_inventory.py`, the same tests listed in `tools/known_test_failures_baseline.txt` on the developer host), and a few single failures such as `assert 1001 != 1001` and `assert () == ('forced_kill', 'final_wait')` in the shell subprocess runner tests.

## Reason for Change
- CI has been red on `master` for every recent push, so a new failure caused by a future change cannot be noticed from the job status.
- The cause is operational (a test and import path that depends on the developer host's home directory), not a product-code logic defect, so it is time-sensitive only because it masks everything else.

## Implementation Intent
- First, confirm why the error started with the run for `c6e9b0507` and not earlier, although the existence check dates from `e1190b048`: this is not explained by the diff of `c6e9b0507` (see Unresolved Questions). The fix design depends on the answer.
- Then remove the dependence on the host path at the right boundary: either the tests that import `git_server` use an isolated Git config whose `allowed_repo_paths` exists (for example the checkout root or a temporary directory), or the import-time config load is made explicit and testable. Prefer the smallest change that keeps the production refusal of a non-existent root (the `RULE_EXISTING_ROOT` rule) unchanged.
- Preserve: the production behavior of `_canonical_roots` for a real deployment, and the shipped value of `config/git_mcp_server.toml`.
- Do not change: the Git security policy, the allowed-roots semantics, or the idempotency boundary.

## Target Files or Areas
- `scripts/mcp_servers/git/git_models.py` (the existence check in `_canonical_roots`)
- `scripts/mcp_servers/git/git_server.py` (import-time `GitConfig.load()`)
- `config/git_mcp_server.toml` (the shipped `allowed_repo_paths`)
- `tests/mcp_servers/git/` and the other failing modules under `tests/mcp_servers/` named in the CI log (config isolation, auth token, route inventory, idempotency boundary, logging sinks, shell tests)
- `tests/conftest.py` or the test config isolation fixtures, if that is where the isolation belongs (Unknown until the cause is confirmed)

## Required Changes
- Reproduce the failure locally on a host-like environment (for example with `HOME` pointing to an empty directory) and record the failing test set.
- Identify why the failure first appeared in the run for `c6e9b0507` and record the reason.
- Make the failing tests independent of the existence of `~/llmagent`, at the boundary chosen after the reproduction.
- Classify the remaining failures (legacy memory surface tests, `1001 != 1001`, the forced-kill assertion, the `nonzero_exit` versus `timeout` assertion) as caused by the same root, flaky under load, or independent; fix only those caused by the same root and file a separate issue for the rest.

## Constraints
- The production refusal of a non-existent allowed root must keep working (security-sensitive boundary of the Git MCP server).
- Do not weaken a test to make it pass: an isolation fixture must provide a real existing directory, not skip the check.
- The fix must hold both on the developer host and on a runner without `~/llmagent`.

## Acceptance Criteria
- With `HOME` set to an empty temporary directory, `uv run pytest tests/mcp_servers -n logical -q` reports no `ConfigFieldTypeError: config key 'allowed_repo_paths[0]'` failure.
- The CI `test` job for a commit that contains the fix shows no failure from this cause in the `Run tests` step (verified from the run log, not only from the job status).
- Every remaining failure of the CI run is either fixed or listed with its cause in a follow-up issue.
- The existing tests that assert the refusal of a missing or non-canonical allowed root still pass.

## Testing Expectations
- Regression test: a test that imports the Git server with a host that has no `~/llmagent` and asserts the chosen isolation works.
- Run `uv run pytest tests/mcp_servers -n logical -q` with `HOME` pointing to an empty directory, then the full suite once.
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `ruff`, and `uv run python tools/run_validation_gates.py` for the changed files.

## Documentation Impact
Documentation update is not expected. If the fix changes how the Git config is loaded or isolated in tests, record the rule (intent and boundary) in the relevant Git MCP document, not the implementation details.

## Out of Scope
- The `ruff format` failure of `tests/tools/test_check_plan_target_overlaps.py` and `tests/tools/test_finalize_plan.py` in the `lint` job.
- Deploying anything to `/opt/llm`.
- Changing the Git security policy or the idempotency boundary.
- Changes to `.github/workflows/ci.yml`, unless the confirmed cause requires it.

## Dependencies
N/A: none. The sibling check (open issues, in-flight plans, and recent `issues/done/` entries that name `scripts/mcp_servers/git/git_models.py` or the failure group) found no open item covering this failure.

## Unresolved Questions
- 不明: why the error first appears in the CI run for `c6e9b0507` although the existence check dates from `e1190b048`, and the diff of `c6e9b0507` does not touch the Git config. Candidates (not verified): a test-ordering or worker-assignment change that makes a test import `git_server` before the isolation applies, or a state left behind by the audit tests.
- 不明: whether the roughly 7 remaining failures share this cause. The legacy memory surface tests are baselined on the developer host and fail there too.
- 不明: whether the intended contract is that `git_server` may load the real config at import time in tests.

## AI Implementation Instruction
- Reproduce first, and state the confirmed cause before changing code.
- Keep the change minimal and limited to the Git config isolation; do not rewrite unrelated tests.
- Preserve the production refusal of a non-existent allowed root.
- If the cause turns out to be different from the one described here, stop and report instead of widening the change.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-134931
- **Related target files**: `scripts/mcp_servers/git/git_models.py`, `scripts/mcp_servers/git/git_server.py`, `config/git_mcp_server.toml`, `tests/mcp_servers/`
