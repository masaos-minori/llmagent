## Goal
- A failing characterization test stays report-only as approved, and is visible on the CI run.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: issue cicover001 is implemented first (same file `rules/toolchain.md`).

## Background
- `.github/workflows/ci.yml` runs pytest with `continue-on-error: true`.
- `tools/check_test_taxonomy.py --junit-xml` fails on contract and unclassified failures; characterization failures are report-only, as `rules/toolchain.md` documents.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Confirmed the CI behavior.
- Refuted the recommendation to block: `rules/toolchain.md` records the report-only policy as a governance approval of 2026-11-27, so rule and CI already agree and blocking would reverse an approval.
- An empty, missing, or unreadable JUnit file makes the report step exit 2, so a crashed run does not pass.

## Problem
A functional regression covered only by a characterization test reaches the main branch with a green run.

## Reason for Change
The policy is approved and documented; the gap is that a failure is easy to miss.

## Implementation Intent
Keep the approved policy and raise each characterization failure as a workflow warning.

## Requirements
- `REQ-001`: A characterization failure produces a warning annotation and does not change the exit code.
- `REQ-002`: `rules/toolchain.md` states the behavior.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_test_taxonomy.py` | Modify: emit the annotations. | Failures are only in the log. | REQ-001; AC-1 | `render_report` (checked in Step 2) | `tests/tools/test_check_test_taxonomy.py` | Verified |
| `tests/tools/test_check_test_taxonomy.py` | Modify: add the annotation cases. | New behavior. | REQ-001; AC-1 | report-mode tests (checked in Step 2) | N/A: no test covers it | Verified |
| `rules/toolchain.md` | Modify: describe the warning. | It owns the policy. | REQ-002; AC-2 | `characterization failure is report-only` (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Tests cover the annotation with and without the variable, and the unchanged exit code.
- `AC-2` (`REQ-002`): The rule text matches.

## Tests
- Annotation and exit code cases.

## Documentation Impact
rules/toolchain.md.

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
| `tools/check_test_taxonomy.py` | Modify | Low | N/A | N/A | not applicable |
| `tests/tools/test_check_test_taxonomy.py` | Modify | Low | N/A | N/A | rsynced |
| `rules/toolchain.md` | Modify | Low | N/A | N/A | not applicable |

## Design
In report mode, when `GITHUB_ACTIONS` is set, `tools/check_test_taxonomy.py` prints one `::warning::` line per module with characterization failures. The exit code is unchanged. `rules/toolchain.md` records that the warning is the intended signal.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`, `rules/toolchain.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/tools/test_check_test_taxonomy.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: Warnings are ignored → **Mitigation**: Blocking remains an owner decision that would amend the approved policy.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130350 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121659_01_tools_check_test_taxonomy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-121659_03_rules_toolchain.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115025_cichar001_gate-characterization-test-failures.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120309
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `tools/check_test_taxonomy.py`, `tests/tools/test_check_test_taxonomy.py`, `rules/toolchain.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/check_test_taxonomy.py` | 1 | AC-1 | `tests/tools/test_check_test_taxonomy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/tools/test_check_test_taxonomy.py` | 1 | AC-1 | targeted tests | Confirmed by repository evidence |
| REQ-002 | Required Changes | `rules/toolchain.md` | 1 | AC-2 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121659 -->
