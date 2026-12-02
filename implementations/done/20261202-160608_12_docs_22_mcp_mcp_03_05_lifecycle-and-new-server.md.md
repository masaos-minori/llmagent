# Implementation Procedure: docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md

## Goal
- Rewrite the procedure step at `:40`, the summary-table row at `:53`, and the bullet list entry at `:75` so the
  required safety-tier declaration is the tool's producer-declared `agent_safety_tier` in the tool definitions
  under `scripts/mcp_servers/`, not an entry in the removed `tool_safety_tiers` map (`REQ-003`; AC-001).
  Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so each cited line was re-checked against current source.
- The current contract: `agent_safety_tier` is a required argument with no default in the strict builder
  (`scripts/shared/runtime_tool.py`); omission fails closed, so the requirement stays REQUIRED but moves from a
  config-file entry to the producer declaration.
- The validator rejects `tool_safety_tiers` as an unknown key (`scripts/agent/production_config_validator.py:65-73`),
  so the steps as written instruct an action the validator fails.
- The neighboring step lines `:39` (`tool_names` hint) and `:39` `[[tool_definitions]]` are recorded as a
  report-only observation in the Plan and are out of scope for this row.

## Design decisions
- Keep each item's REQUIRED status and its position in the procedure/checklist; change only what the developer is
  told to do (declare the tier in the tool definition) and where it is read from.

## Alternatives considered
N/A: wording rewrite with no design alternative; the producer-declaration contract is fixed by `REQ-003`.

## Implementation
### Target file
`docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`

### Procedure
- Rewrite `:40` so step 5 requires declaring `agent_safety_tier` in the tool definition under
  `scripts/mcp_servers/` for every new tool.
- Rewrite `:53` so the summary-table row names the tool definitions under `scripts/mcp_servers/` as the place the
  tier is declared, keeping the Required status.
- Rewrite `:75` so the bullet names the producer-declared tier instead of the removed map key.

### Method
- Read `scripts/shared/runtime_tool.py` (read only, must not change) for the fail-closed registration behavior the
  rewritten step states.
- Keep the step numbering, table shape, and bullet-list shape unchanged.

### Details
- Do not present `tool_safety_tiers` as a live config key (`REQ-006`).

## Compatibility considerations
- `tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` (row's Related Tests) guards the tool-definition
  layers the rewritten step points to; runs unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/mcp_servers/cicd/test_tool_server_layer_consistency.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` returns nothing
  after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- No procedure step, table row, or bullet in this file requires an entry in a removed config map; each names the
  producer declaration (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The `tool_names` / `[[tool_definitions]]` step lines recorded as a report-only observation.
- The other sections of this document.
- `scripts/shared/runtime_tool.py`, `scripts/agent/production_config_validator.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191902 | 20261202-191933 | three entries Files: docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191947 | mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 62 passed; AC-001 rg empty mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 62 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-003` (procedure steps must not require a rejected config entry), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md`
