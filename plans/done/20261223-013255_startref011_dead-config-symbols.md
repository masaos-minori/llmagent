## Goal
- The agent config modules contain no constant, helper, or branch that has no production use, and behavior and error messages are unchanged.

## Priority
Low

## Scope
- **In-Scope**: Delete the unused symbols and branches named by the Issue, the tests that only cover them, and regenerate the API manifest and page.
- **Out-of-Scope**: Validation rules; `LLM_TEMPERATURE_MAX` in `services/config_validators.py`; the unrelated `_record` functions in other modules.
- **Dependencies**: The tool-config key Plan (startref001) and the builder-default refactor (startref010) edit other statements of the builder and dataclass modules.

## Background
`rules/coding.md` Deprecation policy applies the zero-caller rule.

## Problem
`config_dataclasses.py` defines an unused `LLM_TEMPERATURE_MAX` and an unread `_CANONICAL_SUB_CONFIG_CLASSES` whose comment claims a reader; `get_str_or_default` has no caller; `_REQUIRED_NOT_FALSE_KEYS` is empty; `_format_error_or_warning` always returns an error; the `_apply_*` functions and `_get_*_nonempty` getters are used only by tests; the builder docstring names a missing `_validate_dry_run_tools`.

## Reason for Change
The stale canonical list and the empty rule set read as active validation.

## Implementation Intent
Delete each symbol, replace `_record` with a direct `errors.append`, correct the docstrings, and regenerate the references.

## Requirements
- `REQ-001`: `config_dataclasses.py` no longer defines `LLM_TEMPERATURE_MAX` or `_CANONICAL_SUB_CONFIG_CLASSES`.
- `REQ-002`: `config_section_builders.py` no longer defines `get_str_or_default`, and its module docstring names only existing functions.
- `REQ-003`: `production_config_validator.py` no longer has `_REQUIRED_NOT_FALSE_KEYS`, its loop, `_record`, or `_format_error_or_warning`; every message is appended to `errors` with unchanged text and order.
- `REQ-004`: `typed_validators.py` no longer defines any `_apply_*` function or `_get_*_nonempty` getter, and its module docstring describes only the getters.
- `REQ-005`: The tests that only cover removed symbols are deleted.
- `REQ-006`: The generated API manifest and page list no removed symbol.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify: delete `LLM_TEMPERATURE_MAX` and `_CANONICAL_SUB_CONFIG_CLASSES` with its comment. | Neither has a reader. | `REQ-001` / `AC-1` | `scripts/agent/config_dataclasses.py` `LLM_TEMPERATURE_MAX = 2.0`, `_CANONICAL_SUB_CONFIG_CLASSES: frozenset`; `rg -w` finds no reader (checked in Step 2) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify: delete `get_str_or_default` and correct the module docstring. | No caller; the docstring names a missing function. | `REQ-002` / `AC-1` | `scripts/agent/config_section_builders.py` `def get_str_or_default(`, `_validate_dry_run_tools` in the docstring (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/production_config_validator.py` | Modify: delete the empty rule set, its loop, `_record`, and `_format_error_or_warning`, appending to `errors` directly. | The branches never run or never vary. | `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/production_config_validator.py` `_REQUIRED_NOT_FALSE_KEYS: tuple[str, ...] = ()`, `return [msg], []` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/typed_validators.py` | Modify: delete the `_apply_*` functions and `_get_*_nonempty` getters and rewrite the module docstring. | Used only by their tests. | `REQ-004` / `AC-1` | `scripts/agent/services/typed_validators.py` `def _apply_int(`, `def _get_list_nonempty(`; `rg -w` finds only tests outside this module (checked in Step 2) | `tests/agent/services/test_typed_validators.py` | Verified |
| `tests/agent/services/test_typed_validators.py` | Modify: delete `TestNonemptyGetters`, `TestNonemptyAppliers`, their imports and helper data, and the docstring clause about them. | They cover only removed helpers. | `REQ-005` / `AC-1`, `AC-3` | `tests/agent/services/test_typed_validators.py` `class TestNonemptyGetters`, `class TestNonemptyAppliers` (checked in Step 2) | itself | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate the manifest so the `get_str_or_default` entry is gone. | It mirrors the source symbols. | `REQ-006` / `AC-2` | `registry/manifests/agent_api.yaml` `name: get_str_or_default` (checked in Step 2) | `N/A: drift-checked by the generator` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate the generated block so the `get_str_or_default` row is gone. | It is rendered from the manifest. | `REQ-006` / `AC-2` | `docs/23_agent/agent_13_reference-api-generated.md` `get_str_or_default` row (checked in Step 2) | `N/A: generated` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/config_validators.py` | Owns the live `LLM_TEMPERATURE_MAX`, which stays. | `REQ-001` |
| `tools/generate_reference_table.py` | Regenerates the manifest and page. | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`): `rg -w` over `scripts/` and `tests/` finds no removed name, except `LLM_TEMPERATURE_MAX` in `services/config_validators.py` and `_record` definitions in other modules.
- `AC-2` (`REQ-006`): `uv run python tools/generate_reference_table.py --check --type agent` exits 0 and no `get_str_or_default` remains in the manifest or page.
- `AC-3` (`REQ-003`, `REQ-005`): Config builder, config dataclass, and typed validator tests pass with unchanged message assertions.

