## Goal

Re-record the `governance_03_issue-and-uncertainty-management.md` size exception in
`tools/_docs_size_exceptions.py` with a dated comment that names this Plan and states the before and after
byte counts of the ledger rewrite procedure 03 performs (`REQ-006`).

## Scope
**Release unit**: N/A: no release unit; checker configuration change

Plan Phase 2. One entry of the `SIZE_EXCEPTIONS` mapping at `tools/_docs_size_exceptions.py:164` and its
re-acceptance comment history at `:152-164` are updated. No other entry, no other file under `tools/`, and no
`docs/` file is edited by this procedure. Lands in the same commit as procedure 03.

## Assumptions

- Re-verified 2026-11-30 at `db652d4d4`, corrected at HEAD on 2026-11-30 (correction 20261130-215900, from
  Step 3a: the cited lines moved when adrr009 added the `adr_01_index.md` block at `:148-151`): the entry is
  `SIZE_EXCEPTIONS["governance_03_issue-and-uncertainty-management.md"] = 41548` at `:174`, and its
  re-acceptance comment history occupies `:152-173` (the newest record, `:170-173`, is the 40884 -> 41548
  growth from the 2026-11-29 adrr004 approval record).
- On 2026-11-30 the ledger measured 38712 B against the 41548 B ceiling, 2836 B of headroom. Procedure 03's
  rewrite measured 42172 B, 624 B past the ceiling, so the branch that re-accepts the ceiling at the measured
  size is the one that applies; procedure 04 records both numbers.
- `check_size()` resolves the limit by basename — `SIZE_EXCEPTIONS.get(path.name, MAX_SIZE)` with
  `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41,81`) — so the key string at `:164` must stay byte-identical
  and only the integer may change.
- The house pattern for a ceiling is "the ceiling equals the accepted size", written as a dated comment that
  names the cause and the before and after byte counts (`:155-163` is three such records). Where a rewrite
  stays inside the existing ceiling, the record is still written: it names this Plan and the two measurements
  and states that the ceiling is unchanged.
- `tools/_docs_size_exceptions.py` is 16353 B and 213 lines at HEAD (correction 20261130-215900: the
  procedure recorded 15446 B and 203 lines at the Evidence revision), well under `DEFAULT_LIMIT = 24576`
  (`tools/check_module_size.py:38`), and it is not listed in `tools/check_module_size_tools_baseline.txt`
  (13 entries, none for this file), so adding a comment cannot create a module-size violation or a baseline
  regression.
- The file's longest line at HEAD is 97 characters (`:148`, correction 20261130-215900: 95 at `:157` at the
  Evidence revision), so new comment lines stay within that width.
- The `:164` citations in Scope, Procedure, Details, and the Execution Status row 1 and the `:155-163` style
  reference read as `:174` and the comment history `:152-173` at HEAD (correction 20261130-215900, from
  Step 3a); every other entry is unchanged by this procedure.
- No other document exceeds its limit at HEAD with zero headroom except the six entries whose recorded ceiling
  equals the file size (`adr_01_index.md` 50862, `adr_02_01_004` 36992, `adr_02_04_006` 43033,
  `adr_02_04_013` 35654, `adr_02_05_008` 55792, `agent_14` 37795), and this Plan touches none of them
  (correction 20261130-215900: the procedure recorded 47753 and 55499 for `adr_01_index.md` and `adr_02_05_008`
  at the Evidence revision).

## Design decisions

- Record the measurement whether or not the integer changes. The Plan's requirement is a re-recorded size
  record naming the Plan and both byte counts; a comment that only appears when the ceiling moves would leave
  the next editor unable to tell whether the headroom was measured or assumed.
- Keep the ceiling at exactly the accepted size when it moves: a raised value is set to the measured byte
  count, never to a rounded margin, matching the pattern of `:155-163` and of the six zero-headroom entries.
- Add one comment block above `:164` rather than editing the older history lines: the existing lines are the
  record of past acceptances and rewriting them would destroy the ledger's size history.
- Do not add a `tools/check_module_size_tools_baseline.txt` row: the baseline file lists `tools/` modules that
  exceed `DEFAULT_LIMIT`, and this file is below it. Adding an entry for a compliant module would register a
  size the checker is not asked to tolerate.

## Alternatives considered

