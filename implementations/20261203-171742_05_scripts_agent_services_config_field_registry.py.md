## Goal

Register the new capacity section fields so the reload path validates them and the generated config-ownership manifest gains rows (REQ-003 registration through the registry).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/services/config_field_registry.py`. The manifest itself is Plan row 10.

## Assumptions
- Only the Agent-owned fields are registered: the three `[dedup]` keys stay outside the manifest scope (Plan Assumptions), so no dedup entry is added here.
- No new validator is expected; `scripts/agent/services/config_validators.py` supplies the field rules the entry reuses.

## Design decisions
- Each entry uses `section_path` `capacity` and the existing `field_type` rule object, so the registry and the validator reference the same rule (the registry's own contract).
- Threshold fields are hot-reloadable: a threshold change is an operational action, and the parity test compares startup build with `/reload`.

## Alternatives considered
- Hand-editing `registry/manifests/config_ownership.yaml` — rejected: the manifest is generated from this module.

## Implementation
### Target file
`scripts/agent/services/config_field_registry.py`
### Procedure
- Add one `ConfigFieldRegistry` entry per registered capacity field, with `section_path` `capacity`.
- Use the existing field rules from `scripts/agent/services/config_validators.py`; add a validator only if no rule matches the unit-suffixed integer fields.
### Method
- Append to `_CONFIG_ENTRIES`; `registry_for` and `validate_section_fields` need no change because they read the section path.
### Details
- The companion reload test enumerates registered sections by `section_path`, so the new section appears in its assertion only through this entry.

### Companion test files
- `tests/agent/services/test_config_reload.py`
  - Procedure: add the `capacity` section to the enumerated registered sections so the reload path validates the new fields.
  - Validation: `uv run pytest tests/agent/services/test_config_reload.py` reports the new case passing.
- `tests/agent/services/test_config_reload_parity.py`
  - Procedure: add the capacity fields to the parity table so startup build and `/reload` give the same accept or reject result.
  - Validation: `uv run pytest tests/agent/services/test_config_reload_parity.py` reports the new case passing.

## Compatibility considerations
- No existing entry is modified; the generated manifest gains rows only.

## Security considerations
- No new boundary; validation runs through the already-registered rule objects.

## Rollback considerations
- Revert the commit and regenerate the manifest.

## Validation plan
- `uv run pytest tests/agent/services/test_config_reload.py tests/agent/services/test_config_reload_parity.py`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- Every registered capacity field is classified in the registry, reaches the reload path, and appears in the generated manifest (AC-2).

## Out of Scope
- The configuration files, the manifest file, and the dedup keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Manifest is generated, not hand-edited |
| 2 | Add or update tests per Validation plan (companions `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`) | Pending | — | — | — |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | — |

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
- **Requirement ID**: `REQ-003` (thresholds registered through the field registry)
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `scripts/agent/services/config_field_registry.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`
