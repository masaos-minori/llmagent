## Goal

- Satisfy REQ-008: move the `@pytest.mark.repo_scan` decorator at
  `tests/tools/test_check_skill_size.py:189`, which gates the private helper
  `_headroom` (def at `:190`) and no collected test, onto
  `test_live_repository_passes_with_the_recorded_baseline` (def at `:287`), the
  live-scan def the module docstring at `:5-6` already names as the module's one
  `repo_scan` test.

## Scope
**Release unit**: marker-boundary set

## Assumptions

- The defect is placement, not intent: the docstring records the live check as a
  `repo_scan` test, and the decorator as written implements neither the marker nor
  the docstring, so the fix is relocation and the docstring stays unchanged.
- The def the decorator moves onto is itself a boundary-clause (b) live read —
  `assert cs.main([]) == 0` at `:288` passes no root, so the checker resolves the
  live repository — so the boundary requires marking it and no module-level
  exception is needed.

## Design decisions

- The decorator sits on the collected def, never on a helper: a decorator on a
  private function is a defect under the placement rule (AC-3's AST pass fails it).

## Alternatives considered

N/A: the Plan fixes the change as a relocation (REQ-008); no alternative was scoped.

## Implementation
### Target file
`tests/tools/test_check_skill_size.py`

### Procedure
1. Delete the `@pytest.mark.repo_scan` line at `tests/tools/test_check_skill_size.py:189`
   (the decorator above `def _headroom` at `:190`).
2. Add `@pytest.mark.repo_scan` directly above
   `def test_live_repository_passes_with_the_recorded_baseline` at `:287`.
3. Make no other edit: the module docstring at `:5-6` and the `_headroom` helper
   text stay unchanged.

### Method
Line relocation; the module's selection split (1 marked, 26 unmarked) is the evidence.

### Details
- The module collects 27 tests today and contributes 0 to the marked selection while
  its only decorator line gates no def; after the move it contributes exactly 1.
- `import pytest` already exists in the module, so the move needs no import edit.

## Compatibility considerations
- The relocated test leaves the documented filtered run (27 to 26 unmarked tests in
  the module) and joins `-m repo_scan`; CI still runs it unfiltered.

## Security considerations
N/A: decorator placement only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_skill_size.py -m repo_scan --collect-only -q`
  reports 1 test collected — `test_live_repository_passes_with_the_recorded_baseline`
  — and 26 deselected (AC-4).
- `uv run pytest tests/tools/test_check_skill_size.py -m "not repo_scan" -q` passes
  26 tests.
- `rg -c "^\s*@pytest\.mark\.repo_scan" tests/tools/test_check_skill_size.py`
  reports 1, and `_headroom` carries no decorator.

## Completion criteria
- The decorator gates the live-scan def and no helper (AC-3, AC-4); the module's
  marked/unmarked split is 1/26; the docstring is unedited.

## Out of Scope
- Editing the module docstring, the `_headroom` helper, or any other def's marker
  state; the size-gate behavior of the checker itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Move the decorator per Implementation > Procedure | Completed | 20261225-120725 | 20261225-120928 | Files: tests/tools/test_check_skill_size.py Decorator moved from _headroom helper (:189) to test_live_repository_passes_with_the_recorded_baseline; diff = 1 line removed + 1 line added |
| 2 | Run the AC-4 collect and split checks | Completed | 20261225-120928 | 20261225-120928 | Module 27 passed; collect split 1/27 (1 marked, 26 unmarked) per Validation plan; ruff clean |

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
- **Requirement ID**: REQ-008
- **Source issue**: issues/20261224-111432_taudit001_repo-scan-marker-normalization.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-154209_taudit001_repo-scan-marker-normalization.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-112050
- **Related target files**: `tests/tools/test_check_skill_size.py`
