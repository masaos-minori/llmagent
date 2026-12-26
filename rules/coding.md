# rules/coding.md — Shared Coding Conventions

## Mandatory conventions

Enforced by ruff, mypy, and ast-grep. Do not violate.

| Rule | Detail |
|---|---|
| Line length | max 88 chars — enforced by `ruff format` |
| Comments and log output | English only |
| String formatting | f-strings preferred; plain literals when no variables |
| Import order | enforced by ruff `I` rules (isort-compatible) |
| Module addition | see `rules/env.md`, section "Architecture", for the `deploy.sh` impact |
| MCP server addition | create `config/<key>_mcp_server.toml` with app config and `[mcp_servers.<key>]` transport section |
| Session test schema | agent-domain tests build session databases from `db.schema_sql` via `tests/agent/_session_test_store.py`; never copy DDL into test modules |
| Store connections | only a store's connection-owner modules open a connection to it with `sqlite3.connect` or set its connection-policy PRAGMAs; the owner sets and exception categories are in `docs/41_db/db_08_active_databases.md` ("Connection owner"); enforced for `sqlite3.connect` by `tools/check_db_separation.py` |

## Deprecation policy, explicit sign-off gates, Bandit priority findings

These are in `rules/coding-conditional.md`. Load it when writing a Plan that defers a sub-task
behind sign-off, when deprecating or removing a symbol, when Bandit reports a finding, or when reviewing a
small module as a merge candidate (its small-file merge policy).

## Tool configuration

ruff, mypy, bandit, and tox settings live in `pyproject.toml` and `tox.ini`; read them there.
Do not add bandit skips or global ruff ignores without justification. `RUF100` is
intentionally deferred (`plans/done/20260806-134805_plan.md`) and `PLC0415` is intentionally
excluded (inline comment in `pyproject.toml`, `plans/done/20260806-133908_plan.md`).

## Suppression governance

Every `# noqa`, `# type: ignore`, and `# nosec` requires an inline justification.
Suppressions without explanation are prohibited. The primary enforcement mechanism is
the automated `tools/check_suppression_justification.py` check, wired into
`.pre-commit-config.yaml`'s `check-suppression-justification` hook. The `rg` one-liners
below are a secondary, human-readable illustration for manually spot-checking a specific
file — not the sole enforcement mechanism.

The hook checks only the commit's changed `scripts/` and `tests/` Python files; the validation gate and CI scan the whole repository.

`DEFAULT_ALLOWLIST` in `tools/check_suppression_justification.py` skips a listed file entirely, so it also hides new violations in that file; a new entry needs the same justification as a new suppression and is never added to hide a new finding. Accepted entries are test-double private-attribute `type: ignore` suppressions in `tests/` files and the detector-input fixture literals in `tests/tools/test_check_suppression_justification.py`. An entry is removed once its suppressions carry justifications or are gone. After `# type: ignore[code]` put the justification behind a second `#` (`# type: ignore[code]  # — reason`): mypy rejects text directly after the bracket.

```bash
rg '# noqa' scripts/ | grep -v '# noqa:.*—'      # noqa without rule code or justification
rg '# type: ignore' scripts/ | grep -v '\[.*—'    # ignore without error code or justification
rg '# nosec' scripts/ | grep -v ' — '             # nosec without comment
```

## Type-coercion policy

All `*_models.py` config loaders MUST use `get_typed`-style validation for typed fields.
Bare `int()`, `float()`, `list()` coercions are prohibited because they silently accept
wrong types (e.g., `1048576.0` → `1048576`). The `get_typed` helper raises ValueError
with a clear message when the value doesn't match the expected type.

Pattern:
    get_typed(d, "field_name", int, "an integer", default=DEFAULT_VALUE)

When the key is absent or its value is None, `get_typed` returns the provided default.
When the key is present but the value has the wrong type, ValueError is raised.
The default parameter is mandatory — omitting it means "reject missing keys".

## Key library choices

- Use `orjson` (not stdlib `json`) for all JSON serialization — `orjson.dumps()` returns `bytes`; call `.decode()` when a `str` is required; use `option=orjson.OPT_SORT_KEYS` / `OPT_INDENT_2` instead of `sort_keys=True` / `indent=2`
  - Exceptions, where the stdlib bytes are stored, hashed, or compared, or its parser's behavior is relied on. Do not add a `json` import without adding it here:
    - `scripts/agent/tool_preparation.py`: argument canonical form
    - `scripts/mcp_servers/dispatch.py`: idempotency key input
    - `scripts/mcp_servers/shell/shell_audit_details.py`: stored audit text
    - `scripts/shared/execution_snapshot.py`: hashed snapshot bytes
    - `scripts/shared/mcp_dedup_config.py`: hashed and compared form
    - `scripts/shared/mcp_dedup_ledger.py`: stored error record
    - `scripts/shared/mcp_dedup_rows.py`: stored and replayed results
    - `scripts/shared/security/posture_contract.py`: hashed contract form
    - `scripts/eventbus/config.py`: authorization baseline hash
    - `scripts/mcp_servers/server.py`: request parsing that accepts input `orjson` rejects (`NaN`, large integers)
    - `scripts/eventbus/admin_route.py`: request parsing that accepts input `orjson` rejects (`NaN`, large integers)
- Use `httpx` (not `requests`) for HTTP — `httpx.Client` for sync, `httpx.AsyncClient` for async

## Logging convention

- A module-level `logger = logging.getLogger(__name__)` may be declared ahead of the module
  having any call site for it — this is accepted, intentional boilerplate anticipating
  near-future use, not dead code.
- Dead-code tooling (`vulture`, manual review, refactor passes) must not flag or remove an
  unused module-level `logger` declaration on this basis alone.
