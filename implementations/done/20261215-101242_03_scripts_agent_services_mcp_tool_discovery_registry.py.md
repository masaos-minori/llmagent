## Goal
Delete the twelve `# type: ignore[arg-type]` markers in `_build_runtime_tools` and pass `raw_definition=dict(entry)` (`REQ-003`, `REQ-004`) with behavior unchanged (`REQ-005`).

## Scope
**Release unit**: validated entry type

In scope: the `build_runtime_tool(...)` call arguments and the justification comment. Not in scope: filtering, dedup, or registry construction.

## Assumptions
- A TypedDict is not assignable to `dict[str, Any]` (Plan Step 2 scratch run), so `raw_definition=entry` must become `dict(entry)`, a shallow copy that keeps every producer field; the Plan 01 test pins the content.
- `capabilities=tuple(entry.get("capabilities", []) or [])` and `config_dependent=entry.get("config_dependent", False)` type-check against the `NotRequired` fields.
- Release unit with the fetch document.
- Scope note: `tests/agent/services` is outside the repository's mypy gate scope (`pyproject.toml` `files`), so stale `dict[str, object]` annotations in the test file are not gate failures; a TypedDict is a plain dict at runtime.

## Design decisions
- Remove the explanatory comment about suppressions together with the markers; no new suppression of any kind.
- Keep `str(entry["name"])`-style conversions that are behavior, not typing workarounds.

## Alternatives considered
Keeping `raw_definition=entry` with a `cast` was rejected: a second cast where a copy is typed and behavior-equivalent.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery_registry.py`

### Procedure
1. In `_build_runtime_tools`, delete each `# type: ignore[arg-type]` and its trailing justification text on the twelve arguments. 2. Delete the three-line comment above them. 3. Change `raw_definition=entry` to `raw_definition=dict(entry)`. 4. Run mypy.

### Method
mypy must pass with `warn_unused_ignores` on; if an argument still errors, stop and report the field and the check it would need instead of re-adding a suppression.

### Details
`rg -c "type: ignore" scripts/agent/services/mcp_tool_discovery_registry.py` must report no match. Known reads of `raw_definition`: `scripts/shared/runtime_tool_registry.py:347` uses `.get("disabled_reason")` only.

## Compatibility considerations
N/A: `RuntimeTool` values are unchanged apart from the identity of `raw_definition`, which nothing reads.

## Security considerations
N/A: no input handling, authentication, or secret changes; validation behavior is unchanged.

## Rollback considerations
Revert together with the fetch document's commit (release unit).

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py`
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services`
- `uv run pytest tests/agent/services` then `uv run pytest tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- No `type: ignore` remains in the file (`REQ-004`).
- `build_runtime_tool` receives the same values, and the new raw_definition test still passes (`REQ-005`).
- mypy passes with no new suppression (`REQ-003`).

## Out of Scope
- `validate_tool_schema_v2` and `build_runtime_tool` contracts, the server-side `McpTool` model, `_build_runtime_tools` filtering, and an element check for `capabilities`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the twelve suppressions and the justification comment | Completed | 20261215-163617 | 20261215-163617 | land with the fetch document 12 markers + 3-line justification comment removed (rg -c reports no match) |
| 2 | Pass `raw_definition=dict(entry)` | Completed | 20261215-163617 | 20261215-163617 | raw_definition=dict(entry); shallow copy, content-equal |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-164825 | 20261215-164825 | release unit with the fetch document; mypy clean with warn_unused_ignores, no type: ignore remains; end-of-unit run passed 2026-12-15 (full suite with coverage, diff-cover fail-under 90, full gate run Pass) |
| 4 | Update documentation: N/A | Completed | 20261215-163617 | 20261215-163617 | N/A confirmed: no new public symbol in a generated-reference domain; the agent_api.yaml entry comes from the fetch row's ValidatedToolEntry |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-005` (delete the suppressions)
- **Source issue**: issues/20261214-141002_mcprev002_type-validated-tool-entries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095247_mcprev002_type-validated-tool-entries.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101242
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_registry.py`
