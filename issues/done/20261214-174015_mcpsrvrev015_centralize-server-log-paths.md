# Build each MCP server's log path from its server name instead of a literal

## Priority
Medium

## Summary
Eleven `Logger(__name__, "/opt/llm/logs/<name>.log")` literals in `scripts/mcp_servers` hard-code both the production log directory and the log file name, even though each of the ten servers already declares the same identity as a class attribute (`server_name = "shell-mcp"`) and `docs/22_mcp/mcp_06_05_reading-audit-logs.md:55` states the rule as `<log_dir>/<server>-mcp.log`. `shared/logger.py` already owns the production directory constant and the test redirect. Add one path-building helper there, give each server one name constant used by both `server_name` and the logger, and stop spelling the log file eleven times.

## Background
The eleven literals in `scripts/mcp_servers` (`rg -n "/opt/llm/logs" scripts/mcp_servers`):

| module | line | literal |
|---|---|---|
| `shell/shell_server.py` | `:87` | `/opt/llm/logs/shell-mcp.log` |
| `mdq/mdq_server.py` | `:75` | `/opt/llm/logs/mdq-mcp.log` |
| `git/git_server.py` | `:87` | `/opt/llm/logs/git-mcp.log` |
| `github/github_server.py` | `:92` | `/opt/llm/logs/github-mcp.log` |
| `cicd/cicd_server.py` | `:94` | `/opt/llm/logs/cicd-mcp.log` |
| `rag_pipeline/rag_pipeline_server.py` | `:62` | `/opt/llm/logs/rag-mcp.log` |
| `file/read_server.py` | `:51` | `/opt/llm/logs/file-read-mcp.log` |
| `file/write_server.py` | `:67` | `/opt/llm/logs/file-write-mcp.log` |
| `file/delete_server.py` | `:70` | `/opt/llm/logs/file-delete-mcp.log` |
| `web_search/web_search_server.py` | `:70` | `/opt/llm/logs/web-search-mcp.log` |
| `web_search/web_search_service.py` | `:49` | `/opt/llm/logs/web-search-mcp.log` |

Note the last two rows: `web_search` is the only server whose log file is spelled by two different modules (the server module and its service module), and `rag_pipeline` is the only server whose log name (`rag-mcp.log`) does not match its `server_name` (`"rag-pipeline-mcp"`, `rag_pipeline_server.py:341`).

Each of the ten servers also declares the identity a second time as a class attribute (`rg -n "server_name = \""`): `shell_server.py:432`, `mdq_server.py:551`, `rag_pipeline_server.py:341`, `git_server.py:597`, `cicd_server.py:478`, `file/write_server.py:309`, `file/read_server.py:204`, `file/delete_server.py:310`, `github_server.py:380`, `web_search_server.py:436` - all in the `"<x>-mcp"` form. The base class declares `server_name: str  # e.g. "web-search-mcp"` annotation-only (`scripts/mcp_servers/server.py:330`), and `server_name` is what the bootstrap passes to the control API and the posture gate (`server.py:451`, `:466`, `:490`). So each server's public identity string is written twice per module, in two different forms (`"shell-mcp"` and `"/opt/llm/logs/shell-mcp.log"`), and the two are never linked by code.

The documented rule already states the relationship:
- `docs/22_mcp/mcp_06_05_reading-audit-logs.md:55` - "A server's application log (`<log_dir>/<server>-mcp.log`) and the Agent's `agent.log` are operational logs".
- Per-server `Logs:` lines repeat it: `mcp_04_01:83` (`<log_dir>/file-read-mcp.log`), `:129` (`<log_dir>/github-mcp.log`), `mcp_04_02:26` (`file-write-mcp.log`), `:50` (`file-delete-mcp.log`), `:107` (`shell-mcp.log`), `mcp_04_04:48` (`mdq-mcp.log`), and `mcp_04_03:48`, which says "`rag-mcp.log` in the log directory" without the `<log_dir>` placeholder form the others use.

