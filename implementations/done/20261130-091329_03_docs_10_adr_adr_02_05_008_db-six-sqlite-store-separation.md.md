## Goal

Rewrite ADR-008's `### Automated Tests` INV-19 evidence row and the trailing `INV-19 is Partial (…)` clause
of its `### Manual Review` bullet in
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, so the canonical evidence record states the
six-store coverage procedure 01 lands and names the scope that remains unverified (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 04, 05, 07, 08 and after procedures 01 and 02: the body row's claim
must describe behaviour that already exists, the matrix row (04) mirrors this row, and the byte growth needs
procedure 05's re-accepted ceiling in the same commit.

## Assumptions

- Line citations re-verified 2026-11-30 at `eb8797995` before editing: `:323`, `:325`, `:327-328`, `:330`,
  `:357`, `:362`, `:283`, `:454` all resolve unchanged; before size 55499 B confirmed. Note: the AC-9 grep
  counts citation *lines* (the `:330` line holds five `::` tokens); its pre-change value is 2 and stayed 2.

- Line citations re-verified 2026-11-30 at `db652d4d4`: the `## Verification` heading is `:323`, the
  `### Automated Tests` heading is `:325` with its `Test | Verifies | Type | Blocking | Implementation`
  header at `:327` and separator at `:328`; the row being rewritten is `:330`; the `### Manual Review`
  heading is `:357` and the bullet carrying the INV-19 clause is `:362` (the same line also carries the
  INV-20, INV-21, INV-22 and INV-23 text, which stays unchanged). `INV-19`'s invariant text is `:283` and
  is not edited; the MDQ table inventory item is `:454`; the `## Decision` store table ends at `:111`.
- The file is 55499 B, exactly the ceiling recorded at `tools/_docs_size_exceptions.py:71`, so any net
  growth fails `check_size()` (`tools/check_docs_structure.py:80-81`) unless procedure 05 re-accepts the
  measured value in the same commit.
- `tools/check_adr_preservation.py` treats the whole body's set of `` `path.py::node` `` tokens as
  immutable: every removed or added token is an `ERROR` (`:61`, `:155-160`). The five citations in the
  `:330` Implementation cell are therefore copied verbatim and no new citation is added anywhere in the
  file (`AC-9`).
- Section-level protection: `Known Deviations` and `Approval` changes are `ERROR` (`:70`, `:162-164`);
  `Decision`, `Failure Policy`, `Data Ownership and Persistence`, and `Invariants` changes are `WARNING`
  (`:71-76`, `:165-166`); `## Verification` (which contains both edited subsections) carries no restriction.
  `Related ADRs` and `Implementation References` list items are `ERROR` when added or changed
  (`:147-153`), so `:454`'s stale `scripts/mcp_servers/mdq/db_schema.py` attribution is not touched here.
- `tools/_adr_matrix_core.py:123-135` reads the body's `### Automated Tests` rows and
  `check_body_index_agreement()` (`:209-238`) compares the file-level citations of a body row with the
  matrix row at `docs/10_adr/adr_01_index.md:220`; the body row keeps citing
  `tools/check_db_separation.py` and `tests/tools/test_check_db_separation.py`, and the new matrix citations
  point at the same two files, so containment holds. `check_index_only_evidence()` (`:252-278`) requires the
  body to record some test evidence for an invariant the matrix cites, which the existing citations already
  provide.

## Design decisions

- The row's Test cell restates what the checker now proves for six stores (ownership, cross-store foreign
  keys, six distinct store-named paths, no `ATTACH`, no schema-qualified access) rather than "the four
  platform-domain database paths are distinct files", and its `INV-19` parenthetical replaces
  "the five stores including `mcp_dedup.sqlite`; `mdq.sqlite` is not verified" with the registered MDQ scope
  plus the recorded shared-name exception.
- The remaining gaps are named once, in the `### Manual Review` clause, not in the `### Automated Tests`
  row: the row records automated evidence, the Manual Review subsection records what a human still has to
  cover. Procedure 04's `Unverified scope:` cell states the same two items in the same words.
- `Blocking` stays `Yes` and `Type` stays `Static check` for this row: a Gate change is Plan UNK-02 and is a
  maintainer decision, not a consequence of this edit.

## Alternatives considered

