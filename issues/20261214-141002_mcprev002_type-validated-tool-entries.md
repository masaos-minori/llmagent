# Type the validated tool entries instead of ignoring twelve argument errors

## Priority
Medium

## Summary
`_RawEntry` is `tuple[str, str, dict[str, object]]`, so every field read out of a validated MCP tool entry has type `object`, and `_build_runtime_tools()` answers that by placing twelve `# type: ignore[arg-type]` suppressions on the `build_runtime_tool()` call. The validation that proves each field's concrete type happens in other functions, so mypy cannot see it and the suppressions are load-bearing. Give the fetch layer a validated entry type and the twelve suppressions become unnecessary.

## Background
- `scripts/agent/services/mcp_tool_discovery_fetch.py:43`: `_RawEntry = tuple[str, str, dict[str, object]]`, used as the return element type at lines 48, 133, 190 and built at line 192: `entries.append((server_key, server_url, normalized))`.
- `_validate_entry()` (`mcp_tool_discovery_fetch.py:94-118`) returns `tuple[dict[str, object] | None, StartupCheckOutcome | None]` and returns the caller's dict unchanged (`return entry, None`) after validation passes - it never converts the dict into a typed shape.
- The validation is real and lives in three places:
  - `_entry_schema_error()` (`mcp_tool_discovery_fetch.py:203-222`) checks `description: str` and `inputSchema: dict` by `isinstance`, then calls `validate_tool_schema_v2(entry)`.
  - `_entry_optional_field_error()` (`mcp_tool_discovery_fetch.py:224-...`) checks the optional fields.
  - `scripts/shared/resource_scope.py:263-...` `def validate_tool_schema_v2(entry: dict[str, Any]) -> list[str]` - "Never coerces or defaults a missing/mistyped field" - and checks the closed vocabularies against `get_args(...)` of the `Literal` aliases, e.g. `_KNOWN_AGENT_SAFETY_TIERS: frozenset[str] = frozenset(get_args(AgentSafetyTier))` (`resource_scope.py:89`).
- The consumer: `scripts/agent/services/mcp_tool_discovery_registry.py:62-112` `_build_runtime_tools()` calls `build_runtime_tool(...)` and carries twelve `# type: ignore[arg-type]` markers:
  ```
  input_schema=entry.get("inputSchema"),  # type: ignore[arg-type]  # — dict, verified by _entry_schema_error()
  is_write=entry["is_write"],  # type: ignore[arg-type]  # — bool, verified by validate_tool_schema_v2()
  requires_serial=entry["requires_serial"],  # type: ignore[arg-type]  # — bool, verified by validate_tool_schema_v2()
  resource_scope_keys=entry["resource_scope_keys"],  # type: ignore[arg-type]  # — key-to-kind mapping, verified by validate_tool_schema_v2()
  agent_safety_tier=entry["agent_safety_tier"],  # type: ignore[arg-type]  # — closed-set str, verified by validate_tool_schema_v2()
  ... (side_effect_class, retry_policy, reconciliation_policy, idempotency_required, preview_capability, capabilities, config_dependent)
  ```
  `rg -c "type: ignore" scripts/agent/services/mcp_tool_discovery_registry.py` reports 12, all `[arg-type]`. The in-code comment explains them: "Every field below is `object`-typed in `_RawEntry`; the fetch layer's `_validate_entry()` has already verified the concrete type of each one, which is why these suppressions narrow an argument rather than hide a missing check."
- The target signature is precise: `scripts/shared/runtime_tool.py:112-137` `def build_runtime_tool(..., is_write: bool, requires_serial: bool, resource_scope_kind: str, resource_scope_keys: Mapping[str, ResourceKeyKind], agent_safety_tier: AgentSafetyTier, side_effect_class: SideEffectClass, retry_policy: RetryPolicy, reconciliation_policy: ReconciliationPolicy, idempotency_required: bool, preview_capability: PreviewCapability, ...)` where the vocabulary types are `Literal` aliases (`shared/tool_metadata.py:31,36,58,65,72`, `shared/runtime_tool.py:35`). `build_runtime_tool()` re-checks only for `None` (`runtime_tool.py:159-171`: "passing `None` explicitly raises `ValueError`"), not the closed sets - the closed-set proof is the validator's job, which is why an `[arg-type]` suppression here is a real hole rather than a cosmetic one.
- The TypedDict the server side already publishes is `scripts/mcp_servers/models.py:250` `class McpTool(TypedDict)`, and the agent already imports from that package in the same path (`mcp_tool_discovery_fetch.py:29` `from mcp_servers.server import MCP_TOOL_SCHEMA_VERSION`), so reaching a server-side model is not forbidden by the `.importlinter` contract `No agent module imports MCP server config models`, whose forbidden list is `mcp_servers.shell.shell_models`, `mcp_servers.git.git_models`, `mcp_servers.github.github_models_config`, `mcp_servers.cicd.cicd_models` (`.importlinter:84-93`).
(Explicit in code, Confidence: High.)

