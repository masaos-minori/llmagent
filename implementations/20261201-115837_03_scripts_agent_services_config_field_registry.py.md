## Goal
Register the Repository Context keys in `CONFIG_FIELD_REGISTRY` so the reload path classifies them and the startup path validates them through the same entries (REQ-001, REQ-004: a new key is not hot-reload-classified without a registry row).

## Scope
- Five registry entries, one per approved key, all `hot_reloadable=True`.
- The module docstring's section list is extended; no existing entry changes.
**Release unit**: N/A: not part of a release unit

## Assumptions
- `section_path` is `repository_context` (new), the attribute name `AgentConfig` exposes (row 1), because `validate_section_fields` and the reload candidate reach the section through `getattr(candidate, section_path)`.
- The structured source list has no primitive rule in `scripts/shared/config_field_types.py`, so its entry carries `field_type=None` with `allow_empty=True`; the parity test reads `field_type` through `getattr(entry.field_type, "name", "")`, so `None` is accepted there.

## Design decisions
- Keep the registry as the only source of the empty-list rule for that entry, per the module's own stated convention (pinned by `tests/agent/services/test_config_reload_parity.py`).
- Mark every new key hot-reloadable: REQ-004 makes the section reloadable, so no key is a startup-only field.

## Alternatives considered
- A separate section-level entry instead of one entry per key. Rejected: `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`) runs one validator per registered field, so a single entry would leave the other keys validated by neither path.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
1. Add the five validator names from row 2 to the `from agent.services.config_validators import (...)` block, keeping the list alphabetically ordered as the module does today.
2. Append one `ConfigFieldRegistry` block per key after the memory group: `repository_context_enabled` (`RULE_BOOL`), `repository_context_sources` (`field_type=None`, `allow_empty=True`), `repository_context_max_files` (`RULE_INT`), `repository_context_max_total_chars` (`RULE_INT`), `repository_context_reload_behavior` (`RULE_STR`).
3. Extend the `section_path` line of the class docstring (the list `llm, tool, approval, memory`) with `repository_context` (new).

### Method
- Use the same positional style the memory entries use (`name`, `section_path`, `hot_reloadable`, `validator_fn`, `field_type`) so the diff stays in the module's existing shape.

### Details
- No count is pinned on the registry length; the existing tests assert membership and per-section classification, so adding entries is additive.

## Compatibility considerations
- `scripts/agent/services/config_outcome_classification.py` (reference file) reads the registry unchanged; only the expected section set in `tests/agent/services/test_config_reload.py` is extended, by row 20.

## Security considerations
N/A: classification only — this module performs no file access and prints no value.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py -v` (Validation plan row 2).
- Full sequence per `rules/toolchain.md`.

## Completion criteria
- Each approved key has one registry entry with `section_path="repository_context"`, the validator from row 2, and the matching `field_type`; the new section appears in the classification test's expected set.

## Out of Scope
- The reload commit step that consumes the entries (row 13) and the classification test row (row 20).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five registry entries, the imports, and the docstring section list | Pending | — | — | — |
| 2 | Covered by row 20 (`tests/agent/services/test_config_reload.py`), which is not this row's companion | Pending | — | — | — |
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
- **Requirement ID**: `REQ-001` (registry entries for the new keys), `REQ-004` (the reload-behavior field depends on the classification)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/services/config_field_registry.py`
