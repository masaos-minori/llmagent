# Implementation Procedure: config/documentation_canonical_sources.toml

## Goal
- Rewrite the `agent.approval-configuration-posture` note at `:113` so it describes the shipped approval posture
  without presenting the removed keys as shipped content, while keeping the deferral statement (`REQ-004`). Registry
  metadata only, no behavior change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence re-verified 2026-12-02. `check_evidence_freshness.py` reports the Issue file as changed against the
  recorded revision `4cda37ed954e`, so the claim was checked against current source (`:113` confirmed).
- `config/agent.toml` carries no entry for either key, which is what the note contradicts (`REQ-004`).
- The note text is used only for subject extraction and reporting by `tools/check_canonical_document_prose.py`; no
  test pins its current wording, so the change needs the registry schema check only (Plan Assumptions).
- The registered `decision_target` and `claim_type` are not changed; only the `notes` value is rewritten.

## Design decisions
- Name the live shipped posture (the declared `agent_safety_tier` mapping plus the shipped approval rules) instead of
  the removed maps, so the note still identifies the same decision target.

## Alternatives considered
N/A: registry note wording with no technical meaning change.

## Implementation
### Target file
`config/documentation_canonical_sources.toml`

### Procedure
- Rewrite the `notes` value for `decision_target = "agent.approval-configuration-posture"` to the current shipped
  approval posture and keep the deferral to `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`.

### Method
- Read `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md:83`, `:102`, `:129` (read only, must not change)
  for the wording the deferral points to, and keep the note's subject inside the registered decision target so
  `check_canonical_document_prose.py` reports no duplicate subject (Plan Risk).

### Details
- Do not rename `decision_target`, `claim_type`, or `source_paths`; do not change any other `[[canonical_sources]]`
  entry.

## Compatibility considerations
- The file is read by `tools/check_canonical_source_registry.py`, `tools/check_canonical_document_prose.py`,
  `tools/check_canonical_source_conflicts.py`, `tools/_adr_authority_core.py`, `tools/check_test_taxonomy.py`, and
  `tools/_validation_gate_defs.py`; `deploy/deploy.sh` has no copy line for it, so no deployment change is required
  (Plan Affected areas).

## Security considerations
N/A: registry metadata text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_document_prose.py`,
  `uv run python tools/check_config_comment_length.py` — pass, no new WARNING finding (Validation plan row, REQ-004).
- `uv run pytest tests/tools/test_check_canonical_source_registry.py tests/tools/test_check_canonical_document_prose.py` — pass unchanged (row's Related Tests).
- `uv run python tools/run_validation_gates.py` — pass for the changed file (REQ-008).

## Completion criteria
- No note presents a removed key as shipped, and the deferral statement remains (AC-001, AC-002).
- The named tests pass unchanged (AC-003).

## Out of Scope
- Any other `[[canonical_sources]]` entry.
- `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` (read-only reference).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-190601 | 20261202-190610 | registry note text Files: config/documentation_canonical_sources.toml |
| 3 | Run the validation sequence (`rules/tool-gates.md` gates named in Validation plan) | Completed | 20261202-190610 | 20261202-190622 | canonical-source gates plus path-keyed gates gates pass; canonical-source checks pass; named tests 158 passed; check_config_comment_length: 0 errors, 7 grandfathered warnings (no new finding) |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | the note is the documentation change |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: `issues/done/20261202-000833_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-150936_stalekeydocs001_remove-stale-tool_safety_tiers-and-approval_risk_rules-wording-from-documentation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-160608
- **Related target files**: `config/documentation_canonical_sources.toml`
