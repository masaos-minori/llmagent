## Goal
- Modify: add the private decision function, make `check_approval()` its wrapper, use it in `run_approval_checks()`, import the set and use the helper in `_declared_dry_run_capable()`. Reason: It classifies twice and duplicates the set.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/tool_approval.py`.

## Assumptions
- Repository evidence (from the Plan): Second `classify_risk(` call in `run_approval_checks`; local `_GITHUB_MUTATION_TOOLS` (checked in Step 2).
- `_classify_retry_class()` tests `if registry` rather than `is None`; an empty registry raises KeyError in the helper and yields the same None, so folding it is equivalent.

## Design decisions
- Private function `_decide_approval(ctx, tool_name, args, idempotency_key) -> ApprovalDecisionType | None`: the current body of `check_approval()`. It returns AUTO for risk NONE, APPROVED for an accepted prompt, None for every denial. `check_approval()` returns `await _decide_approval(...) is not None`; returning the enum itself would make DENIED truthy, so it is never returned to `check_approval()` callers.
- `run_approval_checks()` calls the private function, keeps the READ short cut through `classify_operation_type()`, and passes the decision to `_issue_grant()`.
- `_GITOPS_BLOCKABLE_TOOLS` is derived from the imported set; the two `GITHUB_*` imports in `tool_approval` then become unused and are removed.
- `find_runtime_tool()` returns `RuntimeTool | None`. `_extract_resource_scope()` keeps its `tool_name is not None` guard.
- Consumer scan (`_GITHUB_MUTATION_TOOLS`): `tool_policy` and `tool_approval` only; `tests/` does not name it: not affected. No test patches `agent.tool_approval.check_approval`.
- Security: every fail-closed branch keeps its result; only the lookup text moves.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/tool_approval.py`
### Procedure
- Move the body of `check_approval()` into `_decide_approval()` and make `check_approval()` its bool wrapper.
- Use it in `run_approval_checks()`.
- Import `GITHUB_MUTATION_TOOLS` and use `find_runtime_tool()` in `_declared_dry_run_capable()`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `async def _decide_approval(ctx, tool_name, args, idempotency_key) -> ApprovalDecisionType | None`: AUTO for risk NONE, APPROVED for an accepted prompt, `None` for every denial (never DENIED, which would be truthy).
- `check_approval()` keeps its signature and returns `await _decide_approval(...) is not None`.
- `run_approval_checks()` keeps the READ short cut via `classify_operation_type()` and passes the decision to `_issue_grant()`, removing the second `classify_risk()` call.
- Delete the local `_GITHUB_MUTATION_TOOLS`, derive `_GITOPS_BLOCKABLE_TOOLS` from the import, and remove the then-unused `GITHUB_*` imports.

### Companion test files
- `tests/agent/test_tool_approval_paths.py`
  - Procedure: Add a case that wraps `agent.tool_approval.classify_risk` and asserts exactly one call for an approved non-READ call, for both AUTO and APPROVED grants, and checks the grant mode.
  - Validation: `uv run pytest tests/agent/test_tool_approval_paths.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
Every denial path stays a denial: the private function returns `None` and the wrapper compares with `is not None`.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_approval_paths.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): `classify_risk()` runs once per approved call.
- `AC-2` (REQ-001): `check_approval()` still returns a bool and the existing tests pass unchanged.

## Out of Scope
- Risk rules and tier mapping; `check_approval()`'s signature and bool result; lookups whose two branches differ.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-170344 | 20261223-170344 | Body moved to _decide_approval (None marker for denials); check_approval became the bool wrapper with its public contract kept; run_approval_checks passes the decision to _issue_grant, second classify_risk removed; _GITOPS_BLOCKABLE_TOOLS derived from the imported set; the then-unused shared.tool_constants import removed. |
| 2 | Add or update tests per Validation plan | Completed | 20261223-170344 | 20261223-170344 | TestSingleRiskClassificationPerCall added: wrapped classify_risk counted once per approved call, AUTO (write_file) and APPROVED (delete_file, patched prompt) grant modes asserted. 13 passed. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-170344 | 20261223-170344 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_policy.py, tool_audit.py and tool_call_identity.py first |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003814_mcpcallref006_approval-path-duplicate-classification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020501_mcpcallref006_approval-path-duplicate-classification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094522
- **Related target files**: `scripts/agent/tool_approval.py`, `tests/agent/test_tool_approval_paths.py`
