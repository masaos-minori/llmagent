## Goal

Restate the `memory_links` clause in the `session.sqlite` schema paragraph with the foreign key and
cascade the DDL actually declares, and label the four Session memory tables as the legacy shape
`SHARED-003` tracks, so the schema reference matches `scripts/db/schema_sql.py` (`REQ-001`).

## Scope
**Release unit**: N/A: no release unit; documentation-only change

Plan Phase 1. One paragraph at `docs/41_db/db_02_architecture_and_schema-schema-reference.md:36` is
rewritten; `:38-40` (the `memories.session_id` provenance paragraphs) stay byte-identical. Lands in the
same commit as procedures 02, 03, 04 and 05 of this pass, with no `scripts/`, `config/`, or `registry/`
change.

## Assumptions

- Re-verified 2026-11-30 at `db652d4d4`: `:36` describes `session.sqlite` in one sentence and calls
  `memory_links` a "many-to-many deduplication table, composite PK, no FK, `INSERT OR IGNORE`". The DDL
  declares `src_id` and `dst_id` as `TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE`
  (`scripts/db/schema_sql.py:126-127`) with `PRIMARY KEY (src_id, dst_id)` at `:128`, so the FK half of
  the claim is false and the cascade is the behaviour that currently carries a memory deletion into its
  relation rows.
- `INSERT OR IGNORE` is accurate: `scripts/agent/memory/ingestion.py:216` writes
  `INSERT OR IGNORE INTO memory_links(src_id, dst_id) VALUES (?,?)`. Keep that phrase in the corrected
  clause; only the FK half changes.
- Cascade deletion is exercised in code today by explicit deletes as well as by the foreign key:
  `scripts/db/store_impl.py:208,210` and `scripts/agent/memory/write_ops.py:162-163` remove `src_id` and
  `dst_id` rows, and `scripts/db/session_consistency.py:43-48` counts orphan `memory_links` rows. The
  paragraph states the declared constraint, not the application-level cleanup.
- The four memory tables the sentence lists today are `memories` (`scripts/db/schema_sql.py:100-118`),
  `memories_fts` (`:119-124`), `memory_links` (`:125-129`), and `memories_vec` (`:142-146`); the legacy
  markers they carry are the `memory_type` CHECK with the `semantic` alternative (`:102`) and the
  `pinned` column (`:115`).
- `SHARED-003` is the ledger entry that tracks this surface
  (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:194-213`, `Observed
  Implementation` at `:209`), and procedure 03 is the document that enlarges it. The label written here
  must name the same ID.
- The file is 8476 B today and `MAX_SIZE` is 32768 (`tools/check_docs_structure.py:41`), so this paragraph
  needs no entry in `tools/_docs_size_exceptions.py`; procedure 04 concerns the ledger, not this file.
- `docs/00_index.md` does not name `db_02` in its "Document References by Task" table; the document is
  reached through `docs/41_db/db_01_architecture_and_schema-overview-and-config.md:12`. No index change is
  part of this procedure.

## Design decisions

- Rewrite only the `memory_links` clause plus a legacy-shape label on the four memory tables, inside the
  existing sentence at `:36`. Adding a heading or a new paragraph would move every following line in a
  document that other procedures (adrr012's frozen row) also target.
- State the implemented shape and cite the ledger ID rather than proposing a target shape: the
  disposition of `memory_links` (renamed, replaced, or kept) is the undecided relation question the Plan
  records as UNK-01, and `REQ-007` forbids writing a shape.
- Name `SHARED-003` in the paragraph instead of describing the deviation in prose, so a reader who lands
  on the schema reference is sent to the entry that carries the removal inventory and the
  ADR-008 Decision Detail #27 gate (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`).

## Alternatives considered

