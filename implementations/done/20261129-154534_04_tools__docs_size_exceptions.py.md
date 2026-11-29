# adrr007 procedure 04: re-accept the adr_01_index.md size ceiling

## Goal

Raise the recorded ceiling for `docs/10_adr/adr_01_index.md` so the documentation size gate
accepts the file after procedure 03 adds the `ADR-002 INV-04` row (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

Phase 2 of the plan: this procedure, procedure 03, and procedure 05 land in one commit. The size
gate fails if the ceiling is raised before the row exists or after the commit, so the two edits
are verified together.

## Assumptions

- The ceiling is `SIZE_EXCEPTIONS["adr_01_index.md"] = 46567` at `tools/_docs_size_exceptions.py:134`
  (re-verified 2026-11-29), with its re-acceptance comment history directly above it, and the
  file is exactly at that size today, so any added line trips `check_size()` in
  `tools/check_docs_structure.py`.
- The table is keyed by doc basename and each ceiling equals the accepted size, so the new value
  must be the measured byte count after procedure 03, not a guess. The predicted count is 47164 B.
- `tools/_docs_size_exceptions.py` is 14891 B, far below the 24576 B `tools/` module-size gate, so
  adding a comment line needs no `tools/check_module_size_tools_baseline.txt` entry.
- Overlap note (plan Assumptions): adrr005 already re-accepted this key at 46567 today, and
  adrr008 also plans a re-acceptance. **Compatible** by sequencing: whoever lands last records
  the final measured size. Re-measure at implementation time rather than reusing the number in
  this document.

## Design decisions

- Record the measured size, not headroom: the file's convention is that each ceiling equals the
  accepted size, which keeps any later growth visible.
- Add the dated comment in the existing style (plan id, procedure file name, before and after
  byte counts) so the history stays readable in the table itself.

## Alternatives considered

- Raise the ceiling by a fixed margin: rejected, it hides later growth from the gate.
- Split the index file to get under `MAX_SIZE`: rejected, out of plan scope and it would move
  matrix rows that other plans in this batch reference.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. Measure `docs/10_adr/adr_01_index.md` after procedure 03 is applied.
2. Replace the ceiling value with that measurement.
3. Insert a re-acceptance comment above the entry, following the comment block already there.

### Method

- Edit the one table entry:

  ```text
  # Before:
      "adr_01_index.md": 46567,
  # After:
      # Re-accepted at <measured> (2026-11-29, adrr007 procedure 20261129-154534_03): the
      # ADR-002 INV-04 row and the Pipeline Mapping Summary update grew the index
      # 46567 -> <measured>; the ceiling equals the accepted size.
      "adr_01_index.md": <measured>,
  ```

- Measure with `wc -c docs/10_adr/adr_01_index.md` after procedure 03, and keep the two byte
  counts in the comment consistent with that measurement.

### Details

- Touch no other key in the table: the other ceilings belong to other files and other plans.
- Keep the comment above the entry it explains; the parser reads a Python dict, so comment
  placement is a readability rule, not a syntax one.

## Compatibility considerations

- `tests/tools/test_check_docs_structure.py` imports `SIZE_EXCEPTIONS` from this module unchanged;
  the dict shape and the key name stay as they are, so no test needs an edit.
- If another plan in this batch lands between procedure 03 and this one, its ceiling edit is the
  one to update rather than duplicate.

## Security considerations

`N/A: gate bookkeeping; no runtime behavior changes.`

## Rollback considerations

`N/A: revert the commit`, which restores the ceiling together with the row that needed it.

## Validation plan

1. `uv run python tools/check_docs_structure.py docs/10_adr/adr_01_index.md` -> exit 0, no size
   finding. Do not pass `--area adr`: the file's Front Matter `area` is `governance`.
2. `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
   -> exit 0, and no stale baseline entry for this module.
3. `uv run pytest tests/tools/test_check_docs_structure.py -q` -> passes unchanged.

## Completion criteria

- The recorded ceiling equals the measured size of `docs/10_adr/adr_01_index.md`.
- The comment names this plan, the procedure, and both byte counts.
- Both gate commands exit 0.

## Out of Scope

- `docs/10_adr/adr_01_index.md` itself (procedure 03).
- `docs/10_adr/adr_02_01_002_platform-config-isolation.md`: not changed, so it needs no ceiling edit.
- `tools/check_module_size_tools_baseline.txt`: no entry is needed at this module size.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure the index and raise the ceiling with the dated comment | Completed | 20261129-164200 | 20261129-164322 | Files: tools/_docs_size_exceptions.py ceiling raised 46567 -> 47164 with dated adrr007 comment; measured size equals ceiling |
| 2 | Run the documentation and module-size gates named in Validation plan | Completed | 20261129-164322 | 20261129-164910 | check_docs_structure (no --area) pass; check_module_size --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt OK (file 15114 bytes, under 16384); tests/tools/test_check_docs_structure.py passed within the 177-pass run; file <500 lines, no split needed. step5/6 N/A: no docs/00_index.md task-scope mapping for tools/_docs_size_exceptions.py; row stays In Progress until end-of-batch run end-of-batch run passed: 16683 passed / 4 skipped, 0 new failures vs baseline (compare_test_baseline), diff-cover >=90 pass |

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
- **Requirement ID**: `REQ-006` (the documentation size gate must accept the changed file with a
  dated re-acceptance comment)
- **Source issue**: issues/20261125-103313_adrr007_adr002-inv04-coverage.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-154534
- **Related target files**: `tools/_docs_size_exceptions.py`