- The exemption is scoped narrowly to this exact `logger = logging.getLogger(__name__)`
  pattern — it does not extend to other unused module-level names (imports, constants,
  functions), which remain subject to normal dead-code review.

## mypy note

`warn_unused_ignores = true` is set in `pyproject.toml` — any `# type: ignore` on a line where mypy finds no error is itself an error. CI and the pre-commit mypy run cover the paths in `files` in `pyproject.toml` (`scripts/`, `tools/`, `tests/eventbus`, `tests/deploy`, `tests/docs`, `tests/audit_store`, `tests/tools`, `tests/db`, `tests/integration`, `tests/mcp_servers`, `tests/shared`, `tests/agent/commands`, `tests/agent/services`, `tests/agent/workflow`, `tests/agent/memory`, `tests/agent/shared`, `tests/agent/repository_context`, `tests/agent/_startup_check_harness.py`, `tests/agent/_state_manager_stubs.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_audit_log_format.py`, `tests/agent/test_capacity_monitor.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_context.py`, `tests/agent/test_context_assembly.py`, `tests/agent/test_context_payload.py`, `tests/agent/test_diagnostic_store.py`, `tests/agent/test_diagnostic_store_security.py`, `tests/agent/test_failure_handling_policy_cross_cutting.py`, `tests/agent/test_history_compression_consistency.py`, `tests/agent/test_history_manager.py`, `tests/agent/test_http_lifecycle.py`, `tests/agent/test_http_lifecycle_command_validator.py`, `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_http_lifecycle_integration.py`, `tests/agent/test_http_lifecycle_launch_spec.py`, `tests/agent/test_http_lifecycle_process_terminator.py`, `tests/agent/test_lifecycle.py`, `tests/agent/test_llm_client.py`, `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_memory_position.py`, `tests/agent/test_message_schema.py`, `tests/agent/test_orchestrator.py`, `tests/agent/test_prompt_source.py`, `tests/agent/test_rag_get_cfg.py`, `tests/agent/test_regression_history_compress_reload.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_repl.py`, `tests/agent/test_repl_input_controller.py`, `tests/agent/test_repl_shutdown_machine.py`, `tests/agent/test_repository_gateway.py`, `tests/agent/test_resource_shutdown_coordinator.py`, `tests/agent/test_security_audit_config_isolation.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/test_session_message_repo.py`, `tests/agent/test_session_persister.py`, `tests/agent/test_session_restore.py`, `tests/agent/test_session_store_repo.py`, `tests/agent/test_session_title_preservation.py`, `tests/agent/test_shutdown_budget.py`, `tests/agent/test_signal_handler.py`, `tests/rag` and `tests/conftest.py`), so a module there must pass mypy; the other test directories are type-checked only when passed to mypy explicitly, one directory per run, because a single run over all of `tests/` stops on duplicate `conftest` modules. Judge unused ignores only with the CI invocation, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools tests/deploy tests/docs tests/conftest.py tests/rag tests/audit_store tests/tools tests/db tests/integration tests/mcp_servers tests/shared tests/agent/commands tests/agent/services tests/agent/workflow tests/agent/memory tests/agent/shared tests/agent/repository_context tests/agent/_startup_check_harness.py tests/agent/_state_manager_stubs.py tests/agent/test_agent_factory.py tests/agent/test_agent_session.py tests/agent/test_audit_log_format.py tests/agent/test_capacity_monitor.py tests/agent/test_config_dataclasses.py tests/agent/test_context.py tests/agent/test_context_assembly.py tests/agent/test_context_payload.py tests/agent/test_diagnostic_store.py tests/agent/test_diagnostic_store_security.py tests/agent/test_failure_handling_policy_cross_cutting.py tests/agent/test_history_compression_consistency.py tests/agent/test_history_manager.py tests/agent/test_http_lifecycle.py tests/agent/test_http_lifecycle_command_validator.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_http_lifecycle_integration.py tests/agent/test_http_lifecycle_launch_spec.py tests/agent/test_http_lifecycle_process_terminator.py tests/agent/test_lifecycle.py tests/agent/test_llm_client.py tests/agent/test_llm_turn_runner.py tests/agent/test_memory_position.py tests/agent/test_message_schema.py tests/agent/test_orchestrator.py tests/agent/test_prompt_source.py tests/agent/test_rag_get_cfg.py tests/agent/test_regression_history_compress_reload.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_repl.py tests/agent/test_repl_input_controller.py tests/agent/test_repl_shutdown_machine.py tests/agent/test_repository_gateway.py tests/agent/test_resource_shutdown_coordinator.py tests/agent/test_security_audit_config_isolation.py tests/agent/test_session_memory_boundary.py tests/agent/test_session_message_repo.py tests/agent/test_session_persister.py tests/agent/test_session_restore.py tests/agent/test_session_store_repo.py tests/agent/test_session_title_preservation.py tests/agent/test_shutdown_budget.py tests/agent/test_signal_handler.py` (see `rules/toolchain.md`): without the flag, mypy reports ignores that CI still needs as unused.

## Documentation notes — "Current behavior" classification

Moved to `skills/python-documentation/current-behavior-classification.md`.

## Prohibited behavior (all tasks)

- comments and log messages: see Mandatory conventions above (English only)
- staging: See `skills/git-commit-and-sync/SKILL.md`, section "Core rules".
- do not commit with `--no-verify`
- suppression justification: see Suppression governance above
- do not add global ignores to `pyproject.toml` without justification
- do not suppress `lint-imports` violations without updating the contract definition
- do not commit `import ipdb`, temporary `structlog` debug calls, viztracer/tracemalloc
  instrumentation, or Sentry DSN — a Sentry DSN in code must be sourced from an
  environment variable only, never hardcoded
