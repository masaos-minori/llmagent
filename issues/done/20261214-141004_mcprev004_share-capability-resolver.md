# Share the catalog required-capability resolver

## Priority
Medium

## Summary
`McpServerStarter._resolve_required_capability()` and `HttpServerLifecycleManager._resolve_required_capability()` are the same eleven-line function: load `config/tool_catalog.toml`, warn and return `None` on `OSError` or `tomllib.TOMLDecodeError`, otherwise return `required_capability_for(catalog, server_key)`. Only the logger prefix differs. Extract one helper and keep the two callers' distinct docstring reasoning as comments at the call sites.

## Background
- `scripts/agent/startup_mcp_starter.py:239-256` (`McpServerStarter`, class declared at line 44):
  ```
  def _resolve_required_capability(self, server_key: str) -> str | None:
      """Resolve the catalog `required_capability` for *server_key*.

      A missing or unreadable catalog resolves to None with a warning here, so the
      post-startup check reads the body through the legacy `ready` fallback (D-6).
      The fail-closed FATAL for a missing catalog stays at tool discovery, which is
      the enforcement point for REQ-005.
      """
      try:
          catalog = load_tool_catalog()
      except (OSError, tomllib.TOMLDecodeError) as exc:
          logger.warning(
              "Post-startup health check: tool catalog unavailable for %r: %s",
              server_key,
              exc,
          )
          return None
      return required_capability_for(catalog, server_key)
  ```
- `scripts/agent/http_lifecycle.py:352-367` (`HttpServerLifecycleManager`, class declared at line 69): the same body, with the docstring's middle sentence "so the poll reads the body through the legacy `ready` fallback (D-6). The fail-closed FATAL for a missing catalog stays at discovery, which is the enforcement point for REQ-005." and the log string `"Lifecycle: tool catalog unavailable for %r: %s"`.
- Both modules import the same two helpers: `startup_mcp_starter.py:26` and `http_lifecycle.py:36` both read `from shared.tool_catalog import load_tool_catalog, required_capability_for`.
- The underlying pair is already shared and documented: `scripts/shared/tool_catalog.py:29-45` `load_tool_catalog()` (raises `OSError` / `tomllib.TOMLDecodeError` by contract) and `:47-58` `required_capability_for(catalog, server_key)` ("Returns None when the server has no `[server.<key>]` entry or declares no `required_capability`, which is the shape the readiness helpers read as the legacy `ready` fallback (D-6)"). `tool_catalog.py` is 2149 B and defines no logger.
- Call sites: `startup_mcp_starter.py:233` inside `_readiness_failure()` (which runs per probe attempt, including retries, in the path that ends in the retry helper), and `http_lifecycle.py:349` inside the health-poll setup, where the resolved value is passed as `required_capability=self._resolve_required_capability(server_key)` to `self._health_checker.poll_until_ready(...)`.
- Test coupling: `tests/agent/test_http_lifecycle_health_check.py` calls the method directly at lines 648, 652 and 659 (`assert mgr._resolve_required_capability("github") == "github.operations"`) and patches it at line 563 (`mgr, "_resolve_required_capability", return_value="github.api"`). No test calls the starter's copy.
(Explicit in code, Confidence: High.)

## Problem
Two implementations of one rule, differentiated only by a log prefix. The rule is a fail-open decision with a stated reason: a catalog that cannot be read must not fail startup or polling, because the fail-closed enforcement for a missing catalog lives at tool discovery (REQ-005), and readiness falls back to the legacy `ready` field (D-6). Stating that reasoning twice means the two copies can drift: today the docstrings already differ in wording ("stays at discovery" vs "stays at tool discovery"), and the exception tuples are identical only by accident of copy-paste. If one site adds a catalog-validation error to the caught set, the other silently keeps raising.

The duplication also obscures which call sites pay for the file read. `_readiness_failure()` is on the probe-attempt path, so each retry re-reads and re-parses `config/tool_catalog.toml`; the lifecycle manager resolves once per poll setup. Because the resolution is wrapped in a method on each class rather than one shared helper with a stated cost, nothing in the code records that the two call sites have different costs, and a reader cannot tell whether re-reading per attempt is intended.

