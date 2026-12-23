## Goal
- The approval gate classifies risk once per call and keeps one GitHub mutation set and one optional registry lookup, with unchanged approval, denial and audit results.

## Priority
Low

## Scope
- **In-Scope**: A private decision function behind `check_approval()`; a public `GITHUB_MUTATION_TOOLS` and `find_runtime_tool()` in `tool_policy`; use them at the sites where a missing registry and an unknown name give the same result.
- **Out-of-Scope**: Risk rules and tier mapping; `check_approval()`'s signature and bool result; lookups whose two branches differ.
- **Dependencies**: The Plan of mcpcallref005 edits the same three modules and comes first.
  - **Depends on**: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md | phase all | it edits tool_policy.py, tool_audit.py and tool_call_identity.py first

## Background
`check_approval()` returns a bool, so `run_approval_checks()` recomputes the risk to derive the grant mode.

## Problem
`classify_risk()` runs twice for an approved non-READ call; `_GITHUB_MUTATION_TOOLS` is defined in both `tool_approval` and `tool_policy`; the pattern "registry is None or KeyError, then no tool" is written out at eight sites.

## Reason for Change
The grant mode can drift from the decision shown to the operator, and each new caller copies the lookup.

## Implementation Intent
Move the body of `check_approval()` into a private function returning the issued `ApprovalDecisionType` (None when denied); keep `check_approval()` as its bool wrapper.

