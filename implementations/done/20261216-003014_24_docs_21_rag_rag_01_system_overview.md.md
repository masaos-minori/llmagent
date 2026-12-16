## Goal
- Widen the `sqlite_vec_so` attribution in the system overview's prerequisites table so the key is not attributed to `config/ingester.toml` alone, while keeping the missing-file sentence that already follows the table (REQ-015, AC-7).

## Scope
**Release unit**: documentation and hand-off

## Assumptions
- Verified at HEAD 146f02001: `## Prerequisites` at `:130`, its table header `| Requirement | Verification Command |` at `:132` and `|---|---|` at `:133`, and the body at `:134-137`, where the `sqlite-vec` row at `:135` reads `` | `sqlite-vec` extension loadable | the file at `sqlite_vec_so` (see `config/ingester.toml`) exists | ``. The `**sqlite-vec extension:**` sentence at `:149` states that a missing file at `sqlite_vec_so` means the extension cannot be loaded. Matches the row's Repository Evidence (`:135`, `:149`).
- Three shipped configuration files supply the key at HEAD: `config/agent.toml:12`, `config/ingester.toml:43`, and `config/rag_pipeline_mcp_server.toml:48`, all to the same packaged path (row Repository Evidence).
- No cross-plan `Gated` overlap applies to this page: the Plan's nine recorded overlaps name the two configuration modules, four test modules, and the two other documentation pages - not `docs/21_rag/rag_01_system_overview.md` (Plan Assumptions, Step 8b).
- `rg -n "30|30000" docs/21_rag` currently returns no match, so this page is already free of the connection values and must stay so (AC-7).

## Design decisions
- Change only the parenthetical attribution in the `:135` cell and keep the verification wording: REQ-015 names one requirement-table cell, and the row's operational claim - the file at `sqlite_vec_so` must exist - stays exactly as written (REQ-015).
- Name the supplying files by path rather than describing the layers: the table's purpose is to tell an operator which file to look at, and the two additional files are `config/agent.toml` and `config/rag_pipeline_mcp_server.toml`, which this Plan makes load-bearing for the rag layer by making the key required when `use_search=True` (REQ-005, REQ-015).
- Keep `:149`'s sentence byte-identical: it states the missing-file consequence, which remains true and is not this row's edit region (REQ-015).
- No numeric connection value and no "removed", "previously", or "no longer" phrasing appears in the new text, per AC-7 (AC-7).

## Alternatives considered
- Add a separate prerequisites row for the rag-pipeline MCP server's `sqlite_vec_so`: rejected - the requirement being verified is the same file existing, and REQ-015 names widening the existing cell rather than a second row (REQ-015).
- Rewrite `:149` to mention the three files too: rejected - the sentence is about the missing-file consequence, and REQ-015 explicitly says to keep it (REQ-015).
- Drop the parenthetical file reference entirely so the page stops naming files: rejected - the cell's verification value depends on naming where the key lives, and the Plan's fix is to name all three rather than none (REQ-015).
- State that the key is now required by the rag layer in this cell: rejected - the requirement statement belongs to the configuration reference (seq 22), and repeating it here splits one contract across two pages (REQ-005, REQ-015).

## Implementation
### Target file
`docs/21_rag/rag_01_system_overview.md`

### Procedure
1. In the Commit 5 commit, re-locate the `sqlite-vec` prerequisites row at `:135` by content and widen its parenthetical so `sqlite_vec_so` is attributed to `config/ingester.toml`, `config/agent.toml`, and `config/rag_pipeline_mcp_server.toml` rather than to `config/ingester.toml` alone, leaving the "the file at `sqlite_vec_so` ... exists" wording otherwise intact (REQ-015).
2. Confirm the table still has the same two-column shape and that the neighboring rows at `:134`, `:136`, and `:137` are byte-identical, and confirm `:149`'s missing-file sentence is unchanged (REQ-015).
3. Run `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` and confirm no finding (Plan Phase 6, Validation plan).

