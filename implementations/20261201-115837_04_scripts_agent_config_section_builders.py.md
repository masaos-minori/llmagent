## Goal
Add the section builder that reads the Repository Context keys into the typed model (REQ-001: every configuration section is read by a builder in this module, so a new section has no path to `AgentConfig` without one).

## Scope
- Add `_build_repository_context_config` (new) and the per-entry helper `_build_source_entry` (new).
- Extend this module's own docstring section list and its `agent.config_dataclasses` import block.
- No validation is added here: defaults and key reading only.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The section is read as flat top-level keys, the way `_build_memory_config` (`scripts/agent/config_section_builders.py:191`) reads its keys, so `config/agent.toml` needs no `[repository_context]` table.
- A source entry arrives as a mapping, so the builder converts it with `_get_dict`, already imported by this module; nothing in this module parses TOML itself.

## Design decisions
- The builder resolves defaults only; the authority set, duplicate-path, and limit rules stay in row 2, so the builder never rejects a value it has not read.
- The empty source list is a valid default, which keeps the section inert until the owner sets values.

## Alternatives considered
- Validating inside the builder. Rejected: `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`) is the single place a built section is validated, and validating twice would give two different messages for the same key.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
1. Add `_build_source_entry` (new): build one `RepositoryContextSourceConfig` (row 1) from a mapping, reading `path`, `required`, `authority`, `max_chars`.
2. Add `_build_repository_context_config` (new) after `_build_memory_config` (`:191`), using `_get_or_default` (`:59`), `_get_str_or_default` (`:72`), `_get_bool`, `_get_int`, and `_get_list` (`scripts/agent/services/typed_validators.py:127`).
3. Add the two models from row 1 to the `from agent.config_dataclasses import (...)` block.
4. Add `repository_context` (new) to the section list in the module header docstring, beside `memory`.

### Method
- Follow the sibling builder shape exactly: read each key once through this module's helpers, then construct the dataclass in field order, so the diff stays inside the module's existing pattern.
- Keep the new functions in the module's existing grouping (the per-section builders block), not in the helper block at the top.

### Details
- Module size stays under the 24576 B gate (12323 B now).
- `authority` and `max_chars` defaults come from row 1's dataclass, not from a default table in `scripts/agent/constants.py`, because row 2 owns the authority rule.

## Compatibility considerations
- Additive: no existing builder, helper, or default changes.
- `tests/agent/test_config_builders.py` (row 19, not this row's companion) asserts per-section builder output at `tests/agent/test_config_builders.py:88` and `:125`; the new case follows that pattern.

## Security considerations
N/A: this module reads values only; the path, limit, and secret rules are enforced by rows 2 and 9 before any file is opened.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py tests/integration/test_standard_config_integration.py -v` (Validation plan row 1).
- Full sequence per `rules/toolchain.md`, including `uv run python tools/check_module_size.py --top 5`.

## Completion criteria
- `_build_repository_context_config` (new) returns a `RepositoryContextConfig` whose fields carry the values read from the config dict, with an empty source list when nothing is configured.
- The module's docstring names the new section; no existing builder changes.

## Out of Scope
- Validators and registry entries (rows 2 and 3), assembly and payload rendering (row 5), `config/agent.toml` keys (row 6).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `_build_source_entry` (new), `_build_repository_context_config` (new), the import, and the docstring section name | Pending | — | — | — |
| 2 | Tests: row 19 (`tests/agent/test_config_builders.py`) is not this row's companion (two rows name it) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-001` (the builder is the path from the configuration file to the typed model)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/config_section_builders.py`
