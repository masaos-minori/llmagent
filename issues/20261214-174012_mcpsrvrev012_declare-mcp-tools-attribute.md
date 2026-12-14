# Give MCPServer.mcp_tools a real value so the bootstrap reads it directly

## Priority
Medium

## Summary
`MCPServer` annotates `mcp_tools: list[McpTool]` without giving it a value, so the base class has no attribute and the bootstrap in `run_http()` reads it four times through `getattr(self, "mcp_tools", ())`. All ten subclasses assign `mcp_tools = TOOL_LIST`. Give the base attribute a typed default and replace the four `getattr` calls with direct reads; verified mypy-clean.

## Background
The annotation-only declaration (`scripts/mcp_servers/server.py:319-339`, class `MCPServer`, a plain class, not a dataclass):

```python
class MCPServer:
    ...
    app_module: str  # uvicorn target, e.g. "WebSearchMCPServer:app"
    own_config_file: str = ""  # e.g. "web_search_mcp_server.toml"; set by subclasses
    mcp_tools: list[McpTool]  # tool definitions (retained for subclass reference)
```

Note `own_config_file` on the line above has a default (`""`) while `mcp_tools` does not, so `mcp_tools` exists only as an annotation: `MCPServer.mcp_tools` raises `AttributeError`. The class docstring at `:323` states the contract: subclasses set "app_module, and mcp_tools as class attributes, and override dispatch()".

