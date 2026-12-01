## Goal

Tighten the two recorded size ceilings in `tools/_docs_size_exceptions.py` to the sizes the attributed
citation rewrite produces, each with a dated comment naming this procedure (`REQ-005` — the ceilings stay
equal to the accepted size).

## Scope
**Release unit**: adr-008-migration

Plan Phase 3. Two entries of the `SIZE_EXCEPTIONS` mapping — `:74` and `:92` — and the dated comment block
above each. No other entry, no other file.

## Assumptions

- Re-measured 2026-12-01 at HEAD `db2d8bd87`: `:74` records 55792 for
  `adr_02_05_008_db-six-sqlite-store-separation.md` and `:92` records 43033 for
  `adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, and each recorded value equals the file
  size at HEAD, so both have zero headroom today.
- Step 3a correction 2026-12-01: the Plan's Reason for Modification said any added text exceeds the
  ceilings. Under the attributed rewrite both files shrink — ADR-008 55792 -> 55695 B, ADR-006 43033 ->
  42973 B — so `check_size()` (`tools/check_docs_structure.py:79-84`, a finding only when the size exceeds
  the limit) passes without a table edit. The row is therefore tightening and bookkeeping, not a gate fix;
  it is kept because the table's own convention is that a recorded ceiling equals the accepted size, and
  `check_docs_structure.py` is a pre-commit hook and a CI step that would keep reporting the stale values.
- `check_size()` resolves the limit by basename (`SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)`), so the key
  strings at `:74` and `:92` must stay byte-identical and only the integers change.
- The file is 17047 B, under `DEFAULT_LIMIT` 24576, and is not in
  `tools/check_module_size_tools_baseline.txt`, so added comment lines cannot breach the module gate.
  Longest line 97 characters (`:148`), which the house comment width follows.
- The house pattern for a change record is the dated comment above the entry naming the plan id and the
  procedure document, with the before and after byte counts and "the ceiling equals the accepted size"
  (`:65-73` and `:88-91` are such records).

### Step 3a corrections (re-verified 2026-12-01 at HEAD `f564e3e64`)

- `check_size()` is `tools/check_docs_structure.py:80-84` (the plan cited `:79-84`).
- The two predicted sizes do not reproduce from the procedures' own scope. Measured on a faithful
  simulation of procedures 03 and 04: ADR-008 55792 -> 55789 B, ADR-006 43033 -> 43021 B. Both are still
  below the recorded ceilings, so the entries stay a tightening; the integers written are the values
  measured from the tree after rows 3 and 4 land, not these predictions.
- Measured from the tree after rows 3 and 4 landed (2026-12-01): ADR-008 55792 -> 55820 B and ADR-006
  43033 -> 43021 B. ADR-008 is above the recorded value, not below it, because the 27 identifier insertions
  (+189 B) outweigh the citation shrink (-161 B); its record is therefore a growth record, and the word for
  it is `Re-accepted at 55820`, while ADR-006 keeps the `Tightened to 43021` form.

## Design decisions

- Write the record for both entries even though the gate does not require it, so the next editor reads the
  current accepted size instead of a stale one.
- Use the word "Tightened" rather than "Re-accepted" for a shrink: every existing record describes growth,
  and a shrink recorded as a re-acceptance reads as though the ceiling was raised.

## Alternatives considered

- Leave both integers at 55792 and 43033 with no comment: rejected, AC-5 requires the ceilings to equal the
  new sizes with a dated comment, and a ceiling above the actual size stops being the record of the accepted
  size.
- Drop this row because no gate failure follows from the shrink: rejected — recorded here as the row
  judgment, since the table's convention is that the ceiling equals the accepted size and a stale ceiling
  hides the next growth.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. Measure both ADRs after rows 3 and 4 land in the working tree (`stat -c "%s"`), which the Plan's
   simulation predicts as 55695 B and 42973 B.
2. Insert a dated comment block above `:74` naming `adrr012` and this procedure document, the before and
   after sizes, and that the ceiling equals the accepted size; set the integer at `:74` to the measured size.
3. Do the same above `:92` for ADR-006.
4. Keep every other entry and comment block byte-identical.
5. Run the validation plan.

### Method

```python
# :74 (Before)
    "adr_02_05_008_db-six-sqlite-store-separation.md": 55792,

