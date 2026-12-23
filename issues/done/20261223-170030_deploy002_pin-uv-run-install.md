# Pin deploy scripts' uv run to the resolved install root

## Priority
High

## Summary
The deploy scripts resolve paths (root, config, PYTHONPATH) from the script's own install root, but run their `uv run` steps in the caller's working directory. On a machine that has both the production install root and a repository checkout, starting the agent from the checkout makes `uv` bind the repository's dev venv to the production startup steps. Make every `uv run` invocation in the deploy scripts resolve to the root each script already resolved, independent of the caller's working directory.

## Background
Found during the 2026-12-23 production deploy (deployed commit `80182bc53`).

- `Operationally observed`: the first agent start attempt (16:44) ran `bash /opt/llm/start_agent.sh` with the working directory set to the repository checkout. The script logged `リポジトリ: /opt/llm`, yet the process list showed the Audit Writer running as `/home/sugimoto/llmagent/.venv/bin/python -m audit_store.writer_main ...` — the repository dev venv, not the production venv `/opt/llm/.venv/`.
- `Operationally observed`: that start failed fatally — `/opt/llm/logs/agent.log` records `Post-startup health check failed for MCP subprocess 'shell': HTTP 503: shell.execution not proven`, the Agent exited, and its shutdown close hook failed with `AuditUnavailableError`.
- `Operationally observed`: manual reproduction of the gate — with no Audit Writer running, a shell MCP server's `/health` returned 503 with the capability `audit_writer_readiness` in state `unavailable` and `shell.execution` derived to the same state; after starting the Writer from the production venv, the same server returned 200 with both capabilities `ok`. A later Agent start with the working directory set to the install root passed post-startup health checks for all 10 MCP servers and the readiness summary (`Tool discovery: OK`).
- `Explicit in code`: `scripts/mcp_servers/dispatch.py` gates the `audit_writer_readiness` prerequisite on the bound AuditClient accepting new operations, and `scripts/mcp_servers/health_response.py` marks declared capabilities `unavailable` when a prerequisite is unproven; `scripts/agent/startup_mcp_starter.py` turns an unproven required capability into the fatal `not proven` message.
- `Explicit in code`: `deploy/init_db.sh` already runs every one of its `uv run` calls inside a `(cd /opt/llm && ...)` subshell, which shows this hazard class was previously mitigated in one script only.

## Problem
- `deploy/start_agent.sh`, `deploy/deploy.sh`, `deploy/setup_services.sh`, and `deploy/load_env.sh` (`preflight_eventbus_tokens`, sourced by `setup_services.sh`) call `uv run` with no pin. Only `start_agent.sh` prefers the production install root for `REPO_ROOT`; `deploy.sh` and `setup_services.sh` always derive `REPO_ROOT` from the script path, so for a checkout launch it is the checkout. `setup_services.sh` runs the deployed `/opt/llm/scripts`, so pinning it to `REPO_ROOT` would keep the dev venv. `uv` discovers the project from the current working directory, so the interpreter and installed environment come from the caller's directory while the paths come from the script's resolved root: a mixed production/dev environment. `Strongly implied by code` (confirmed by the two process observations in Background: the same command from two working directories produced two different venvs).
- `Explicit in code`: the `deploy/start_agent.sh` header states `実行前提: リポジトリのルートディレクトリから実行すること。` — with the production install root present, this is exactly the invocation that binds the dev venv, as observed.
- `Needs confirmation`: the exact mechanism by which the dev-venv-bound Audit Writer answered the script's readiness check yet its clients reported it unavailable (no traceback was recorded in the Writer log). This issue fixes the cwd-dependent environment binding, not this mechanism; re-verify it against current source after the fix.

## Reason for Change
Production agent startup failed once on this path and needed manual diagnosis and a restart from a different directory. Every future agent restart launched from the repository checkout re-exposes the same failure, and the script's own header recommends the failing launch directory. `deploy/deploy.sh` and `deploy/setup_services.sh` share the pattern, so their Python helper steps carry the same latent risk.

## Implementation Intent
Make one deterministic rule: the environment a deploy script runs Python in is the environment of the root the script already resolved, regardless of the caller's working directory. Use `uv run --directory <root>` for every call (decided at verification): `--project` picks the venv but keeps the caller's working directory on `sys.path`, so a same-named module there still shadows the deployed one. Root per script: `start_agent.sh` and `deploy.sh` use `REPO_ROOT`; `setup_services.sh` and `load_env.sh` use the production install root when its `pyproject.toml` exists, else `REPO_ROOT`, with a `DEPLOY_ROOT` override for sandbox tests; `init_db.sh` keeps `/opt/llm` as the `DEPLOY_ROOT` default. Relative path overrides passed to a Python step are made absolute first, so they keep meaning caller-relative. Keep startup order, the Audit Writer readiness gate, the traps, the compiled-binary launch, and the `--frozen --no-dev` semantics unchanged. Align the script header comment with the corrected contract.

