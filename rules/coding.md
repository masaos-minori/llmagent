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

## Deprecation policy

Deprecated symbols are removed the next time `plans/` touches the corresponding file for an
unrelated reason, provided a zero-caller `rg` re-check still holds. This applies to all
future deprecations unless a different interval is explicitly documented in the deprecation
comment itself.

## Explicit sign-off gates

When a requirement splits work into independently schedulable sub-tasks and gates a later
sub-task behind "explicit sign-off before implementation," document the required sign-off
channel in the follow-up issue/plan entry. The preferred channel is a comment on the
corresponding `plans/` entry (most discoverable for implementers). Alternative channels:
comment on the original issue, or a short-lived approval note in `issues/` referencing both
the issue and the plan. The record must be a maintainer statement that the risk assessment
for the gated sub-task is acceptable.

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

```bash
rg '# noqa' scripts/ | grep -v '# noqa:.*—'      # noqa without rule code or justification
rg '# type: ignore' scripts/ | grep -v '\[.*—'    # ignore without error code or justification
rg '# nosec' scripts/ | grep -v ' — '             # nosec without comment
```

## Bandit priority findings

Must resolve before merge:

| Code | Issue | Fix |
|---|---|---|
| B105/B106 | Hardcoded password/token | Move to env/conf.d |
| B301/B302 | Pickle deserialization | Replace with JSON or Pydantic |
| B501/B502 | TLS verification disabled | Never in production |
| B608 | SQL injection in f-string query | Parameterized queries |
| B404 | subprocess import | Acceptable; document why |
| B603 | subprocess without shell=True | Preferred; document if shell=True needed |

If a finding is a false positive, suppress with an inline justification (see Suppression
governance above):

```python
result = subprocess.run(cmd)  # nosec B603 — cmd is a validated static list, no user input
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

`warn_unused_ignores = true` is set in `pyproject.toml` — any `# type: ignore` on a line where mypy finds no error is itself an error. CI and the pre-commit mypy run cover `scripts/`, `tests/eventbus`, and `tools/` (`files` in `pyproject.toml`), so a test module under `tests/eventbus` and every module under `tools/` must pass mypy; the other test directories are type-checked only when passed to mypy explicitly, one directory per run, because a single run over all of `tests/` stops on duplicate `conftest` modules. Judge unused ignores only with the CI invocation, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (see `rules/toolchain.md`): without the flag, mypy reports ignores that CI still needs as unused.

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
