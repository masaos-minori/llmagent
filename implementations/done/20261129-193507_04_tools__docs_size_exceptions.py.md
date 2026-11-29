## Goal

Re-accept the recorded size ceiling for `docs/10_adr/adr_01_index.md` in
`tools/_docs_size_exceptions.py` at the byte count measured after procedure 01 rewrites the
`ADR-002 INV-04` row, so `check_docs_structure.py` passes (`REQ-004`).

## Scope
**Release unit**: adr002-inv04-promotion-commit

Plan Phase 4. The index sits exactly at its accepted ceiling, so procedure 01's longer row trips
the size gate unless the ceiling is raised in the same commit (`AC-004`).

## Assumptions

- The ceiling entry is `"adr_01_index.md": 47164,` at `tools/_docs_size_exceptions.py:137`, with its
  re-acceptance comment history directly above it at `:120-136` (re-verified 2026-11-29).
- `docs/10_adr/adr_01_index.md` is exactly 47164 bytes today, so `check_size()` in
  `tools/check_docs_structure.py` fails on any growth until this value changes.
- The predicted post-edit size is 47753 bytes (row `:190` 580 -> 1169, Pipeline Mapping Summary
  `:254` 98 -> 114, `:258` 85 -> 69). The recorded value must be the measured count after procedures
  01-03 are applied, not this prediction.
- The ceiling is keyed by doc basename and must equal the accepted size, per the wording of every
  existing re-acceptance comment in `:120-136`.
- No ceiling entry is needed for `docs/10_adr/adr_02_01_002_platform-config-isolation.md`: it is
  25082 bytes today and procedures 02 plus the `adrr017` bullet predict 25572 bytes, below the
  default `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`), and `SIZE_EXCEPTIONS`
  (`tools/_docs_size_exceptions.py:17`) contains no key for it.

## Design decisions

- Record the measured number with a dated comment naming the Plan id and this procedure file, the
  shape every earlier re-acceptance in the same block uses (for example the adrr007 entry at
  `:134-136`), so the next reader can trace which change consumed the growth.
- Change only this one integer and add one comment block; every other key in the table
  (`tools/_docs_size_exceptions.py:17`, the `SIZE_EXCEPTIONS` dict) stays byte-identical.

## Alternatives considered

- Raise the ceiling before procedure 01 lands: rejected, the recorded value must equal the accepted
  size, and an early bump would leave a gate gap for the intermediate state.
- Split the row across multiple commits to stay under 47164 bytes: rejected, the row and its
  manifest, pin, and body-side evidence are one atomic gate state (Plan Phases 1-5, one release unit).

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. Apply procedures 01-03 first, then measure:
   `uv run python -c 'import pathlib; print(len(pathlib.Path("docs/10_adr/adr_01_index.md").read_bytes()))'`.
2. Replace `"adr_01_index.md": 47164,` at `:137` with `"adr_01_index.md": <measured>,`.
3. Insert the comment block in Method directly above that line, after the existing adrr007 comment,
   with the measured value and the measured before -> after sizes.
4. Confirm `check_docs_structure.py` reports no size finding for the index.

### Method

```text
# Before (tools/_docs_size_exceptions.py:134-137):
    # Re-accepted at 47164 (2026-11-29, adrr007 procedure 20261129-154534_03): the
    # ADR-002 INV-04 row and the Pipeline Mapping Summary update grew the index
    # 46567 -> 47164; the ceiling equals the accepted size.
    "adr_01_index.md": 47164,
# After (<N> is the measured byte count):
    # Re-accepted at 47164 (2026-11-29, adrr007 procedure 20261129-154534_03): the
    # ADR-002 INV-04 row and the Pipeline Mapping Summary update grew the index
    # 46567 -> 47164; the ceiling equals the accepted size.
    # Re-accepted at <N> (2026-11-29, adrr013 procedure 20261129-193507_01): the ADR-002
    # INV-04 row became Blocking / Partial with the three boundary-test node ids and the
    # Pipeline Mapping Summary entry moved to CI (pull request), Partial, growing the index
    # 47164 -> <N>; the ceiling equals the accepted size.
    "adr_01_index.md": <N>,
```

### Details

- The comment must fit the existing style: one `# Re-accepted at <N>` block, dated, naming the Plan
  id (`adrr013`) and the procedure file (`20261129-193507_01`) that caused the growth.
- `tools/_docs_size_exceptions.py` is a data table; nothing in it is executed logic beyond the
  dict, so the edit carries no behavior change other than the new ceiling.

## Compatibility considerations

- Plans `adrr008`, `adrr009`, `adrr010`, and `adrr012` also target this file (overlap report
  re-run 2026-11-29). Judged **compatible**: each re-accepts the ceiling from its own measurement,
  so the Plan that lands later records the then-current size; values are never copied between Plans.
- `tests/tools/test_check_docs_structure.py` exercises the ceiling behavior against fixtures, not
  against the literal 47164 value (grep-verified 2026-11-29), so no test literal changes.
- The gate shape is unchanged: `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`) stays as it
  is, and this is a re-acceptance of an existing `SIZE_EXCEPTIONS` key rather than a new key.
- `tests/tools/test_check_docs_structure.py` contains no literal for 47164; the only
  `adr_01_index.md` mention is a tail-section fixture at `:748` that does not read sizes
  (grep-verified 2026-11-29).

## Security considerations

`N/A: a size ceiling value.`

## Rollback considerations

`N/A: revert the commit`, which restores the ceiling together with the row that grew the file.

## Validation plan

1. `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` -> exit 0 (AC-004).
   Do not use `--area docs/10_adr`: that flag compares Front Matter `area` values and reports
   unrelated `db_*`/`deployment_*`/`security_*` findings.
2. `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_002_platform-config-isolation.md`
   -> exit 0 with no new exception key.
3. `uv run pytest tests/tools/test_check_docs_structure.py -q` -> all pass.
4. If the index exceeds the new ceiling later in this cycle (for example another ADR-00x Plan lands
   first), re-measure and re-record per `rules/tool-gates.md` rather than guessing a larger number.

## Completion criteria

- `SIZE_EXCEPTIONS["adr_01_index.md"]` equals the measured byte size of the index after
  procedures 01-03, with a dated re-acceptance comment naming `adrr013` procedure
  `20261129-193507_01`.
- `check_docs_structure.py docs/10_adr/adr_01_index.md` exits 0.
- The diff of this file is one integer and one comment block.

## Out of Scope

- Any other key in `SIZE_EXCEPTIONS`, and any `Needs-Confirmation` marker.
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md`, which needs no ceiling entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the index after procedures 01-03 and record the ceiling with a dated comment | Completed | 20261129-201901 | 20261129-201901 | Files: tools/_docs_size_exceptions.py. Ceiling raised 47164 -> 47753 with a dated comment recording the measured final index size. |
| 2 | Run `check_docs_structure.py` on both ADR files and the structure tests | Completed | 20261129-201901 | 20261129-201901 | validation results: check_docs_structure (path form) and check_docs_content_policy pass; pytest tests/tools/test_check_docs_structure.py -q -> 82 passed. |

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
- **Requirement ID**: `REQ-004` (the documentation size gate accepts the rewritten index)
- **Source issue**: issues/20261129-170031_adrr013_adr002-inv04-gate-promotion.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-175111_adrr013_adr002-inv04-gate-promotion.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-193507
- **Related target files**: `tools/_docs_size_exceptions.py`
