## Goal

Add the typed Episodic retention fields to `MemoryConfig` so the retention policy is configuration, not code (REQ-001, typed retention configuration in the Memory section).

## Scope
**Release unit**: config contract

## Assumptions

- Field names are not fixed by the Plan. This document uses `memory_episodic_retention_periods` (new), `memory_episodic_retention_batch_size` (new), `memory_episodic_retention_max_rows_per_cycle` (new), `memory_episodic_retention_importance_threshold` (new), `memory_episodic_retention_recurrence_step` (new), following the existing `memory_` prefix convention of the Memory section. Non-blocking `Needs confirmation`: the same names must be used by Plan rows 3, 4, 5, 6, 16, 17, 19, 20 and the config key table (row 30).
- The defaults are the owner-approved configuration values recorded in the Plan's Assumptions (periods 90/180/365, batch 500, per-cycle 1000, threshold 0.8); the recurrence step 15 stays unapproved (UNK-001, non-blocking) and carries the Needs-confirmation marker registered by Plan row 28. Maintainer decision (2026-12-03): no unapproved value is written as a code default — the field's default is 0, meaning no recurrence extension, and 15 remains only the candidate recorded in the `Needs confirmation` entry. Field names are confirmed as this document's proposal.
- The field set is pinned elsewhere: `tests/agent/services/test_config_reload.py` (row 19), the defaults table `tests/agent/_config_test_defaults.py` (this document's companion), and `tests/agent/test_config_builders.py` (row 17). Adding fields without updating those pins fails the config contract.

## Design decisions

- The periods stay a `dict[str, int]` field, matching the `dict[str, int]` precedent at `scripts/agent/config_dataclasses.py:181` (`tool_concurrency_limits`), so the mapping keeps one field per section rather than one field per event type.
- The dataclass holds values only: the eligibility decision lives in the `db/` layer (Plan row 7), because `db` may import only `shared`, so the engine receives plain typed values, never this dataclass.

## Alternatives considered

- One field per event type (one key per type as a separate field): rejected, it multiplies registry entries and pinned field sets and cannot express the taxonomy the Plan keeps as a mapping.

## Implementation
### Target file
`scripts/agent/config_dataclasses.py`

### Procedure
- Add the five fields to `MemoryConfig` (`scripts/agent/config_dataclasses.py:213`) with the approved defaults; `memory_episodic_retention_periods` (new) uses `field(default_factory=...)` because a mutable default is not allowed in a dataclass.
- Keep `memory_retention_days` (`scripts/agent/config_dataclasses.py:232`) unchanged: it is retired by ADR-008 and its removal belongs to `amem008` (REQ-013).

### Method
Field additions only, in the existing Memory block order, with a one-line comment above each field stating its unit and that a value of zero or a negative value is rejected by the validator (Plan row 4).

### Details

- The comment style follows the surrounding fields (`# Entries older than this are pruned` at `scripts/agent/config_dataclasses.py:231`); each comment states the protected semantics, not the decision logic.
- `memory_episodic_retention_periods` (new) keys are the six event types owned by `docs/23_agent/agent_11_01_memory-overview-and-modes.md` (ADR-008 Decision Detail 24); the factory carries the approved defaults so an absent key still yields the approved policy.
- `mypy` must resolve the mapping as `dict[str, int]` without a suppression.

### Companion test files
- `tests/agent/_config_test_defaults.py`
  - Procedure: add a shared Memory retention defaults table (`MEMORY_RETENTION_DEFAULTS`, new) to this file, and extend the Memory entries of `RELOAD_FIXTURE_PAYLOAD` (`tests/agent/_config_test_defaults.py:144-149`) with the five new keys and their approved default values. Step 3b correction: this file holds the pinned reload fixture payload, not a builder defaults table; the builder table is `_MEMORY_DEFAULTS` in `tests/agent/test_config_builders.py:195-211` (Plan row 17), and `tests/agent/test_config_dataclasses.py` has no defaults table of its own — Plan row 16 asserts the values through the new shared table (procedure 16).
  - Validation: `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py`. Step 3b correction: `test_every_registry_entry_is_covered_by_the_table` (`tests/agent/services/test_config_reload_parity.py:477`) compares the registry against the parity module's own row tables, not the fixture payload, so it does not pass because of this file; the payload entries are the pinned defaults the assertions read, and that test plus the pinned Memory field set (`tests/agent/services/test_config_reload.py:1075-1095`) pass only after Plan rows 19 and 20 add the names.

## Compatibility considerations

- `scripts/agent/production_config_validator.py` derives the accepted `config/agent.toml` keys from the dataclass fields, so the new keys become accepted without changing that file (Plan reference row).
- 12 scripts and 32 test files import this module; the added fields are additive defaults, so no existing construction breaks.

## Security considerations

N/A: configuration values only; no input handling or permission change.

## Rollback considerations

N/A: revert the commit; no persisted state is involved.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Defaults and field presence | `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/_config_test_defaults.py` | Pass with the new fields asserted (Plan row 16 adds the assertions) |
| Startup build and `/reload` parity | `uv run pytest tests/agent/services/test_config_reload_parity.py` | Pass after Plan rows 19 and 20 are updated |
| Toolchain gates | `rules/toolchain.md` sequence: ruff, `uv run mypy --no-namespace-packages scripts/ tests/agent`, `uv run lint-imports`, targeted pytest, pre-commit | Pass |
| Module size | `uv run python tools/check_module_size.py` | `scripts/agent/config_dataclasses.py` stays under the 24576 B gate |

## Completion criteria

Every retention key has a dataclass field with the approved default, the same value is read from `config/agent.toml` through the builder, and the config-contract tests accept the new fields; the retired `memory_retention_days` field is unchanged.

## Out of Scope

- Validators and registry entries (Plan rows 4 and 5), the builder (row 3), `config/agent.toml` (row 6).
- Physical removal of `memory_retention_days` (`amem008`).
- Legal hold and backup state as eligibility inputs (REQ-015).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five typed retention fields to `MemoryConfig` | Completed | 20261203-122953 | 20261203-123729 | Plan Phase 1; field names are the procedure's proposal (Needs confirmation) Step 1 executed. Changed file: scripts/agent/config_dataclasses.py (18177 B -> 19399 B, under the 24576 B gate). Five fields added after memory_max_events_per_session, each with a unit-and-rejection comment. Field names as this procedure proposed (maintainer decision 2026-12-03); recurrence step default is 0 (no extension) per the maintainer decision, so UNK-001's candidate 15 is not a code default. mypy resolves the mapping as dict[str, int] with no suppression. |
| 2 | Extend the Memory defaults table in the companion `tests/agent/_config_test_defaults.py` | Completed | — | 20261203-123729 | Companion of this row; must land with step 1 so the pinned defaults table matches Step 2 executed. Changed file: tests/agent/_config_test_defaults.py (9331 B -> 9578 B). Shared table MEMORY_RETENTION_DEFAULTS at :76-95; the Memory entries of RELOAD_FIXTURE_PAYLOAD read it through **MEMORY_RETENTION_DEFAULTS at :170, so the payload and the dataclass-default assertions have one source. Values: periods failure/resolution/review_finding 180, investigation_result/work_result 90, decision_history 365, batch 500, per-cycle 1000, threshold 0.8, recurrence step 0. |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the config-contract tests | Completed | — | 20261203-123729 | The parity and pinned-field-set tests also depend on Plan rows 16, 17, 19, 20 Step 3 executed: ruff format+check pass; mypy primary scope (scripts/ tests/eventbus tools) Success 681 files; lint-imports 9 kept 0 broken; check_module_size OK; bandit -ll on the two changed files reports no Medium or High finding; run_validation_gates.py Pass. Targeted pytest: tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py = 490 passed. Rows 16 and 17 assertions are not written yet, so this run confirms no regression only. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker. UNK-001 affects only the recurrence step value, not this row's scope | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (typed retention configuration in the Memory section)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/config_dataclasses.py`, `tests/agent/_config_test_defaults.py`
