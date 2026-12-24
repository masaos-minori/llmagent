## Goal
- Path-value coercion lives in one flat function with unchanged yield, skip, and raise behavior.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/agent/tool_policy.py:203-230`: the generator yields each inspectable path value
  under the given resource-scope keys; a value that is neither a non-empty `str` nor a
  `list` of non-empty `str` raises `_NotInspectablePathValueError` so callers fail closed
  (docstring contract).
- Nesting depth 6 (custom AST metric, measured 2026-12-24; code reading confirms):
  `for key` loop, then the type branch (`str` / `list` / other), then the element loop, then
  the element type branch, then the empty-string check.
- Callers are all inside the same module (grep 2026-12-24): `tool_policy.py:356`, `:524`,
  `:532` — risk classification and path inspection. The fail-closed contract is
  security-relevant: an uninspectable value must raise, never skip silently.
- The two raise sites carry distinct messages (`list element {item!r} is not a string` and
  `value {val!r} is neither a string nor a list of strings`), which existing tests pin.

Adversarial verification (2026-12-24):
- The Issue says existing tests pin both messages; none does.
- The Issue's line numbers are stale: the function is near line 307 and its callers near lines 474, 648, and 656.
- A helper returning a list would raise before yielding earlier elements; a generator keeps the order.

## Problem
The fail-closed contract — two distinct raise sites plus the skip semantics for `None` and
empty strings — is spread across a deeply nested loop body. Auditing "which inputs raise"
requires tracking three levels of branching, and a small change to the accepted shapes risks
silently altering the skip semantics or a raise condition.

## Reason for Change
Readability of a security-adjacent contract at minimal cost: the coercion logic gets one
named home per value, and the generator keeps only key iteration, the `None` skip, and the
yield. No behavior change is intended.

## Implementation Intent
Move the per-value branch into a helper generator.

## Requirements
- `REQ-001`: The generator body is one loop and nesting in the coercion is at most two levels.
- `REQ-002`: Yield order, skips, and both error messages are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify: add `_coerce_path_value` and flatten the loop. | Nesting depth 6. | REQ-001, REQ-002; AC-1, AC-2 | `_iter_path_arg_values` (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |
| `tests/agent/test_tool_policy.py` | Modify: add coercion cases before the change. | No test pins either message. | REQ-002; AC-2 | `rg 'neither a string' tests` finds nothing (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_tool_policy_comprehensive.py` | The second characterization suite | REQ-002 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): Inspection of the two functions.
- `AC-2` (`REQ-002`): New tests pin yield-before-raise and both messages; the existing suites pass unedited.

## Tests
- Add the cases, run them on the unchanged code, then flatten.

## Documentation Impact
None: no behavior change.

## Assumptions
- The fail-closed docstring stays on the code that raises.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_policy.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`_coerce_path_value(key, val)` is a generator with early returns for `None` and `str`, so elements before a bad list element are still yielded before the error, as today. `_iter_path_arg_values` becomes one loop with `yield from`.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/test_tool_policy.py tests/agent/test_tool_policy_comprehensive.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A value is skipped instead of raising → **Mitigation**: Cases for every input shape are added first.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-112858 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-112140_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-105246_policy001_flatten-path-value-coercion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-111639
- **Evidence revision**: b261eb7d09f2bffb008659958a37a03209c307eb
- **Related target files**: `scripts/agent/tool_policy.py`, `tests/agent/test_tool_policy.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_policy.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_tool_policy.py` | 1 | AC-2 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-112140 -->
