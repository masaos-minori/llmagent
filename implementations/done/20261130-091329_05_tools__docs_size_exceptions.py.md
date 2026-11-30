## Goal

Re-accept the two docs size ceilings in `tools/_docs_size_exceptions.py` that procedures 03 and 04 grow past
their current values, so `check_docs_structure.py` keeps passing at the post-change byte counts (`REQ-008`).

## Scope
**Release unit**: N/A: not part of a release unit

Plan Phase 2, same commit as procedures 03 and 04: the ceiling must land with the growth it accepts, because
the before values are exactly the current file sizes (`check_size()`, `tools/check_docs_structure.py:80-81`).

## Assumptions

- Re-verified 2026-11-30 at `eb8797995` before editing. The index half of this procedure was stale in the
  expected direction its Compatibility section predicts: `adr_01_index.md` was already 50216 B at entry `:145`
  (adrr008 procedure `20261130-075437_05` re-accepted 47753 -> 50216 first), so the before value recorded in
  the new comment is 50216 and the adr008 entry stayed at `:71` / 55499. `tools/detect_stale_references.py`
  reported "Procedure is not stale — all referenced constructs found."

- Line citations re-verified 2026-11-30 at `db652d4d4`: the adr008 entry is `SIZE_EXCEPTIONS["adr_02_05_008_db-six-sqlite-store-separation.md"] = 55499` at
  `:71` with its dated comment history at `:65-70`, and the index entry is `SIZE_EXCEPTIONS["adr_01_index.md"] = 47753` at
  `:141` with its comment at `:137-140`. The measured file sizes today are 55499 B and 47753 B, so both
  ceilings equal the accepted size and any net growth fails.
- The table semantics are stated in the module docstring at `:10-12`: each ceiling equals the file's accepted
  size, a new ceiling is recorded with a dated comment naming the procedure that accepted it, and the default
  `MAX_SIZE` stays in `tools/check_docs_structure.py` (`:41`).
- `check_size()` compares the file size against the basename-keyed exception and reports the overage
  (`tools/check_docs_structure.py:80-81`); `tools/check_docs_structure.py:28` imports the table by name, and
  `tests/tools/test_check_docs_structure.py` and `tests/tools/test_generate_reference_table.py` import it the
  same way (module docstring `:6-8`), so only the two values and their comments change.
- The ceiling must be recorded at the **measured** post-change byte count, not at an estimated one: the Plan's
  Assumptions state that writing a smaller or larger number either fails the gate or accepts an unmeasured
  margin.
- `tools/_docs_size_exceptions.py` is 15446 B against `DEFAULT_LIMIT` 24576 (`tools/check_module_size.py:38`)
  and has no entry in `tools/check_module_size_tools_baseline.txt`, so the added comment lines stay inside the
  default headroom and need no baseline change (`AC-8`).

## Design decisions

- Add a new dated comment above each of the two entries instead of editing the existing ones: the comment
  history is how a later reader sees which procedure moved which file to which size, and the module's own rule
  (`:11`) requires a dated comment naming the procedure.
- Change only these two keys. No other exception value, no `MAX_SIZE` change, and no new key: the Plan touches
  only these two docs files, and a widened default would weaken the gate for every other file.

## Alternatives considered

- Keep the ceilings and shrink the rewritten rows until both files fit their current ceilings: rejected, the
  required content is fixed by `AC-7` and `AC-9` (six-store scope statement, five citations, gap fields), and
  cutting it to fit would drop evidence rather than record it.
- Raise `MAX_SIZE` in `tools/check_docs_structure.py:41`: rejected, that changes the default for every doc
  file, which the module docstring at `:12` and the Plan's Out-of-Scope section both exclude.
- Add the two keys to `tools/check_module_size_tools_baseline.txt`: rejected, that baseline gates Python
  modules under `tools/`, not Markdown docs, and neither doc has an entry there.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. After procedures 03 and 04 are applied in the working tree, measure both files
   (`stat -c "%s" docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md docs/10_adr/adr_01_index.md`).
2. Replace the value at `:71` with the measured adr008 byte count and add the dated comment above it naming
   this Plan and procedure id, in the shape of `:68-70`.
3. Replace the value at `:141` with the measured index byte count and add the dated comment above it naming
   this Plan and procedure id, in the shape of `:137-140`.
4. Change no other entry, no `MAX_SIZE`, and no key, then run the docs-structure gate and the `tools/`
   module-size gate (AC-8).

### Method

```python
# :71 (Before -> After). Before value: 55499 (equals the current file size).
    # Re-accepted at <measured> (2026-11-30, adrr009 procedure 20261130-091329_03): the six-store
    # `### Automated Tests` claim for INV-19 and the rewritten INV-19 `### Manual Review` clause grew
    # the ADR 55499 -> <measured>; the ceiling equals the accepted size.
    "adr_02_05_008_db-six-sqlite-store-separation.md": <measured>,

