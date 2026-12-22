## Goal
- Extend the `is_local_file_url()` predicate bullet in `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` to name the extractor and builder added beside it, so the shared-utilities doc owns the names and rules of the new pair (REQ-006, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Evidence freshness judgment: shared with the sibling documents of this Plan — the predicate bullet at `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md:51` ("is the shared local-file URL rule ... validation-failure reason.", no extractor named) verified unchanged at revision ce4c9bee2aba.
- Cross-plan overlap: no other Frozen Plan targets `rag_02_09` (`check_plan_target_overlaps.py` reports none for this file).
- 20261223 adversarial re-verification: predicate bullet confirmed unchanged at `:51`, no extractor named; overlap re-checked, none. Function names must match the sibling rag/utils document (`local_file_url_path`, `local_file_url`) exactly.

## Design decisions
- Append to the existing bullet rather than add new bullets: the doc's convention here is one bullet per shared utility rule; the extractor and builder are the same rule's helpers, so they extend the same sentence family.

## Alternatives considered
- N/A: docs-only wording change scoped to one bullet.

## Implementation
### Target file
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Procedure
- After the `is_local_file_url()` bullet at `:51`, extend it with the pair: `local_file_url_path()` returns the decoded `Path` for a `file://` URL whose authority is empty or `localhost`, and None otherwise (bare prefix, foreign authority, non-file URL); `local_file_url()` builds the stored form (`file://` plus the resolved absolute path) and is the single writer of the `file://` literal.

### Method
- Keep the existing validation-failure sentence first, append the helper descriptions in the same bullet style; no decision-table enumeration (the tests own that detail).

### Details
- Function names must match the implemented names from the sibling rag/utils document exactly.

## Compatibility considerations
- Validate only after the sibling rag/utils document lands (the gate compares doc claims against code).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (fast mode selects the docs-consistency checker for the changed `docs/` file).

## Completion criteria
- The predicate bullet names the extractor and builder with their rules (AC-5) and the docs-consistency gate reports Pass.

## Out of Scope
- The crawler pipeline doc (sibling row 7); other shared-utility bullets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the predicate bullet with the extractor and builder | Completed | 20261223 | 20261223 | Bullet extended at `:51`; names match the landed sibling code (`local_file_url_path`, `local_file_url`) |
| 2 | Run the documentation checkers via `uv run python tools/run_validation_gates.py` | Completed | 20261223 | 20261223 | Fast gates Pass; `check_docs_consistency.py --domain rag` Pass (20261223) |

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
- **Requirement ID**: `REQ-006` (shared-utilities doc names the extractor and builder)
- **Source issue**: `issues/done/20261221-045559_crawlrev005_file-url-predicate-residue.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-190958_crawlrev005_file-url-predicate-residue.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-200149
- **Related target files**: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`