- Add the five new fixture node ids to the row's Implementation cell: rejected, each added token is an
  `ERROR` from `tools/check_adr_preservation.py:155-160` (`AC-9`), and the citation split the Plan chose puts
  the new nodes in the matrix row only (procedure 04).
- Add a new `### Automated Tests` row for the MDQ store: rejected, the row would duplicate the existing
  invariant mapping (`INV-19` already maps to this row through `tools/_adr_matrix_core.py:123-135`) and would
  grow the file further with no additional evidence.
- Leave the `### Manual Review` clause as it is: rejected, once `mdq.sqlite` is covered its claim
  ("`mdq.sqlite` is not … covered by a real automated test") is false, and `AC-7` requires the matrix row and
  the body to agree.

## Implementation
### Target file
`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`

### Procedure

1. Replace the single line at `:330` with the After row in the Method block, keeping the Implementation
   cell's five `` `path.py::node` `` tokens byte-identical and keeping `Static check` and `Yes`.
2. In the bullet at `:362`, replace only the trailing clause that starts `INV-19 is Partial (` with the After
   clause in the Method block; the INV-20, INV-21, INV-22 and INV-23 sentences before it, their three cited
   node ids, their `Expected evidence:` and `Cadence:` sentences stay byte-identical.
3. Change nothing else in the file: `:283`, the `## Decision` store table (`:84-111`), `## Known Deviations`,
   `## Approval`, `## Related ADRs`, `## Implementation References` (including `:454`), and the front matter
   stay byte-identical.
4. Measure the resulting byte count and hand it to procedure 05; run the Phase 2 gate set (AC-7 to AC-9).

### Method

```text
# Row :330. Before (claim cell and invariant cell):
| The platform-domain database boundary holds: each table is created only in its owning database, no DDL
  foreign key crosses databases, the four platform-domain database paths are distinct files, and no `ATTACH`
  or schema-qualified `FROM`/`JOIN` exists in `scripts/` SQL | INV-01, INV-02, INV-03, INV-04, INV-05, INV-19
  (the five stores including `mcp_dedup.sqlite`; `mdq.sqlite` is not verified) | Static check | Yes | … |
# After (one physical line; Implementation cell copied byte-identical):
| The platform-domain database boundary holds: each table is created only in its owning database, no DDL
  foreign key crosses databases, the six store paths are distinct files named after their store, and no
  `ATTACH` or schema-qualified `FROM`/`JOIN` exists in `scripts/` SQL | INV-01, INV-02, INV-03, INV-04,
  INV-05, INV-19 (the six stores including `mcp_dedup.sqlite` and `mdq.sqlite`; `documents`, `chunks`, and
  `chunks_fts` are shared by `rag.sqlite` and `mdq.sqlite` under the checker's recorded name allowlist)
  | Static check | Yes | … |

# The Implementation cell stays exactly as at :330 today:
`tools/check_db_separation.py` (CI `lint` job and the deploy pre-deploy check),
`tests/tools/test_check_db_separation.py::test_live_repository_has_no_violations`,
`tests/tools/test_check_db_separation.py::test_detects_table_in_wrong_database`,
`tests/tools/test_check_db_separation.py::test_detects_cross_db_foreign_key`,
`tests/tools/test_check_db_separation.py::test_detects_shared_physical_path`,
`tests/tools/test_check_db_separation.py::test_detects_attach_and_qualified_access`

# Bullet :362, trailing clause. Before:
INV-19 is Partial (`mcp_dedup.sqlite` is covered for ownership and path by `tools/check_db_separation.py`;
`mdq.sqlite` is not): the six-store scope stays Not verified until `mdq.sqlite` is covered by a real
automated test
# After:
INV-19 is Partial (all six stores are covered for table ownership, store-path naming and distinctness,
cross-store foreign keys, `ATTACH`, and schema-qualified access by `tools/check_db_separation.py`): the
remaining scope is schema-qualified access written with the `mcp_dedup.` alias, which `_QUALIFIED_RE` does
not match, and stores opened at paths outside the six registered store-path values
```

### Details

- The Method block wraps the row for readability; each row is one physical line in the file. Apply the edit
  as a line replacement, not a rewrap.
- `mdq.sqlite` is named in the row's parenthetical, so the row must be committed only after procedure 01
  registers the store and procedure 02's `test_mdq_store_registered_in_ownership_inventory` passes; otherwise
  the body would record evidence that does not exist.
