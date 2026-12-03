## Goal

Register the five retention fields in `CONFIG_FIELD_REGISTRY` with the shared rule objects, so the `/reload` path validates the same fields with the same rules as the startup build (REQ-002; AC-01).

## Scope
**Release unit**: config contract

## Assumptions

- Field names follow procedure 02 (`memory_episodic_retention_periods`, `memory_episodic_retention_batch_size`, `memory_episodic_retention_max_rows_per_cycle`, `memory_episodic_retention_importance_threshold`, `memory_episodic_retention_recurrence_step`, all (new)); the Plan does not fix names, which is a non-blocking `Needs confirmation`.
- The five entries are `hot_reloadable=True`, matching the surrounding Memory entries that hold policy values (`memory_retention_days` at `scripts/agent/services/config_field_registry.py:250-256`, where `hot_reloadable` is the third positional argument, `True` at `:253`); none of them is read once at startup.
- `allow_empty` stays `False` except for the periods mapping, where `True` records the fail-closed state: an empty mapping means no event type has an approved period, so nothing is deletable.

## Design decisions

- The rule objects are the ones from `scripts/shared/config_field_types.py` (`RULE_INT` at `scripts/shared/config_field_types.py:39`, `RULE_FLOAT` at `scripts/shared/config_field_types.py:40`, `RULE_MAPPING` at `scripts/shared/config_field_types.py:44`); the registry entry references the same object the validator composes, which is what keeps the two paths identical (REQ-010).
- Item-level rules for the mapping cannot be expressed by `FieldRule` (it exposes container rules only), so the per-key integer check stays in the validator function (Plan row 4) rather than in the registry.

## Alternatives considered

- Declaring `RULE_STR_MAPPING` for the periods field: rejected, the values are integers, and `RULE_STR_MAPPING` would accept string values the engine cannot compare with `event_time`.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`

### Procedure
- Add five `ConfigFieldRegistry` entries under `# Memory section` (`scripts/agent/services/config_field_registry.py:249`) after the existing entries, in the same positional style as `memory_retention_days` at `scripts/agent/services/config_field_registry.py:250-256`.
- Each entry carries `name`, `section_path="memory"`, `hot_reloadable=True`, the validator from Plan row 4, the rule object, and `allow_empty` as recorded in Assumptions. `allow_empty` is the keyword field with default `False` at `scripts/agent/services/config_field_registry.py:90`, so it is passed as a keyword after the positional rule object.

### Method

- Registry entries only; no change to the entry dataclass and no new rule object in `scripts/shared/config_field_types.py`.
- Entry order follows the plan field order (periods, batch size, per-cycle bound, threshold, recurrence step) so the pinned field set in Plan row 19 reads in the same order.

### Details

- The validator function and the rule object must be the same pair the validator module composes; a registry entry whose `field_type` does not match its `validator_fn` is exactly the divergence the parity test reports (Plan row 20).
- `tests/agent/services/test_config_reload.py` pins the Memory field set at `tests/agent/services/test_config_reload.py:1075-1095`, so this row and Plan row 19 are one change set.
- No gate enforces registry-versus-docs consistency for this file: `tools/check_config_field_registry.py` does not exist and is not registered in `tools/TOOL_DESCRIPTIONS.md`, so the registry change is verified by the tests in the Validation plan and by the `config_ownership` manifest drift check. Step 3b correction: the procedure originally cited that tool as documented drift; it is not documented anywhere, so the citation is removed rather than reported.
- Adding entries here changes `registry/manifests/config_ownership.yaml`, which `tools/generate_reference_table.py` generates from this file (`_MANIFEST_SOURCES["config_ownership"]` at `tools/generate_reference_table.py:523`) and drift-checks as an unbound manifest (`UNBOUND_MANIFESTS` at `tools/generate_reference_table.py:546-550`). That manifest is not a Plan target row, so the same change set must regenerate it with `uv run python tools/generate_reference_table.py --manifests`; recorded as a `Needs confirmation` gap in the Plan's target table. Step 3b correction: `--type` takes a domain, not a manifest name, and `config_ownership` is unbound (it is not in `MANIFESTS_BY_DOMAIN`), so `--type config_ownership` is not a valid invocation; the unbounded `--manifests` run is what writes it.

