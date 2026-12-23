## Goal
- The config dataclasses are the only source of section defaults, and every built value stays identical for the same input.

## Priority
Low

## Scope
- **In-Scope**: Pass to each model only the configured keys, in the section builders and in `_assemble_agent_config`; characterization and agreement tests.
- **Out-of-Scope**: Changing any default or built value; the dataclass definitions; budget derivation and rejection rules.
- **Dependencies**: Follows the two other config builder Plans (startref001, then startref011).
  - **Depends on**: plans/20261223-013213_startref001_tool-config-dropped-keys.md | phase all | the two missing keys must be read first, and its builder/field agreement test is rewritten here
  - **Depends on**: plans/20261223-013255_startref011_dead-config-symbols.md | phase all | same builder module; the dead wrapper and docstring entries are removed first

## Background
`config_section_builders.py` reads keys; `config_dataclasses.py` declares the fields with defaults.

## Problem
The builders repeat the dataclass defaults as literal fallbacks, including the retention table and default lists. One already differs: an absent `diagnostics.sensitive_fields` builds an empty set although the dataclass declares two entries.

## Reason for Change
Every new or changed default needs two edits, and a missed edit is silent.

## Implementation Intent
One helper reads each configured key with its typed getter and returns only the values that are set; the model supplies every other default.

## Requirements
- `REQ-001`: A test pins the values built from a minimal mapping, for absent keys and for empty strings, before the builders change.
- `REQ-002`: One helper takes a mapping of key to typed getter and returns the keys whose getter result is neither `None` nor an empty string; the getter still runs, so a wrong-typed value or an empty string for a non-string field is rejected as today.
- `REQ-003`: The section builders, `_build_source_entry`, and `_assemble_agent_config` pass no literal or constant equal to a dataclass field default (derived budget values excepted); `_get_or_default` is removed once unused.
- `REQ-004`: An absent or non-list `diagnostics.sensitive_fields` still builds an empty set, passed explicitly.
- `REQ-005`: The builder/field agreement test reads the key mappings and the explicit keywords and still fails for an unread field.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_config_builders.py` | Add the characterization test, then replace the `_get_or_default` cases with cases for the new helper and adapt the agreement test. | Current values must be pinned before the refactor. | `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3` | `tests/agent/test_config_builders.py` imports `_get_or_default` and `test_get_or_default_treats_empty_string_as_unset` (checked in Step 2) | itself | Verified |
| `scripts/agent/config_section_builders.py` | Add the helper and per-model key mappings, and remove the literal fallbacks and the then-unused imports and `_get_or_default`. | The defaults are duplicated. | `REQ-002`, `REQ-003`, `REQ-004` / `AC-1`, `AC-2` | `scripts/agent/config_section_builders.py` `def _build_llm_config(` passes `30.0`, `_build_memory_config` repeats the retention table (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_builders.py` | Remove the literal fallbacks in `_assemble_agent_config` by passing only configured keys. | It repeats `AgentConfig` and `ObservabilityConfig` defaults. | `REQ-003` / `AC-1`, `AC-2` | `scripts/agent/config_builders.py` `"approval_grant_ttl_seconds", _get_float, 300.0`, `"llm-agent"` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/config_dataclasses.py` | The remaining single source of defaults; not modified, although the Issue lists it. | `REQ-003` |
| `scripts/agent/services/typed_validators.py` | Getter rejection behavior the helper must keep. | `REQ-002` |
| `scripts/agent/diagnostic_store.py` | Unions hardcoded sensitive fields with the configured set. | `REQ-004` |
| `scripts/agent/services/config_outcome_classification.py` | Compares `diagnostics.sensitive_fields` on reload. | `REQ-004` |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`, `REQ-004`): The characterization test passes before and after the change, for absent keys and empty strings, including an empty `sensitive_fields` when absent.
- `AC-2` (`REQ-003`): Review and search show no default literal equal to a dataclass default in the builders or `_assemble_agent_config`.
- `AC-3` (`REQ-002`, `REQ-005`): Wrong-typed values are rejected as before, and the agreement test passes and fails when a key is removed from a mapping.

