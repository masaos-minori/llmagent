# Deduplicate the runtime-tools accessor, LLM-visible count, and diagnostics table in the MCP command paths

## Priority
Low

## Summary
Four sites independently fetch `ctx.services_required.runtime_tools`, guard against `None` with their own message, and two of them re-derive the same "LLM-visible tool count" and the same diagnostics table. Consolidate them into one accessor helper and one table renderer in `scripts/agent/commands/cmd_mcp.py`, with `/help` consuming the shared count.

## Background
Current sites (Explicit in code, Confidence: High):
- `scripts/agent/commands/registry.py:97-107` — `_cmd_help`: `tool_registry = ctx.services_required.runtime_tools`; if not None, `n_tools = str(sum(1 for row in tool_registry.diagnostics() if row.get("enabled_for_llm")))`; else `n_tools = "N/A"`.
- `scripts/agent/commands/cmd_mcp.py:253-256` — `_cmd_mcp_status` fetches `ctx.services_required.runtime_tools` and passes it to `_write_tool_summary` (lines 281-297) and `_write_tool_diagnostics` (lines 373-400).
- `cmd_mcp.py:281-297` — `_write_tool_summary(tool_registry)`: `if tool_registry is None:` writes `"  Tools       — (no RuntimeToolRegistry available)"` and returns; otherwise recomputes `diag_rows = tool_registry.diagnostics()` and counts `llm_visible` with the same `row.get("enabled_for_llm")` predicate as `_cmd_help`, plus `disabled` and `unavailable`.
- `cmd_mcp.py:373-400` — `_write_tool_diagnostics(tool_registry)`: `if tool_registry is None: return` (no message), then `diag_rows = tool_registry.diagnostics()`, `excluded = tool_registry.excluded_tools()`, and renders `self._out.write_table(_TOOL_DIAGNOSTIC_HEADERS, _format_tool_diagnostic_rows(diag_rows))`.
- `cmd_mcp.py:435-449` — `_cmd_mcp_tools()`: fetches `self._ctx.services_required.runtime_tools` again; `if tool_registry is None:` writes `"  No RuntimeToolRegistry available."`; then `diag_rows = tool_registry.diagnostics()`, `if not diag_rows: write "  No tools registered."`, and renders the *same* `write_table(_TOOL_DIAGNOSTIC_HEADERS, _format_tool_diagnostic_rows(diag_rows))` call as `_write_tool_diagnostics`.
- The repository already treats scattered `services_required.* is None` guards as tested fail-closed defenses, not as errors to remove: see `issues/done/20261004-143009_as010_no_required_validation.md` and `issues/done/20261004-143010_rr011_services_invariant_uncertainty.md`, and the same consolidation pattern filed for the startup side in `issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md`.

## Problem
- The same derived value — the LLM-visible tool count from `diagnostics()` — is computed in two modules with two separate `sum(... row.get("enabled_for_llm") ...)` expressions (`registry.py:101-105`, `cmd_mcp.py:287`), so a change to how visibility is reported must be applied twice (Explicit in code).
- The `/mcp tools` output and the `/mcp status` tool section are two independent renderers of one table (`_TOOL_DIAGNOSTIC_HEADERS` + `_format_tool_diagnostic_rows`), with different empty-case wording ("No tools registered." versus silent omission) and different `None` handling (a message versus silence) (Explicit in code, Confidence: High).
- Three different fallback strings exist for the same "no RuntimeToolRegistry" condition: `"  Tools       — (no RuntimeToolRegistry available)"`, silence, and `"  No RuntimeToolRegistry available."`, plus `"N/A"` in `/help`. Users of `/mcp status` and `/mcp tools` see different phrasing for an identical state (Explicit in code).

## Reason for Change
The MCP command surface is the operator's main diagnostic view; having one owner for the visibility count and one renderer for the tool table removes a live drift risk, in the same way the startup-side consolidation issue handles the same duplication class on the other side of the MCP boundary.