The shared module that already owns the directory (`scripts/shared/logger.py:46-63`):

```python
# Test-only override: when set, log files requested under the production log
# directory are written under this directory instead. Production processes never
# set it, so their behavior is unchanged.
LOG_DIR_ENV = "LLMAGENT_LOG_DIR"
_PRODUCTION_LOG_PREFIX = "/opt/llm/logs/"


def _apply_log_dir_override(log_file: str) -> str:
    """Redirect a /opt/llm/logs/ path into LLMAGENT_LOG_DIR when that variable is set.

    Returns ``log_file`` unchanged when the variable is empty or the path is not
    under the production log directory. Only the test configuration sets the
    variable.
    """
    log_dir = os.environ.get(LOG_DIR_ENV)
    if not log_dir or not log_file.startswith(_PRODUCTION_LOG_PREFIX):
        return log_file
    target = Path(log_dir) / log_file[len(_PRODUCTION_LOG_PREFIX) :]
    target.parent.mkdir(parents=True, exist_ok=True)
    return str(target)
```

`_PRODUCTION_LOG_PREFIX` is private and used only inside this module (`rg -n "_PRODUCTION_LOG_PREFIX" scripts tests` reports the three uses at `:49`, `:60`, `:62`), so the eleven call sites each re-type the same directory string.

The redirect is a settled design, not an accident. `plans/done/20261019-131444_plan.md:28` records the diagnosis - "about 36 modules under `scripts/` call `Logger(__name__, \"/opt/llm/logs/<name>.log\")` at import time and `shared/logger.py` opens a `FileHandler` on that literal path with no test-mode branch ... in `agent.log`, test bursts account for 3189 of 4067 lines" - and the chosen answer was the environment redirect, not path injection through config: `tests/conftest.py:204` sets `LLMAGENT_LOG_DIR` for every test run, `:217` forwards it to subprocess workers, and `:541` documents that "Loggers created at import time are covered by the LLMAGENT_LOG_DIR redirect". `tests/shared/test_logger.py:286-330` (`class TestLogDirOverride` at `:286`; `test_log_dir_override_redirects_production_path` at `:299`, `test_log_dir_override_leaves_other_paths_unchanged` at `:312`, `test_apply_log_dir_override_is_inactive_without_variable` at `:325`) is the contract for the redirect itself.

There is no configuration path for log location: `rg -n "log_dir" scripts/config scripts/agent/config_dataclasses.py` reports no match, and `MCP servers` config sections are keyed by underscore form (`config/agent.toml:300-383`: `[mcp_servers.web_search]`, `[mcp_servers.file_read]`, ...), which is a third spelling of the same identity (`server_key = WEB_SEARCH_SERVER_KEY` at `web_search_server.py:439`, `server_key = "shell"` at `shell_server.py:435`). `shared/runtime_paths.py` resolves config, registry, repo-root, and Sudachi-dict paths (`:68`, `:87`, `:106`, `:125`) and is the repository's existing home for path resolution, but it has no log resolver.

The repository also has a precedent for turning a validated server identifier into a path component: `scripts/shared/mcp_config.py:41-51` `validate_server_key()` rejects an identifier "before it reaches a path", and `scripts/agent/http_lifecycle_stderr_log_manager.py:65-82` validates `server_key` first and then builds `f"{tempfile.gettempdir()}/mcp_server_logs/{server_key}/stderr.log"`. The MCP application logs are the only place where a server identity enters a path without going through that check.

Repo-wide count, recorded so a follow-up reviewer does not re-derive it: `rg -c "/opt/llm/logs" scripts` reports 40 occurrences in 36 modules - 12 in `scripts/agent` (all `/opt/llm/logs/agent.log`), 12 in `scripts/rag` (`ingest.log`, `chunk.log`, `crawl.log`, `search.log`), 11 in `scripts/mcp_servers` (this issue), and 4 in `scripts/shared/logger.py` (docstring and prefix). This issue's scope is the 11 `scripts/mcp_servers` occurrences.
(Explicit in code, Confidence: High.)