## Compatibility considerations

- Adding entries is additive; existing entries and their pinned values are unchanged.
- `scripts/agent/production_config_validator.py` accepts the new `config/agent.toml` keys through the dataclass fields, so `config/agent.toml` (Plan row 6) must land with this row for the file to load.

## Security considerations

N/A: registry declaration only; no permission or approval behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| Pinned Memory field set | `uv run pytest tests/agent/services/test_config_reload.py` | Pass after Plan row 19 extends the field set |
| Startup build against `/reload` parity | `uv run pytest tests/agent/services/test_config_reload_parity.py` | Same accept and reject results through the registry path |
| Toolchain gates | ruff, mypy, `uv run lint-imports`, targeted pytest, pre-commit (`rules/toolchain.md`) | Pass |

## Completion criteria

Every retention field has a registry entry with the rule object the validator composes, and the reload path accepts and rejects the same values as the startup build with the same field-level text.

## Out of Scope

- The validator functions themselves (Plan row 4) and the dataclass fields (Plan row 2).
- `tools/check_config_field_registry.py`, which does not exist and is not registered in `tools/TOOL_DESCRIPTIONS.md`; this row does not create it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the five registry entries in the Memory section | Completed | — | 20261203-124745 | Plan Phase 1 Step 1 executed. Changed file: scripts/agent/services/config_field_registry.py (11121 B -> 11824 B). Five entries appended at the end of the Memory section in plan field order, all hot_reloadable=True, rules RULE_MAPPING/RULE_INT/RULE_INT/RULE_FLOAT/RULE_INT; allow_empty=True only on the periods entry (fail-closed empty mapping). RULE_MAPPING added to the shared.config_field_types import and the five validator names to the config_validators import. |
| 2 | Extend the pinned Memory field set in `tests/agent/services/test_config_reload.py` (Plan row 19) | Completed | 20261203-140742 | 20261203-140742 | Executed through Plan row 19 (procedure 19), whose pinned set is this row's pinned contract: the five names are now in the expected set at tests/agent/services/test_config_reload.py:1091-1097. The case's registry-coverage assertion failed until procedure 20 added the accept rows; both modules pass together (284 tests), so the cross-row dependency recorded in this procedure's Test procedure is satisfied. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261203-124753 | Includes the parity gate for AC-01 Step 3 executed. Gates: ruff format and check pass; mypy primary scope Success (681 files); lint-imports 9 kept 0 broken; check_module_size OK; run_validation_gates.py Pass. Manifest: registry/manifests/config_ownership.yaml regenerated with  (the --type form is a domain, not a manifest name; see the Step 3b correction) and  reports no drift. Targeted pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py = 274 passed, 2 failed: test_memory_section_fields_are_classified_correctly (field set pinned by Plan row 19) and test_every_registry_entry_is_covered_by_the_table (parity row tables extended by Plan row 20). Failure log: the two failures are the assertions this row is designed to report and are resolved by rows 19 and 20, not by a change in this file. Note correction for the previous entry: the manifest commands in this note were lost to shell quoting. The commands actually run were uv run python tools/generate_reference_table.py --manifests and uv run python tools/generate_reference_table.py --check; the first wrote registry/manifests/config_ownership.yaml (five new field rows) and the second reported no drift. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker for the row's own content | — | — |
| 1 | `registry/manifests/config_ownership.yaml` is generated from this file and drift-checked as an unbound manifest, so the registry additions require the manifest to be regenerated in the same change set; that manifest is not a Plan target row | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no Unknown or Risk issue file is filed for this row | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (register the retention fields in `CONFIG_FIELD_REGISTRY` with the shared rule objects)
- **Source issue**: `issues/done/20261127-085933_amem005_episodic-retention-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-235450_amem005_episodic-retention-policy.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-102752
- **Related target files**: `scripts/agent/services/config_field_registry.py`
