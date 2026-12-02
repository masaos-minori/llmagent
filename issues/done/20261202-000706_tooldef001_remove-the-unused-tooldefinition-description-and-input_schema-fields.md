# Remove the unused ToolDefinition description and input_schema fields

## Priority
Medium

## Summary
`shared.tool_registry.ToolDefinition` carries two fields, `description` and `input_schema`, that no production code constructs or reads. Remove them so the reference-seed dataclass contains only fields that are actually read, and let the documentation describe `ToolDefinition` as exactly the contract validation uses.

## Background
RouteDocs001 (`issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`) established that `ToolRegistry` is a reference seed for drift validation, not a runtime routing authority. Its documentation scope deliberately did not state a purpose for `description` / `input_schema` because no current purpose exists, and recorded the field removal as a separate code-cleanup follow-up. This issue is that follow-up; the documentation plan (``plans/20261202-001250_routedocs001_tool-routing-authority-docs.md``) lists the fields as out of its own scope.

Evidence checked on 2026-12-02:

- `scripts/shared/tool_registry.py:48-67` — `ToolDefinition` declares `name`, `server_key`, `description: str = ""` (`# reserved for future use; not populated today`) and `input_schema: dict[str, Any] = field(default_factory=dict)` (same comment).
- No consumer reads either attribute: `rg -n "\.description\b|\.input_schema\b" scripts/ tests/` returns no `ToolDefinition` attribute access.
- No construction site populates them. The reference seed is built by `_register_set()` (`scripts/shared/tool_registry.py:254-259`) with `ToolDefinition(name=..., server_key=...)`; every test construction site uses only those two arguments.
- `scripts/shared/tool_routing_validation.py` reads `name`, `server_key`, and the declared `agent_safety_tier` only; `scripts/agent/production_config_validator.py` and `scripts/agent/startup_validation.py` read tool names and server keys.
- The class docstring (`scripts/shared/tool_registry.py:49-58`) states the fields "remain present as a compatibility shim for servers that may supply them in their `/v1/tools` payloads". No code path constructs a `ToolDefinition` from a `/v1/tools` payload, so that stated purpose is not implemented anywhere. The same docstring cites `scripts/shared/tool_registry.py:233` as the construction site, while `_register_set()` is at line 254 — a stale internal line reference.

## Problem
Two frozen-dataclass fields have neither a producer nor a consumer. They are dead state that:

- forces documentation to describe a purpose the code does not support;
- makes the docstring assert an unimplemented compatibility purpose;
- keeps the reference-seed contract larger than the fields validation actually reads.

## Reason for Change
The documentation plan cannot describe these fields without inventing a purpose, and `rules/coding.md`'s Deprecation policy already makes zero-caller deprecated symbols removable the next time the file is touched for an unrelated reason. Doing the removal as its own issue keeps the documentation change and the code change separate, as RouteDocs001 requires.

## Implementation Intent
Code-only cleanup with no behavior change.

- Remove `description` and `input_schema` from `ToolDefinition`.
- Remove the docstring paragraph that asserts the unimplemented `/v1/tools` compatibility purpose, and the stale internal line reference.
- Re-run the zero-caller `rg` re-check required by `rules/coding.md` before removal.

## Target Files or Areas
- `scripts/shared/tool_registry.py` (`ToolDefinition`)
- `tests/shared/test_tool_registry.py`
- `tests/agent/services/test_mcp_tool_discovery.py`
- `tests/agent/test_config_dataclasses.py`
- `tests/shared/test_route_resolver.py`

## Required Changes
- Delete `description` and `input_schema` from `ToolDefinition` (`scripts/shared/tool_registry.py:48-67`).
- Delete the docstring sentences that claim the `/v1/tools` compatibility shim purpose and the stale `scripts/shared/tool_registry.py:233` construction-site reference.
- Confirm no remaining reference resolves the removed attributes; no test currently asserts their default values, so no test change is expected beyond a rename/import check.

## Constraints
- No behavior change: drift validation must return identical results for the current seed data.
- Do not document a speculative purpose for the removed fields.
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is generated from `registry/manifests/` and must not be hand-edited.

## Acceptance Criteria
- `rg -n "description|input_schema" scripts/shared/tool_registry.py` returns no `ToolDefinition` field declaration.
- `uv run pytest tests/shared/test_tool_registry.py tests/agent/services/test_mcp_tool_discovery.py tests/agent/test_config_dataclasses.py tests/shared/test_route_resolver.py` passes.
- The full validation sequence in `rules/toolchain.md` passes, including `uv run python tools/check_docs_content_policy.py --strict`.

## Testing Expectations
- Existing tests must pass unchanged; no new behavior is introduced.
- Add no new test asserting a speculative purpose for the removed fields.
- Documentation consistency checks must confirm that every `ToolDefinition` documentation row lists only fields with a current consumer.

## Documentation Impact
Documentation update is required after the code change, limited to the rows already aligned to the reference-seed contract:

- `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md` — `ToolDefinition` field list becomes `name`, `server_key` only.
- `docs/22_mcp/mcp_03_02_tool-registry.md` — remove the "reserved and unused here" sentence (PlanRouteDocs001 already rewrites this row to describe the fields validation reads; after field removal it must not describe removed fields).

## Out of Scope
- The documentation wording changes owned by PlanRouteDocs001.
- Renaming `ToolDefinition` or moving the reference seed data out of `shared/tool_registry.py`.
- Any runtime use of `description` or `input_schema` (inventing one is explicitly excluded).

## Dependencies
- Depends on: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md` (defines the reference-seed boundary this cleanup follows).
- Depend on this: none.

## Unresolved Questions
- `check_tool_safety_tiers()` reports drift for seed tools that have no live `RuntimeToolRegistry` entry, so the safety tier comes from the live entry, not from `ToolDefinition`. Whether the dataclass should keep a tier field is not decided here; this issue removes only fields with no producer and no consumer.

## AI Implementation Instruction
Remove only the two fields and the unimplemented-purpose docstring text. Re-run the zero-caller `rg` re-check before editing. Do not add a replacement purpose statement. Do not touch documentation files other than the two rows listed under Documentation Impact.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-000706
- **Related target files**: scripts/shared/tool_registry.py, tests/shared/test_tool_registry.py, tests/agent/services/test_mcp_tool_discovery.py, tests/agent/test_config_dataclasses.py, tests/shared/test_route_resolver.py
