## Goal
Add one characterization test that a registered tool's `raw_definition` equals the producer entry including extra fields, guarding the later `dict(entry)` change (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: one new test in `TestRegistryBuildingLayer`. Not in scope: editing existing tests or the stale `dict[str, object]` annotations.

## Assumptions
- This file is named by two code rows' `Related Tests` (fetch and registry), so it is not a companion and gets its own document.
- No test currently asserts `raw_definition` for discovery: `rg -l raw_definition tests` now reports `tests/shared` (4 modules), `tests/mcp_servers/mdq/test_mdq_metadata_consistency.py`, and `tests/agent/` helper or policy modules (`_producer_registry.py`, `test_tool_policy.py`, `commands/test_cmd_mcp.py`, `test_tool_approval_paths.py`, `test_tool_approval_repos.py`) that build entries directly, none of them `tests/agent/services/test_mcp_tool_discovery.py` (re-verified 2026-12-15; the Plan's "only `tests/shared`" evidence is stale, the operative claim holds).
- `RuntimeToolRegistry.get(name)` raises `KeyError` for an unregistered name (`scripts/shared/runtime_tool_registry.py:195`); the entry registered here is under the allowlist, so `get` is usable, though sibling tests in this class use `resolve()`.
- Scope note: `tests/agent/services` is outside the repository's mypy gate scope (`pyproject.toml` `files`), so stale `dict[str, object]` annotations in the test file are not gate failures; a TypedDict is a plain dict at runtime.

## Design decisions
- The test passes before and after the source change: it pins content equality, not identity.

## Alternatives considered
Asserting identity (`is`) was rejected: the Plan deliberately passes a shallow copy.

## Implementation
### Target file
`tests/agent/services/test_mcp_tool_discovery.py`

### Procedure
1. In `TestRegistryBuildingLayer`, add a test that builds one entry with `self._entry("read_file")` plus `"disabled_reason": "quota"`, calls `_build_runtime_tools([("live", "http://127.0.0.1:9000", entry)], frozenset(), allowed_servers=frozenset({"live"}))`, and asserts `registry.get("read_file").raw_definition == entry`. 2. Run it green on current code.

### Method
Use the existing `_entry` helper and `_ENTRY_SCHEMA`; the extra key proves producer-declared fields beyond the validated ones survive.

### Details
`RuntimeToolRegistry.get(name)` returns the `RuntimeTool` whose `raw_definition` is read; equality of dicts is the assertion.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input handling, authentication, or secret changes; validation behavior is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py`

## Completion criteria
- The new test passes on unchanged source and after the later change (`REQ-005`).

## Out of Scope
- `validate_tool_schema_v2` and `build_runtime_tool` contracts, the server-side `McpTool` model, `_build_runtime_tools` filtering, and an element check for `capabilities`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `raw_definition` characterization test and run it green | Completed | 20261215-162724 | 20261215-162811 | Files: tests/agent/services/test_mcp_tool_discovery.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-164825 | 20261215-164825 | Files: tests/agent/services/test_mcp_tool_discovery.py; targeted run 109 passed, the new test green on unchanged source and again after the release unit landed; end-of-unit run passed 2026-12-15 (full suite with coverage, diff-cover fail-under 90, full gate run Pass) |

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
- **Requirement ID**: `REQ-005` (pin raw_definition content)
- **Source issue**: issues/20261214-141002_mcprev002_type-validated-tool-entries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095247_mcprev002_type-validated-tool-entries.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101242
- **Related target files**: `tests/agent/services/test_mcp_tool_discovery.py`