# Comment block to insert above it (shape, within the 97-character house width)
    # Tightened to <after> (2026-12-01, adrr012 procedure 20261201-114516_03): the citation rewrite to the
    # attributed form `ADR-008 DD-NN` shrank the ADR 55792 -> <after>; the ceiling equals the accepted size.

# :92 (Before)
    "adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md": 43033,

# Comment block to insert above it (shape)
    # Tightened to <after> (2026-12-01, adrr012 procedure 20261201-114516_04): the attributed citation at the
    # `INV-07` line and item 9 shrank the ADR 43033 -> <after>; the ceiling equals the accepted size.
```

### Details

- Record the numbers measured from the tree, not the predicted ones: the two ADRs are edited by procedures
  03 and 04, and the comment must state the sizes the gate will measure.
- Write the plan reference in the form the neighbouring records use (`adrr012 procedure <document name>`) so
  `tools/sweep_history_comments.py`'s citation-run rules keep each block intact.
- Byte counts are `stat -c "%s"` results, matching the numbers already recorded; do not record line counts.
- Keep each comment block inside the same bracket region as its entry, immediately above it.

## Compatibility considerations

`N/A: two integers and two comment blocks. The checkers that read this table are
check_docs_structure.py and check_skill_size.py, and both only fail on a size above the recorded value, so a
tightening that matches the measured size cannot fail them.`

## Security considerations

`N/A: checker configuration record; no executable behavior changes.`

## Rollback considerations

`N/A: revert the commit`. Reverting while keeping rows 3 and 4 leaves ceilings above the actual sizes, which
is the state AC-5 exists to prevent.

## Validation plan

1. `uv run python tools/check_docs_structure.py` — exit 0 with the two tightened values (AC-5).
2. `uv run python tools/check_module_size.py --scripts-dir tools --baseline
   tools/check_module_size_tools_baseline.txt` — exit 0; the file stays below `DEFAULT_LIMIT` and gains no
   baseline entry.
3. `uv run ruff check tools/_docs_size_exceptions.py`, `uv run ruff format --check` on the same file,
   `uv run mypy --no-namespace-packages tools` — all pass.
4. Measurement record: `stat -c "%s"` for both ADRs equals the integers written, and each comment names
   `adrr012` and this procedure (AC-5).
5. `git diff tools/_docs_size_exceptions.py` shows two added comment blocks and two changed integers, with
   every other entry unchanged (AC-5).

## Completion criteria

- Both ceilings equal the measured post-rewrite sizes (55789 B and 43021 B on the simulation, written from
  the tree), each with a dated comment naming `adrr012` and this procedure (AC-5).
- The key strings are unchanged, no other entry or comment changed, and no baseline entry was added (AC-5).
- `check_docs_structure.py` and the tools module-size gate pass, with lint and type checks clean.

## Out of Scope

- Any other `SIZE_EXCEPTIONS` entry, a new entry, or a new baseline row.
- Splitting either ADR to fit under `MAX_SIZE`, and any change to the ADR text itself (rows 3 and 4).
- `rules/tool-gates.md` and `tools/TOOL_DESCRIPTIONS.md` (rows 6 and 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure both ADRs after rows 3 and 4, tighten `:74` and `:92`, and add the two dated comment blocks | Completed | 20261201-142437 | 20261201-142437 | REQ-005. Predicted 55695 B and 42973 B; write the measured values. Must land in the same commit as rows 3 and 4 (unit `adr-008-migration`). Measured from the tree: key :74 55820 B (Re-accepted, a growth) and key :92 43021 B (Tightened); both dated comment blocks added. |
| 2 | Run the docs structure, module-size, lint, and type checks named in the Validation plan | Completed | 20261201-142437 | 20261201-142437 | AC-5. check_docs_structure, check_module_size --scripts-dir tools, ruff check and format pass. |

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
- **Requirement ID**: `REQ-005` (the two recorded ceilings are brought back to the accepted size)
- **Source issue**: issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114516
- **Related target files**: `tools/_docs_size_exceptions.py`