## Problem
The rule "a server's log file is named after the server" exists only as documentation and as eleven hand-copied strings. Two drifts are already present in today's code, which shows the copies do not stay in step:

- `rag_pipeline_server.py:62` logs to `rag-mcp.log` while `:341` names the server `rag-pipeline-mcp`. A reader applying the documented rule (`mcp_06_05:55`, `<server>-mcp.log`) looks for `rag-pipeline-mcp.log`, and `docs/22_mcp/mcp_04_03:48` names yet another form ("`rag-mcp.log` in the log directory") with no placeholder. The mismatch also means the log file cannot be derived from `server_name` without an exception list.
- `web-search-mcp.log` is written by two modules that each hard-coded the name (`web_search_server.py:70`, `web_search_service.py:49`). A rename of the file - or a decision to split the service's log into its own file - requires editing two unrelated literals, and half-editing produces two log files for one server with no test failure: no test asserts an MCP log filename anywhere (`rg -n "\-mcp\.log" tests` matches only `tests/tools/test_check_agent_docs_consistency.py:217` and `tests/tools/test_check_compat_shims.py:101`, both synthetic doc-text fixtures, not server behavior).

The cost is not only rename friction. `Logger.__init__` opens the `FileHandler` at module import time, which is why `conftest.py:204` must set `LLMAGENT_LOG_DIR` before any test imports a server module and why `tests/conftest.py:535-548` exists as a guard that fails a test opening a `FileHandler` under `/opt/llm`. Each new server module that copies the literal adds another import-time production path, and the literal is the only place the directory is stated - so the same directory string appears eleven times in `scripts/mcp_servers` and once in `shared/logger.py`, while the module that owns the redirect (`_apply_log_dir_override`, `logger.py:53-63`) is the one file none of them call by name.

Finally, the literal bypasses the identity validation the repository applies to every other identity-derived path. `validate_server_key()` (`shared/mcp_config.py:41`) and the stderr-log builder (`http_lifecycle_stderr_log_manager.py:65-82`) show the intended pattern: validate the identifier, then compose the path. The MCP application log path is composed from a string that has never been checked, so a typo in a log name (`shel-mcp.log`) is discovered only when an operator cannot find the log.

## Reason for Change
This batch consolidates places where one fact has several owners. Server identity is the fact here, and today it has three owners per server (the class attribute, the log literal, and the config section key) with no single source. The `shared/logger.py` anchor makes the fix small and low-risk: the directory constant and the redirect already live in the module the eleven call sites already import (`from shared.logger import Logger` in all of them), so the change adds one function there and shortens each call site without introducing a new module or a new import edge across packages (`mcp_servers -> shared` is an allowed direction, `.importlinter` `mcp_servers` contracts).

## Implementation Intent
1. In `scripts/shared/logger.py`, add a builder that makes the directory public through behavior rather than through a constant copy, for example:

```python
def server_log_path(name: str) -> str:
    """Return the production log path for a server application log.

    `name` is the server's log stem (for example "shell-mcp"). The returned path is the
    literal a call site used to type by hand; `Logger` then applies the LLMAGENT_LOG_DIR
    redirect unchanged.
    """
    return f"{_PRODUCTION_LOG_PREFIX}{name}.log"
```

   Do not resolve `LLMAGENT_LOG_DIR` inside it: the redirect stays in `Logger`, so the helper's output remains the production path and `tests/shared/test_logger.py`'s contract stays intact.
2. In each of the ten server modules, name the identity once and derive both uses from it, for example in `shell/shell_server.py`:

