# Implementation Procedure: docs/91_security/security_01_architecture-and-trust-boundaries.md

## Goal
- Rewrite the fail-closed row at `:153` and the approval row at `:162` so the risk source is the tool's
  producer-declared `agent_safety_tier` instead of the removed `tool_safety_tiers` map, and no row presents a
  per-tool override as a live configuration input (`REQ-002`; row responsibility: rows state the map as a live
  input and as an override source). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02. `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so each cited line was re-checked against current source.
- `:153` currently states fail-closed behavior through the map ("`tool_safety_tiers` entries must match
  registered tools exactly"). The current contract is registration-time: a tool with no declared
  `agent_safety_tier` is rejected by the strict builder (`scripts/shared/runtime_tool.py`), so the fail-closed
  outcome is preserved while the mechanism changes from a config comparison to the producer declaration.
- `:162` currently states "overridable per tool by `approval_risk_rules`". The current contract has no override
  source: `classify_risk()` maps the declared tier through `_TIER_TO_RISK` and applies argument-dependent
  escalation only (`scripts/agent/tool_policy.py:461-474`).
- `check_docs_consistency.py` has no `security` domain, so this file is covered by the quality and
  content-policy gates only (`rules/tool-gates.md`).

## Design decisions
- Keep the fail-closed framing of `:153` (same governance intent), restate its mechanism as the producer
  declaration at registration; the classification-time fail-safe (unregistered tool resolves to `high`) may be
  named as the second half of the row.
- For `:162`, name the effective risk source as the tier mapping plus escalation conditions and defer the
  evaluation order to the canonical policy document `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`
  instead of restating it.

## Alternatives considered
N/A: wording rewrite with no design alternative; the single-risk-source contract is fixed by `REQ-002`.

## Implementation
### Target file
`docs/91_security/security_01_architecture-and-trust-boundaries.md`

### Procedure
- Rewrite `:153` so the row reads: a tool whose producer declares no `agent_safety_tier` is rejected at
  registration (fail-closed); remove the claim that entries must match a config map.
- Rewrite `:162` so the approval behavior follows from the declared tier mapping plus the surviving escalation
  conditions, with no override source named.

### Method
- Read `scripts/agent/tool_policy.py:461-474` and `scripts/shared/runtime_tool.py` (read only, must not change)
  for the contracts the rows must state.
- Keep both entries as table rows in the same table so the structural gates stay unaffected.

### Details
- Do not write either key as a live config key; the removal history stays in the migration mapping rows
  (`REQ-006`).
- Keep the deferral pointer in `:162` to `agent_06_02` as it already exists.

## Compatibility considerations
- `tests/agent/test_tool_approval_risk.py` (row's Related Tests) pins the behavior, not the wording; runs
  unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only; the fail-closed behavior itself is unchanged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict` — pass on the changed file (AC-002); no
  `security` domain exists in `check_docs_consistency.py`, so these are the applicable consistency gates.
- `uv run pytest tests/agent/test_tool_approval_risk.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/91_security/security_01_architecture-and-trust-boundaries.md`
  returns nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- Neither row presents either key as a live input or as an override source; the fail-closed row states the
  producer declaration as the gate (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other rows of the fail-closed table in this file.
- `scripts/agent/tool_policy.py`, `scripts/shared/runtime_tool.py`,
  `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191025 | 20261202-191048 | two table rows Files: docs/91_security/security_01_architecture-and-trust-boundaries.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191059 | no security domain in the consistency gate quality/structure pass; content-policy --strict clean on changed file (only pre-existing baseline mcp_04_03 warning); named test 40 passed; AC-001 rg empty no security domain in the consistency gate quality/structure pass; content-policy --strict clean on changed file (only pre-existing baseline mcp_04_03 warning); named test 40 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Related target files**: `docs/91_security/security_01_architecture-and-trust-boundaries.md`
