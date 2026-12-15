## Goal
Declare `ValidatedToolEntry` (new), retype `_RawEntry`, and return the typed entry from `_validate_entry` through one documented boundary `cast` (`REQ-001`, `REQ-002`, `REQ-003`) with all findings unchanged (`REQ-005`).

## Scope
**Release unit**: validated entry type

In scope: the TypedDict, `_RawEntry`, `_validate_entry`'s return type and docstring. Not in scope: any added, removed, or reordered check.

## Assumptions
- Scratch mypy runs (Plan Step 2) showed `str` is not narrowed to a `Literal` by `isinstance` plus `in frozenset(get_args(...))`, so one `cast(ValidatedToolEntry, entry)` (new) after all validators is the only workable form.
- `capabilities` is typed `list[str]` while the validators check only that it is a list; the docstring must say elements are not checked today (Plan UNK-02).
- This row and the registry row are one release unit: with `warn_unused_ignores` on, retyping `_RawEntry` turns the twelve suppressions into errors until they are deleted.
- Scope note: `tests/agent/services` is outside the repository's mypy gate scope (`pyproject.toml` `files`), so stale `dict[str, object]` annotations in the test file are not gate failures; a TypedDict is a plain dict at runtime.

## Design decisions
- Reuse the `Literal` aliases and `Mapping[str, ResourceKeyKind]` from `shared.tool_metadata`/`shared.runtime_tool`; no restated vocabularies.
- `NotRequired` for `status`, `enabled`, `capabilities`, `config_dependent`, so an absent optional field keeps today's behavior.

## Alternatives considered
A frozen dataclass was rejected: tests build entries as dict literals and the dedup step reads items by key. Per-field `isinstance` narrowing was rejected as infeasible for the `Literal` fields.

## Implementation
### Target file
`scripts/agent/services/mcp_tool_discovery_fetch.py`

### Procedure
1. Define `class ValidatedToolEntry(TypedDict)` (new) next to `_RawEntry` with the required fields (`name`, `description`, `inputSchema`, `is_write`, `requires_serial`, `resource_scope_kind`, `resource_scope_keys`, `agent_safety_tier`, `side_effect_class`, `retry_policy`, `reconciliation_policy`, `idempotency_required`, `preview_capability`, `policy_version`) and `NotRequired` optionals. 2. Set `_RawEntry = tuple[str, str, ValidatedToolEntry]`. 3. Change `_validate_entry` to return `tuple[ValidatedToolEntry | None, StartupCheckOutcome | None]`, ending with `return cast(ValidatedToolEntry, entry), None` and a docstring naming `_entry_schema_error`, `_entry_optional_field_error`, and `validate_tool_schema_v2` as the proof. 4. Update `_normalize_entries`' local types.

### Method
Add imports for `TypedDict`, `NotRequired`, `cast`, `Any`, and the `Literal` aliases and `ResourceKeyKind`. Do not change `_entry_schema_error` or `_entry_optional_field_error`.

### Details
Importers of `_RawEntry`: `mcp_tool_discovery.py:78,200-227` and `mcp_tool_discovery_registry.py`; both annotate lists of it. `rg -c "cast(" scripts/agent/services/mcp_tool_discovery_fetch.py` must report exactly one.

## Compatibility considerations
N/A: all names are private to the discovery path; a TypedDict is a dict at runtime so tests that build dict literals keep working.

## Security considerations
N/A: no input handling, authentication, or secret changes; validation behavior is unchanged.

## Rollback considerations
Revert the commit together with the registry document's commit (release unit).

## Validation plan
- `uv run pytest tests/agent/services/test_mcp_tool_discovery.py`
- `uv run mypy scripts/agent/services` and `uv run ruff check scripts/agent/services`
- `uv run pytest tests/agent/services` then `uv run pytest tests/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`, `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- `ValidatedToolEntry` (new) exists and `_RawEntry` carries it (`REQ-001`, `REQ-003`).
- `_validate_entry` has exactly one documented `cast` and unchanged finding text (`REQ-002`, `REQ-005`).
- With the registry document applied, mypy passes with no new suppression.

## Out of Scope
- `validate_tool_schema_v2` and `build_runtime_tool` contracts, the server-side `McpTool` model, `_build_runtime_tools` filtering, and an element check for `capabilities`.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Declare `ValidatedToolEntry` (new) and retype `_RawEntry` | Pending | — | — |  |
| 2 | Return the typed entry through one documented `cast` in `_validate_entry` | Pending | — | — | land with the registry document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — |  |
| 4 | Update documentation: N/A | Pending | — | — |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-005` (validated entry type)
- **Source issue**: issues/20261214-141002_mcprev002_type-validated-tool-entries.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095247_mcprev002_type-validated-tool-entries.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101242
- **Related target files**: `scripts/agent/services/mcp_tool_discovery_fetch.py`
