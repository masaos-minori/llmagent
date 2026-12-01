## Goal
Add the two immutable configuration models for the Repository Context section (REQ-001: typed configuration for the non-persistent replacement of legacy Memory) and attach them to `AgentConfig` through the existing dataclass convention.

## Scope
- Add `RepositoryContextSourceConfig` (new) and `RepositoryContextConfig` (new) as frozen dataclasses.
- Add one field to `AgentConfig` that holds the section; no existing field or default is changed.
- Validation itself is not added here — the per-key validators are row 2 and run through the field registry.
**Release unit**: N/A: not part of a release unit

## Assumptions
- The key names are the owner-approved set from `UNK-06` (Decision D2): `repository_context_enabled` (new), `repository_context_sources` (new), `repository_context_max_files` (new), `repository_context_max_total_chars` (new), `repository_context_reload_behavior` (new).
- The source entry holds only data: `path` (relative), `required`, `authority`, `max_chars`; the authority value set is not defined here because row 2 owns the constant.
- No `__post_init__` validation is added: the typed-config convention validates a built section through `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`), called by `_assemble_agent_config` for each registered section (row 5).
  - Correction (Step 3a, 2026-12-01): the sibling `MemoryConfig` at `scripts/agent/config_dataclasses.py:211` does have a `__post_init__` (`:242`) that calls the row 2 pattern validators. This row still adds none: adding one here would import `agent.services.config_validators` from `agent.config_dataclasses`, which is already the direction this module uses (`:38-109`), but the registry loop is the single validation entry point the Plan names, and `__post_init__` would give the same key a second, differently worded rejection path.

## Design decisions
- `@dataclass(frozen=True)` for both models, because REQ-001 and Decision D3 require the section to be immutable once built; the sibling `MemoryConfig` is mutable only because legacy Memory predates the rule.
- The section is an additive optional field with `default_factory`, so the 30 `tests/` and 14 `scripts/` consumers of `AgentConfig` see no change.

## Alternatives considered
- Mutable dataclass like the existing sections. Rejected: a snapshot consumer must not be able to mutate the configuration after validation.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
1. Add `RepositoryContextSourceConfig` (new): `path: str`, `required: bool = False`, `authority: str = "observed"`, `max_chars: int = 0`, `frozen=True`.
2. Add `RepositoryContextConfig` (new): `repository_context_enabled: bool = False`, `repository_context_sources: list[RepositoryContextSourceConfig] = field(default_factory=list)`, `repository_context_max_files: int = 0`, `repository_context_max_total_chars: int = 0`, `repository_context_reload_behavior: str = "atomic_candidate"`, `frozen=True`.
3. Add `repository_context: RepositoryContextConfig = field(default_factory=RepositoryContextConfig)` to `AgentConfig` after `memory`, keeping the existing field order of the composed sections.
4. Update the `AgentConfig` docstring (`scripts/agent/config_dataclasses.py:366`) so the counted section list names the new section.

### Method
- Place the two dataclasses immediately after `MemoryConfig` (`:211`) so the reader sees the new section beside its sibling pattern.
- Do not import anything new: `dataclass` and `field` are already used by this module.

### Details
- Module size stays under the 24576 B gate (16846 B now).
- Default `authority` is `observed` per the owner decision of 2026-12-01 (`UNK-01`); the literal set check lives in row 2, so this module holds no authority constant.

## Compatibility considerations
- Additive: no existing key, default, or field is renamed or retired; retired Memory keys stay out of scope until amem008.
- `tests/integration/test_standard_config_integration.py` builds `AgentConfig` through the shared fixture defaults, so it only needs the new section when it asserts the section set.

## Security considerations
N/A: this file stores values only; limits are enforced by row 2 before any file is read, and no value is logged here.

## Rollback considerations
Revert the commit; no persisted state is touched.

## Validation plan
- `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py tests/integration/test_standard_config_integration.py -v` (Validation plan row 1).
- Then the full sequence in `rules/toolchain.md`, including `uv run python tools/check_module_size.py`.

## Completion criteria
- Both models exist and are frozen; `AgentConfig` exposes the section; an unapproved authority value is rejected by the validator rather than by the model; the existing configuration tests still pass.

## Out of Scope
- Validators, registry entries, section builder, payload rendering, and `config/agent.toml` keys (rows 2 to 6).
- Any `docs/*.md` change (amem009).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two frozen models and the `AgentConfig` field, and update the class docstring | Completed | 20261201-140111 | 20261201-140111 | Files: scripts/agent/config_dataclasses.py; Step 3b correction: MemoryConfig has __post_init__ at :242 |
| 2 | Tests: row 17 (`tests/agent/test_config_dataclasses.py`) is not this row's companion (two rows name it), so the new-model cases are added by that document | Completed | 20261201-140111 | 20261201-140111 | 157 targeted tests passed; no test change in this cycle (row 17 owns the new cases) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261201-180642 | 20261201-180642 | ruff + mypy pass on this file; full-suite run deferred to the end of the plan batch Batch end 2026-12-01: full suite 17233 passed / 4 skipped / 0 failed; diff-cover 93% over 147 changed lines (fail-under 90); fast gates pass on the changed files; pre-commit clean; reference-table manifests and generated docs regenerated. |
| 4 | Documentation: N/A — no `docs/` row in this Plan (amem009 owns it) | N/A | 20261201-140111 | — | N/A: no docs/00_index.md task-scope row (amem009 owns the documentation) |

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
- **Requirement ID**: `REQ-001` (immutable configuration models for the Repository Context section)
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-104252_amem002_repository-context-implementation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-115837
- **Related target files**: `scripts/agent/config_dataclasses.py`