- Leave the ceiling untouched and add no comment: rejected, `REQ-006` and AC-6 require a dated record naming
  this Plan and the before and after byte counts, and the next batch edit to the ledger cannot tell how much
  headroom the current entry consumed.
- Raise the ceiling to a round number (for example 44000) so future ledger entries need no re-acceptance:
  rejected, the recorded value is the accepted size, not a budget; a generous value hides the next breach until
  it is larger than the padding.
- Remove this entry and split the ledger document so it fits under `MAX_SIZE`: rejected, splitting the Known
  Issues ledger is a documentation-architecture decision outside this Plan, and
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:373-377` cites entries by ID in one document.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure

1. Before procedure 03's edit, record the ledger's byte size (`stat -c "%s"`), which is 38712 B in the Plan's
   baseline measurement, and the current ceiling value at `:164`.
2. After procedure 03's edit lands in the working tree, measure the ledger again and compute the growth.
3. If the after-size is at or below the current ceiling, insert one dated comment line block above `:164`
   naming this Plan, stating the before and after byte counts and that the ceiling is unchanged; leave `41548`
   as the value.
4. If the after-size exceeds the current ceiling, insert the same dated comment block naming the before and
   after sizes, and set the value at `:164` to the after-size.
5. Leave every other entry of `SIZE_EXCEPTIONS` byte-identical, including the four ADR entries and the
   `agent_14_reference-api-subpackages-generated.md` entry.
6. Run the validation plan below.

### Method

```python
# :174 (Before; correction 20261130-215900 — the key moved from :164 to :174 when adrr009 added the
# adr_01_index.md block at :148-151).
    "governance_03_issue-and-uncertainty-management.md": 41548,

# Comment block to insert above it (shape; within the file's 97-character house width, matching the
# :152-173 style).
    # Re-accepted at <after_size> (2026-11-30, plans/20261128-223708_adrr010_agent-memory-schema.md
    # procedure 20261130-103056_03): recording the four removal layers, the three age-deletion sites, and
    # the Decision Detail #27 gate inside SHARED-003 grew the ledger <before> -> <after_size>; the ceiling
    # equals the accepted size.

# Alternative outcome when the growth stays inside the recorded ceiling (shape).
    # No ceiling change (2026-11-30, plans/20261128-223708_adrr010_agent-memory-schema.md procedure
    # 20261130-103056_03): the SHARED-003 removal inventory grew the ledger <before> -> <after_size>
    # against the 41548 ceiling accepted at :160-163, leaving <headroom> B.
```

### Details

- The key string must stay byte-identical: `check_size()` looks the limit up by `path.name`
  (`tools/check_docs_structure.py:81`), so a renamed key silently drops the document back to `MAX_SIZE`
  (`:41`) and fails.
- Write the date as `2026-11-30` and the Plan path as
  `plans/20261128-223708_adrr010_agent-memory-schema.md`, the form the neighbouring comments use, so
  `tools/sweep_history_comments.py`'s citation-run rules keep the block intact.
- Byte counts are `stat -c "%s"` results (bytes on disk), matching the numbers already recorded at
  `:152-163`; do not record line counts.
- Keep the comment inside the same bracket region as the entry so a reader of `:164` reads the reason first,
  as `:155-163` does.

## Compatibility considerations

- `tools/_docs_size_exceptions.py` is a frozen row of both this Plan and
  `plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md`
  (`tools/check_plan_target_overlaps.py --plan plans/20261128-223708_adrr010_agent-memory-schema.md` reports
  that single overlap). adrr012 rewrites ADR citation identifiers, and `adr_02_05_008_...md` sits at its
  55499 B ceiling with zero headroom; if adrr012 lands first, re-read `:152-164` and re-measure both the
  ledger and any ADR ceiling adrr012 re-accepted, and write this procedure's numbers from the tree after that
  landing.
- This procedure changes no `docs/` file, so the docs checkers validate procedure 03's document, not this one;
  the two must still be committed together so the size record and the document it describes never diverge.
- `tools/check_docs_structure.py` is a pre-commit hook and a CI step
  (`.github/workflows/governance-docs-consistency.yml:89,95`); a ceiling that is short by even one byte fails
  every later `docs/` commit until it is re-accepted.

## Security considerations

`N/A: checker configuration record. Its function is to keep the size gate honest about a governance document
that records which memory-deletion paths are still live in production.`

## Rollback considerations

`N/A: revert the commit` (one comment block and at most one integer). Reverting this file while keeping
procedure 03 leaves the ledger without its recorded ceiling reason, which is the state AC-6 exists to prevent.

## Validation plan

1. `uv run python tools/check_docs_structure.py "docs/**/*.md"` -> exit 0 with the recorded ceiling in place
   (AC-6). This is the gate that fails if the integer is short. It reported the size breach for the ledger
   before procedure 04's value was written, and the `--check-duplicates` run keeps its 86-finding pre-existing
   baseline (correction 20261130-215900: the plain run was not clean at the Evidence revision either — the
   duplicate-flag run reports that baseline and CI runs it as a `continue-on-error` step).
2. `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
   -> "OK - no new violations (13 baselined module(s) at or below their recorded size)" today; the same output
   after this procedure, with `tools/_docs_size_exceptions.py` still below `DEFAULT_LIMIT` 24576 (AC-6).
