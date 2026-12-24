## Goal
- A wrong-typed `diagnostics.sensitive_fields` fails configuration loading.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `_build_diagnostics_config` in `scripts/agent/config_section_builders.py` builds an empty `frozenset` for any non-list value, by an explicit comment.
- Other keys reject a wrong type.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the silent fallback; the built-in `_SENSITIVE_FIELDS` still apply, so only the operator's additions are lost, not all redaction.
- An existing characterization test pins the fallback on purpose and must change.
- `config/agent.toml` does not set the key.

## Problem
`sensitive_fields = "token"` does not redact `token` as asked, without any message.

## Reason for Change
It contradicts the fail-closed handling of the other keys.

## Implementation Intent
Reject a non-list value and a non-string element; keep the absent-key result.

## Requirements
- `REQ-001`: A non-list value or a non-string element raises `ValueError` that names the key and not the value.
- `REQ-002`: An absent key still yields an empty set, so the built-in redaction list applies.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_section_builders.py` | Modify: raise on a wrong type. | A non-list silently drops the operator's fields. | REQ-001, REQ-002; AC-1, AC-2 | `_build_diagnostics_config` (checked in Step 2) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify: replace the lenient characterization case and add the rejection cases. | It pins the old behavior. | REQ-001, REQ-002; AC-1, AC-2 | `TestDiagnosticsSensitiveFieldsFallback` (checked in Step 2) | N/A: no test covers it | Verified |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Modify: state that a wrong type is rejected. | It documents the key. | REQ-001; AC-1 | `sensitive_fields` entry (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Parametrized tests cover string, table, integer, and a mixed list.
- `AC-2` (`REQ-002`): The absent-key test passes unchanged.

## Tests
- Rejection and absent-key cases.

## Documentation Impact
agent_08_04 states the rejection.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_section_builders.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_config_builders.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`_build_diagnostics_config` raises `ValueError` naming `diagnostics.sensitive_fields` and the received type, never the value. The characterization test that pins the lenient fallback is replaced.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`, `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/test_config_builders.py tests/agent/test_diagnostic_store.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: An operator file uses a single string → **Mitigation**: It fails at startup with the key name; `config/agent.toml` does not set the key.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130123 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121406_01_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121406_03_docs_23_agent_agent_08_04_configuration-mcp-approval-obs.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115028_cfgsens001_reject-wrong-sensitive-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120212
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/agent/config_section_builders.py`, `tests/agent/test_config_builders.py`, `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/config_section_builders.py` | 1 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/config_section_builders.py` | 1 | AC-1, AC-2 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_config_builders.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_config_builders.py` | 1 | AC-1, AC-2 | targeted tests | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121406 -->