```python
SERVER_NAME = "shell-mcp"
logger = Logger(__name__, server_log_path(SERVER_NAME))
...
class ShellMCPServer(MCPServer):
    server_name = SERVER_NAME
```

   Keep the existing module-level logger position (the module-level functions use it) and keep the constant defined before the `Logger(...)` call.
3. For `web_search/web_search_service.py:49`, import the shared constant instead of re-typing the name. The natural source is `web_search/web_search_models.py`, which `web_search_service.py:33-46` already imports from; moving `WEB_SEARCH_SERVER_KEY` (`web_search_server.py:77`) to the same leaf is an option to record, not this issue's default (see Out of scope).
4. Resolve the `rag_pipeline` naming exception explicitly in code: either keep `rag-mcp.log` and document the exception where the constant is declared, or rename the log to `rag-pipeline-mcp.log`. A rename changes an operational path operators rely on, so it must be decided by the owner, not implied by this refactor (`不明`, see Open questions). Do not leave the mismatch implicit.
5. Do not change `Logger`, `_apply_log_dir_override`, `LOG_DIR_ENV`, or `_PRODUCTION_LOG_PREFIX` semantics, and do not add a config key for the log directory.

## Target Files or Areas
- `scripts/shared/logger.py` (`:46-63`, new helper)
- `scripts/mcp_servers/shell/shell_server.py` (`:87`, `:432`)
- `scripts/mcp_servers/mdq/mdq_server.py` (`:75`, `:551`)
- `scripts/mcp_servers/git/git_server.py` (`:87`, `:597`)
- `scripts/mcp_servers/github/github_server.py` (`:92`, `:380`)
- `scripts/mcp_servers/cicd/cicd_server.py` (`:94`, `:478`)
- `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py` (`:62`, `:341`)
- `scripts/mcp_servers/file/read_server.py` (`:51`, `:204`)
- `scripts/mcp_servers/file/write_server.py` (`:67`, `:309`)
- `scripts/mcp_servers/file/delete_server.py` (`:70`, `:310`)
- `scripts/mcp_servers/web_search/web_search_server.py` (`:70`, `:436`)
- `scripts/mcp_servers/web_search/web_search_service.py` (`:49`)

## Required Changes
- `rg -n "/opt/llm/logs" scripts/mcp_servers -g '!__pycache__'` reports no match.
- Each of the ten server modules contains one server-name constant used by both its `Logger` call and its `server_name` class attribute.
- `scripts/shared/logger.py` exports one log-path builder, and `_PRODUCTION_LOG_PREFIX` stays private to it.

## Constraints
- The resolved paths must stay byte-identical to today's for all eleven sites. The eleven current filenames are operational facts recorded in `docs/22_mcp/mcp_04_01:83,129`, `mcp_04_02:26,50,107`, `mcp_04_03:48`, `mcp_04_04:48`, and in `skills/python-debug-root-cause/workflow.md:110,147,154`; an operator searching a log file by name must find the same file after the change.
- The helper must not perform the `LLMAGENT_LOG_DIR` redirect. `tests/shared/test_logger.py:287-330` (`test_llmagent_log_dir_redirect...`, `:304`, `:317`, `:330`) locks redirect behavior on the `Logger` side, and `tests/conftest.py:204,217,541` depend on the import-time redirect working for module-level loggers. Moving the redirect into the builder would make the redirect depend on when the string is built rather than when the handler opens.
- Keep the logger at module level and before its first use: the server modules use `logger` in module-level functions (for example `shell_server.py:87` is defined long before `ShellMCPServer` at `:432`), so deriving the path from `self.server_name` inside `run_http()` is not an option - the constant must exist at module scope.
- Do not rename `server_name`, `server_key`, `own_config_file`, or `app_module`, and do not change any `config/agent.toml` section name (`:300-383`): `validate_server_key` (`shared/mcp_config.py:41-51`, `:161`, `:290`) and `McpServerConfig.key` tie those names to routing and audit stamping (`docs/22_mcp/mcp_06_05_reading-audit-logs.md` `service` field).
- Do not route the log name through `validate_server_key()`: the underscore config key (`web_search`) and the hyphenated log stem (`web-search-mcp`) are different forms, and adding validation here would reject today's valid stems (`不明` whether a stem validator is wanted - see Open questions).
- Do not change `scripts/agent` or `scripts/rag` logger lines in this issue (12 and 12 occurrences respectively); they are the same pattern in other domains and belong to those domains' reviews.
- `scripts/shared/logger.py` size after the helper must stay under the 32768 B gate (`tools/check_module_size.py:43`; the module is currently small), and no baseline entry changes (`tools/check_module_size_baseline.txt` is 0 bytes). `tools/check_docstrings_baseline.txt` already carries `shared/logger.py` and `mcp_servers/*/...` entries; adding a function must not remove a baseline line, and the new function needs a docstring so `check_docstrings.py` does not gain a finding.

