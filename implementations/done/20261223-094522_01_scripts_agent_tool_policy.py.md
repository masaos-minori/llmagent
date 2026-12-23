## Goal
- Add `find_runtime_tool()`, rename `_GITHUB_MUTATION_TOOLS` to `GITHUB_MUTATION_TOOLS` (new), and use the helper in `classify_operation_type`, `_resolve_path_keys`, `_escalate_for_github_branch`, `is_plan_mode_blocked` and `classify_risk`. Reason: Single home of the set and the lookup.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/tool_policy.py`.

## Assumptions
- Repository evidence (from the Plan): `_GITHUB_MUTATION_TOOLS` and the `except KeyError` blocks in those five functions (checked in Step 2).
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
`scripts/agent/tool_policy.py`
### Procedure
- Add `find_runtime_tool(registry, tool_name)`.
- Rename `_GITHUB_MUTATION_TOOLS` to `GITHUB_MUTATION_TOOLS` (new).
- Use the helper in `classify_operation_type`, `_resolve_path_keys`, `_escalate_for_github_branch`, `is_plan_mode_blocked` and `classify_risk`.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- The helper returns `None` when `registry is None` or `registry.get()` raises `KeyError`; return type `RuntimeTool | None`.
- In each caller keep the current result of the no-tool branch (fail-closed values unchanged).

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_tool_policy.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-3` (REQ-002): `rg` finds one definition of the mutation set in `scripts/agent`.
- `AC-4` (REQ-003): Approval, denial and audit results are unchanged: the listed test modules pass.

## Out of Scope
- Risk rules and tier mapping; `check_approval()`'s signature and bool result; lookups whose two branches differ.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-170344 | 20261223-170344 | Helper added public (importable from tool_approval per document 02); five caller blocks folded with fail-closed results unchanged; TYPE_CHECKING RuntimeTool import added. Generator picked up the new public symbol and the renamed set (reference doc + agent_api.yaml, gate Pass). |
| 2 | Add or update tests per Validation plan | Completed | 20261223-170344 | 20261223-170344 | Gated: plans/20261223-020138_mcpcallref005_one-side-effect-predicate.md phase all - it edits tool_policy.py, tool_audit.py and tool_call_identity.py first |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-170344 | 20261223-170344 | Full gate run Pass (all gates, single run, no flaky); full suite green; diff-cover >=90 on changed lines. |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003814_mcpcallref006_approval-path-duplicate-classification.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020501_mcpcallref006_approval-path-duplicate-classification.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-094522
- **Related target files**: `scripts/agent/tool_policy.py`
