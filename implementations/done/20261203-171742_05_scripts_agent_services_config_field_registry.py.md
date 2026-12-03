## Goal

Register the new capacity section fields so the reload path validates them and the generated config-ownership manifest gains rows (REQ-003 registration through the registry).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/agent/services/config_field_registry.py`. The manifest itself is Plan row 10.
- Scope addition (class `scope`, approved by the maintainer on 20261203): `scripts/agent/services/config_validators.py`,
  `scripts/agent/config_dataclasses.py`, `scripts/agent/config_builders.py`,
  `scripts/agent/config_section_builders.py`, and `scripts/agent/services/config_reload.py`. The parity contract in
  `tests/agent/services/test_config_reload_parity.py:542` requires every hot-reloadable registry
  entry to appear as a parity row, and a parity row needs the section object on the typed Agent
  config plus the reload path's section set, so `capacity` has to become an Agent-owned section.
  The plan is archived (`plans/done/`), so `tools/amend_plan.py` refuses these rows; the approval is
  recorded here instead of in the plan.

## Assumptions
- Only the Agent-owned fields are registered: the three `[dedup]` keys stay outside the manifest scope (Plan Assumptions), so no dedup entry is added here.
- Correction to the plan claim: `scripts/agent/services/config_validators.py` has no rule that covers the
  severity-direction invariant, and `tests/agent/services/test_config_reload.py` requires a validator on
  every registry entry, so one validator is added there; it calls the shared rule rather than restating the
  comparison. `config_field_registry.py` remains the only place a field is classified.
- Correction found during execution: `config_section_reload.py:68-85` applies the declared rule to every
  registry field before comparing it with the live value, and `apply_field_rule` rejects `None` for the plain
  `RULE_INT`/`RULE_FLOAT`. A capacity threshold is unconfigured, so its live value is `None` (UNK-01), and the
  plain rules rejected the unchanged field. The registry therefore declares `RULE_OPTIONAL_INT` and
  `RULE_OPTIONAL_FLOAT`, added to `scripts/shared/config_field_types.py` (class `scope` addition, approved by
  the maintainer on 20261203) with `strict_optional_int` and `strict_optional_float`. Keeping the rule in the
  shared type module preserves the single owner of type decisions; the reload contract that a declared rule is
  always applied is unchanged.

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
  - Procedure: add the capacity fields to the parity table so startup build and `/reload` give the same accept
    or reject result. A cross-field rule cannot be one table row (a row names a single field), so the
    severity-direction case is a dedicated test class in the same file, which is what the module docstring
    reserves for a cross-field rule.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-03 | 2026-12-03 | 12 capacity entries registered with the optional numeric rules; capacity became an Agent-owned section field on AgentConfig (approved scope addition). |
| 2 | Add or update tests per Validation plan (companions `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`) | Completed | 2026-12-03 | 2026-12-03 | capacity rows added to the parity table plus a dedicated cross-field direction case; two capacity cases added to the reload test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-03 | 2026-12-03 | ruff, mypy, validation gates and both companion test files pass; config_ownership.yaml regenerated. |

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
