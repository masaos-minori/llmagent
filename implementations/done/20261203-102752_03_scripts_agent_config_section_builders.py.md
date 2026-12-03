## Goal

Build the retention fields from the raw config dict in `_build_memory_config` so the startup path produces the same values the `/reload` path accepts (REQ-001, typed retention configuration; AC-01 parity).

## Scope
**Release unit**: config contract

## Assumptions

- Field names are those proposed by procedure 02 (`memory_episodic_retention_periods`, `memory_episodic_retention_batch_size`, `memory_episodic_retention_max_rows_per_cycle`, `memory_episodic_retention_importance_threshold`, `memory_episodic_retention_recurrence_step`, all (new)); the Plan does not fix names, which is a non-blocking `Needs confirmation`.
- The builder keeps the existing per-key style, so every key is read with `_get_or_default` and falls back to the approved default when absent.

## Design decisions

- The mapping field is read with `_get_dict` (the precedent call at `scripts/agent/config_section_builders.py:184-185`, the `_get_dict` argument at `:185`), which is the only dict-reader in this module, so the builder does not introduce a new type-coercion path.
- The builder applies no policy decision: it only materializes values. Eligibility is decided in `scripts/db/episodic_retention.py` (Plan row 7).

## Alternatives considered

N/A: single-function change confined to the Memory builder; the reader style is fixed by the module's existing helpers.

## Implementation
### Target file
`scripts/agent/config_section_builders.py`

### Procedure
- In `_build_memory_config` (`scripts/agent/config_section_builders.py:208-242`), read the five new keys with the existing helpers: `_get_dict` for the periods mapping, `_get_int` for batch size, per-cycle bound and recurrence step, `_get_float` for the importance threshold.
- Pass them to `_build_model(MemoryConfig, ...)` in the same named-argument style as the existing fields.

### Method
One function, five reads plus five keyword arguments; no new helper and no change to any other section builder.

### Details

- The defaults passed to `_get_or_default` must be the same values as the dataclass defaults in Plan row 2, otherwise the builder and the dataclass disagree when a key is absent; the builder is the path the tests exercise.
- `_get_dict` returns the raw mapping, so the values are not type-checked here; the registry rule `RULE_MAPPING` (`scripts/shared/config_field_types.py:44`) and the validators (Plan row 4) are what reject a non-integer period.
- Line length at most 88 characters and an English docstring (`rules/coding.md`).

## Compatibility considerations

- `tests/agent/test_config_builders.py` (Plan row 17) pins the builder value table, so this change fails until that table gains the five keys; the shared defaults table `tests/agent/_config_test_defaults.py` is the companion of Plan row 2.

## Security considerations

N/A: configuration reading only; no path, credential, or dynamic evaluation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Builder value table | `uv run pytest tests/agent/test_config_builders.py` | Pass after Plan row 17 adds the keys |
| Startup build against `/reload` parity | `uv run pytest tests/agent/services/test_config_reload_parity.py` | Same accept/reject results for the new keys |
| Toolchain gates | ruff, mypy, `uv run lint-imports`, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Every retention key in `config/agent.toml` reaches its dataclass field through this builder with the approved default when absent, and the builder test table agrees with the dataclass defaults.

## Out of Scope

- Validation rules and registry entries (Plan rows 4 and 5).
- The eligibility decision, which the `db/` engine owns (Plan row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the five retention keys in `_build_memory_config` | Completed | — | 20261203-124150 | Plan Phase 1 Step 1 executed. Changed file: scripts/agent/config_section_builders.py (15659 B -> 17334 B, under the 24576 B gate). Five reads added at the end of _build_memory_config with _get_dict for the periods mapping and _get_int/_get_float for the others, each default equal to the Plan row 2 dataclass default (recurrence step 0), plus the five keyword arguments in the existing named-argument style. |
| 2 | Add the keys to the builder value table in `tests/agent/test_config_builders.py` (Plan row 17) | N/A | — | — | The test is its own Plan row; this step records the dependency, not a second target file Dependency recorded, not executed here: the builder value table is Plan row 17's own target file and its keys are added in that procedure's cycle (procedure 17). This row does not edit tests/agent/test_config_builders.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-124150 | Includes the parity gate for AC-01 Step 3 executed: ruff format and check pass; mypy primary scope Success (681 files); lint-imports 9 kept 0 broken; check_module_size OK; run_validation_gates.py Pass. Targeted pytest tests/agent/test_config_builders.py tests/agent/services/test_config_reload_parity.py = 304 passed (no regression; the table assertion cannot cover the new keys until procedure 17 adds them). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (typed retention configuration built from the raw config dict)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/config_section_builders.py`