## Acceptance Criteria
- `rg -n "server_log_path" scripts/shared/logger.py` reports one definition; `rg -c "server_log_path" scripts/mcp_servers` totals 11 across 11 files.
- `rg -n "/opt/llm/logs" scripts/mcp_servers` reports no match, and the eleven resolved file names are unchanged (print each built path from a probe, or run `uv run python -c` importing the ten modules with `LLMAGENT_LOG_DIR` unset and compare `logger` handler paths).
- `uv run mypy scripts` and `uv run ruff check scripts` are clean with no new suppression, `uv run python tools/check_module_size.py` reports ALL OK, and `uv run python tools/check_docstrings.py` reports no new finding.
- `PYTHONPATH=scripts uv run lint-imports` stays 10 kept / 0 broken (the new edges are `mcp_servers -> shared.logger`, already present in all eleven modules; `web_search_service.py -> web_search_models` already exists).

## Testing Expectations
- `uv run pytest tests/shared/test_logger.py` first: it is the redirect and redaction contract, and the helper must not interfere with it.
- `uv run pytest tests/mcp_servers -k "config or require_auth or isolation"` (`tests/mcp_servers/test_config_isolation_import.py:72` and `tests/mcp_servers/test_require_auth_token.py:107` run server subprocesses with `LLMAGENT_LOG_DIR` set, which is where a path regression would surface), then `tests/test_production_isolation.py` (the `/opt/llm` FileHandler guard, `:87`), then `uv run pytest tests/mcp_servers`, then full `uv run pytest`.
- Add one small test that asserts each server module's logger resolves to the documented name (for example a table of ten `(module, expected_stem)` pairs checked through `server_log_path`), because today no test names an MCP log file, and that absence is what makes a half-applied rename invisible.
- Confirm the redirect still works for a helper-built path: one test that builds a path through `server_log_path("shell-mcp")`, passes it to `Logger`, and asserts the file lands under `LLMAGENT_LOG_DIR` (the behavior `conftest.py` relies on, currently only tested with a hand-typed literal at `tests/shared/test_logger.py:305`).

## Documentation Impact
Expected, but only if the `rag_pipeline` naming decision changes a filename. `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:48` is the only `Logs:` line that omits the `<log_dir>` placeholder form the other six use; aligning it to `<log_dir>/rag-mcp.log` is a prose fix that can be done with this issue or recorded separately. If a log file is renamed (option 4), `docs/22_mcp/mcp_04_03:48`, `mcp_06_05:55`, and `skills/python-debug-root-cause/workflow.md:110,147,154` must be updated together, and `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` must run for each edited document (`rules/tool-gates.md`), plus `tools/run_validation_gates.py` before finishing.

