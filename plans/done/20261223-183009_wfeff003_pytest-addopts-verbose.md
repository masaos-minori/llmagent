## Goal
- A default pytest run no longer prints one line per test.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: Marker selection, `-n` usage, the CI command, `-v` in debugging commands.
- **Dependencies**: N/A: none.

## Background
CI passes `-v` explicitly. Failure readers use the short summary lines or JUnit XML.

## Problem
`addopts` holds `-v`, which a later `-q` only cancels by one level.

## Reason for Change
Passing output costs tokens and reading time.

## Implementation Intent
Remove `-v` from `addopts` and make the documented commands quiet.

## Requirements
- `REQ-001`: `addopts` is `--tb=short`.
- `REQ-002`: The documented routine commands use `-q` or no verbosity flag.
- `REQ-003`: Failure summaries and the baseline comparison still work.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `pyproject.toml` | Modify `addopts`. | It forces verbose output. | REQ-001, REQ-003; AC-1, AC-3 | `pyproject.toml` `[tool.pytest.ini_options]` `addopts` (checked in Step 3) | `tests/tools/` | Verified |
| `rules/toolchain.md` | Modify the two `-v` commands of section 6. | They restore verbose output. | REQ-002; AC-2 | `rules/toolchain.md` targeted and boundary-test commands (checked in Step 3) | N/A: instruction file | Verified |
| `skills/python-test-and-fix/workflow.md` | Modify the `-v` flags of the flaky and replay commands. | They are routine AI-facing commands. | REQ-002; AC-2 | `skills/python-test-and-fix/workflow.md` `--randomly-seed` command block (checked in Step 3) | N/A: instruction file | Verified |
| `skills/test-audit/workflow.md` | Modify the documented serial full run. | It prints every test of the suite. | REQ-002; AC-2 | `skills/test-audit/workflow.md` `coverage run -m pytest -v` (checked in Step 3) | N/A: instruction file | Verified |
| `tools/check_ci_results.py` | Modify the comment above `_FAILED_RE`. | It names the old `addopts`. | REQ-003; AC-3 | `tools/check_ci_results.py` `_FAILED_RE` comment (checked in Step 3) | `tests/tools/` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `issues/done/20261223-174402_wfeff003_pytest-addopts-verbose.md` | Verified source requirement and decisions. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A full run prints progress lines and a summary, not one line per test.
- `AC-2` (`REQ-002`): The three instruction files hold no routine `pytest ... -v` command.
- `AC-3` (`REQ-003`): `summarize_pytest_failures.py` and `compare_test_baseline.py` each process one run of the new output.

## Tests
- `REQ-001`: `uv run pytest tests/tools -n logical` passes and prints no per-test lines.
- `REQ-003`: run a deliberately failing temporary test outside the repository tree through both tools.

## Documentation Impact
N/A: no `docs/` file changes; instruction and inventory files that change are target rows.

## Assumptions
- Timings are from this host on 2026-12-23 and serve as comparison values, not limits for other hosts.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: the Issue's open questions are resolved in its Verification Results. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `pyproject.toml` | Modify | Medium | 6 | High (95% single author) | not applicable (not rsynced) |
| `rules/toolchain.md` | Modify | Low | 15 | High (98% single author) | not applicable (not rsynced) |
| `skills/python-test-and-fix/workflow.md` | Modify | Low | 4 | High (94% single author) | not applicable (not rsynced) |
| `skills/test-audit/workflow.md` | Modify | Low | 0 | High (94% single author) | not applicable (not rsynced) |
| `tools/check_ci_results.py` | Modify | Low | 1 | High (100% single author) | not applicable (not rsynced) |

## Design
Every consumer was checked: `check_procedure_mutations.py` and the two tools above read `FAILED`/`ERROR` summary lines or JUnit XML, `.github/run_cited_adr_tests.py` reads `-rs` summary lines, and other callers use the exit code. Assertion diffs are truncated more without `-v`; the debugging skill keeps `-v` for that.

## Implementation steps
1. **Phase 1: Change `addopts`**
   - [ ] Change `addopts` (REQ-001, REQ-003; `pyproject.toml`)
2. **Phase 2: Update the commands and the comment**
   - [ ] Update the commands and the comment (REQ-002, REQ-003; `rules/toolchain.md`, `skills/python-test-and-fix/workflow.md`, `skills/test-audit/workflow.md`, `tools/check_ci_results.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `pyproject.toml` | Unit | `uv run pytest tests/tools -n logical` | pass | `rg -n 'addopts' pyproject.toml` shows `-v --tb=short` |
| all targets | Static | `uv run python tools/run_validation_gates.py` | pass | Not run on host: recorded at implementation |

Coverage baseline: N/A: no scripts/ Python target.

## Risks
- **Risk**: An unchecked consumer reads per-test `PASSED` lines. → **Mitigation**: search `tools/` and `.github/` for `PASSED` before the change; likelihood low.
- **Risk**: A failure is harder to read. → **Mitigation**: rerun the failing node with `-v`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change `addopts` | Completed | — | 20261223-190713 |  |
| 2 | Update the commands and the comment | Completed | — | 20261223-190713 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-185615_01_pyproject.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-185615_02_rules_toolchain.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185615_03_skills_python-test-and-fix_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185615_04_skills_test-audit_workflow.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-185615_05_tools_check_ci_results.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-174402_wfeff003_pytest-addopts-verbose.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-183009
- **Evidence revision**: a76b9a9883723d84d634c8e42a3e492f8d0a9ada
- **Related target files**: `pyproject.toml`, `rules/toolchain.md`, `skills/python-test-and-fix/workflow.md`, `skills/test-audit/workflow.md`, `tools/check_ci_results.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `pyproject.toml` | 1 | AC-1, AC-3 | `tests/tools/` | Confirmed by repository evidence |
| REQ-003 | Constraints | `pyproject.toml` | 1 | AC-1, AC-3 | `tests/tools/` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `rules/toolchain.md` | 2 | AC-2 | rg over the three files | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `skills/python-test-and-fix/workflow.md` | 2 | AC-2 | rg over the three files | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `skills/test-audit/workflow.md` | 2 | AC-2 | rg over the three files | Confirmed by repository evidence |
| REQ-003 | Constraints | `tools/check_ci_results.py` | 2 | AC-3 | `tests/tools/` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-185615 -->