## Implementation Intent
- Add a module-level helper in `cmd_mcp.py` (or a `MixinBase` helper, implementer's choice) that returns the registry and the report line for the missing case, e.g. `_runtime_tools_or_note(out) -> RuntimeToolRegistry | None` plus a single canonical fallback string per context (status line vs standalone command).
- Extract the diagnostics-table rendering into one helper, e.g. `_render_tool_table(tool_registry) -> None`, used by both `_write_tool_diagnostics` and `_cmd_mcp_tools`; keep each call site's existing empty-case wording by passing it as a parameter rather than inventing new text.
- Have `_cmd_help` obtain the LLM-visible count from the shared counting helper in `cmd_mcp.py` (or from a small shared helper module if the maintainer prefers keeping `registry.py` free of MCP specifics), preserving `"N/A"` when the registry is absent.

## Target Files or Areas
- `scripts/agent/commands/cmd_mcp.py` (lines 253-256, 281-297, 373-400, 435-449)
- `scripts/agent/commands/registry.py` (`_cmd_help`, lines 97-107)
- `scripts/agent/commands/mixin_base.py` (only if the accessor helper is placed there)

## Required Changes
- One place computes the LLM-visible count.
- One place renders the `_TOOL_DIAGNOSTIC_HEADERS` table.
- Each of the four call sites keeps its current observable output for both the present and the `None` case.

## Constraints
- Observable output must not change: `tests/agent/commands/test_cmd_mcp.py` asserts `/mcp status` and `/mcp tools` output shapes, including the excluded-tools section and the REQ-008 "fixed at construction" note (`cmd_mcp.py:391-398`), and `/help`'s `Tools:` line (`cmd_mcp.py` and registry help tests). Confirm those assertions before touching any string.
- Keep the fail-closed `None` guards themselves (tested behavior per the completed `as010` / `rr011` decisions); this issue only removes duplicate *derivations and renderers*, and the divergent fallback strings may only be unified if the affected tests are updated in the same commit with a note.
- Do not move `diagnostics()` / `excluded_tools()` ownership: they stay on `RuntimeToolRegistry`.

## Acceptance Criteria
- `rg "row\.get\(\"enabled_for_llm\"\)" scripts/agent` matches exactly one helper.
- `rg "_TOOL_DIAGNOSTIC_HEADERS" scripts/agent/commands` shows the header constant used by exactly one rendering helper (plus its definition and the two call sites).
- `/mcp status`, `/mcp tools`, and `/help` produce their current outputs for both the initialized and the `services_required.runtime_tools is None` state.

## Testing Expectations
- No new test behavior required; existing `tests/agent/commands/test_cmd_mcp.py` (48 KB, including the `/mcp install` rejection assertion at line 637) and `/help` tests pass.
- Add one test asserting the `None`-registry path of `/mcp tools` and `/mcp status` still reports rather than raising, if not already covered.
- `uv run pytest tests/agent/commands -q`, full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
`docs/23_agent/agent_07_07_`..`agent_07_10_` command chapters document `/mcp status` and `/mcp tools` output; verify the samples still match the shared renderer. No change expected if outputs are byte-identical.

## Out of Scope
- `McpStatusService.probe_all` and the health/availability sections (`cmd_mcp.py:258-278`).
- The startup-side MCP duplication (`issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md`).
- Removing the `None` guards or weakening the required-services invariant.

## Dependencies
- Independent of the other REPL issues; shares `cmd_mcp.py` text with `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md`, so the later one rebases.

## Unresolved Questions
- Whether the fallback strings should be unified into one canonical phrase (a user-visible change requiring test updates) or kept per context (`不明`; the acceptance criteria assume today's outputs, so unification needs an explicit maintainer decision).

## AI Implementation Instruction
Extract helpers and reuse them; do not alter message text unless a test is updated in the same change and the change is recorded. Do not merge `/mcp status` and `/mcp tools` behavior beyond sharing the renderer and the count helper.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102125
- **Related target files**: `scripts/agent/commands/cmd_mcp.py`, `scripts/agent/commands/registry.py`, `scripts/agent/commands/mixin_base.py`
