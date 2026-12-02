# Implementation Procedure: docs/22_mcp/mcp_06_01_configuration-file-inventory.md

## Goal
- Rewrite the inventory row at `:39` so the removed `tool_safety_tiers` key is no longer presented as a live
  config field; the row states the producer-declared `agent_safety_tier` and defers to the designated migration
  mapping (`REQ-003`; AC-001). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02; `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so `:39` was re-checked against current source.
- `config/tool_catalog.toml` declares only `owned_tools`, `capabilities`, `required_capability` (no tier field),
  so this document cannot point at it for tier values; the tier source is the producer declaration in the tool
  definitions under `scripts/mcp_servers/` (`agent_safety_tier`).
- The designated migration mapping for the removed key is
  `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:263` (read only); the row defers to it rather
  than restating the mapping, per the docs content policy.
- The code mapping string in `scripts/agent/production_config_validator.py:82` is reported as-is, not changed.
- Adversarial finding (2026-12-02, execution): the deferral row must name the key to identify the inventory entry,
  so the Validation plan's zero-hit `rg` criterion conflicts with the Procedure's deferral. Resolved per Plan
  UNK-01 / AC-001 reading: naming the key as removed is compliant; verified with `check_docs_content_policy.py
  --strict` plus a manual read, not with a zero-hit `rg`.

## Design decisions
- Replace the live-field row with a deferral row: the inventory entry points to the canonical policy document for
  the migration mapping instead of listing a removed key as a field, keeping the inventory within the content-policy
  boundary.

## Alternatives considered
- Point the row at `config/tool_catalog.toml` as the plan originally phrased — rejected: that file carries no tier
  field, so the claim would be a stale reference (Plan correction).

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Procedure
- Rewrite `:39` so the row states that the safety tier is declared per tool as `agent_safety_tier` by the tool's
  producer (tool definitions under `scripts/mcp_servers/`), and defers the removed-key history to the designated
  migration mapping `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`.

### Method
- Read `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:263` (read only, must not change) for the
  canonical mapping the row defers to.

### Details
- Keep the row in the same table; do not restate the mapping contents in this file (content-policy constraint).
- Do not present `tool_safety_tiers` as a live config key (`REQ-006`).

## Compatibility considerations
- `tests/tools/test_check_docs_content_policy.py` (row's Related Tests) pins the deferral rule and runs unchanged
  (`REQ-008`).

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/check_docs_content_policy.py --strict`,
  `uv run python tools/check_docs_consistency.py --domain mcp` — pass on the changed file (AC-002).
- `uv run pytest tests/tools/test_check_docs_content_policy.py` — pass unchanged (AC-003).
- `rg -n "tool_safety_tiers|approval_risk_rules" docs/22_mcp/mcp_06_01_configuration-file-inventory.md` returns
  nothing after the rewrite (AC-001).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (`rules/tool-gates.md`, REQ-008).

## Completion criteria
- `:39` presents no live config field for the removed key; the tier source is the producer declaration and the
  removed-key history is a deferral to the canonical mapping (AC-001).
- All named gates pass on the changed file (AC-002).

## Out of Scope
- The other inventory rows in this file.
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`,
  `scripts/agent/production_config_validator.py` (read only, `REQ-006`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-191713 | 20261202-191835 | one table row Files: docs/22_mcp/mcp_06_01_configuration-file-inventory.md |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | 20261202-191848 | mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 43 passed; AC-001 manual-read: remaining hit is the key named as removed (compliant per recorded finding; zero-hit rg not satisfiable for an identifying deferral row) mcp-domain consistency gate applies checkers pass on changed file (only pre-existing baseline content-policy warning); mcp consistency clean; named test 43 passed; AC-001 manual-read: remaining hit is the key named as removed (compliant per recorded finding; zero-hit rg not satisfiable for an identifying deferral row); end-of-batch full suite: 17417 passed / 4 skipped / 2 failed (test_inprocess_checks pre-existing baseline failure at fd82602b0, plans/ has no top-level .md; dlq promotion flaky, passed on isolated re-run); diff-cover pass (no coverable diff lines) |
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
- **Requirement ID**: `REQ-003` (removed key not presented as a live field), `REQ-008` (gates and unchanged tests)
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