## Problem
The type hole is structural, not incidental: the fetch layer validates a dict and hands it on as `dict[str, object]`, so twelve downstream uses are type-checked as `object -> Literal/bool/Mapping` mismatches. Each one is silenced by a comment asserting that some other function checked the type. Nothing enforces that claim. If `_validate_entry()` or `validate_tool_schema_v2()` drops a check - say the `capabilities` list check moves or the `resource_scope_keys` shape check is loosened - the suppressions keep mypy quiet while `build_runtime_tool()` happily accepts a wrong value, because the builder only rejects `None`.

The placement is also wrong for review purposes: the twelve markers sit on a data-construction call in the registry module, while the code that establishes the types sits in the fetch module. A reviewer of `mcp_tool_discovery_registry.py` sees twelve suppressed argument errors and must read two other files to conclude they are safe. `rules/coding.md:42` suppression governance is about keeping suppressions local to the fact that justifies them; here the justification is in another module and expressed as prose comments.

Finally, the count itself is a maintenance hazard: `warn_unused_ignores` is enabled, so these suppressions cannot simply be deleted - each must be paired with a real narrowing. A fix that only removes some of them leaves the same pattern in place with a smaller count, which is worse than either extreme (all twelve typed away, or a documented boundary cast).

## Reason for Change
`mcp_tool_discovery_registry.py` and `mcp_tool_discovery_fetch.py` are otherwise clean, mid-sized modules (8472 B and 9510 B), and this is the one place in the MCP-call batch where the type surface is actively suppressed rather than merely loose (`mcprev003` is a single `cfg: Any`, `mcprev007` a redundant `cast`). Closing it also makes the batch's other registry-adjacent item readable: `RuntimeTool`'s declared metadata types stop being aspirational at the one place production builds them.

## Implementation Intent
Establish the entry type where the validation happens:
- Introduce a validated entry type for the discovery path - a `TypedDict` (e.g. `ValidatedToolEntry`) or a frozen dataclass - declared in `agent/services/mcp_tool_discovery_fetch.py` (the module that owns `_RawEntry`), with fields typed to match `build_runtime_tool()`'s parameters: `name: str`, `description: str`, `input_schema: dict[str, Any]`, `is_write: bool`, `requires_serial: bool`, `resource_scope_kind: str`, `resource_scope_keys: Mapping[str, ResourceKeyKind]`, `agent_safety_tier: AgentSafetyTier`, `side_effect_class: SideEffectClass`, `retry_policy: RetryPolicy`, `reconciliation_policy: ReconciliationPolicy`, `idempotency_required: bool`, `preview_capability: PreviewCapability`, `policy_version: str`, plus the optional `capabilities` and `config_dependent`.
- Have `_validate_entry()` construct that type after validation passes, so the conversion is a single explicit step in the function that already proves the values: narrow with local `isinstance` checks (mypy can narrow them in one function) and build the new object field by field. Reject instead of coercing, matching `validate_tool_schema_v2()`'s "never coerces" rule.
- Change `_RawEntry` to `tuple[str, str, ValidatedToolEntry]` and delete the twelve `# type: ignore[arg-type]` markers and their justification comments.
- If local narrowing proves impractical for the closed `Literal` vocabularies, the acceptable fallback is one narrowing boundary in `_validate_entry()` (a single `cast` to the validated type) plus the TypedDict - one suppression at the fact's location instead of twelve across the consumer - and that choice must be recorded in the function docstring rather than left as an unexplained cast.

## Target Files or Areas
- `scripts/agent/services/mcp_tool_discovery_fetch.py` (`_RawEntry`, `_validate_entry()`, `_normalize_entries()`, `_entry_schema_error()`, `_entry_optional_field_error()`)
- `scripts/agent/services/mcp_tool_discovery_registry.py` (`_build_runtime_tools()` and its twelve suppressions)
- `scripts/agent/services/mcp_tool_discovery.py` (the module that calls both halves; verification only)
- tests under `tests/agent/services/` that exercise discovery with malformed entries

## Required Changes
- Declare the validated entry type and return it from `_validate_entry()`.
- Update `_RawEntry` and every place that unpacks it.
- Remove all twelve `# type: ignore[arg-type]` markers from `mcp_tool_discovery_registry.py`.
- Keep the rejection behavior identical: an entry that fails validation must still produce the same `StartupCheckOutcome` finding text and must not be registered.
- Keep `build_runtime_tool()`'s `None`-rejection contract and its defaults (`enabled_for_llm` `False`, `capabilities` `()`, `config_dependent` `False`) unchanged; the discovery path passes producer-declared values and must keep doing so.