## Tests
- `REQ-001`, `REQ-002`, `REQ-004`: `rg` search and `mypy`.
- `REQ-003`: Existing production validation message assertions.
- `REQ-005`: Remaining typed validator tests.
- `REQ-006`: Generator drift check.

## Documentation Impact
Only the generated API page changes (`REQ-006`); no hand-written page names a removed symbol.

## Assumptions
- The overlaps with the startref001 and startref010 Plans on the config modules are compatible: they edit other statements.
- The `warnings` list of `ProductionConfigValidator.validate` stays because `ConfigValidationResult` carries it.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Low | 15 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/typed_validators.py` | Modify | Low | 1 | High (88% single author) | not applicable (rsynced) |
| `tests/agent/services/test_typed_validators.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low | 66 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 39 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: removes a public module function and touches seven files.
- Consumer scan (`rg -w` over `scripts`, `tools`, `tests`, `registry`, `docs`, `config`): every removed name has no consumer outside its own tests and the generated references.
- `_record` also names unrelated functions in other modules; only the validator method is removed.
- Predictable fallout check: every target shrinks; no pinned count or tool inventory changes; the generated `agent_api` block is a target row.

## Implementation steps
1. **Phase 1: Config modules**
   - [ ] Delete the two constants (`REQ-001`; `scripts/agent/config_dataclasses.py`).
   - [ ] Delete the wrapper and correct the docstring (`REQ-002`; `scripts/agent/config_section_builders.py`).
2. **Phase 2: Validators and tests**
   - [ ] Remove the empty rule set and inline the append (`REQ-003`; `scripts/agent/production_config_validator.py`).
   - [ ] Delete the appliers and nonempty getters (`REQ-004`; `scripts/agent/services/typed_validators.py`).
   - [ ] Delete their tests (`REQ-005`; `tests/agent/services/test_typed_validators.py`).
3. **Phase 3: Generated references**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and keep only the removal hunks (`REQ-006`; `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-005`; `tests/agent/services/test_typed_validators.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/production_config_validator.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Config modules | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py` | All pass | Pass (297 passed) |
| Generated references | Drift | `uv run python tools/generate_reference_table.py --check --type agent` | No drift | Not run on host: run at implementation; hand off to the implementer |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A caller appears before implementation. → **Mitigation**: Re-run the `rg -w` search first and stop if a production caller exists.
- **Risk**: Regeneration pulls in drift from parallel work. → **Mitigation**: Keep only the hunks for the removed symbol and report any other drift.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove symbols from the dataclass and builder modules | Completed | — | 20261223-131042 |  |
| 2 | Simplify the validator and typed helpers | Completed | — | 20261223-131042 |  |
| 3 | Regenerate manifest and page | Completed | — | 20261223-131042 |  |
| 4 | Validate and hand off | Completed | — | 20261223-131042 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-123902_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-123902_02_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-123902_03_scripts_agent_production_config_validator.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261223-123902_04_scripts_agent_services_typed_validators.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-123902_06_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |
| implementations/20261223-123902_07_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002431_startref011_dead-config-symbols.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013255
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/production_config_validator.py`, `scripts/agent/services/typed_validators.py`, `tests/agent/services/test_typed_validators.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; Constraints | `scripts/agent/config_dataclasses.py` | 1 | AC-1 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Problem | `scripts/agent/config_section_builders.py` | 1 | AC-1 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Problem; Constraints | `scripts/agent/production_config_validator.py` | 2, 4 | AC-1, AC-3 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Problem | `scripts/agent/services/typed_validators.py` | 2 | AC-1 | `tests/agent/services/test_typed_validators.py` | Confirmed by repository evidence |
| REQ-005 | Implementation Intent | `tests/agent/services/test_typed_validators.py` | 2, 4 | AC-1, AC-3 | `tests/agent/services/test_typed_validators.py` | Explicit in issue |
| REQ-006 | Acceptance Criteria; Documentation Impact | `registry/manifests/agent_api.yaml` | 3 | AC-2 | Drift check | Explicit in issue |
| REQ-006 | Acceptance Criteria; Documentation Impact | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-2 | Drift check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-123902 -->
