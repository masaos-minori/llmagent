## Goal

Re-record the accepted size ceiling for `docs/10_adr/adr_01_index.md` in
`tools/_docs_size_exceptions.py` at the byte count measured after procedure 05 inserts the four ADR-009
matrix rows, so `check_docs_structure.py` keeps passing (`REQ-007`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 04, 05, 07, 08. The index sits exactly at its accepted ceiling,
so procedure 05's longer rows trip the size gate unless the ceiling is raised in the same commit
(Plan AC-9).

## Assumptions

- Line citations re-verified 2026-11-30 at `db652d4d4`: the ceiling entry is
  `"adr_01_index.md": 47753,` at `tools/_docs_size_exceptions.py:141`, with its re-acceptance comment
  history directly above it at `:136-140` (the 2026-11-29 adrr013 entry that recorded 47164 -> 47753).
  Re-read them if another Plan lands first.
- `docs/10_adr/adr_01_index.md` is 47753 bytes today, so `check_size()` in `tools/check_docs_structure.py`
  fails on any growth until this value changes. The default limit is `MAX_SIZE = 32768` at
  `tools/check_docs_structure.py:41`; `SIZE_EXCEPTIONS` is imported by that module at `:28` and resolved
  per-file by basename.
- The table convention (module docstring at `tools/_docs_size_exceptions.py:10-12`): each ceiling equals
  the file's accepted size, so a new ceiling is recorded with a dated comment naming the procedure that
  accepted it.
- The module itself is 15446 bytes and `tools/check_module_size.py` collects the scripts directory only
  (`collect_sizes()`, `--scripts-dir`), so this file is not module-size gated and needs no baseline entry.
- `tests/tools/test_check_docs_structure.py` and `tests/tools/test_generate_reference_table.py` import
  `SIZE_EXCEPTIONS` and resolve ceilings the same way the checker does (`SIZE_EXCEPTIONS.get(doc.name,
  MAX_SIZE)`), so they follow the new value without edit.

## Design decisions

- Record the measured byte count, not a predicted one: the ceiling convention is "equals the accepted
  size", so a predicted value either leaves headroom (which the convention forbids) or fails the gate.
- Keep the entry in place and append a new dated comment above it, following the `:136-140` precedent,
  rather than replacing the history: the comment chain is how the ceiling's provenance stays auditable.
- No change to `MAX_SIZE` and no new exception key: only the one existing entry's value changes.

## Alternatives considered

- Shorten procedure 05's four rows so the index stays at 47753 bytes: rejected, the rows must carry
  `Unverified scope:`, `Cadence:`, `Expected evidence:` and `Owner:` (`tools/check_adr_invariant_matrix.py:299-328`
  reports an ERROR when a `Partial` row lacks the cadence fields), so the growth is required by the
  checker rules.
- Move the four rows into a separate generated document: rejected, the matrix is the single source the
  cited-test runner and the manifest generator read (`tools/generate_reference_table.py:525`
  `_MANIFEST_SOURCES` names `docs/10_adr/adr_01_index.md` for `invariant_coverage`).

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. Measure the index after procedure 05's rows are written: `wc -c docs/10_adr/adr_01_index.md`. Record
   the number in the Execution Status Notes before editing.
2. Replace `"adr_01_index.md": 47753,` at `:141` with the measured value.
3. Add one dated re-acceptance comment block directly above the entry, above the `:136-140` block, in the
   shape of the Method block, naming this Plan and procedure id, the cause (four ADR-009 matrix rows plus
   the Pipeline Mapping Summary extension), and the old -> new byte counts.
4. Change no other entry in `SIZE_EXCEPTIONS`.

### Method

```text
# Insert directly above the existing comment block that ends at :140:
    # Re-accepted at <measured> (2026-11-30, adrr008 procedure 20261130-075437_05): the four ADR-009
    # INV-05, INV-06, INV-08 and INV-11 rows and the Pipeline Mapping Summary entry grew the index
    # 47753 -> <measured>; the ceiling equals the accepted size.
    # Re-accepted at 47753 (2026-11-29, adrr013 procedure 20261129-193507_01): ...   (unchanged, :136-140)
    "adr_01_index.md": <measured>,
```

### Details

- The comment must state the old and new byte counts, as the `:136-140` precedent does; the ceiling value
  and the comment's number must be the same measured value.
- `SIZE_EXCEPTIONS` is keyed by doc basename (`adr_01_index.md`), not by path; do not add a
  `10_adr/adr_01_index.md` key.
- If procedure 05's text changes after this measurement, re-measure and update this entry again before
  the commit.

## Compatibility considerations

- `docs/10_adr/adr_01_index.md` is also targeted by Plans `adrr009` and `adrr012`, which will each raise
  this same ceiling again after their own rows land. Judged compatible and sequencing-only: this Plan
  lands first and each later Plan measures its own value.
- `rules/tool-gates.md` selects `tools/check_docs_structure.py` for any `docs/` edit; this entry is what
  makes that gate pass for the index change.
- No `tools/`↔`tools/TOOL_DESCRIPTIONS.md` drift is possible here: the file has no CLI interface and
  `tools/check_tool_descriptions_sync` covers CLI tools.

## Security considerations

`N/A: a documentation size ceiling; no runtime behavior or credential is involved.`

## Rollback considerations

`N/A: revert the commit`, which restores 47753 together with the matrix rows, body rows, pin, and
manifest entries that made the larger size necessary.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> exit 0 (AC-9), the invocation
   `.github/workflows/governance-docs-consistency.yml:89` uses.
2. `wc -c docs/10_adr/adr_01_index.md` equals the recorded ceiling exactly (the convention: ceiling equals
   accepted size).
3. `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py -q`
   -> all pass.
4. `uv run python tools/check_module_size.py` -> no finding for `tools/` (this file is outside the
   collected scripts tree).

## Completion criteria

- `SIZE_EXCEPTIONS["adr_01_index.md"]` equals the measured post-edit byte count of
  `docs/10_adr/adr_01_index.md`, with a dated comment naming this Plan and procedure above it.
- `check_docs_structure.py` over `docs/**/*.md` exits 0 with procedures 04-05 applied.
- Every other entry in `SIZE_EXCEPTIONS` is unchanged.

## Out of Scope

- `MAX_SIZE` in `tools/check_docs_structure.py` and every other key in `SIZE_EXCEPTIONS`.
- The ADR body rows (procedure 04), the matrix rows (procedure 05), the cited-node pin (procedure 07), and
  the manifest (procedure 08).
- The docs-structure rules themselves; this Plan does not change any checker.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure `docs/10_adr/adr_01_index.md` after procedure 05's rows | Completed | 2026-11-30 | 2026-11-30 | `wc -c` -> 50216 bytes (47753 -> 50216). Measured after procedure 05's final row text, i.e. after the `scripts/db/store_impl.py` backtick removal recorded in procedure 05's Blocker Log; an earlier draft of the rows measured 50222 and that value was replaced before the commit |
| 2 | Replace the `:141` ceiling value and add the dated re-acceptance comment | Completed | 2026-11-30 | 2026-11-30 | Row: REQ-007. Changed file: `tools/_docs_size_exceptions.py` (only): `"adr_01_index.md": 50216,` with the dated re-acceptance comment above it naming adrr008 and procedure 20261130-075437_05. Every other entry in `SIZE_EXCEPTIONS` unchanged |
| 3 | Run `check_docs_structure.py` and the two tools tests | Completed | 2026-11-30 | 2026-11-30 | `check_docs_structure.py "docs/**/*.md"` -> "All checks passed" (exit 0, the `.github/workflows/governance-docs-consistency.yml:89` invocation); `wc -c docs/10_adr/adr_01_index.md` = 50216 = the recorded ceiling; `pytest tests/tools/test_check_docs_structure.py tests/tools/test_generate_reference_table.py -q` -> passed (126 passed together with `tests/test_run_cited_adr_tests.py`); `check_module_size.py` -> "OK - no new violations" |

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
- **Requirement ID**: `REQ-007` (the docs-structure, cited-test, and manifest gates pass with the new rows present)
- **Source issue**: issues/20261125-103314_adrr008_adr009-verification-gaps.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-213005_adrr008_adr009-verification-gaps.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-075437
- **Related target files**: `tools/_docs_size_exceptions.py`