## Out of Scope
- The 12 `scripts/agent` and 12 `scripts/rag` literals, including whether `agent.log` / `ingest.log` should come from the same helper. The counts and file lists are recorded in Background so the next reviewer can act without re-deriving them.
- Moving log-path selection into configuration (no `log_dir` key exists today, and `plans/done/20261019-131444_plan.md` chose the environment redirect instead).
- Relocating the redirect out of `Logger` into a resolver, or folding log paths into `shared/runtime_paths.py`'s resolver family (`:68-125`).
- Adding a stem validator modeled on `validate_server_key()`.
- Renaming `WEB_SEARCH_SERVER_KEY` or moving it from `web_search_server.py:77` to `web_search_models.py`, and the general question of whether `server_key` should live in each server's models leaf rather than its server module.
- `scripts/agent/http_lifecycle_stderr_log_manager.py`'s stderr-log paths (`:81`), which are a per-server subprocess mechanism, not application logs.

## Dependencies
- Edits all ten server modules, so it must not share a commit with `mcpsrvrev001` (posture-gate bodies in the same ten modules), `mcpsrvrev009` (the three file servers' exception-handler registration), `mcpsrvrev011` (the `_FastAPIApp` cast in the same ten modules), or `mcpsrvrev012`/`mcpsrvrev015` neighbours in `server.py`. Five items in this batch edit these modules; keep them sequential so a logging regression is separable from an auth regression.
- Independent of `mcpsrvrev010` (`dispatch.py`, `health_response.py`) and `mcpsrvrev014` (mdq index modules).
- If the `rag_pipeline` rename option is taken, it must land after the docs update for `mcp_04_03:48` is planned, not before.

## Unresolved Questions
- Needs confirmation: whether `rag-mcp.log` is an intentional name or an oversight, and whether renaming it to `rag-pipeline-mcp.log` is acceptable for operators and existing log tooling (`不明` intended name; no document states a reason for the shorter name).
- Needs confirmation: whether `shared/logger.py` is the right home for the builder, or whether log paths belong in `shared/runtime_paths.py` beside the config/registry/repo resolvers. The redirect lives in `logger.py`, which argues for `logger.py`; the resolver family argues for `runtime_paths.py` (`不明` intended home).
- Needs confirmation: whether the ten module-level `SERVER_NAME` constants should instead be declared once in a shared table (a mapping of server key to log stem) that the servers and the agent-side launcher both read. `scripts/mcp_launcher.py` uses `server_name` once (`rg -c "server_name" scripts/mcp_launcher.py` = 1), and the registry contains no log-name entry (`rg -n "mcp\.log" registry` reports no match), so a central table does not exist today (`不明` whether one is wanted).
- Needs confirmation: whether `web_search_service.py` should log to the server's file at all, or to its own stem. Two modules writing one file is today's behavior and `docs/22_mcp/mcp_04_01` documents one web-search log (`不明` whether that is intended).
- Needs confirmation: whether the helper should validate its `name` argument. `validate_server_key()` (`shared/mcp_config.py:41`) is the existing pattern for identity-to-path, but the log stems use hyphens while config keys use underscores (`不明` whether a stem validator should be added).

## AI Implementation Instruction
Add `server_log_path()` to `shared/logger.py`, introduce one `SERVER_NAME` constant per server module used by both `Logger(...)` and `server_name`, and make `web_search_service.py` import the shared stem instead of re-typing it. Do not change the redirect, do not rename any existing log file, and record the `rag-mcp.log` mismatch as an explicit code comment or a docs fix rather than silently keeping both forms.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174015
- **Related target files**: `scripts/shared/logger.py`, `scripts/mcp_servers/shell/shell_server.py`, `scripts/mcp_servers/mdq/mdq_server.py`, `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/github/github_server.py`, `scripts/mcp_servers/cicd/cicd_server.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py`, `scripts/mcp_servers/file/read_server.py`, `scripts/mcp_servers/file/write_server.py`, `scripts/mcp_servers/file/delete_server.py`, `scripts/mcp_servers/web_search/web_search_server.py`, `scripts/mcp_servers/web_search/web_search_service.py`, `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`
