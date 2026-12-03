## Goal

Update the `SHARED-006` ledger entry with the owners, specifications, and evidence this Plan produces, and register the `Needs confirmation` markers for the unconfirmed default values (REQ-003, REQ-011, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Assumptions
- `SHARED-006` stays `open`: it is closed only when the CI evidence for AC-3 exists and the maintainer confirms the numeric defaults, so this change records progress, not closure.
- The unconfirmed numeric defaults remain unconfirmed (UNK-01); the entry registers the markers rather than resolving them.

## Design decisions
- Every `Needs confirmation` marker introduced by the configuration files and the code is registered here, because `tools/check_needs_confirmation_inventory.py` enforces that each marker has an inventory entry.
- The evidence field cites the integration test only after it exists and passes, so the entry does not claim evidence that has not run.

## Alternatives considered
- N/A: the governance document is the inventory; no other file owns the ledger entry.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
- Update `SHARED-006` with the per-store owners, the monitoring specification pointer, and the CI evidence pointer.
- Add one inventory entry per `Needs confirmation` marker for the unconfirmed default values.
### Method
- Keep the existing entry fields; change only Summary, Current Description, and the evidence pointer, and add the new marker entries in the inventory section.
### Details
- No entry is marked resolved, so no inline marker is removed from a source document.
- What was written: SHARED-006 stays `open` and records the delivered state, the per-store owners, the monitoring specification pointer, and the CI evidence pointer (`tests/integration/test_capacity_policy_invariant.py::TestInvariantPerOwningPath`, seven cases, passing). Part 2 gains NC-006 to NC-010, one entry per configuration-file marker, with the Source File, Section, and Line Number read from the shipped files (`config/agent.toml:31`, `config/ingester.toml:15`, `config/crawler.toml:15`, `config/rag_pipeline_mcp_server.toml:21`, `config/mdq_mcp_server.toml:24`), all fifteen fields, `Status: open`, and `Last Reviewed: 2026-12-04`.

## Compatibility considerations
- The inventory checker reports any marker without an entry, so this document must be changed in the same commit as the files that carry the markers.
- Correction on which fields carry the stale claim: `Observed Implementation` is the field that asserted no size, threshold, or capacity behavior exists, and the `Title` repeats the same claim ("are not implemented"), so Title, Summary, Current Description, Observed Implementation, Impact, and Recommended Action all change, not only the three fields the procedure names. The `Type` value stays `document-code-mismatch` because the open content is now an unconfirmed decision and Part 1's Type vocabulary has no label for it; that is left to the maintainer.
- Correction on the checker's scope: `tools/check_needs_confirmation_inventory.py` scans `docs/` only, so the five `config/` comment markers are never reported as inline markers. The entries register them manually, which is the pairing this row exists for.
- Correction on the `Blocking` field: the checker validates it against a single NC id and reports a WARNING for a comma-separated list, so NC-007 records `None` and the copy dependency is expressed by `Related NC` on NC-008 and NC-009, which name NC-007.
- The ADR-008 body's `## Known Deviations` line repeated the stale title, so it was brought in line with the entry in the same change. No row of the plan's frozen target table owns `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`; this is the same out-of-table addition recorded for Plan row 45. The ID citation is unchanged, which is what the sync checker verifies.
- Pre-existing, not a finding of this row: `tools/detect_stale_references.py` reports `source_missing` for `/memory` in this document, which also occurs against the `HEAD` version.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_needs_confirmation_inventory.py`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- `SHARED-006` records the owners, specifications, and evidence, and every `Needs confirmation` marker this Plan introduces has an entry (AC-5).

## Out of Scope
- The ADR index row, the generated manifests, and the confirmation decision itself.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | SHARED-006 stays open and now records the delivered state, the per-store owners, the monitoring specification pointer, and the CI evidence pointer; Part 2 gains NC-006 to NC-010, one entry per configuration-file marker, with fields read from the shipped files. Corrections: Title, Summary, Current Description, Observed Implementation, Impact, and Recommended Action all carry the stale claim, not only the three fields the procedure names; the ADR-008 Known Deviations line was brought in line in the same change, which is an out-of-table file like row 45. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-04 | 2026-12-04 | check_needs_confirmation_inventory, check_known_deviation_sync, check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_japanese, check_metadata_field_policy, manage_frontmatter add-missing, check_adr_invariant_matrix, check_adr_structure, check_adr_reference, generate_adr_authority pass; run_validation_gates passes for the changed files. Corrections recorded: the inventory checker scans docs/ only so config markers are never reported, and the Blocking field accepts a single NC id, so NC-007 records None and the copy dependency is expressed by Related NC on NC-008 and NC-009. |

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
- **Requirement ID**: `REQ-003`, `REQ-011`, `AC-5`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
