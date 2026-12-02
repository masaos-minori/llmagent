# Implementation Procedure: docs/40_shared/shared_01_overview.md

## Goal
- Rewrite the validator bullet at `:142` so the removed `tool_safety_tiers` key is no longer listed as a
  validated key; the bullet states the current contract: the validator rejects it as an unknown key
  (`REQ-002`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:142` was re-checked against current source.
- Current contract: `scripts/agent/production_config_validator.py:65-73` holds `_REMOVED_PRODUCTION_KEYS`
  (including `tool_safety_tiers`) rejected as unknown keys at config validation; the validator still validates
  required keys and `allowed_tools`.
- `tests/agent/test_removed_config_keys_rejected.py` pins the rejection behavior and runs unchanged (`REQ-008`).

## Design decisions
- State the key as rejected history, not as a validated input: the bullet names required keys and
  `allowed_tools` as validated and adds that the removed key is rejected as unknown.

## Alternatives considered
N/A: single-bullet wording rewrite with no design alternative.

## Implementation
### Target file
`docs/40_shared/shared_01_overview.md`

### Procedure
- Rewrite `:142` so the validated-key list no longer contains `tool_safety_tiers`; state that the removed key is
  rejected as an unknown key at validation.

### Method
- Read `scripts/agent/production_config_validator.py:65-73` (read only, must not change) for the rejected-key set
  the bullet must state.
- Keep the bullet in the same list so `check_docs_structure.py` is unaffected.

### Details
- Do not present the key as a live config key; the removal history stays in the migration mapping rows
  (`REQ-006`).

## Compatibility considerations
- `tests/agent/test_removed_config_keys_rejected.py` (row's Related Tests) runs unchanged (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain shared` — pass on the changed file (AC-002).
- `uv run pytest tests/agent/test_removed_config_keys_rejected.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/40_shared/shared_01_overview.md` returns nothing after the
  rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- `:142` lists no removed key as validated; the rejection is stated as the current behavior (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other bullets of the development-conventions section in this file.
- `scripts/agent/production_config_validator.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191247 | 20261202-191314 | one bullet Files: docs/40_shared/shared_01_overview.md; adversarial finding: Procedure wording conflicted with AC-001 (naming the key would make rg match); executed as a no-key-name statement per AC-001 |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191326 | shared-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); shared consistency clean; named test 11 passed; AC-001 rg empty shared-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); shared consistency clean; named test 11 passed; AC-001 rg empty; end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Related target files**: `docs/40_shared/shared_01_overview.md`