3. `uv run python tools/check_known_deviation_sync.py` -> exit 0; unchanged, recorded because procedure 03
   edits the ledger the ADR bullets cite (AC-5).
4. Measurement record: `stat -c "%s" docs/00_governance/governance_03_issue-and-uncertainty-management.md`
   equals the number written in the new comment, and the comment names
   `plans/20261128-223708_adrr010_agent-memory-schema.md` (AC-6).
5. `git diff tools/_docs_size_exceptions.py` shows one added comment block and at most one changed integer,
   with every other `SIZE_EXCEPTIONS` entry unchanged (AC-6).

## Completion criteria

- `tools/_docs_size_exceptions.py` carries a dated comment naming this Plan and both byte measurements of the
  ledger rewrite (AC-6).
- `check_docs_structure.py` and `check_module_size.py --scripts-dir tools --baseline
  tools/check_module_size_tools_baseline.txt` both pass with the recorded value (AC-6).
- The `governance_03_issue-and-uncertainty-management.md` key string is unchanged, and no other
  `SIZE_EXCEPTIONS` entry or baseline file changed (AC-6).

## Out of Scope

- Editing any other `SIZE_EXCEPTIONS` entry, adding a new entry, or splitting a document to fit under
  `MAX_SIZE`.
- Adding or tightening a row in `tools/check_module_size_tools_baseline.txt`.
- Any change to the ledger content itself (procedure 03 owns it) or to the ADR documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the ledger's before-size and the current ceiling at `:164` | Completed | 20261130-215943 | 20261130-215943 | REQ-006 - Files: tools/_docs_size_exceptions.py. Before-size 38712, ceiling 41548 at :174 (key moved from the procedure's :164). Step 3a corrections: comment history :152-173, file 16353 B / 213 lines, longest line 97 at :148, adr_01_index 50862 and adr_02_05_008 55792. Baseline check: the file was clean before the edit. |
| 2 | Measure the ledger after procedure 03's edit and compute the growth | Completed | 20261130-220011 | 20261130-220011 | AC-6 - after-size 42172, growth 3460 B, 624 B past the 41548 ceiling, so the re-acceptance branch applied and the ceiling was set to the measured size, not a rounded margin. |
| 3 | Insert the dated comment and set the ceiling to the measured size if it moved | Completed | 20261130-220011 | 20261130-220011 | AC-6 - comment block inserted above the entry (key string byte-identical, lines within the file's 97-character house width), value set to 42172, all other SIZE_EXCEPTIONS entries unchanged. |
| 4 | Run the docs structure and tools module-size checkers | Completed | 20261130-220011 | 20261130-220011 | AC-6 - gates: check_docs_structure plain run exit 0 with the recorded ceiling, --check-duplicates back to the 86-finding baseline; check_module_size --scripts-dir tools exit 0 with 13 baselined modules; check_known_deviation_sync exit 0; git diff shows one added comment block plus the one integer. Step 3e validators for the changed tools file: ruff check and ruff format --check, mypy on the file, bandit, lint-imports all exit 0. Test run N/A no test change needed (documentation-only plus checker configuration). |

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
- **Requirement ID**: `REQ-006` (the size record the ledger edit requires is re-recorded in the same commit)
- **Source issue**: issues/done/20261125-103316_adrr010_agent-memory-schema.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-223708_adrr010_agent-memory-schema.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-103056
- **Related target files**: `tools/_docs_size_exceptions.py`
