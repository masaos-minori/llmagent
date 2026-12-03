## Goal

Add the per-field validators and the cross-field bound for the retention configuration, so the startup build and the `/reload` path reject the same values with the same field-level text (REQ-002, validation for the retention fields).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02 (`memory_episodic_retention_periods`, `memory_episodic_retention_batch_size`, `memory_episodic_retention_max_rows_per_cycle`, `memory_episodic_retention_importance_threshold`, `memory_episodic_retention_recurrence_step`, all (new)); non-blocking `Needs confirmation`.
- The existing primitives are the only validators this module uses: `_require_at_least` (`scripts/agent/services/config_validators.py:57`), `_require_positive` (`:63`), `strict_int` and `strict_float` (imported at `:31-32`), so the new validators must compose the same rule objects the registry declares. The Memory precedent `validate_memory_retention_days` spans `:276-282` and composes `_require_at_least` with `strict_int`.
- A zero period or a zero bound is not accepted: the retention semantics treat 0 as "no period for that type" only through the fail-closed rule, so the validators require at least 1 for every numeric field, matching `validate_memory_retention_days`.

## Design decisions

- The cross-field rule `memory_episodic_retention_batch_size <= memory_episodic_retention_max_rows_per_cycle` lives inside the batch-size validator, because `CONFIG_FIELD_REGISTRY` maps one field to one validator; a separate cross-field function would not be reachable from the registry entry (Plan row 5).
- The importance threshold is validated as a positive `float` within the column's range (`importance` is `CHECK (importance >= 0.0 AND importance <= 1.0)` in `scripts/db/schema_sql.py:162`; `:161` is the `recurrence` column), so a threshold above 1.0 is rejected at validation rather than silently protecting nothing.

## Alternatives considered

- Rejecting the mapping through `RULE_NON_EMPTY`: rejected, an empty mapping is a valid fail-closed state (no approved type, nothing deletable), so emptiness is decided by the registry's `allow_empty` flag in Plan row 5, not by this module.

## Implementation
### Target file
`scripts/agent/services/config_validators.py`

### Procedure
- Add five validators for the new fields, in the Memory block after `validate_memory_retention_days` (`scripts/agent/services/config_validators.py:276-280`), each one clause long and using the same primitive the field's declared rule composes.
- In `validate_memory_episodic_retention_batch_size` (new), add the cross-field bound against `cfg.memory_episodic_retention_max_rows_per_cycle` after the per-field check.

### Method

- Per-field checks use `strict_int` / `strict_float` so a wrong type is reported with the field name; the bound check raises with both field names in one message, in the existing `_require_at_least` wording style.
- The periods validator checks the container shape only (values are integers), because item rules are not part of the rule objects (`scripts/shared/config_field_types.py` exposes container rules only).
- Maintainer decision (2026-12-03): the recurrence step validator requires `>= 0`, not positive, because 0 is the no-extension default the dataclass carries; the unapproved candidate value (UNK-001) is never encoded as a code default. The other four fields keep the positive / at-least-1 requirement.

### Details

- Error text must match the wording the parity test compares between the two paths (`tests/agent/services/test_config_reload_parity.py`, Plan row 20); the cross-field case cannot run through the generic parity table, so it needs its own case there.
- Each validator's docstring is one line naming what it requires, in the existing style (`Validate that memory_retention_days is at least 1.`).

## Compatibility considerations

- No existing validator changes, so the current suite is unaffected; the new entries are reachable only after Plan row 5 registers the fields.

## Security considerations

N/A: numeric bounds validation only; no input source, path, or credential handling.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Typed validator behavior | `uv run pytest tests/agent/services/test_typed_validators.py` | Pass; the new validators follow the same rule composition |
| Parity between startup build and `/reload` | `uv run pytest tests/agent/services/test_config_reload_parity.py` | Same accept and reject results and the same field-level text for the new keys, including the cross-field bound |
| Suppression policy | `uv run python tools/check_suppression_justification.py` | No new suppression |
| Toolchain gates | ruff, mypy, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Every retention field is rejected for a non-positive or wrongly typed value, and the batch bound is rejected when it exceeds `memory_episodic_retention_max_rows_per_cycle`, with the same message on both the startup build and the `/reload` path.

## Out of Scope

- Registry entries (Plan row 5) and the dataclass fields (Plan row 2).
- The eligibility decision itself, which the `db/` engine owns (Plan row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five validators, with the cross-field bound in the batch-size validator | Completed | — | 20261203-124535 | Plan Phase 1; AC-01 Step 1 executed. Changed file: scripts/agent/services/config_validators.py (21831 B -> 24063 B, under the 24576 B gate). Five validators added after validate_memory_retention_days; batch-size validator carries the cross-field bound; importance threshold requires > 0 and <= 1.0; recurrence step requires >= 0 per the maintainer decision (0 is the code default); periods validator composes strict_mapping with allow_empty=True, matching the registry flag procedure 05 records, then strict_int per key. strict_mapping added to the module's shared.config_field_types import. Failure log: the first version assigned batch and threshold from _require_at_least/_require_positive, which return None, and mypy reported Unsupported operand types at the comparisons; corrected by assigning the strict_int/strict_float result and then calling the require helper, which is the module's existing pattern (validate_llm_budget_warn_ratio). |
| 2 | Add the cross-field case to the parity module (Plan row 20) | N/A | — | — | The mapping field and the cross-field bound cannot run through the generic parity table Dependency recorded, not executed here: the parity cases are Plan row 20's own target file and are added in procedure 20's cycle. This row does not edit tests/agent/services/test_config_reload_parity.py. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-124535 | Includes `check_suppression_justification.py` Step 3 executed: ruff format and check pass; mypy primary scope Success (681 files); lint-imports 9 kept 0 broken; check_module_size OK; check_suppression_justification.py no new suppression. Targeted pytest tests/agent/services/test_typed_validators.py tests/agent/services/test_config_reload_parity.py = 257 passed. The new validators are not reachable from the registry yet (Plan row 5), so this run confirms no regression; their rejection cases are executed by procedure 20's parity cases, which is also the coverage source for these lines at the config-contract unit's full-suite run. |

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
- **Requirement ID**: `REQ-002` (validators and the cross-field retention bound rule for the retention configuration)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/services/config_validators.py`
