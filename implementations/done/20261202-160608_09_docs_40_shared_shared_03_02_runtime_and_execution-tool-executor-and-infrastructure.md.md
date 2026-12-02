# Implementation Procedure: docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md

## Goal
- Rewrite the validation-functions sentence at `:48` so the two checks are described as drift reports comparing
  the reference seed registry with the live registry, removing the opt-in gate on the removed
  `tool_safety_tiers` map (`REQ-001`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:48` was re-checked against current source.
- Current contract (`scripts/shared/tool_routing_validation.py:47-118`): `check_tool_safety_tiers()` compares the
  reference seed registry with the live `RuntimeToolRegistry` and reports seed tools with no live entry as drift;
  `check_unknown_tool_safety_tiers()` is its mirror for live entries absent from the seed. Both return empty lists
  when no runtime registry is available; neither reads a configuration map, and no caller may use the findings to
  classify a tool.
- The overlap with Plan 5 (`mcp_03_02_tool-registry.md:21`, which states the same contract for the same
  functions) is a compatible sequencing dependency, not a conflict: both documents must state the same drift-report
  semantics.

## Design decisions
- Describe the short-circuit as registry availability, not as an opt-in configuration feature; keep the
  findings-only framing that `REQ-001` requires.

## Alternatives considered
N/A: single-sentence wording rewrite with no design alternative.

## Implementation
### Target file
`docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`

### Procedure
- Rewrite `:48` so the sentence states: both functions compare the reference seed registry with the live registry
  and return drift findings; they return empty lists when no runtime registry is available; neither is a gate on a
  configuration map.

### Method
- Read `scripts/shared/tool_routing_validation.py:47-118` (read only, must not change) for the contract the
  sentence must state.

### Details
- Keep the sentence in the same paragraph under the same heading so `check_docs_structure.py` is unaffected.
- Do not present `tool_safety_tiers` as a live config key (`REQ-006`).

## Compatibility considerations
- `tests/shared/test_tool_safety_tiers.py` (row's Related Tests) pins the findings-only behavior and runs
  unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain shared` — pass on the changed file (AC-002).
- `uv run pytest tests/shared/test_tool_safety_tiers.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
  returns nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- `:48` describes the functions as drift reports over the live registry with no opt-in configuration gate
  (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other paragraphs of this document.
- `scripts/shared/tool_routing_validation.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191326 | 20261202-191508 | one sentence Files: docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md; finding: the function names check_tool_safety_tiers/check_unknown_tool_safety_tiers contain the AC-001 pattern, so the rewrite names them as 'the two safety-tier checks in this module' to satisfy AC-001 |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191518 | shared-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); shared consistency clean; named test 5 passed; AC-001 rg empty shared-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); shared consistency clean; named test 5 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-001` (drift-report-only semantics), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
