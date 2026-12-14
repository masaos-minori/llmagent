# Apply or remove the MCP response-size truncation the docs promise

## Priority
High

## Summary
`_truncate_with_meta()`, `TruncationResult`, and `MCP_MAX_RESPONSE_BYTES` exist in `scripts/mcp_servers/server.py` and are documented as an operating constraint, but no production code path calls them: every server returns the dispatch output unchanged. Either wire the mechanism into the response builder or delete it and correct the two documents that describe it as live.

## Background
Definitions (`scripts/mcp_servers/server.py`):
- `:50` `MCP_MAX_RESPONSE_BYTES: int = 512 * 1024` with the comment "Maximum response size returned to the agent; larger responses are truncated."
- `:88-94` `@dataclasses.dataclass(frozen=True) class TruncationResult` with fields `text`, `truncated`, `total_bytes`, `actual_visible_bytes`.
- `:97-118` `def _truncate_with_meta(text: str, max_bytes: int = MCP_MAX_RESPONSE_BYTES) -> TruncationResult`, which appends `"\n[TRUNCATED: {total:,} bytes total, showing {actual_visible:,} bytes]"` and decodes the cut with `errors="ignore"` so a multi-byte character is dropped rather than split.

Production call sites: zero. `rg -n "_truncate_with_meta|TruncationResult" scripts` returns seven matches, all inside `scripts/mcp_servers/server.py` (the class at `:88`, its docstring at `:89`, the function at `:97,99,100`, and the two constructor returns at `:104,113`). The actual response builder is `scripts/mcp_servers/dispatch.py:374-384`:

```python
def _to_call_tool_response(r: DispatchResult) -> CallToolResponse:
    """Convert a DispatchResult into a CallToolResponse."""
    return CallToolResponse(
        result=r.output,
        ...
    )
```

`CallToolResponse` (`scripts/mcp_servers/models.py:62-90`) has `result`, `is_error`, `dedup_state`, `execution_mode`, `side_effect_applied`, `write_outcome`, `error_type` - no byte-count fields, so the `total_bytes` / `actual_visible_bytes` metadata has no place to travel even if truncation ran.

Test-only consumers: 24 matches for `_truncate_with_meta` in `tests/mcp_servers/test_mcp_server_base.py`, all inside `class TestTruncateWithMeta` (`:318-366`): `test_short_text_returned_unchanged`, `test_text_exactly_at_limit_returned_unchanged`, `test_long_text_is_truncated_and_notice_appended`, `test_truncated_output_starts_with_original_prefix`, `test_multibyte_unicode_truncated_cleanly`, `test_under_limit_no_truncation`.

