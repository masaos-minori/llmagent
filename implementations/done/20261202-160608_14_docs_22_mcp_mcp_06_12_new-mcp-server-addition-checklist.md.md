# Implementation Procedure: docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md

## Goal
- Rewrite the checklist item at `:24` so the required safety-tier declaration is the tool's producer-declared
  `agent_safety_tier` in the tool definition under `scripts/mcp_servers/`, not an entry in the removed
  `tool_safety_tiers` map (`REQ-003`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:24` was re-checked against current source.
- `:24` currently reads "For every new tool, add an entry for `tool_safety_tiers` in `config/agent.toml`". The
  validator rejects `tool_safety_tiers` as an unknown key
  (`scripts/agent/production_config_validator.py:65-73`), so the item as written instructs an action the validator
  fails.
- The current contract: `agent_safety_tier` is a required argument with no default in the strict builder
  (`scripts/shared/runtime_tool.py`); omission fails closed, so the checklist item stays mandatory and only the
  place of declaration changes.

## Design decisions
- Keep the checklist item as an unchecked box in the same list; change only what the developer is told to do and
  where it is done.

## Alternatives considered
N/A: wording rewrite with no design alternative; the producer-declaration contract is fixed by `REQ-003`.

## Implementation
### Target file
`docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`

### Procedure
- Rewrite `:24` so the item requires declaring `agent_safety_tier` in the tool definition under
  `scripts/mcp_servers/` for every new tool.

### Method
- Read `scripts/shared/runtime_tool.py` (read only, must not change) for the fail-closed registration behavior the
  rewritten item relies on.
- Keep the item as a checkbox line so `check_docs_structure.py` is unaffected.

### Details
- Do not present `tool_safety_tiers` as a live config key (`REQ-006`).

## Compatibility considerations
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (row's Related Tests) guards the tool-definition
  layer the rewritten item points to; runs unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
  returns nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- `:24` names the producer declaration as the required action and no removed config map (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other checklist items in this file.
- `scripts/shared/runtime_tool.py`, `scripts/agent/production_config_validator.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-192026 | 20261202-192036 | one checklist item Files: docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-192057 | mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 62 passed; AC-001 rg empty mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 62 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-003` (checklist items must not require a rejected config entry), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md`