## Target Files or Areas
- `deploy/start_agent.sh`
- `deploy/deploy.sh`
- `deploy/setup_services.sh`
- `deploy/init_db.sh`
- `deploy/load_env.sh`
- `tests/deploy/`
- `docs/90_deployment/deployment_01_deployment.md`

## Required Changes
- Pin every `uv run` invocation in the five deploy files to the runtime root defined under Implementation Intent (the production install root or the development checkout), with one consistent mechanism.
- Correct the `deploy/start_agent.sh` header comment so the stated working-directory precondition no longer recommends a launch that binds the wrong environment.
- Add or extend behavior tests under `tests/deploy/` (the existing driver-harness style, e.g. `tests/deploy/test_start_agent_preflight.py`) that prove the pinning from a foreign working directory.
- State the cwd-independence guarantee in the deployment doc's `uv run` invocation paragraph.

## Constraints
- Both modes must keep working: production (install root present; Python must come from the install root's environment) and development checkout (no install root; Python must come from the checkout's environment). Existing `tests/deploy/` behavior tests must stay green.
- Keep `--frozen --no-dev` and `UV_SYSTEM_CERTS=true` semantics; the production path must never run `uv sync` or rewrite `uv.lock`.
- The chosen mechanism must be supported by both installed `uv` versions (0.11.19 first on `PATH`, `/usr/bin/uv` 0.13.8); if a candidate mechanism is not available, stop and report rather than invent a shell workaround.
- Do not change the Agent binary launch, the MCP startup order, or the Audit Writer readiness gate.

## Acceptance Criteria
- With the working directory set to a repository checkout while the production install root exists, the Audit Writer process runs with the install root's environment (verify the process interpreter path is the install root's venv, not the checkout's).
- Every executed `uv run` call in `deploy/start_agent.sh`, `deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/load_env.sh`, and `deploy/init_db.sh` resolves its project to the script's resolved root regardless of the caller's working directory (review against the diff).
- Development-checkout mode (no production install root) behaves as before and all existing `tests/deploy/` tests pass.
- The new or extended `tests/deploy/` test fails against the unfixed scripts and passes after the fix.
- `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Driver-style behavior tests in `tests/deploy/` that run a stubbed script section from a foreign working directory and assert the pinned project/venv resolution.
- Targeted pytest run of `tests/deploy/`.
- Manual production verification of the Audit Writer process interpreter path after an agent start launched from the repository checkout.
- Documentation consistency check via `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Update the deployment doc's paragraph that describes how the deploy scripts invoke Python through `uv run`: state the cwd-independence guarantee (operational note), not commands or file inventories. The `deploy/start_agent.sh` header comment is part of the fix.

## Out of Scope
- Investigating or fixing the Audit Writer-side mechanism behind the observed `unavailable` client state (recorded under Unresolved Questions).
- Changing the health-gate semantics: the `audit_writer_readiness` prerequisite, its derivation, or the `not proven` fatal rule.
- Changing `scripts/agent/`, the MCP servers, or the compiled binaries.
- The binary-freshness WARN that `deploy/start_agent.sh` prints when run without a git repository (documented best-effort degradation, not this issue's cause).

## Dependencies
- N/A: none. `issues/20261223-102153_dbref014_recovery-procedure-working-directory.md` shares the "working directory" theme but targets a different document (`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`) and does not overlap with these scripts.

## Unresolved Questions
- Exact mechanism by which the dev-venv Audit Writer passed the script's readiness check but its clients reported it unavailable (`Needs confirmation`; no Writer traceback was logged, and the Agent-side close hook also failed with `AuditUnavailableError` in the same run). Re-verify against current source after this fix, because the fix removes the reproduction path.
- Resolved (probe with two throwaway projects, uv 0.11.19): resolution follows the working directory; `--project` changes the venv only, `--directory` changes venv, working directory, and `sys.path`. Both installed uv versions list `--directory`.

## AI Implementation Instruction
Change only the `uv run` invocations, the root variables and path absolutization they need, the affected script comments, `tests/deploy/`, and the one deployment-doc paragraph. Pick a single pinning mechanism and apply it identically in all five files; do not mix subshell-cd and flag forms in one fix. Do not reorder the Audit Writer gate, its trap, or the Agent launch. Keep every existing `tests/deploy/` test passing. If the chosen mechanism conflicts with the installed uv or with dev-checkout mode, stop and report instead of falling back to an ad hoc shell workaround.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-170030
- **Related target files**: `deploy/start_agent.sh`, `deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/init_db.sh`, `deploy/load_env.sh`, `tests/deploy/`, `docs/90_deployment/deployment_01_deployment.md`