## Reason for Change
The MCP-call batch already removes one duplicated pair (`mcprev001`, a dead probe) and three re-implementations (`mcprev005`). This is the clearest of the cross-module duplicates in the batch: the two functions are byte-comparable except for one string, both callers already import the same pair of shared functions, and the shared pair sits in a 2149 B module that has room for the wrapper.

## Implementation Intent
One helper, two callers:
- Add the catalog-read-with-fallback helper where its callers can reach it. The two candidate homes are `shared/tool_catalog.py` (next to `load_tool_catalog()` and `required_capability_for()`, requiring the helper to own or receive a logger) and a small agent-side helper (`agent/shared/`). The choice is a design decision recorded in this issue's resolution; both keep `agent -> shared` legal.
- Give the helper the caller's log context instead of hard-coding a prefix, for example `required_capability_or_none(server_key: str, *, logger: logging.Logger, context: str) -> str | None`, so the emitted message keeps its current prefix and the exception handling exists once.
- Delete both `_resolve_required_capability()` methods and call the helper from `startup_mcp_starter.py:233` and `http_lifecycle.py:349`, keeping each site's D-6 / REQ-005 reasoning as a short comment or a call-site docstring sentence.
- Consider caching the resolved catalog per startup pass so `_readiness_failure()` does not re-read the TOML file on every retry attempt; only do this if the current re-read is confirmed to be unintended (see Unresolved Questions).

## Target Files or Areas
- `scripts/agent/startup_mcp_starter.py` (`_resolve_required_capability`, lines 239-256; call site line 233)
- `scripts/agent/http_lifecycle.py` (`_resolve_required_capability`, lines 352-367; call site line 349)
- `scripts/shared/tool_catalog.py` (if the helper is placed there) or a new small helper module under `scripts/agent/shared/`
- `tests/agent/test_http_lifecycle_health_check.py` (lines 563, 648, 652, 659)

## Required Changes
- Introduce the shared helper with one `try/except (OSError, tomllib.TOMLDecodeError)` and one warning.
- Delete both private methods and update the two call sites.
- Update the four test references so the behavior they pin (returns the catalog value; returns `None` and warns on an unreadable catalog) is asserted against the helper or the surviving call path.
- Keep the emitted warning text recognizable: the current messages are `"Post-startup health check: tool catalog unavailable for %r: %s"` and `"Lifecycle: tool catalog unavailable for %r: %s"`.

## Constraints
- `shared/` is a leaf package: a helper placed in `shared/tool_catalog.py` must not import anything from `agent/`. Passing a `logging.Logger` in from the caller, or returning a structured `(value, warning_message)` pair for the caller to log, are both compatible with the leaf rule; importing an agent logger is not.
- `PYTHONPATH=scripts uv run lint-imports` must stay at 10 contracts kept / 0 broken; the `shared must not import from agent, mcp_servers, rag, or db` contract (`.importlinter:24-28`) is the one at risk if the helper is misplaced.
- The D-6 fallback semantics must not change: an unreadable catalog resolves to `None`, and the readiness check then uses the legacy `ready` field. Do not turn the warning into an exception at either call site - the fail-closed enforcement point is tool discovery (REQ-005).
- Keep `required_capability_for()`'s documented behavior (no entry or non-string value returns `None`) unchanged; the helper wraps it, it does not replace it.
- Test patches that replace `mgr._resolve_required_capability` must keep proving the same thing: that the resolved capability reaches the poll. Re-point them at the helper's return value rather than deleting the assertion.
- Do not add caching while changing the failure semantics: if the catalog is cached, a config reload must still see catalog changes. `rg -n "tool_catalog" scripts` shows the read sites; confirm none of them depend on a fresh read after `/reload`.