# :141 (Before value: 47753, equals the current file size).
    # Re-accepted at <measured> (2026-11-30, adrr009 procedure 20261130-091329_04): the ADR-008 INV-19
    # row gained five MDQ fixture citations and the `Unverified scope:` clause was rewritten, growing
    # the index 47753 -> <measured>; the ceiling equals the accepted size.
    "adr_01_index.md": <measured>,
```

### Details

- `<measured>` is a placeholder for the byte count measured in step 1 at commit time; the value written must
  equal `path.stat().st_size` of the changed file exactly, which is what `tools/check_docs_structure.py:80-81`
  compares against.
- Each comment records the before value from this document's Assumptions (55499 and 47753) so the delta is
  auditable, matching the existing `55003 -> 55499` and `47164 -> 47753` comment shapes.
- The two procedures named in the comments are the procedures that cause the growth (03 for the ADR body, 04
  for the index row); this document (05) is the vehicle, which is the pattern the existing comments use.

## Compatibility considerations

- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` and `docs/10_adr/adr_01_index.md` are both
  also targeted by other frozen Plans (`tools/check_plan_target_rows.py` overlap notes: adrr012 and adrr011).
  If either lands first, re-measure both files before writing these values, because the before values recorded
  here (55499, 47753) will then no longer be current.
- Procedure 03 measures the ADR byte count and hands it over; procedure 04 measures the index count. This
  document is the only one that writes the ceilings, so the two measurements must be taken after both rows are
  in the working tree, not one at a time.
- `tools/check_docs_structure.py` and `tools/_adr_matrix_core.py` have their own `tools/` baseline entries;
  this Plan does not edit either file.

## Security considerations

`N/A: size-ceiling bookkeeping. The gate this keeps intact is the docs size gate that forces ADR and matrix
content to stay reviewable rather than growing without record.`

## Rollback considerations

`N/A: revert the commit`, which restores both ceilings to 55499 and 47753 together with the row growth that
made the increase necessary; reverting only this file would fail `check_docs_structure.py`.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md"
   "docs/10_adr/adr_01_index.md"` -> exit 0 with procedures 03 and 04 applied (AC-8). No `--area` flag is valid
   for these files: they carry Front Matter `area: governance`, and `--area` asserts the Front Matter value
   (`tools/check_docs_structure.py:111-113`).
2. `uv run python tools/check_docs_structure.py` -> exit 0 with the default `docs/**/*.md` glob
   (`tools/check_docs_structure.py:418-420`, `:442`), proving no unrelated ceiling was disturbed (AC-8).
3. `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
   -> exit 0 for this file (AC-8).
4. `stat -c "%s"` on both docs files equals the two written values exactly (AC-8).
5. `uv run pytest tests/tools/test_check_docs_structure.py -q` -> exit 0 (AC-8).

## Completion criteria

- Both entries hold the measured post-change byte counts, each with a dated comment naming this Plan and its
  procedure id.
- No other entry, key, or `MAX_SIZE` changed.
- The `docs/**/*.md` docs-structure gate and the `tools/` module-size gate both exit 0.

## Out of Scope

- Any change to `tools/check_docs_structure.py`, its `MAX_SIZE`, or its imports.
- Ceilings for files this Plan does not grow: `tools/TOOL_DESCRIPTIONS.md` is not size-gated
  (`tools/check_tool_descriptions_sync.py` checks registration symmetry only), and
  `registry/manifests/invariant_coverage.yaml` has no entry in this table.
- Raising `MAX_SIZE` or removing an existing exception.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure both docs files after procedures 03 and 04 are applied | Completed | 2026-11-30 | 2026-11-30 | Measured 55792 and 50862; index before value was 50216, not 47753 (adrr008 procedure 20261130-075437_05 landed first and re-accepted 47753 -> 50216; the index entry moved to `:145`) |
| 2 | Rewrite the adr008 entry and its dated comment | Completed | 2026-11-30 | 2026-11-30 | REQ-008; 55499 -> 55792 |
| 3 | Rewrite the index entry and its dated comment | Completed | 2026-11-30 | 2026-11-30 | REQ-008; 50216 -> 50862 |
| 4 | Run the docs-structure and `tools/` module-size gates | Completed | 2026-11-30 | 2026-11-30 | AC-8; two-file gate exit 0, default `docs/**/*.md` gate exit 0, module-size gate exit 0, `stat` equals both written values, `tests/tools/test_check_docs_structure.py` 82 passed; ruff/mypy clean. Changed files: `tools/_docs_size_exceptions.py` |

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
- **Requirement ID**: `REQ-008` (existing gates continue to pass after the extension)
- **Source issue**: issues/20261125-103315_adrr009_db-separation-mdq.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-220018_adrr009_db-separation-mdq.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-091329
- **Related target files**: `tools/_docs_size_exceptions.py`