- Delete the four memory tables from the paragraph because the approved model does not permit them:
  rejected, the tables exist in the DDL today and `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
  is the schema reference; documenting a DDL that omits them would be a new inaccuracy.
- Add a `## Migration Notes` block for the future cutover: rejected, the cutover is blocked by ADR-008
  Decision Detail #27 (`:143`), this Plan changes no DDL, and the rules the Plan records for the cutover
  (archive-and-recreate, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:138`) live in the
  Session-DB document (`docs/23_agent/agent_09_01_data-layer-session-db.md:64`), not here.
- Also restate the `memories.session_id` provenance paragraphs at `:38-40`: rejected, they are accurate
  against the DDL comment block at `scripts/db/schema_sql.py:104-106`, and the frozen row names them as
  unchanged.

## Implementation
### Target file
`docs/41_db/db_02_architecture_and_schema-schema-reference.md`

### Procedure

1. Read the `memory_links` clause in the `## 6. session.sqlite Schema` paragraph at `:36` and the DDL it
   describes (`scripts/db/schema_sql.py:125-129`) side by side before editing.
2. Replace the clause's "composite PK, no FK, `INSERT OR IGNORE`" tail with the declared shape: composite
   primary key on `(src_id, dst_id)`, both columns `REFERENCES memories(memory_id) ON DELETE CASCADE`,
   written with `INSERT OR IGNORE`.
3. Append the legacy-shape label to the four memory tables named in the same sentence
   (`memories`, `memories_fts`, `memories_vec`, `memory_links`), citing `SHARED-003`.
4. Leave `:38-40` byte-identical, leave the `sessions`, `messages`, and `session_diagnostics` clauses of
   `:36` byte-identical, and change no other section of the document.
5. Run the validation plan below.

### Method

```markdown
# :36 (Before -> After, the `memory_links` clause inside the existing sentence).
# Before:
`memory_links` (many-to-many deduplication table, composite PK, no FK, `INSERT OR IGNORE`)
# After:
`memory_links` (many-to-many deduplication table, composite PK on `src_id, dst_id`, both columns
`REFERENCES memories(memory_id) ON DELETE CASCADE`, written with `INSERT OR IGNORE`)

# :36 (legacy-shape label, appended to the four memory tables named in the same sentence):
# After, in the sentence's existing position:
... `memories`, `memories_fts`, `memories_vec`, and `memory_links` are the legacy memory shape tracked
by Known Issue SHARED-003; the approved model (ADR-008 Decision Detail #24) has no Semantic Memory and no
pin state.
```

### Details

- The After text is a shape, not a literal: keep the sentence's existing clause order and half-width
  punctuation, and keep the whole edit inside the existing paragraph so no heading or blank line is added.
- Write the ledger ID as plain text, with no Markdown link and no backticked path.
  `check_docs_structure.py`'s `check_links()` (`tools/check_docs_structure.py:223`) resolves every link
  target, and its front-matter coverage rule reports a body-referenced document that is absent from
  `related:` (`:355-362`); this document's `related:` (`:8-13`) does not list
  `governance_03_issue-and-uncertainty-management.md`, so a path here would be a new finding. Name the
  ledger by its Known Issue ID only, the way `docs/23_agent/agent_09_01_data-layer-session-db.md:58` cites
  `SHARED-005` (correction 20261130-214750, from Step 3a).
- The label text must not add a new body section or a body code reference: `check_docs_structure.py`
  requires the `## Keywords` section (`tools/check_docs_structure.py:218-219`) and scans body references
  against the document body (`:358-359`), so a new `` `path` `` backreference in the paragraph would be a
  new finding to resolve. Name the ledger by its Known Issue ID, as the other governance documents do.
- The label's ADR citation is Decision Detail #24 at `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:140`.

## Compatibility considerations

- `docs/41_db/db_02_architecture_and_schema-schema-reference.md` is also a frozen target of
  `plans/20261128-234157_adrr012_docs-size-inventory.md` (`tools/check_plan_target_rows.py` reports the
  overlap). If adrr012 lands first, re-read `:36` before editing: line numbers and the sentence's content
  may have moved, and procedure 04's byte counts must be taken from the tree after both edits.
- `docs/40_shared/shared_01_overview.md`, `docs/21_rag/rag_01_system_overview.md`,
  `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, and four other documents link
  this file (`grep` over `docs/` finds them); none of them quote the `memory_links` clause, so no second
  document needs the same correction in this Plan.
- The ADR `## Known Deviations` bullets (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:373-377`)
  are not edited; `tools/check_known_deviation_sync.py` compares IDs and headings, and this Plan changes
  neither.

## Security considerations

`N/A: documentation correction. The constraint it records accurately — the cascade from a memory row into
its `memory_links` rows — is the behaviour that makes memory deletion destructive, so stating it correctly
is what keeps an operator from assuming a memory row can be removed in isolation.`

## Rollback considerations

`N/A: revert the commit` (single paragraph). Reverting only this file while keeping procedure 03 leaves
the ledger's removal inventory describing a surface the schema reference still mis-states, which is the
finding this Plan closes.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md" --check-duplicates` -> no new finding for
   this file and no size breach. (correction 20261130-214750, from Step 3a: the command does not exit 0
   today — it reports 86 pre-existing duplicate-link findings across `docs/`; the same command without
   `--check-duplicates` exits 0. CI runs the duplicate check as a `continue-on-error` step
   (`governance-docs-consistency.yml:92,95`) and the blocking structural step at `:89` without the flag, so
   the pass condition here is "the finding set does not gain an entry for this file".)
2. `uv run python tools/check_docs_quality.py` -> exit 0 ("No issues found" today).
3. `uv run python tools/check_docs_consistency.py --domain db` -> exit 0 ("No issues found" today; the db
   domain maps to `docs/41_db`, `tools/check_docs_consistency.py:70,83`).
4. Manual diff check against the DDL: the corrected clause matches
   `scripts/db/schema_sql.py:126-128` (foreign key text, `ON DELETE CASCADE`, `PRIMARY KEY (src_id, dst_id)`)
   and `scripts/agent/memory/ingestion.py:216` (`INSERT OR IGNORE`) (AC-1).
5. `git diff --stat` for this file shows one changed paragraph and `:38-40` unchanged (AC-1).

## Completion criteria

- The `memory_links` clause states the composite primary key, the foreign key to `memories(memory_id)`, and
  `ON DELETE CASCADE`; the "no FK" wording is gone (AC-1).
- `memories`, `memories_fts`, `memories_vec`, and `memory_links` are labelled as the `SHARED-003` legacy
  shape inside the same paragraph (AC-1).
- `docs/23_agent/agent_09_01_data-layer-session-db.md`-style delegation text is not introduced: the
  paragraph names no canonical Episodic table or column (AC-7).
- The checkers in the Validation plan report no finding for this file and no size breach; the duplicate-link
  run keeps its 86-finding pre-existing baseline unchanged (correction 20261130-214750: "exit 0" is not the
  current baseline for the `--check-duplicates` run).

## Out of Scope

- Any change to `memories.session_id` provenance text (`:38-40`), the `sessions`, `messages`, or
  `session_diagnostics` clauses, or any other section of the document.
- Any DDL change: `scripts/db/schema_sql.py` is read, not edited (`REQ-007`).
- Renaming, replacing, or removing `memory_links` or its cascade (UNK-01, owned by amem003).
- Edits to `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` or the invariant matrix rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the `:36` clause against `scripts/db/schema_sql.py:125-129` | Completed | 20261130-214905 | 20261130-214905 | REQ-001 — verified against source at HEAD; stale references clean (detect_stale_references exit 0); Step 3a corrections: (a) --check-duplicates baseline is 86 pre-existing findings not exit 0, (b) ledger ID written as plain text because db_02 related: does not list governance_03. Files: docs/41_db/db_02_architecture_and_schema-schema-reference.md |
| 2 | Rewrite the `memory_links` clause | Completed | 20261130-215054 | 20261130-215054 | REQ-001/AC-1 - clause rewritten: composite PK on src_id and dst_id, FK to memories(memory_id) ON DELETE CASCADE, INSERT OR IGNORE kept; the no FK wording is gone. |
| 3 | Add the `SHARED-003` legacy-shape label | Completed | 20261130-215054 | 20261130-215054 | REQ-001/AC-1 - legacy-shape label appended inside the same paragraph, written as plain-text SHARED-003 with no link (per the Step 3a correction). |
| 4 | Run the docs structure, quality, and db-domain checkers | Completed | 20261130-215054 | 20261130-215054 | REQ-001/AC-1 - docs gates run: check_docs_structure --check-duplicates 86 findings (pre-existing baseline unchanged, no entry for this file), the same command without the flag exits 0; check_docs_quality exit 0; check_docs_consistency --domain db exit 0; check_docs_content_policy --strict pre-existing 1 warning unchanged; check_db_separation and check_needs_confirmation_inventory exit 0; check_issue_inventory_conformance pre-existing AAL-042 error at :664 unchanged. Diff: one changed paragraph, lines 38-40 unchanged. Test run: N/A, documentation-only change. |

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
- **Requirement ID**: `REQ-001` (the session-schema reference describes the session memory tables as implemented)
- **Source issue**: issues/done/20261125-103316_adrr010_agent-memory-schema.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-223708_adrr010_agent-memory-schema.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-103056
- **Related target files**: `docs/41_db/db_02_architecture_and_schema-schema-reference.md`