### Method
- One table cell widened in one row; the executable proof is the documentation checker set plus the neighboring-row byte-identity check.

### Details
- The page is the one the Plan's documentation-scope row designates as "the page that tells an operator which file supplies `sqlite_vec_so`", which is why the attribution rather than the requirement statement is what changes here (Plan Documentation Impact).
- The embedding server rows at `:134` and `:139` and the `/health` troubleshooting block at `:143-147` are unrelated surfaces this row leaves byte-identical (REQ-015).
- The configuration-files row at `:136` lists `config/crawler.toml`, `config/chunk_splitter.toml`, and `config/ingester.toml` for the ingestion path; this row does not extend that list, because its subject is the `sqlite_vec_so` key specifically (REQ-015).

## Compatibility considerations
- This row lands in Commit 5 and is independent of the code commits in one respect - the three files already supply the key at HEAD - but the Plan records it as part of the documentation unit because the key becomes required in the rag layer only after Commit 2 and Commit 3 land (REQ-005, REQ-015).
- Blast radius is documentation only; no code imports this page, and the two checkers named in the Validation plan are the only consumers (Affected areas).

## Security considerations
- No security surface changes. The change reduces the chance an operator edits only `config/ingester.toml` while the agent or MCP-server process reads a different copy of the key (AC-7).

## Rollback considerations
- Revert with Commit 5: reverting this page alone restores the single-file attribution while the rag layer still requires the key in two other files, so any rollback must be the whole Commit 5 unit to keep prose and code consistent (REQ-015).

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain rag` and `uv run python tools/check_docs_quality.py` report no finding (REQ-015, Validation plan).
- `uv run python -m tools.check_compat_shims --check-removed-names --check-doc-symbols` reports no finding for this page (AC-7).
- `rg -n "sqlite_vec_so" docs/21_rag/rag_01_system_overview.md` matches the widened prerequisites row and the unchanged `:149` sentence, and `rg -n "30|30000" docs/21_rag` still returns no match (AC-7).

## Completion criteria
- The prerequisites row names all three supplying files, `:149` is unchanged, the table shape and neighboring rows are intact, and both documentation checkers report no finding (REQ-015; AC-7).

## Out of Scope
- `docs/21_rag/rag_05_01-configuration-reference.md` and `docs/21_rag/rag_05_04-error-handling-reference.md` (seq 22 and seq 23); the ingestion configuration-files row at `:136`; the `/health` troubleshooting block; the code-side resolver and connection edits that make the key required (seq 04 and seq 05).

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `sqlite-vec` prerequisites row and confirm the three shipped files supply the key | Completed | 2026-12-16 | 2026-12-16 | REQ-015 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 2 | Widen the attribution in that row | Completed | 2026-12-16 | 2026-12-16 | REQ-015 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |
| 3 | Run the documentation checker set | Completed | 2026-12-16 | 2026-12-16 | AC-7 ; executed in Commit 5 d36b477cc; gates green at Plan Phase 5 |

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
- **Requirement ID**: REQ-015
- **Source issue**: issues/20261214-204009_piprev009_sqlite-default-conflict.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-110742_piprev009_sqlite-default-conflict.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-003014
- **Related target files**: `docs/21_rag/rag_01_system_overview.md`
## Execution Result (2026-12-16)
- Anchor re-confirmed at HEAD: the prerequisites-table row attributing `sqlite_vec_so` to `config/ingester.toml` only was byte-identical to the record.
- Executed in Commit 5 (d36b477cc): the row now attributes `sqlite_vec_so` to `config/ingester.toml`, `config/agent.toml` and `config/rag_pipeline_mcp_server.toml`, matching the three shipped configs that carry the key. Docs gates after the edit: `check_docs_quality.py`, `check_docs_consistency.py --domain rag`, `check_compat_shims.py --check-removed-names --check-doc-symbols`, and `run_validation_gates.py` all clean.