## Acceptance Criteria
- `rg -n "def _resolve_required_capability" scripts` returns no match, and `rg -n "_resolve_required_capability" scripts tests` returns no match.
- Exactly one `except (OSError, tomllib.TOMLDecodeError)` handling of `load_tool_catalog()` exists for the required-capability path (`rg -n "TOMLDecodeError" scripts/agent/startup_mcp_starter.py scripts/agent/http_lifecycle.py` shows at most the remaining unrelated handlers, and none for capability resolution).
- Both warning messages still appear in the tests that assert log output, or the tests are updated to assert the single helper's message.
- `uv run pytest tests/agent/test_http_lifecycle_health_check.py tests/agent/test_startup_mcp_starter.py` passes, then `uv run pytest tests/agent` passes.
- `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept, 0 broken; `uv run python tools/check_module_size.py` stays ALL OK (`startup_mcp_starter.py` is 11671 B, `http_lifecycle.py` 20733 B, `tool_catalog.py` 2149 B).

## Testing Expectations
- Run `uv run pytest tests/agent/test_http_lifecycle_health_check.py` first (it asserts the resolved value and the `None` fallback), then `uv run pytest tests/agent/test_startup_mcp_starter.py`, then `uv run pytest tests/agent`.
- Fallback proof: a test that makes the catalog unreadable (missing file or invalid TOML) and asserts the readiness check still proceeds through the legacy `ready` field and logs a warning - the behavior both copies currently provide.
- `uv run mypy scripts/agent scripts/shared`, `uv run ruff check scripts/agent scripts/shared`, `PYTHONPATH=scripts uv run lint-imports`.

## Documentation Impact
`docs/22_mcp/mcp_02_02_startup-modes-and-health.md` describes the readiness poll and the `required_capability` proof; it names no private method. `docs/40_shared/` documents the shared config loaders - if the helper lands in `shared/tool_catalog.py`, the shared-runtime chapter that lists catalog loading should be checked for a claim that `load_tool_catalog()` has no fallback wrapper. Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` per `rules/tool-gates.md` for any document actually edited. No manifest change is expected (private methods are not manifest entries); verify with `uv run python tools/generate_reference_table.py --check`.

## Out of Scope
- The three `_interruptible_sleep` re-implementations (`issues/20261214-141005_mcprev005_share-interruptible-sleep.md`), which are the batch's other shared-helper candidate in the same files.
- `HealthChecker.parse_report()` / `is_ready()` semantics and the D-6 legacy `ready` fallback itself.
- Tool-discovery fail-closed enforcement of a missing catalog (REQ-005), which stays where it is.
- `/reload` handling of MCP server changes (`agent/services/config_reload.py`).

## Dependencies
- Sequence with `issues/20261214-141005_mcprev005_share-interruptible-sleep.md`: both edit `scripts/agent/startup_mcp_starter.py` and `scripts/agent/http_lifecycle*` files; land one at a time.
- Independent of the `mcp_status.py` items (`mcprev001`, `mcprev003`, `mcprev007`, `mcprev008`).
- `issues/20261214-092809_startuprev003_*` covers duplication *inside* `startup_mcp_starter.py`; this issue is the cross-module duplicate that batch does not cover, and the two must not both introduce a helper with the same name.

## Unresolved Questions
- Needs confirmation: whether `_readiness_failure()` re-reading the catalog per probe attempt is intended (a fresh catalog read after a config change during retries) or incidental. The code reads it per attempt; no comment states the intent (`不明`).
- Needs confirmation: whether the helper belongs in `shared/tool_catalog.py` (next to the pair it wraps) or in an agent-side module so the logger stays agent-side. `shared/tool_catalog.py` currently defines no logger, which is evidence the package keeps logging out of config loading (`不明` which home the maintainer wants).
- Needs confirmation: whether the two warning prefixes must stay distinct for operators (they are the only trace of which path failed), or whether one message with a `context` argument is acceptable (`不明`).

## AI Implementation Instruction
Add one helper, delete both methods, and keep each call site's D-6 / REQ-005 reasoning visible at the call site. Do not change the fallback semantics and do not add caching unless the re-read question is answered.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141004
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `scripts/agent/http_lifecycle.py`, `scripts/shared/tool_catalog.py`, `tests/agent/test_http_lifecycle_health_check.py`
