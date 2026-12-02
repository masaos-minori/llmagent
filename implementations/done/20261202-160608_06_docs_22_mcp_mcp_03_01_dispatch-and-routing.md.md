# Implementation Procedure: docs/22_mcp/mcp_03_01_dispatch-and-routing.md

## Goal
- Rewrite the risk-classification step line at `:158` so the priority chain starts from the tool's
  producer-declared `agent_safety_tier` instead of the removed `approval_risk_rules` and `tool_safety_tiers`
  maps (`REQ-002`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:158` was re-checked against current source.
- Current contract (`scripts/agent/tool_policy.py:462-474`): lookup order is the registered tool's declared
  `agent_safety_tier` mapped through `_TIER_TO_RISK`, then `_special_case_risk()`, `_escalate_for_path()`,
  `_escalate_for_github_branch()`; a base of `none` returns before escalation; an unregistered tool or a call
  without a registry resolves to `high` (fail closed).
- The operation-type classification (`classify_operation_type()`, `tool_constants.py` frozensets then
  `RuntimeToolRegistry` for READ vs UNKNOWN) remains valid for the audit step `:159`; only the priority prefix of
  `:158` is stale.

## Design decisions
- State the lookup order as tier mapping plus argument-dependent escalation; do not restate the escalation
  details, deferring to the canonical policy document `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`.

## Alternatives considered
N/A: single-line wording rewrite with no design alternative.

## Implementation
### Target file
`docs/22_mcp/mcp_03_01_dispatch-and-routing.md`

### Procedure
- Rewrite the Priority clause of `:158`: `agent_safety_tier` declared by the tool's producer mapped through
  `_TIER_TO_RISK`, then argument-dependent escalation; the operation-type classification tail stays as written.

### Method
- Read `scripts/agent/tool_policy.py:462-474` (read only, must not change) for the order the line must state.
- Keep `:158` inside the fenced code block of the pipeline diagram; the line shape (numbered step plus module
  reference) must not change.

### Details
- Do not present either key as a live config key (`REQ-006`); the removal history stays in the migration mapping.

## Compatibility considerations
- `tests/agent/test_tool_policy_comprehensive.py` (row's Related Tests) pins behavior, not wording; runs
  unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/agent/test_tool_policy_comprehensive.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_03_01_dispatch-and-routing.md` returns nothing
  after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- `:158` names the declared tier as the first lookup source and no removed map as a priority input (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other pipeline steps `:155-157`, `:159` in this file.
- `scripts/agent/tool_policy.py` and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`
  (read only, `REQ-006`).
- `docs/22_mcp/mcp_03_01` line 106 overlap handled by Plan 1 (`shared_03_02` / Plan 5 inventory notes): sequencing
  dependency, no conflict.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191116 | 20261202-191138 | one diagram line Files: docs/22_mcp/mcp_03_01_dispatch-and-routing.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191151 | mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 138 passed; AC-001 rg empty mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 138 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-002` (single risk source), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_03_01_dispatch-and-routing.md`
