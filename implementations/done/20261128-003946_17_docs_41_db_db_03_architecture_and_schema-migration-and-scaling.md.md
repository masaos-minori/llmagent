# Implementation Procedure — docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md

## Goal

State the FTS5 definition comparison and align the mdq runbook rows with the identity and the readiness
conditions (REQ-001, REQ-007, AC-4).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-001 (definition comparison), REQ-007 (the runbook rows match the behavior).
Acceptance criterion: AC-4.

Lightweight fill: documentation-only row.

## Assumptions
- Section 8e (line 66) owns the per-store archive-and-recreate table; the mdq row (line 74) has no
  readiness-based verification step today. It already carries a counts-based one: the recreated store must be
  accepted by the shared fingerprint and the re-indexed counts must match the Markdown sources. What was
  missing is the readiness confirmation of the definition comparison and the trigger synchronization, so this
  row adds that clause rather than introducing verification for the first time.
- The re-index verification step is recorded in the 8e mdq row and points to db_07 section 11, which is
  the plan default for UNK-04.
- Line 109 names the mdq schema creation source; after row 19 the canonical text is owned by
  `scripts/shared/mdq_schema.py` (new), so that line must name the shared module as the schema authority.
- This file is also a target row of the mdqmcp010 plan; the Plan's dependency bullets order this Plan
  before it, so the overlap is a compatible ordering overlap.

## Design decisions
- The comparison is stated as normalized stored-definition text, not as a name check, so the doc matches
  what the fingerprint actually compares.
- The verification step is one clause in the existing mdq row, not a new section.

## Alternatives considered
- N/A: documentation-only change.

## Implementation
### Target file
`docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`

### Procedure
- Update the section 8d paragraph (line 62) so the acceptance condition states the FTS5 definition
  comparison by normalized stored text, names the three trigger bodies as part of the comparison, and states
  that a name-only match is not acceptance.
- Add the identity to the same paragraph and to the section 10 Source of Truth line (line 109): the canonical
  text the comparison reads has one source, `scripts/shared/mdq_schema.py` (new), and its shape identity is
  the value the health body and the execution snapshot publish. Line 109 named only the creation entry point,
  so the identity wording is what makes the runbook rows match the behavior the plan states.
- Add the readiness-based verification step to the mdq row of the 8e table (line 74): after recreation, the
  readiness conditions must report `healthy` — definition comparison and trigger synchronization passing, FTS
  index not empty over the rows it should cover — before the store is accepted, while the existing
  counts-based clause stays.
- Update line 109 so the mdq schema authority is `scripts/shared/mdq_schema.py` (new) with the creation
  entry point named separately.

### Method
- Prose only. This file has no `AUTO-GENERATED` guarded block, so the 8e table is edited by hand and the
  reference-table check only compares the generated reference data against the docs; it stayed clean.

### Details
- The readiness conditions named in the row are the same names row 15 documents, so the two docs do not
  invent different vocabularies.

## Compatibility considerations
- `uv run python tools/generate_reference_table.py --check` must stay clean for the db domain.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_structure.py docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`
- `uv run python tools/check_docs_consistency.py --domain db`
- `uv run python tools/generate_reference_table.py --check`

## Completion criteria
- The doc states the definition comparison, the mdq row carries the verification step, and the schema
  authority names the shared module; the docs checkers pass (AC-4).

## Out of Scope
- The readiness-condition mapping section, owned by row 16; the snapshot component, owned by row 18.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the doc changes described in Procedure/Method/Details | Completed | 20261129-142059 | 20261129-142059 | Phase 4 Citations verified (62, 66, 74, 109 all correct). Two content findings applied before writing: the assumption that the 8e mdq row has no re-index verification step is wrong — it already carries a counts-based step (fingerprint acceptance plus re-indexed counts matching the Markdown sources), so this row adds the readiness-based confirmation of the definition comparison and trigger synchronization on top of it; and the Implementation section had no identity bullet although the goal and the plan row require the runbook rows to align with the identity, so the identity was added to section 8d and to the section 10 Source of Truth line, which named only the creation entry point. The Method claim about a guarded reference-table block is wrong for this file: it has no AUTO-GENERATED block, so the table is edited by hand. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 20261129-142059 | 20261129-142059 | check_docs_content_policy --strict: only the pre-existing unrelated warning at docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:85. check_docs_quality, check_docs_structure on this file, check_docs_consistency --domain db, and generate_reference_table.py --check (no drift) all pass. Full gate set passes (base master). The condition names used in the 8e row are the same names row 16 documents. |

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
- **Requirement ID**: REQ-001, REQ-007
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`