The four guarded reads (`scripts/mcp_servers/server.py:474-475` and `:493-494`, inside `run_http()`'s bootstrap sequence):

```python
        configure_reconciliation_policies(getattr(self, "mcp_tools", ()))
        register_audit_reconcilers(getattr(self, "mcp_tools", ()), created_epoch_for)
        ...
        configure_tool_retry_policies(getattr(self, "mcp_tools", ()))
        configure_tool_preview_capabilities(getattr(self, "mcp_tools", ()))
```

All ten concrete subclasses assign it (`rg -n "mcp_tools" scripts/mcp_servers --glob '*_server.py'`): `shell_server.py:439`, `mdq_server.py:557`, `git_server.py:605`, `github_server.py:387`, `rag_pipeline_server.py:348`, `file/write_server.py:316`, `file/read_server.py:209`, `file/delete_server.py:317`, `web_search_server.py:443`, `cicd_server.py:485` - each is exactly `mcp_tools = TOOL_LIST`. The two test subclasses also assign it: `tests/agent/test_startup.py:727` and `tests/agent/test_config_permission_cross_server.py:72` (`mcp_tools = []`).

The four consumers all take an iterable of mappings (`McpTool` is a `TypedDict`, `scripts/mcp_servers/models.py:250`):
- `scripts/mcp_servers/control_api.py:100` `configure_reconciliation_policies(entries: Iterable[Mapping[str, Any]]) -> None`
- `scripts/mcp_servers/audit_reconciler.py:176-179` `register_audit_reconcilers(entries: Iterable[Mapping[str, Any]], created_epoch_lookup: CreatedEpochLookup) -> int`
- `scripts/mcp_servers/dispatch.py:215` `configure_tool_retry_policies(entries: Iterable[Mapping[str, Any]]) -> None`
- `scripts/mcp_servers/execution_context.py:63-65` `configure_tool_preview_capabilities(entries: Iterable[Mapping[str, object]]) -> None`

Verified: direct reads type-check. A probe was run against a copy of `scripts/mcp_servers/server.py` with `:339` changed to `mcp_tools: list[McpTool] = []` and the four `getattr(self, "mcp_tools", ())` replaced by `self.mcp_tools`. `uv run mypy` on that file returned `Success: no issues found in 1 source file`, and `uv run ruff check` returned `All checks passed!`. No consumer signature change and no cast were needed. (The probe was a temporary copy and was deleted; it is not part of the tree.)
(Explicit in code, Confidence: High.)

## Problem
`getattr(self, "mcp_tools", ())` is a fallback for a condition that cannot happen in the repository today: every subclass defines the attribute. What the fallback actually does is make four bootstrap calls type-blind - `getattr(..., ())` has type `Any`, so mypy never checks `self.mcp_tools` against the four parameter types. The declared contract at `:339` is therefore unchecked, and the check that would catch a mismatch (for example a subclass assigning a `tuple` of dicts whose values do not satisfy `Mapping[str, object]`, or assigning the tool list with a mistyped policy field) does not run at the place where the value enters the policy registries.

The `# (retained for subclass reference)` comment at `:339` also records the ambiguity rather than resolving it: `mcp_tools` is simultaneously (a) the source of the four policy-bootstrap reads, (b) the list `/v1/tools` returns through `build_tools_response` from each server's own `TOOL_LIST` import, and (c) "retained for subclass reference". Three roles, one unchecked annotation. If a future subclass relies on the fallback, the effect is silent: `configure_reconciliation_policies(())` and `configure_tool_retry_policies(())` register nothing, and their documented fail-safe makes every tool non-retryable and unreconciled (`dispatch.py:218-221`, `control_api.py:103-105`) - the failure looks like a policy choice rather than a missing attribute.

## Reason for Change
This is the MCP-server-side counterpart of the getattr cleanup in `issues/20261214-174010_mcpsrvrev010_replace-dedup-getattr.md`: a guarded attribute read standing in for a checked contract. Here the fix is one default value on `:339` plus four shorter expressions, and the probe shows the type layer accepts it as-is, so the change converts four unchecked `Any` feeds into four checked attribute reads with no behavioral difference for any existing server.

## Implementation Intent
- Give `mcp_tools` a value on `MCPServer` so the attribute always exists. Either:

```python
    mcp_tools: list[McpTool] = []  # tool definitions; every server overrides with its TOOL_LIST
```

or, if a mutable class-level default is judged undesirable, widen the annotation to `Sequence[McpTool]` with a `()` default, which matches today's fallback exactly.
- Replace `getattr(self, "mcp_tools", ())` with `self.mcp_tools` at `:474`, `:475`, `:493`, `:494`.
- Rewrite the trailing comment at `:339` so it names the real role (the source of the four policy-bootstrap reads) instead of "retained for subclass reference".
- Keep the ten `mcp_tools = TOOL_LIST` subclass assignments unchanged.

## Target Files or Areas
- `scripts/mcp_servers/server.py` (`:319-339`, `:474-475`, `:493-494`)
- No change expected in the ten server modules or in the consumers (`control_api.py`, `audit_reconciler.py`, `dispatch.py`, `execution_context.py`)

## Required Changes
- `rg -n "getattr\(self, \"mcp_tools\"" scripts` reports no match.
- `MCPServer` defines `mcp_tools` with a value, so `MCPServer.mcp_tools` is readable on the base class.
- The four bootstrap calls pass a value mypy has checked against each consumer's parameter type.

## Constraints
- Runtime behavior must not change for the ten production servers: each overrides the attribute, so the default is unreachable in production. Do not change any `TOOL_LIST`.
- The default is a class-level attribute shared by every subclass that does not override it. If `list[McpTool] = []` is chosen, nothing may mutate `self.mcp_tools` in place: an in-place append on one server instance would leak into the shared default. Prefer the immutable `()` form (with `Sequence[McpTool]`) if in-place mutation is possible anywhere, or add an assertion. `rg -n "mcp_tools" scripts/mcp_servers` shows only assignments today, no mutation.
- Keep the four calls in the same order inside `run_http()`: `configure_reconciliation_policies` before `register_audit_reconcilers` (the comment at `:468-473` records that the declared policy map must be configured first, audout002 REQ-004/REQ-005), and both before `_enforce_startup_posture_gate()` at `:496`.
- Do not change the fail-safe semantics of the consumers: an empty tool list must keep producing "no policies registered" rather than an error, because `tests/agent/test_startup.py:727` and `tests/agent/test_config_permission_cross_server.py:72` both pass `mcp_tools = []` through this path.
- `server.py` has a baseline entry at `tools/check_docstrings_baseline.txt:190	missing separator`; the module stays in the baseline and no baseline line changes. The module-size gate (`tools/check_module_size.py:43`, limit 32768) only shrinks.
- `tools/check_compat_shims.py` (see `tests/tools/test_check_compat_shims.py:203-217`) guards legacy token forms; `mcp_tools` is a live name and must not be renamed to a shim form or aliased.

## Acceptance Criteria
- `rg -n "mcp_tools" scripts/mcp_servers/server.py` shows one declaration with a value and four direct `self.mcp_tools` reads, with no `getattr`.
- `uv run mypy scripts` reports `Success: no issues found` with no new suppression, and `uv run ruff check scripts` is clean.
- `uv run python tools/check_module_size.py` ALL OK, `uv run python tools/check_docstrings.py` no new failure.

## Testing Expectations
- `uv run pytest tests/agent/test_startup.py tests/agent/test_config_permission_cross_server.py` first: these are the two tests that construct `MCPServer` subclasses and drive the bootstrap path with `mcp_tools = []`.
- `uv run pytest tests/mcp_servers -k "posture or startup or reconcil or retry or preview"` (the four policy registries and the gate that follows them), then `uv run pytest tests/mcp_servers`, then full `uv run pytest`.
- Add one assertion to an existing bootstrap test (or one small test) that `MCPServer.mcp_tools` is readable on the base class, so a future change that removes the default fails a test instead of surfacing as empty policies.
- Confirm the four registries still receive the real tool lists: the existing per-server tool-registry tests (`tests/mcp_servers/github/test_github_tool_registry.py` and the equivalent per-family tests) must be unchanged.

## Documentation Impact
`docs/22_mcp/` documents each server's tool list and the policy-declaration contract (`docs/22_mcp/mcp_07_tool_schema_export_policy.md`), but names no attribute (`rg -n "mcp_tools" docs` matches only generated `ConversationActionResult`-style rows for the agent side and `_cmd_mcp_tools` agent commands), so no prose change is expected. Run the `rules/tool-gates.md` doc gates only if a document is edited.

## Out of Scope
- Renaming `mcp_tools`, or merging it with each server's module-level `TOOL_LIST` so the server has one source instead of two (a larger design change; it touches all ten `TOOL_LIST` modules and the schema validator).
- Making a missing `mcp_tools` a startup error: today the consumers treat an empty list as "no policy", and that fail-safe is documented in each consumer's docstring.
- `getattr(self, "_http", None)` in `rag_pipeline/rag_pipeline_service.py:126`, a lazy-init on the same class.
- `getattr(module, "_enforce_posture_gate", None)` at `server.py:378` (`issues/20261214-174001_mcpsrvrev001_consolidate-posture-gate-bodies.md`).
- The `_FastAPIApp` cast in the same file (`issues/20261214-174011_mcpsrvrev011_remove-fastapiapp-cast-shim.md`).

## Dependencies
- Pairs naturally with `mcpsrvrev010` (the same "guarded read instead of a checked contract" pattern), but they edit different files (`server.py` vs `dispatch.py` / `health_response.py`) and can land in either order.
- It edits `server.py`, so it must not share a commit with `mcpsrvrev001` (`_enforce_posture_gate` at `server.py:451-...` plus the ten servers), `mcpsrvrev002` (`:50`, `:88-118`), `mcpsrvrev003` (`:52-75`), or `mcpsrvrev011` (`:79-83`, `:122`). Five items touch `server.py`; keep them sequential.

## Unresolved Questions
- Needs confirmation: whether `mcp_tools` on `MCPServer` is meant to be a real inherited attribute or purely a subclass contract that the annotation documents. The comment "retained for subclass reference" at `:339` suggests the latter, while the four `getattr` reads in `run_http()` treat it as the policy source (`不明` intended role; the answer decides whether a default value or an abstract declaration is correct).
- Needs confirmation: whether `list[McpTool] = []` or `Sequence[McpTool] = ()` is preferred. `()` matches today's fallback exactly and is immutable (`不明` preferred default).
- Needs confirmation: whether `MCPServer` should become a dataclass or gain `@abc.abstractmethod` enforcement so subclass contracts (`server_name`, `http_port`, `app_module`, `mcp_tools`) are declared in one mechanism instead of a mix of defaults and annotations (`不明` intended class shape).

## AI Implementation Instruction
Add the default at `:339`, replace the four `getattr(self, "mcp_tools", ())` with `self.mcp_tools`, update the trailing comment, and run the startup and per-family registry tests. Do not touch the consumers or any `TOOL_LIST`.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174012
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/control_api.py`, `scripts/mcp_servers/audit_reconciler.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/execution_context.py`, `tests/agent/test_startup.py`, `tests/agent/test_config_permission_cross_server.py`
