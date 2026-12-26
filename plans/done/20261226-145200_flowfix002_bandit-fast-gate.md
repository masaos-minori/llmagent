## Goal
- The default validation run executes `bandit` when a Python file under `scripts/` changed, so a finding that fails the CI Security scan fails locally first.

## Priority
High

## Scope
- **In-Scope**: Fast-mode selection of the existing `bandit` gate, its tests, and the descriptions of fast mode.
- **Out-of-Scope**: Existing suppressions; the CI workflow; tests in fast mode; `mypy` and `lint-imports` in fast mode.
- **Dependencies**: N/A: none

## Background
The `bandit` gate is a full-mode toolchain gate, while the commit workflow runs the default fast mode. The CI `lint` job runs `uv run bandit -r scripts/ -ll`.

## Problem
The pre-commit validation does not run a scan that a required CI check runs.

## Reason for Change
On 2026-12-26 the CI Security scan on `master` failed with B608 findings that the local run had not reported.

## Implementation Intent
Keep one gate definition and let fast mode select a toolchain gate that declares fast mode and matching path patterns.

## Requirements
- `REQ-001`: Fast mode selects `bandit` when a changed path is a Python file under `scripts/` at any depth, and only then.
- `REQ-002`: Full mode selects the same gates as before, and no other toolchain gate enters fast mode.
- `REQ-003`: The descriptions of fast mode name this exception.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_validation_gate_toolchain.py` | Modify the `bandit` gate: fast mode and the `scripts/**/*.py` pattern. | The gate is full-mode only. | REQ-001 / AC-1, AC-2 | `name="bandit"` with `mode=MODE_FULL` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/run_validation_gates.py` | Modify `select_gates` and the module docstring to select such a toolchain gate in fast mode. | Fast mode never selects a toolchain gate. | REQ-001, REQ-002 / AC-1, AC-2, AC-3 | `select_gates`: `elif mode == MODE_FULL` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/_validation_gate_defs.py` | Modify the comment above `MODE_FAST`. | It says fast mode runs only the routing selection. | REQ-003 / AC-4 | Comment `fast mode runs only the routing selection` (checked in Step 3) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tests/tools/test_run_validation_gates.py` | Modify the fast-mode tests and add selection tests. | Two tests assert that fast mode holds no toolchain gate. | REQ-001, REQ-002 / AC-1, AC-2, AC-3 | `test_selection_scripts_fast_excludes_toolchain`, `test_modes_full_adds_toolchain_sequence` (checked in Step 3) | itself | Verified |
| `rules/toolchain.md` | Modify the description of the gate runner and of the security scan. | It states fast mode as the default without the exception. | REQ-003 / AC-4 | Paragraph `fast mode by default`; 15666 B of 20480 B (checked in Step 3) | N/A: documentation or data | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify the two `run_validation_gates.py` rows. | They map full mode to the toolchain sequence and fast mode to routing checkers only. | REQ-003 / AC-4 | Rows `run_validation_gates.py` naming `(fast mode)` (checked in Step 3) | N/A: documentation or data | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `.github/workflows/ci.yml` | The `lint` job command the gate mirrors. | REQ-001 |
| `tools/_validation_gate_coverage.py` | Adapts the selected gates by name. | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A fast run for a diff holding a new B608 finding under `scripts/` reports `bandit` as `Fail`.
- `AC-2` (`REQ-001`): A fast selection for a diff without `scripts/` Python files does not hold `bandit`.
- `AC-3` (`REQ-002`): The full selection is unchanged, and `bandit` is the only toolchain gate in a fast selection.
- `AC-4` (`REQ-003`): `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`, and the comments of both modules state the exception.

## Tests
- Fast selection holds `bandit` for `scripts/x.py` and for `scripts/pkg/x.py` (REQ-001).
- Fast selection omits `bandit` for `docs/`, `tools/`, and a non-Python file under `scripts/` (REQ-001).
- `bandit` is the only toolchain gate in a fast selection, and the full selection holds every toolchain gate (REQ-002).

## Documentation Impact
No `docs/*.md` change. `rules/toolchain.md` and `tools/TOOL_DESCRIPTIONS.md` state which gates fast mode runs (REQ-003).

## Assumptions
- The gate passes `-c pyproject.toml` and CI does not; `pyproject.toml` holds no bandit section (only the `bandit[toml]` dependency), so both use the same options.
- A diff that only deletes a `scripts/` Python file may also run `bandit`, which scans the whole tree; this is accepted.
- Overlaps with other frozen Plans are compatible: tmaudit001 to tmagent005 change only the `mypy` gate and section 2 of the toolchain rules; planclose001, taxyrule001, impcyc001, and procmut001 change other tools' rows of the tool descriptions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether another hook already covers `mypy` and `lint-imports` before a commit. | Not checked. | Outside this Plan; file separately if a gap shows. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_validation_gate_toolchain.py` | Modify | Low | 3 | High (100% single author) | not applicable (not deployed) |
| `tools/run_validation_gates.py` | Modify | Medium | 11 | High (100% single author) | not applicable (not deployed) |
| `tools/_validation_gate_defs.py` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low | 11 | High (100% single author) | not applicable (not deployed) |
| `rules/toolchain.md` | Modify | Low | 25 | High (99% single author) | not applicable (not deployed) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low | 147 | High (100% single author) | not applicable (not deployed) |