- Do not restate the allowlist as an `Exception:` reference: the approved-exception grammar
  (`tools/check_adr_invariant_matrix.py:111`) belongs to matrix `Not verified` rows, not to the ADR body.

## Compatibility considerations

- The same file is also targeted by `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`
  (`tools/check_plan_target_rows.py` overlap note). Judged compatible and sequencing-only: this Plan edits
  `:330` and `:362`; adrr012 migrates Decision item identifiers. Re-verify the line numbers before editing if
  adrr012 lands first.
- Procedure 05 re-accepts the ceiling at the measured byte count with a dated comment naming this Plan; the
  before value is 55499 (`tools/_docs_size_exceptions.py:71`).
- Procedure 04's matrix row and procedure 07's manifest entry mirror this row's scope wording; the two gap
  statements must stay identical in wording so a reader cannot read them as two different gaps.

## Security considerations

`N/A: evidence-record edit; the enforcement it records is implemented in procedure 01 and proved by
procedure 02.`

## Rollback considerations

`N/A: revert the commit`, which restores the five-store claim, the "not verified" parenthetical, and the
Manual Review gap clause together with the checker extensions, matrix row, manifest entry, and ceiling.

## Validation plan

1. `uv run python tools/check_adr_preservation.py --base <pre-change commit>` -> no ERROR and no WARNING for
   this file, which proves the five citations are intact and no token was added (`AC-9`).
2. `uv run python tools/check_adr_invariant_matrix.py` -> exit 0 with procedure 04 applied: no body/index
   containment issue and no `Manual`/`Partial` field error (`AC-7`).
3. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> exit 0 only together with procedure 05's
   re-accepted ceiling (`AC-8`). No `--area adr` invocation is valid for `docs/10_adr/`: the files carry Front
   Matter `area: governance`, and `--area` asserts the Front Matter value (`tools/check_docs_structure.py:111-113`).
4. `git diff -- docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` review: only `:330` and the
   `:362` trailing clause changed (`AC-8`).
5. `grep -c 'tests/tools/test_check_db_separation.py::' docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
   -> unchanged from the pre-change count (`AC-9`).

## Completion criteria

- The `### Automated Tests` row covering `INV-19` states six-store coverage, names `mdq.sqlite`, and records
  the shared-name allowlist exception, with its five citation tokens unchanged.
- The `### Manual Review` bullet no longer claims `mdq.sqlite` is uncovered, and names the `mcp_dedup.`
  alias and the beyond-registered-paths scope instead.
- `check_adr_preservation.py` reports no ERROR and no WARNING for the file, and `check_docs_structure.py`
  passes with procedure 05's ceiling (`AC-8`, `AC-9`).

## Out of Scope

- `INV-19`'s invariant text at `:283`, the `## Decision` store table (`:84-111`), and the
  `## Implementation References` attribution at `:454` (Plan UNK-03, UNK-04).
- The Gate value for the row (Plan UNK-02) and any new test citation (Plan AC-9).
- The matrix row, manifest entry, ceiling, and tool-description row (procedures 04, 07, 05, 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `### Automated Tests` row at `:330` and the `:362` trailing clause | Completed | 2026-11-30 | 2026-11-30 | REQ-007; `git diff` shows exactly the two lines changed |
| 2 | Confirm no citation token was added or removed | Completed | 2026-11-30 | 2026-11-30 | AC-9; `check_adr_preservation.py --base eb8797995`: no issues; citation-line count 2 unchanged |
| 3 | Run the ADR preservation, matrix, and docs-structure gates | Completed | 2026-11-30 | 2026-11-30 | Changed files: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`. Preservation gate exit 0; matrix gate (`check_adr_invariant_matrix.py`, procedure 04 cycle) exit 0; docs-structure gate exit 0 on both the two-file invocation and the default run. The end-of-batch full-suite run is recorded at plan level |
| 4 | Hand the measured byte count to procedure 05 | Completed | 2026-11-30 | 2026-11-30 | Measured: 55792 B (before: 55499 B, +293) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| UNK-03 maintainer decision on naming specific tests in the store-table Verification cells | 1 | Follow-up task | Open | Maintainer | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007` (update ADR-008 INV-19 evidence after the six-store coverage passes)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`
