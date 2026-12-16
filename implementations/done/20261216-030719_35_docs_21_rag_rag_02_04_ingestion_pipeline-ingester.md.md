## Goal

- Change the one sentence that names `scripts/rag/exceptions.py` as the home of `IngestionFailureReason` so it names `scripts/rag/enums.py`, keeping the four reason values it lists as written (REQ-005, REQ-009).

## Scope

**Release unit**: ingestion enum moved to the enum module

## Assumptions

- Verified at HEAD 146f02001: `:142-144` reads: "Reason values are the `scripts/rag/exceptions.py` `IngestionFailureReason` values (`parse_failed`, `validation_failed`, `group_validation_failed`, `storage_failed`)."
- Verified at HEAD 146f02001: the three `scripts/rag/exceptions.py` citations in `docs/21_rag/rag_05_04-error-handling-reference.md` (`:67,100,116`) stay correct after commit 3, because they cite exception classes that remain in that module (Plan row evidence).
- No closed Plan targets this page, so no gate applies and the recorded position holds until commit 3 lands (Plan row evidence).

## Design decisions

- Edit only the module path inside the sentence: the four listed values are the enum members that move unchanged, so the page's factual content about ingestion failure handling stays as written (Plan row responsibility, AC-4).
- Land it in commit 3, the commit that moves the enum, so the page never describes a home that no longer exists (Plan Release unit 3 reason, REQ-009).

## Alternatives considered

- Leave the sentence and let `piprev014` (stale docstring and documentation claims) fix it: rejected - `piprev014` audits claims about behavior, and this sentence names a module path this Plan itself makes false (Plan row evidence, UNK-03 note).
- Extend the sentence to list all six members: rejected - the page deliberately lists only the four reasons its surrounding section about transaction and storage handling discusses, and widening it is an unrelated documentation change.
- Also rewrite `docs/21_rag/rag_05_04-error-handling-reference.md`'s citations: rejected - they name exception classes that stay in `exceptions.py`, so editing them would introduce an error (Plan row evidence).

## Implementation

### Target file
`docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

### Procedure

1. Re-locate the sentence by its "Reason values are the" wording (Plan Phase 1).
2. Change `scripts/rag/exceptions.py` to `scripts/rag/enums.py` inside it (Plan Phase 4, REQ-005, REQ-009).
3. Leave the four value literals, the surrounding transaction-handling section, and every other citation untouched (Plan row responsibility).
4. Run `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` (Plan Validation plan).

### Method

- One module path inside one sentence; no section, heading, or value changes.

### Details

- This is the only documentation mention of `IngestionFailureReason` in `docs/`, which is why the Plan routes the whole documentation half of candidate 3 through this single sentence (Plan row evidence).
- `docs/21_rag/rag_05_04-error-handling-reference.md` keeps its three `scripts/rag/exceptions.py` citations, and the Plan records that explicitly so a later reviewer does not read this row as a missed edit (Plan row evidence).

## Compatibility considerations

- No pending Plan targets this page, so the edit cannot collide with another landing (Plan row evidence).

## Security considerations

- The page documents which failure reasons the ingestion pipeline records; keeping the citation truthful keeps that documentation usable for operations (Plan REQ-009).

## Rollback considerations

- Reverting commit 3 restores the sentence together with the enum's old home (Plan Release unit 3 reason).

## Validation plan

- `rg -n "scripts/rag/exceptions.py` `IngestionFailureReason" docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` returns no match, and `rg -n "scripts/rag/enums.py" docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` reports the rewritten sentence (AC-4, AC-7).
- `rg -n "parse_failed|validation_failed|group_validation_failed|storage_failed" docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` still reports the same four values (Plan row responsibility).
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` are green (Plan Validation plan).

## Completion criteria

- The ingestion page names `scripts/rag/enums.py` as the enum's home, its four listed values are unchanged, and the error-handling page's citations are untouched (REQ-005, REQ-009; AC-4, AC-7).

## Out of Scope

- `docs/21_rag/rag_05_04-error-handling-reference.md`'s exception citations; the ingestion transaction section's behavior description; the enum declaration (seq 23).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the sentence by its wording | Completed | 2026-12-16 | 2026-12-16 | REQ-005 evidence executed in piprev013 commits d583ba334 |
| 2 | Re-point the module path in the sentence to `scripts/rag/enums.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-005, REQ-009, AC-4, AC-7 executed in piprev013 commits d583ba334 |
| 3 | Run the rag docs consistency and docs quality gates | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-7 executed in piprev013 commits d583ba334 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005, REQ-009
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`

## Execution Result (2026-12-16)
- Verified and executed in Commit 3 (d583ba334): the measured sentence runs `:143-144` (plan-cited `:142-144`); the two-line form 'Reason values are the `scripts/rag/enums.py` `IngestionFailureReason` values' keeps the four reason values as written (AC-4, AC-7).
- Scope check: `rg -n IngestionFailureReason docs` shows the other two mentions (`rag_05_02-execution-guide.md:46`, `rag_05_04-error-handling-reference.md:49`) name no module, so they stay correct and untouched, as the row states; the three `scripts/rag/exceptions.py` citations in `rag_05_04` (`:67,100,116`) are likewise unchanged.