## Design
Task path B (six target files and a change of the tool's default behavior).

The patterns are `scripts/*.py` and `scripts/**/*.py`: the matcher of `select_gates` requires a slash after `**`, so the second pattern alone misses a file directly under `scripts/`.

`select_gates` selects a toolchain gate in fast mode when the gate declares `mode=MODE_FAST` and one of its patterns matches. The gate keeps `source=SOURCE_TOOLCHAIN`, so full mode and the `rules/tool-gates.md` drift check are unaffected. A second routing gate with the same command was rejected: it would define the command twice.

Consumer scan (`tools/scan_change_consumers.py`): `select_gates` and `TOOLCHAIN_GATES` are used by `tools/run_validation_gates.py` and `tests/tools/test_run_validation_gates.py`; `tools/check_procedures.py` runs the tool in its default mode and needs no change, it gets the added gate.

Fallout check: module sizes stay under the gate (`check_module_size.py` for `tools/` reports no violation); no tool is added or removed; no pinned count of fast-mode gates was found beyond the two tests in the target table. The default run grows by the scan time, 31 s wall clock on the development host.

## Implementation steps
1. **Phase 1: Selection and tests**
   - [ ] Set the gate's fast mode and pattern (REQ-001; `tools/_validation_gate_toolchain.py`)
   - [ ] Change `select_gates` and the docstring (REQ-001, REQ-002; `tools/run_validation_gates.py`)
   - [ ] Reword the mode comment (REQ-003; `tools/_validation_gate_defs.py`)
   - [ ] Update the two tests and add the selection tests (REQ-001, REQ-002; `tests/tools/test_run_validation_gates.py`)
2. **Phase 2: Descriptions**
   - [ ] State the exception (REQ-003; `rules/toolchain.md`)
   - [ ] Update the two tool rows (REQ-003; `tools/TOOL_DESCRIPTIONS.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| gate selection | Unit | `uv run pytest tests/tools/test_run_validation_gates.py` | all pass | 147 passed |
| fast selection for `scripts/x.py` | Unit | `uv run python -c 'from tools.run_validation_gates import select_gates; print("bandit" in {g.name for g in select_gates(["scripts/x.py"], "fast")})'` | `True` | `False` |
| B608 detection | Integration | a temporary uncommitted B608 line under `scripts/`, then `uv run python tools/run_validation_gates.py`; revert the line | `bandit` `Fail` | Not run on host: needs the change; `bandit` is not selected today |
| tool files | Static | `uv run ruff check tools tests/tools` and `uv run mypy --no-namespace-packages tools` | no finding | Not run on host: unchanged files; run at implementation |
| coverage | N/A | N/A: no scripts/ Python target | N/A | N/A |

## Risks
- **Risk**: The added 31 s leads a user of the default run to skip it → **Mitigation**: the gate runs only for `scripts/` Python changes and runs concurrently with the other non-exclusive gates.
- **Risk**: `bandit` scans the whole tree, so an unrelated existing finding fails a run → **Mitigation**: the tree has no finding today, and CI would fail on it anyway.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Select bandit in fast mode and update the tests | Completed | — | 20261226-152107 |  |
| 2 | State the exception in the descriptions | Completed | — | 20261226-152107 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261226-150252_01_tools__validation_gate_toolchain.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150252_02_tools_run_validation_gates.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150252_03_tools__validation_gate_defs.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150252_04_tests_tools_test_run_validation_gates.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261226-150252_05_rules_toolchain.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261226-150252_06_tools_TOOL_DESCRIPTIONS.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261226-113128_flowfix002_bandit-fast-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261226-145200
- **Evidence revision**: ed6c18a1c61742882b41be78f035f5c839692b1b
- **Related target files**: `tools/_validation_gate_toolchain.py`, `tools/run_validation_gates.py`, `tools/_validation_gate_defs.py`, `tests/tools/test_run_validation_gates.py`, `rules/toolchain.md`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes: fast mode selects bandit | `tools/_validation_gate_toolchain.py` | 1 | AC-1, AC-2 | Selection tests | Confirmed by repository evidence |
| REQ-001 | Required Changes: fast mode selects bandit | `tools/run_validation_gates.py` | 1 | AC-1, AC-2, AC-3 | Selection tests | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria: full mode unchanged | `tools/run_validation_gates.py` | 1 | AC-1, AC-2, AC-3 | Selection tests | Explicit in issue |
| REQ-003 | Required Changes: fast mode description | `tools/_validation_gate_defs.py` | 1 | AC-4 | Review of the descriptions | Explicit in issue |
| REQ-001 | Required Changes: fast mode selects bandit | `tests/tools/test_run_validation_gates.py` | 1 | AC-1, AC-2, AC-3 | Selection tests | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria: full mode unchanged | `tests/tools/test_run_validation_gates.py` | 1 | AC-1, AC-2, AC-3 | Selection tests | Explicit in issue |
| REQ-003 | Required Changes: fast mode description | `rules/toolchain.md` | 2 | AC-4 | Review of the descriptions | Explicit in issue |
| REQ-003 | Required Changes: fast mode description | `tools/TOOL_DESCRIPTIONS.md` | 2 | AC-4 | Review of the descriptions | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261226-150252 -->
