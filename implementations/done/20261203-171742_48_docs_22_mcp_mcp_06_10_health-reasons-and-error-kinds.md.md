## Goal

Add the capacity reason code to the documented closed reason-code vocabulary, keeping the shared contract as the canonical definition (REQ-007, AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`.

## Assumptions
- The Code and Meaning table in the closed-vocabulary section is the place the code belongs; the producer and consumer responsibilities do not change.

## Design decisions
- The document states the code and its meaning and keeps the shared contract module as the single definition both sides read, so the prose stays a pointer to the canonical source rather than a second definition.
- No numeric threshold appears in this document (AC-2).

## Alternatives considered
- N/A: the closed vocabulary has one documented home; no other document owns the reason codes.

## Implementation
### Target file
`docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
### Procedure
- Add the capacity code row to the Code and Meaning table.
- State that the code is emitted for a capacity-critical store by the process that owns it.
### Method
- Follow the existing table row style and the existing single-definition sentence that cites the contract module.
### Details
- The display-reason section is unchanged: the capacity code stays inside the closed vocabulary, not in the derived display string.
- What was written: the Code and Meaning table gains the `capacity_critical` row with the meaning that the process owning a store reports that store at critical capacity, and one bullet after the existing producer rule states that only the owning process emits it, through the producer-side mapping named as the canonical source, that a warning level reports `degraded` with no code because the vocabulary has one capacity code and it names the critical condition, and that an unconfigured store reports no level and therefore no code. Front Matter, Keywords, and the other sections are unchanged.

## Compatibility considerations
- The pinned test that asserts the exact reason-code set is Plan row 40; the document and that test must agree in the same phase. Verified after implementation: `tests/shared/test_mcp_health_contract.py::TestClosedVocabulary` asserts the four-code set including `capacity_critical`, which matches the table.
- `tools/detect_stale_references.py` reports `source_missing` for the `/health` endpoint path in this file, which is a false positive that also occurs against the `HEAD` version, so it is not a finding of this row.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_docs_consistency.py --domain mcp`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- The documented closed vocabulary includes the capacity code and still names the shared contract as its single definition (AC-3).

## Out of Scope
- The contract module and the health-body mapping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Code and Meaning table gains the capacity_critical row and one bullet states that only the owning process emits it through the producer-side mapping, with warning reporting degraded without a code and an unconfigured store reporting no level. No numeric value written (AC-2). |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-04 | 2026-12-04 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain mcp, check_docs_japanese, manage_frontmatter add-missing, check_metadata_field_policy, check_needs_confirmation_inventory pass; run_validation_gates passes for the changed files. The pinned four-code set in tests/shared/test_mcp_health_contract.py agrees with the table and that file reports 13 passed. detect_stale_references reports only the pre-existing /health false positive that also occurs against HEAD. |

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
- **Requirement ID**: `REQ-007`, `AC-3`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`