## Requirements
- `REQ-001`: `run_approval_checks()` issues the grant from the decision of one private function, so `classify_risk()` runs once per approved call, and `check_approval()` keeps its signature and bool result.
- `REQ-002`: The GitHub mutation set is defined once, in `tool_policy`, under a public name.
- `REQ-003`: One `find_runtime_tool(registry, tool_name)` in `tool_policy` returns None for a missing registry or an unknown name, and the equivalent sites use it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Add `find_runtime_tool()`, rename `_GITHUB_MUTATION_TOOLS` to `GITHUB_MUTATION_TOOLS`, and use the helper in `classify_operation_type`, `_resolve_path_keys`, `_escalate_for_github_branch`, `is_plan_mode_blocked` and `classify_risk`. | Single home of the set and the lookup. | REQ-002, REQ-003 / AC-3, AC-4 | `_GITHUB_MUTATION_TOOLS` and the `except KeyError` blocks in those five functions (checked in Step 2) | `tests/agent/test_tool_policy.py` | Verified |
| `scripts/agent/tool_approval.py` | Modify: add the private decision function, make `check_approval()` its wrapper, use it in `run_approval_checks()`, import the set and use the helper in `_declared_dry_run_capable()`. | It classifies twice and duplicates the set. | REQ-001, REQ-002, REQ-003 / AC-1, AC-2 | Second `classify_risk(` call in `run_approval_checks`; local `_GITHUB_MUTATION_TOOLS` (checked in Step 2) | `tests/agent/test_tool_approval_paths.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify `_extract_resource_scope()` to use the helper. | It repeats the lookup. | REQ-003 / AC-4 | `runtime_tools.get(tool_name).resource_scope_keys` under `except KeyError` (checked in Step 2) | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/tool_call_identity.py` | Modify `_classify_retry_class()` to use the helper. | It repeats the lookup. | REQ-003 / AC-4 | `registry.get(tool_name).retry_policy if registry else None` (checked in Step 2) | `tests/agent/test_tool_runner.py` | Verified |
| `tests/agent/test_tool_approval_paths.py` | Add a case that counts `classify_risk()` calls for an approved non-READ call and checks the grant mode. | Nothing pins the single classification. | REQ-001 / AC-1 | Cases patch `agent.tool_approval._approval_read` and call `run_approval_checks` (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_tool_approval_preflight.py` | Many assertions on `check_approval()`'s bool; must pass unchanged. | REQ-001 |
| `scripts/shared/runtime_tool_registry.py` | `get()` raises KeyError for an unknown name. | REQ-003 |

## Acceptance Criteria
- `AC-1` (REQ-001): `classify_risk()` runs once per approved call.
- `AC-2` (REQ-001): `check_approval()` still returns a bool and the existing tests pass unchanged.
- `AC-3` (REQ-002): `rg` finds one definition of the mutation set in `scripts/agent`.
- `AC-4` (REQ-003): Approval, denial and audit results are unchanged: the listed test modules pass.

## Tests
- `REQ-001`: patch `agent.tool_approval.classify_risk` with a wrapper around the real function and assert one call, for both AUTO and APPROVED grants.
- `REQ-002`, `REQ-003`: existing policy, audit and runner tests.

## Documentation Impact
N/A: internal only; no document names the changed private names.

## Assumptions
- `_classify_retry_class()` tests `if registry` rather than `is None`; an empty registry raises KeyError in the helper and yields the same None, so folding it is equivalent.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_policy.py` | Modify | Low | 2 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/tool_approval.py` | Modify | Medium | 2 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Low | 6 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/tool_call_identity.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_approval_paths.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Private function `_decide_approval(ctx, tool_name, args, idempotency_key) -> ApprovalDecisionType | None`: the current body of `check_approval()`. It returns AUTO for risk NONE, APPROVED for an accepted prompt, None for every denial. `check_approval()` returns `await _decide_approval(...) is not None`; returning the enum itself would make DENIED truthy, so it is never returned to `check_approval()` callers.
- `run_approval_checks()` calls the private function, keeps the READ short cut through `classify_operation_type()`, and passes the decision to `_issue_grant()`.
- `_GITOPS_BLOCKABLE_TOOLS` is derived from the imported set; the two `GITHUB_*` imports in `tool_approval` then become unused and are removed.
- `find_runtime_tool()` returns `RuntimeTool | None`. `_extract_resource_scope()` keeps its `tool_name is not None` guard.
- Consumer scan (`_GITHUB_MUTATION_TOOLS`): `tool_policy` and `tool_approval` only; `tests/` does not name it: not affected. No test patches `agent.tool_approval.check_approval`.
- Security: every fail-closed branch keeps its result; only the lookup text moves.

## Implementation steps
1. **Phase 1: Refactoring**
   - [ ] Add the helper, rename the set and use the helper in policy (REQ-002, REQ-003; `scripts/agent/tool_policy.py`)
   - [ ] Replace the double classification and the local set (REQ-001 to REQ-003; `scripts/agent/tool_approval.py`)
   - [ ] Replace the audit lookup (REQ-003; `scripts/agent/tool_audit.py`)
   - [ ] Replace the retry-class lookup (REQ-003; `scripts/agent/tool_call_identity.py`)
2. **Phase 2: Tests**
   - [ ] Add the call-count case (REQ-001; `tests/agent/test_tool_approval_paths.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the validation plan (REQ-001 to REQ-003)
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push (user decision)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| Five agent test modules | Unit | `uv run pytest tests/agent/test_tool_approval_paths.py tests/agent/test_tool_approval_preflight.py tests/agent/test_tool_audit.py tests/agent/test_tool_policy.py tests/agent/test_tool_runner.py` | All pass | 566 passed |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A denial path returns a truthy value after the move → **Mitigation**: the private function returns None for every denial and the wrapper compares with `is not None`; the existing bool assertions cover it
- **Risk**: Line anchors move after the mcpcallref005 Plan → **Mitigation**: locate by symbol name

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Single mutation set and lookup helper | Completed | — | 20261223-170354 |  |
| 2 | Pin the single classification | Completed | — | 20261223-170354 |  |
| 3 | Verify and hand off deployment | Completed | 20261223-170354 | 20261223-170354 | Validation plan run (gates Pass, single run); deployment hand-off remains a user decision. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-094522_01_scripts_agent_tool_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094522_02_scripts_agent_tool_approval.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094522_03_scripts_agent_tool_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-094522_04_scripts_agent_tool_call_identity.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-003814_mcpcallref006_approval-path-duplicate-classification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-020501
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `scripts/agent/tool_policy.py`, `scripts/agent/tool_approval.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_call_identity.py`, `tests/agent/test_tool_approval_paths.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes: one mutation set | `scripts/agent/tool_policy.py` | 1 | AC-3, AC-4 | `tests/agent/test_tool_policy.py` | Explicit in issue |
| REQ-003 | Required Changes: lookup helper | `scripts/agent/tool_policy.py` | 1 | AC-3, AC-4 | `tests/agent/test_tool_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: private decision function | `scripts/agent/tool_approval.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_approval_paths.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes: one mutation set | `scripts/agent/tool_approval.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_approval_paths.py` | Explicit in issue |
| REQ-003 | Required Changes: lookup helper | `scripts/agent/tool_approval.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_approval_paths.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: lookup helper | `scripts/agent/tool_audit.py` | 1 | AC-4 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes: lookup helper | `scripts/agent/tool_call_identity.py` | 1 | AC-4 | `tests/agent/test_tool_runner.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes: private decision function | `tests/agent/test_tool_approval_paths.py` | 2 | AC-1 | `tests/agent/test_tool_approval_paths.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-094522 -->