## Tests
- `REQ-001`: Characterization test captured from the unchanged builders as literal expected values.
- `REQ-002`: Helper cases for absent, empty string, empty list (kept), zero, and `False`.
- `REQ-005`: Agreement test over the key mappings.

## Documentation Impact
N/A: internal refactor with no behavior change; the removed helpers are private and do not appear in the generated references.

## Assumptions
- The builder is the only construction path that depends on the literal fallbacks; `agent_config_payload()` renders every field and is unaffected.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_config_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: three files; only private helpers change.

### Owner decision: `diagnostics.sensitive_fields`
- The Issue marks whether to keep the empty built value `Needs confirmation`. The owner's written instruction (`memo-issue.md`) is: "オーナーに確認が必要な事項があれば、事項を詳細に検討し、推奨案ですすめてください。" (examine such items in detail and proceed with the recommended option). The choice below is adopted under that instruction; it is not an individually given approval.
- Option A (chosen): keep the empty set by passing it explicitly. It meets the Issue constraint that built values stay identical, and redaction is unaffected because `DiagnosticStore` unions hardcoded defaults.
- Option B: let the dataclass default apply. Rejected: it changes a built value and the reload comparison of that field inside a refactor; a later change can do it on its own evidence.

### Implementation notes
- Keep `_get_str_or_default` for `path` (no dataclass default) and the `allowed_root` check.
- Keep key mappings as module constants so the agreement test can read them.
- Predictable fallout check: both source files shrink; no inventory or generated block changes.

## Implementation steps
1. **Phase 1: Characterization**
   - [ ] Add the characterization test and run it on the unchanged builders (`REQ-001`; `tests/agent/test_config_builders.py`).
2. **Phase 2: Builders**
   - [ ] Replace the helper tests and adapt the agreement test (`REQ-002`, `REQ-005`; `tests/agent/test_config_builders.py`).
   - [ ] Add the helper and remove the literal fallbacks (`REQ-002`, `REQ-003`, `REQ-004`; `scripts/agent/config_section_builders.py`).
   - [ ] Remove the fallbacks in the assembly function (`REQ-003`; `scripts/agent/config_builders.py`).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run the Validation plan commands (`REQ-001`; `tests/agent/test_config_builders.py`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/config_builders.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Config builders | Unit | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_config_dataclasses.py tests/agent/services` | All pass | Pass (builder, dataclass, and typed validator modules: 297 passed) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: An empty string for a list or number field starts being silently ignored. → **Mitigation**: The helper calls the getter before filtering, so it is rejected as today; a case covers it.
- **Risk**: The helper drops a configured `0`, `False`, or empty list. → **Mitigation**: Filter only `None` and the empty string; cases cover each.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin current built values | Completed | — | 20261223-131113 |  |
| 2 | Remove duplicated defaults | Completed | — | 20261223-131113 |  |
| 3 | Validate and hand off | Completed | — | 20261223-131113 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-123942_01_tests_agent_test_config_builders.py.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261223-123942_02_scripts_agent_config_section_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-123942_03_scripts_agent_config_builders.py.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-002430_startref010_builder-default-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-013349
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/agent/test_config_builders.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/config_builders.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Testing Expectations; Acceptance Criteria | `tests/agent/test_config_builders.py` | 1, 2, 3 | AC-1, AC-3 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-002 | Required Changes; Constraints | `tests/agent/test_config_builders.py` | 1, 2, 3 | AC-1, AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-005 | Dependencies | `tests/agent/test_config_builders.py` | 1, 2, 3 | AC-1, AC-3 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-002 | Required Changes; Constraints | `scripts/agent/config_section_builders.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes; Acceptance Criteria | `scripts/agent/config_section_builders.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Constraints; Unresolved Questions | `scripts/agent/config_section_builders.py` | 2 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; Acceptance Criteria | `scripts/agent/config_builders.py` | 2, 3 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-123942 -->
