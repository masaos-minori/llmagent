## Goal
- Add one clause to the Conditional GET bullet naming the connection source and the skip, so the document matches the post-change code (REQ-008).

## Scope
**Release unit**: N/A: the plan step that cites this row is the documentation step, which is not part of a release unit

## Assumptions
- `UNK-03` recommendation, not owner-confirmed: the clause is added, since the read-back found no contradictory claim and the issue's conditional deletion does not apply.
- The Conditional GET bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` states the header read, the 304 skip-persist, and the depth-limit refetch, and never states the once-per-fetcher warning nor a per-crawl connection, so nothing is reworded and the added clause is the only place naming the connection source.
- The task mapping for crawler changes in `docs/00_index.md:186` names this document, and the mapping for configuration names `docs/21_rag/rag_05_01-configuration-reference.md` at `docs/00_index.md:192`; the error-handling reference has no row for the deleted warning, so it needs no change.
- `check_canonical_document_prose.py` reports nothing for this document at HEAD: it flags unregistered canonical claims only, and this document is not registered in `config/documentation_canonical_sources.toml`, so the constraint is that the clause must not assert canonical authority.
- Post-freeze overlap on this document is compatible (plan Assumptions): `crawlrev010` writes the redirect-hop policy section and `crawlrev013` the user-agent headers; this row writes only the Conditional GET bullet.

## Design decisions
- One clause in an existing bullet, no new section: the document already owns the Conditional GET behavior, and the change is which connection the lookup uses.

## Alternatives considered
- N/A: single-bullet documentation change.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- Append one clause to the Conditional GET bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:89` stating that the lookup uses the connection the crawl session holds, and that no conditional headers are sent when the session has no open connection.
- No other section of this document changes.

### Method
- The clause must match the post-change code, so it is written after rows 1 and 2 land, not before.

### Details
- The existing wording about `documents.etag` and `documents.last_modified` stays, since the table and the header names are unchanged.

## Compatibility considerations
- No test asserts this clause, so the gate is the documentation checker named in the Validation plan.

## Security considerations
- N/A: no policy decision changes.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_canonical_document_prose.py` is green; the clause stays in the Conditional GET section and asserts no canonical authority (AC-8).
- `uv run python tools/check_docstrings.py` is green, per `rules/tool-gates.md` for a changed document.

## Completion criteria
- The bullet names the connection source and the skip, the wording matches the implemented code, and the documentation gates are green (AC-8).

## Out of Scope
- The redirect-hop policy and user-agent-header sections; the configuration reference row (row 7); the error-handling reference, which has no row to delete.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add one clause to the Conditional GET bullet | Completed | 20261217-165803 | 20261217-165803 | Document generated this cycle (row 6); `UNK-03` recommendation, not owner-confirmed Verification findings: the Conditional GET bullet is at docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:96 at HEAD, not :89, and the file is 167 lines. Applied per UNK-03: one clause appended to that bullet naming the connection the crawl session holds as the source and the skip when the session has no open connection; nothing was written to the configuration reference, which is row 7. |
| 2 | Run the documentation gates named in the Validation plan | Completed | 20261217-165803 | 20261217-165803 | Documentation gates green for this document. Gate green: ruff clean for the changed files with E402 I RUF100 F401 PLC0415, ruff format check, mypy green at 508 source files against the recorded 512, tests/rag/ingestion 530 passed against the recorded 514 baseline, tests/rag 1112 against 1050, full suite 19892 passed and 1 skipped. check_docstrings reports no new violation with 250 grandfathered, check_test_taxonomy reports no findings, check_canonical_document_prose exit 0, check_suppression_justification passes, check_config_comment_length 0 errors, check_module_size, check_docs_quality, check_docs_content_policy, check_needs_confirmation_inventory, check_mock_patch_targets, and manage_frontmatter pass, lint-imports 10 contracts kept, bandit 0 findings on the three changed source files, diff-cover 100 percent on the changed lines. run_validation_gates.py passes on all 8 changed files. |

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
- **Requirement ID**: `REQ-008` (documentation read-back and the added clause)
- **Source issue**: issues/done/20261214-221006_crawlrev006_conditional-header-dead-fallback.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-074923_crawlrev006_conditional-header-dead-fallback.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-234635
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