## Constraints
- `validate_tool_schema_v2()` stays the single schema-2.1 authority (`shared/resource_scope.py:263`): the new validated type must not duplicate its checks into a second validator, and it must not coerce. Where the new type needs `isinstance` narrowing to satisfy mypy, that narrowing must reject with the existing finding path rather than default a value.
- Closed vocabularies stay sourced from the `Literal` aliases via `get_args(...)` (`resource_scope.py:89` and neighbors); do not restate tier or policy strings.
- REQ-007 as recorded in the current comments: the producer-declared `config_dependent` value is carried, not inferred, and an entry that omits it is read with the `RuntimeTool` default - the typed refactor must preserve that asymmetry (`config_dependent` is optional in the entry, required-by-default in the tool).
- Do not make the agent depend on `mcp_servers.models.McpTool` unless the maintainer decides server-side TypedDict reuse is desirable: it is contract-legal today (`agent` already imports `mcp_servers.server`), but it would tie the agent's discovery validation shape to the server's response shape.
- `agent -> shared` and `agent -> mcp_servers` edges must keep `PYTHONPATH=scripts uv run lint-imports` at 10 contracts kept / 0 broken.
- `tests/agent/services` currently assert discovery findings for malformed entries; those assertions (finding text and status) must stay identical.
- `warn_unused_ignores` is enabled, so leftover suppressions become errors: the deletion of each marker must be real, not replaced by `# type: ignore` variants (`rules/coding.md:42,107`).
- Module sizes must stay under `tools/check_module_size.py`'s 32768 B ceiling (8472 B and 9510 B today); adding the validated type to the fetch module is expected to grow it slightly.

## Acceptance Criteria
- `rg -c "type: ignore" scripts/agent/services/mcp_tool_discovery_registry.py` reports no match (or exactly the one documented boundary narrowing if the fallback option is chosen, with the reason stated in a docstring).
- `_RawEntry` no longer contains `dict[str, object]`, and `rg -n "dict\[str, object\]" scripts/agent/services` shows no match in the discovery path.
- `uv run mypy scripts/agent/services` passes with the same or stricter result and no new suppression.
- `uv run pytest tests/agent/services` then `uv run pytest tests/agent` pass unchanged, including the malformed-entry finding cases.
- `uv run python tools/check_module_size.py` reports ALL OK.

## Testing Expectations
- Run `uv run pytest tests/agent/services -k "discovery or tool"` first, then `uv run pytest tests/agent/services`, then `uv run pytest tests/agent`.
- Typed-shape proof: a scratch test that feeds an entry whose `agent_safety_tier` is a valid string but whose `capabilities` is not a list, and confirm discovery reports the same finding as today and registers nothing.
- mypy proof: after deleting the markers, `uv run mypy scripts/agent/services` must pass; then temporarily revert one field's type in the validated type to `object` and confirm mypy reports the error, which shows the hole is closed by types rather than by suppressions.
- `uv run ruff check scripts/agent/services`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`.

## Documentation Impact
`docs/22_mcp/mcp_07_tool_schema_export_policy.md` documents the schema-2.1 field contract and the closed vocabularies; it describes the contract, not the Python shape of `_RawEntry`, so no prose change is expected. `docs/23_agent/agent_14_reference-api-subpackages-generated.md` renders manifest rows - `_RawEntry` is a private module alias, so regeneration should show no change; verify with `uv run python tools/generate_reference_table.py --check`. Run the `rules/tool-gates.md` doc gates only for a document actually edited.

## Out of Scope
- `McpToolProperty` and `McpTool` TypedDict usage on the server side recorded separately in the MCP-server batch (`scripts/mcp_servers/models.py`).
- `_build_runtime_tools()`'s filtering semantics (unavailable servers, posture allowlist, `degraded_capabilities` pass-through), which are behavior, not typing.
- `build_runtime_tool()`'s own parameter types and its `None`-rejection contract.
- `RuntimeTool` field additions.

## Dependencies
- `issues/20261214-141003_mcprev003_type-status-probe-config.md` is the batch's other typing item and touches a different file; order is free.
- Independent of `issues/20261214-141001_mcprev001_delete-uninterpreted-status-probe.md`.
- The schema-2.1 requirement trail (agentcfg003 REQ-002/REQ-003/REQ-007 as quoted in the current comments) must be re-read before the refactor; no open issue owns it.

## Unresolved Questions
- Needs confirmation: whether the validated entry type belongs in `agent/services/` (agent-side discovery shape) or should mirror `mcp_servers/models.py::McpTool` (server response shape). Both are layer-legal; no document states which the design intends (`不明`).
- Needs confirmation: whether a single documented `cast` at the validation boundary is acceptable under `rules/coding.md:42`, or whether the maintainer requires local `isinstance` narrowing for every field. The current code chose twelve per-call suppressions, which is the option this issue rejects (`不明`).
- Needs confirmation: whether `validate_tool_schema_v2()` should gain a typed-conversion variant (return the validated values) instead of only problem strings. That would remove the duplication but changes a shared validator used by other callers; the caller list was not enumerated in this review (`不明`).

## AI Implementation Instruction
Make the validated type the return type of `_validate_entry()`, then delete every suppression. Do not weaken `validate_tool_schema_v2()` and do not add a second validator. If a field cannot be narrowed without duplicating a check, stop and report which field and which check it needs instead of adding a cast.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141002
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_fetch.py`, `scripts/agent/services/mcp_tool_discovery_registry.py`, `scripts/shared/runtime_tool.py`, `scripts/shared/resource_scope.py`, `scripts/mcp_servers/models.py`
