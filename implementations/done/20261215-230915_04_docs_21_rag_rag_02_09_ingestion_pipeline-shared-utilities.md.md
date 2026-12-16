## Goal
- Delete the `cosine_sim()` bullet from the `**Vectors**` group of `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` in the same Plan Phase 3 commit that deletes the helper, leaving `floats_to_blob()` and every other inventory entry intact (REQ-005, REQ-007).

## Scope
**Release unit**: unconsumed vector helper removal

## Assumptions
- Verified at HEAD 146f02001: `:32` is the `**Vectors**` group heading, `:34` is the single `cosine_sim()` bullet ("returns cosine similarity and returns `0.0` when either vector has zero magnitude"), and `:35` is the `floats_to_blob()` bullet that stays. Matches the Plan's recorded evidence.
- `Gated`: `plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md` phase 9 ("Record the helpers in the utilities inventory") adds `format_chunk_content` and `chunk_label` bullets to this same Shared Utilities Detail section, shifting the cited lines. That Plan is Frozen and archived but its phase is unexecuted, so the bullet must be located by content before deletion (Plan Depends-on).
- The `check_function_references` path in `tools/_docs_consistency_lib.py` fails when a `def` under `scripts/` disappears while a documentation page still references it, so this deletion rides in the same commit as seq 01's helper deletion and seq 02's suite deletion (REQ-005; Plan Step 8 analysis).

## Design decisions
- Delete only the bullet, keep the `**Vectors**` heading: `floats_to_blob()` remains under it, so the group is not stranded (Plan target-row evidence).
- No replacement text (no "removed" note): the page is an inventory of live helpers, and the reintroduction guard (seq 03) is the enforcement of the removal (Plan Design decision 1).

## Alternatives considered
- Rewriting the bullet to say the helper was removed - rejected: the documentation is a current-state inventory, and a stale-claim sentence is exactly what `piprev014` audits against; the guard module records the removal instead.
- Deferring the deletion to Plan Phase 4 - rejected by the same-commit rule above: splitting the code and documentation deletions fails `check_function_references` (Plan Validation quality row).

## Implementation
### Target file
`docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`

### Procedure
1. In the Plan Phase 3 commit, re-read the page after the piprev002 phase 9 bullets land, locate the `cosine_sim()` bullet by its text under the `**Vectors**` heading, and delete that single bullet line together with no other line in the section (Plan Phase 3; REQ-005).
2. Confirm `floats_to_blob()` remains the group's first bullet and the group heading stays, then record the deletion in the same commit message as the helper and suite deletions (REQ-005, REQ-001 baselines).

### Method
- Content-anchored deletion of the named bullet, verified by `rg -n "cosine_sim" docs` (no match in this page) and `uv run python -m tools.check_compat_shims --check-doc-symbols` after the commit (AC-2).

### Details
- Keep the module intro at `:30`, the `**Text normalization**` group, the sanitizer contracts at `:43-45`, and the ingestion prose untouched (REQ-007).
- Do not add any pointer to the guard module in this page; the Plan's Scope does not extend the inventory beyond helper facts (REQ-006).

## Compatibility considerations
- `uv run python -m tools.check_compat_shims --check-doc-symbols` must stay clean with the helper gone from both the code and this page in the same commit (REQ-001 baselines).
- `rg -n "cosine_sim" docs` must return no match after the Phase 3 commit (AC-2).
- The piprev002 phase 9 helper bullets and this deletion touch different bullets of the same section, so the relation is ordering, not contradiction (Plan overlap analysis).

## Security considerations
- N/A: documentation inventory edit only; no contract or behavior text changes (REQ-007).

## Rollback considerations
- Reverting the Phase 3 commit restores this bullet together with the helper, the suite, the guard assertion, and the seq 05 cross-reference sentence as one unit (Plan Release unit "unconsumed vector helper removal").

## Validation plan
- `rg -n "cosine_sim" docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md` returns no match (AC-2).
- `uv run python -m tools.check_compat_shims --check-doc-symbols` passes (Plan gate set).
- `uv run python tools/generate_reference_table.py --check` stays clean: this page's edits are prose only and the generated reference content is configuration tables (Plan Compatibility).
- Executed 2026-12-16 (commit deff26f6b): the bullet was still at `:34` at execution - the landed piprev002 phase 9 bullets did not shift this section - and was deleted by its content; the `**Vectors**` heading at `:32` and the `floats_to_blob()` bullet (now `:34`) are intact, no removal annotation. `rg cosine_sim` on the page returns no match; `--check-doc-symbols`, `check_docs_quality.py`, and `check_docs_consistency.py --domain rag` all clean in the Phase 4 pass.

## Completion criteria
- The `cosine_sim()` bullet is gone, the `**Vectors**` group still documents `floats_to_blob()`, no documentation page references the helper, and the deletion rode in the Phase 3 commit (REQ-005; AC-2).

## Out of Scope
- The helper and suite deletions (seq 01, 02), the cross-reference sentence in the query-pipeline page (seq 05), the helper bullets `format_chunk_content` and `chunk_label` (`piprev002` phase 9), the module docstring of `scripts/rag/utils.py` (`piprev014`), and merging this page (`piprev013` rejects candidates above 2 KB).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the `cosine_sim()` bullet in the Phase 3 commit (Plan Phase 3) | Completed | 2026-12-16 | 2026-12-16 | REQ-005; Gated: plans/done/20261215-072405_piprev002_dedupe-chunk-formatting-sites.md phase 9 - adds bullets to this section and shifts the cited lines |
| 2 | Run the rg and doc-symbol checks after the commit (Plan Phases 3, 5) | Completed | 2026-12-16 | 2026-12-16 | AC-2 |
| 3 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-16 | 2026-12-16 | N/A: this row is the documentation edit |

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
- **Requirement ID**: REQ-005, REQ-007
- **Source issue**: issues/20261214-204006_piprev006_delete-dead-utils-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-090628_piprev006_delete-dead-utils-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-230915
- **Related target files**: `docs/21_rag/rag_02_09_ingestion_pipeline-shared-utilities.md`