Docs that present it as live:
- `docs/22_mcp/mcp_01_system_overview.md:127` (Major Constraints table): `| Max response size | Fixed limit (\`MCP_MAX_RESPONSE_BYTES\`) | \`scripts/mcp_servers/server.py\` |`
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:155-169` (section "Response Truncation"): states the suffix format, defines `total_bytes` and `actual_visible_bytes`, and at `:169` claims "`total_bytes` and `actual_visible_bytes` in the HTTP response metadata describe the *original* dispatch output" - metadata that does not exist in `CallToolResponse`.

The agent side has no counterpart: `rg -n "truncat" scripts/shared/http_transport.py scripts/shared/tool_transport_invoker.py` returns 0 matches. The only truncation the transport layer actually does is on the durable-dedup stored result (`scripts/shared/mcp_dedup_rows.py:162` writes `{"truncated": True, "sha256": ..., "preview": ...}`) and in the MDQ schema (`scripts/shared/mdq_schema.py:51 is_truncated INTEGER`), neither of which bounds the `/v1/call_tool` response size.

This gap was already pointed at but never filed: `issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md:80` records "Response-size truncation on the MCP-server side (`scripts/mcp_servers/server.py`), which is a separate docs/code contradiction recorded in the MCP-server batch rather than here." Before this issue, `rg -l "truncate_with_meta|MCP_MAX_RESPONSE_BYTES|TruncationResult" issues issues/done` matched only `mcprev001` itself, so no such issue existed.
(Explicit in code, Confidence: High.)

## Problem
A 512 KB ceiling that is documented as a fixed constraint is not enforced anywhere, so the real behavior is "the whole tool output is returned". Two documents state the opposite, and one of them describes response metadata that no model can carry. A reader or an operator relying on the docs gets a false bound: a tool that returns 3 MB (a large `grep_docs` or `read_document` result) is sent in full to the agent, and nothing in the log or the payload shows that the limit was skipped.

The six tests keep the mechanism green while it is unreachable, which is the failure mode this batch targets: a test suite that exercises a helper nobody calls. `TestTruncateWithMeta` proves the helper works, not that responses are bounded, so it actively conceals the missing wiring.

## Reason for Change
This is a contract contradiction, not a style issue: the constraint table in `mcp_01_system_overview.md` is the place an integrator reads to know how large a response can be. Leaving it either unenforced or undocumented is a decision that must be made explicitly, because the two available resolutions have opposite operational meaning (bounded responses versus unbounded responses). The batch already resolved a similar "documented but unwired" case for the agent-side status probe in `mcprev001`, and `mcprev001:80` explicitly deferred this one to this batch.

## Implementation Intent
Decide one direction and land it with the documents.

Path A - enforce it (behavior change): in `scripts/mcp_servers/dispatch.py::_to_call_tool_response`, call `_truncate_with_meta(r.output)` and pass the returned `text` as `result`. Keep the metadata out of the model unless `CallToolResponse` is deliberately extended with `total_bytes` / `actual_visible_bytes`, which also means `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:169` becomes true.

Path B - remove it (no behavior change): delete `MCP_MAX_RESPONSE_BYTES`, `TruncationResult`, and `_truncate_with_meta` from `scripts/mcp_servers/server.py`, delete `class TestTruncateWithMeta` from `tests/mcp_servers/test_mcp_server_base.py`, and rewrite the two documents to state that MCP responses are unbounded. Path B is the smaller change and does not alter what any client receives.

Recommended default is Path B, because Path A changes payload content for every tool and needs an owner decision on whether a truncated tool result is acceptable to the agent (a truncated `write` outcome could hide whether a side effect applied). Record the choice in `Unresolved Questions`.

## Target Files or Areas
- `scripts/mcp_servers/server.py` (`:50`, `:88-118`)
- `scripts/mcp_servers/dispatch.py` (`:374-384`, Path A only)
- `scripts/mcp_servers/models.py` (`CallToolResponse`, Path A only)
- `tests/mcp_servers/test_mcp_server_base.py` (`:318-366`)
- `docs/22_mcp/mcp_01_system_overview.md` (`:127`)
- `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` (`:155-169`)

## Required Changes
- `MCP_MAX_RESPONSE_BYTES`, `TruncationResult`, and `_truncate_with_meta` either have a production caller or do not exist.
- `docs/22_mcp/mcp_01_system_overview.md` and `docs/22_mcp/mcp_02_02_startup-modes-and-health.md` match whichever behavior ships.
- No test asserts behavior that no production path can produce.

## Constraints
- Path A must not truncate before the dispatcher has recorded the result: the durable-dedup store writes the dispatch output (`scripts/shared/mcp_dedup_rows.py`), and truncating at the wrong point would store a different value than the one the replay returns. Truncate only when building the HTTP response.
- Path A must keep the UTF-8 boundary rule (`errors="ignore"`, `actual_visible_bytes != max_bytes` only when a multi-byte character straddles the cut) exactly as the helper implements it, because `mcp_02_02:166-168` documents that rule.
- Path A changes what the agent receives; `issues/20261214-141009_mcprev009_single-canonical-args-hash.md` shows that agent-side and server-side views of a call are already compared by tests, so any payload-content change must be checked against `tests/integration/`.
- Path B must not delete `MCP_TOOL_SCHEMA_VERSION` (`server.py:55`), which is live: `scripts/agent/services/mcp_tool_discovery_fetch.py:29,168-178` imports and enforces it.
- Do not repurpose `MCP_MAX_RESPONSE_BYTES` as a dedup or audit limit; the stored-result cap already exists on the dedup side (`shared/mcp_dedup_rows.py:131`, `mcpdl005 REQ-004`).
- Keep `/v1/call_tool` semantics otherwise unchanged: `is_error`, `dedup_state`, `execution_mode`, `side_effect_applied`, `write_outcome`, and `error_type` must not be affected.

## Acceptance Criteria
- Path A: `rg -n "_truncate_with_meta" scripts/mcp_servers/dispatch.py` reports one call, and `rg -n "MCP_MAX_RESPONSE_BYTES" scripts` reports the constant plus its use site.
- Path B: `rg -n "_truncate_with_meta|TruncationResult|MCP_MAX_RESPONSE_BYTES" scripts tests docs` returns no match in `scripts/`, no match in `tests/`, and no match in `docs/`.
- `rg -n "Max response size" docs/22_mcp/mcp_01_system_overview.md` either names a limit that is enforced or is replaced by an explicit statement that MCP responses are unbounded.
- `uv run mypy scripts` and `uv run ruff check scripts` clean with no new suppression.

## Testing Expectations
- Path A: add a test that builds a `DispatchResult` whose output exceeds `MCP_MAX_RESPONSE_BYTES`, calls `_to_call_tool_response`, and asserts the `[TRUNCATED: ...]` suffix plus that `side_effect_applied` and `write_outcome` are unchanged by truncation; keep the six existing `TestTruncateWithMeta` tests.
- Path B: delete `class TestTruncateWithMeta` and confirm `uv run pytest tests/mcp_servers/test_mcp_server_base.py` passes; then `uv run pytest tests/mcp_servers` and `uv run pytest tests/integration` to confirm no test depended on the deleted names.
- Both paths: `uv run pytest tests/mcp_servers -k "call_tool or response"`, then the full `uv run pytest tests/mcp_servers`.

## Documentation Impact
Two documents are the change, not a side effect: `docs/22_mcp/mcp_01_system_overview.md:127` (constraint table row) and `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:155-169` (Response Truncation section). `docs/22_mcp/mcp_07_tool_schema_export_policy.md` and the MCP reference tables are not expected to change (`rg -n "MCP_MAX_RESPONSE_BYTES" docs` currently matches only the two files above). Run `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` for each document edited, per `rules/tool-gates.md`.

## Out of Scope
- The agent-side context budget and its own reduction order (`scripts/agent/context_budget.py`), which bounds prompts, not tool responses.
- The durable-dedup stored-result cap and its `truncated` sentinel (`scripts/shared/mcp_dedup_rows.py`, `mcpdl005`).
- The MDQ `is_truncated` column (`scripts/shared/mdq_schema.py:51`).
- Response-field additions other than the truncation metadata.
- Agent-side status probing (`issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md`).

## Dependencies
- No dependency on other `mcpsrvrev` items; it touches `server.py` only in the constant/helper region, so it can land before `mcpsrvrev003` (which edits the same file's schema-vocabulary region) or after it, but the two must not fight over `server.py:50-75` in one commit.
- Path A depends on an owner decision about accepting truncated tool output.

## Unresolved Questions
- Needs confirmation: which direction the maintainer wants - enforce the 512 KB limit (behavior change for every tool response) or delete the mechanism and document "no response size limit" (`不明` which is intended; the issue recommends deletion).
- Needs confirmation: whether `CallToolResponse` is meant to carry `total_bytes` / `actual_visible_bytes`. `docs/22_mcp/mcp_02_02_startup-modes-and-health.md:169` says it does, `scripts/mcp_servers/models.py:62-90` says it does not (`不明` which is the contract).
- Needs confirmation: whether 512 KB was chosen from measurement (`不明`: no document or test records why `512 * 1024`).

## AI Implementation Instruction
First ask for the direction. Then apply the chosen path in one commit: helper plus call site plus docs, or helper deletion plus test deletion plus docs rewrite. Do not leave the helper in place with a comment claiming it is used.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174002
- **Related target files**: `scripts/mcp_servers/server.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/models.py`, `tests/mcp_servers/test_mcp_server_base.py`, `docs/22_mcp/mcp_01_system_overview.md`, `docs/22_mcp/mcp_02_02_startup-modes-and-health.md`
