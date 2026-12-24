## Goal
- Count cited repository-root files in the evidence freshness check.

## Priority
High

## Scope
- **In-Scope**: The path rule of `cited_paths` and `cited_ranges`, the tool docstring, and tests.
- **Out-of-Scope**: Other tools' path patterns; re-recording existing documents.
- **Dependencies**: N/A: none

## Background
Found while implementing wfpath001.

## Problem
`_PATH_RE` requires a slash, so a cited root file such as `pyproject.toml` or `.importlinter` is never compared and `check` can exit 0 although it changed.

## Reason for Change
Exit 0 means a claim is not re-verified.

## Implementation Intent
Also treat a backticked token as a path when it equals the name of a file at the repository root.

## Requirements
- `REQ-001`: A cited root file that changed, or was deleted, since the revision is reported.
- `REQ-002`: A backticked token that names no root file is not counted, and paths with a slash are treated as before.
- `REQ-003`: `check` and `record` apply the same rule.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/check_evidence_freshness.py` | Modify the path rule and the docstring. | Root files are skipped. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2 | `tools/check_evidence_freshness.py` `_PATH_RE` requires at least one slash (checked in Step 3) | `tests/tools/test_check_evidence_freshness.py` | Verified |
| `tests/tools/test_check_evidence_freshness.py` | Add root-file tests. | Regression coverage. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2, AC-3 | `tests/tools/test_check_evidence_freshness.py` `test_only_repository_paths_are_cited` covers no root file (checked in Step 3) | itself | Verified |

### Direct route details
- `tools/check_evidence_freshness.py`: location: `cited_paths`, `cited_ranges`, `main`, module docstring; method: add a root-file name set and accept those tokens; validation: `uv run pytest tests/tools/test_check_evidence_freshness.py`
- `tests/tools/test_check_evidence_freshness.py`: location: after `test_only_repository_paths_are_cited`; method: add tests for changed, deleted, dot-leading, ignored and non-file tokens; validation: `uv run pytest tests/tools/test_check_evidence_freshness.py`

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_validation_gate_defs.py` | Invokes the tool. | REQ-003 |

## Acceptance Criteria
- `AC-1` (`REQ-001`, `REQ-003`): a later commit to, or deletion of, a cited root file is reported as changed, and `record` refuses while it is uncommitted.
- `AC-2` (`REQ-002`): a backticked word or ignored file that is no root file is not counted.
- `AC-3` (`REQ-001`, `REQ-002`, `REQ-003`): `uv run pytest tests/tools/test_check_evidence_freshness.py` passes.

## Tests
Unit tests over a temporary git repository (REQ-001, REQ-002, REQ-003).

## Documentation Impact
`tools/check_evidence_freshness.py` docstring: which paths are cited (REQ-001).

## Assumptions
- A root file name in backticks refers to that file.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_evidence_freshness.py` | Modify | Low | N/A | N/A | not applicable (not rsynced) |
| `tests/tools/test_check_evidence_freshness.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
A root file name is one listed by `git ls-files --cached --others --exclude-standard` without a slash, or a blob at the root of the revision (`git ls-tree`), so a deleted file still counts. Ignored files stay excluded, because `git status` cannot report them. `check` uses the recorded revision and `record` uses `HEAD`. `cited_paths` and `cited_ranges` take the set as an optional argument. Fallout check: module size not affected (about 12 KB); skill size not affected; pinned counts not affected; no tool added or removed.

## Implementation steps
1. **Phase 1: Implement with tests**
   - [ ] Add failing tests, then the root-file rule and the docstring (REQ-001, REQ-002, REQ-003; `tools/check_evidence_freshness.py`, `tests/tools/test_check_evidence_freshness.py`).
2. **Phase 2: Verify**
   - [ ] Run the tests, lint, types, and gates, and compare the check output of the open work items (REQ-001, REQ-002; `tools/check_evidence_freshness.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_evidence_freshness.py` | Unit | `uv run pytest tests/tools/test_check_evidence_freshness.py` | Pass | see Step 3 run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | No gates selected on a clean tree |

## Risks
- **Risk**: An example mention of a root name makes a document report it → **Mitigation**: It is re-verified once, which is the safe direction; compare the open work items before and after.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Implement with tests | Completed | 20261224-172134 | 20261224-172810 | Files: tools/check_evidence_freshness.py, tests/tools/test_check_evidence_freshness.py |
| 2 | Verify | Completed | — | 20261224-172810 | tool tests, ruff, mypy, gates, full suite passed; open work items now also report changed root files |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|---|---|---|---|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---|---|---|---|---|---|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-171400_wfeff005_freshness-root-file-citations.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-172114
- **Evidence revision**: 038d11920733f1041c242d787074e5c6db4085fc
- **Related target files**: `tools/check_evidence_freshness.py`, `tests/tools/test_check_evidence_freshness.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tools/check_evidence_freshness.py` | 1, 2 | AC-1, AC-2 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tools/check_evidence_freshness.py` | 1, 2 | AC-1, AC-2 | `tests/tools/test_check_evidence_freshness.py` | Explicit in issue |
| REQ-003 | Required Changes | `tools/check_evidence_freshness.py` | 1, 2 | AC-1, AC-2 | `tests/tools/test_check_evidence_freshness.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_evidence_freshness.py` | Confirmed by repository evidence |
| REQ-002 | Constraints | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_evidence_freshness.py` | Explicit in issue |
| REQ-003 | Required Changes | `tests/tools/test_check_evidence_freshness.py` | 1 | AC-1, AC-2, AC-3 | `tests/tools/test_check_evidence_freshness.py` | Explicit in issue |
