## Goal

State the citation rule in the two `check_adr_preservation.py` rows of `tools/TOOL_DESCRIPTIONS.md`
(`REQ-002` — the gate's description states the rule), so the inventory row and the behavior row match the
rule procedure 01 implements.

## Scope
**Release unit**: adr-008-migration

Plan Phase 3, documentation-only. Two rows: `:110` under `## Index` and `:247` under `## Domain
Documentation Consistency Checkers`. No other row, no other file.

## Assumptions

- Anchors re-measured 2026-12-01 at HEAD `db2d8bd87`: `:110` (173 B) and `:247` (1016 B); the plan
  previously recorded `:108`/`:243`, and `:100`/`:228` before that.
- The `tools/TOOL_DESCRIPTIONS.md:208` note the plan cited is not a row: at HEAD that line is the
  invocation-form prose paragraph and the `_tool_common.py` prose paragraph is at
  `tools/TOOL_DESCRIPTIONS.md:211`. Nothing is edited there, so this row is two cells.
- No size gate covers `tools/TOOL_DESCRIPTIONS.md`: `check_skill_size.py` covers skill, rule, prompt,
  template, `routing.md`, and `AGENTS.md` files, and `check_docs_structure.py` covers `docs/**/*.md`, so the
  added text is not a size finding. The file is 159174 B and becomes 159468 B with the two clauses.
- `check_tool_descriptions_sync.py` (a pre-commit hook, `.pre-commit-config.yaml:32`) checks that every
  `tools/*.py` file is mentioned here and that no mention points to a missing file, plus config references
  and tool naming; it does not compare row text with the tool docstring, so the rows must be kept in agreement
  by hand in the same commit as procedure 01's docstring change.
- `tools/find_tool.py` reads these rows for keyword search, so the tool name cell must stay byte-identical.

### Step 3a corrections (re-verified 2026-12-01 at HEAD `f564e3e64`)

- The two rows are `:111` (173 B, under `## Index`) and `:248` (1016 B, under `## Domain Documentation
  Consistency Checkers`), not `:110`/`:247`.
- The file is 159486 B at HEAD, not 159174 B, so with the two clauses (116 B and 178 B) it becomes
  159780 B, not 159468 B. Measured after the edit: `:111` 289 B, `:248` 1194 B, file 159780 B.
- The `_tool_common.py` prose paragraph is at `:212`; the invocation-form list is `:208-210`. Nothing is
  edited there.
- Insertion point for the behavior row: after the ADR WARNING enumeration and before the `Non-ADR
  documents (`--dir docs/24_eventbus`)` clause, so the rule is not read as part of the generic rule set
  (the Details bullet keeps the rule out of the generic set; inserting it before "Prints per-file and total
  byte reduction" would place it after the generic description).

## Design decisions

- Keep the `## Index` row short and put the full rule in the behavior row: the index row is a one-line
  summary read by `find_tool.py`, and the behavior row is where the ERROR/WARNING classes are already
  enumerated.
- Use the same wording as `rules/tool-gates.md` and the tool docstring for the outcome half of the rule, so
  the three descriptions of the gate cannot drift.

## Alternatives considered

`N/A: two table cells; adding a third row for the citation rule would split one tool across two inventory
entries.`

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. Append to the description cell of the `## Index` row at `:111`: ` (decision-item citation forms compare
   as one citation; added attribution is a WARNING, changed or removed an ERROR)`.
2. Append the full rule sentence to the behavior cell of the row at `:248`, after the existing WARNING
   enumeration for ADRs and before the `Non-ADR documents` clause, so the rule is not read as part of the
   generic rule set and the size-report clause stays last.
3. Keep the tool-name cell and the row's column count unchanged; keep both rows on a single line.
4. Run the validation plan, in the same commit as procedures 01 and 6.

### Method

```
:111, appended to the third cell (116 B):
 (decision-item citation forms compare as one citation; added attribution is a WARNING, changed or removed an ERROR)

:248, appended to the third cell (178 B), before the `Non-ADR documents` clause:
 Citation forms `Decision Detail #N`, `Decision N`, and `DD-NN` compare as one citation; an added attribution is a WARNING, a changed or removed one an ERROR (governance_01:341).
```

### Details

- The four citation forms must be named in the behavior row, because the gate compares forms that are
  written differently in the documents it reads; the index row names none of them.
- `governance_01` is cited as a bare name, as the neighbouring rows do; `check_skills_references.py` does not
  read a `tools/` file, so the citation is not a checked reference.
- Do not restate the rule for the non-ADR generic rule set in the same cell: the rule applies to decision-item
  citations, which the generic set does not read.

## Compatibility considerations

`N/A: inventory text. The checkers that read this file are check_tool_descriptions_sync.py and find_tool.py;
both read the tool-name cell, which is unchanged.`

## Security considerations

`N/A: documentation row; no executable behavior.`

## Rollback considerations

`N/A: revert the commit` — two cells. Reverting while keeping procedure 01 leaves the inventory describing a
gate that no longer behaves as documented, which is the state `REQ-002` exists to prevent.

## Validation plan

1. `uv run python tools/check_tool_descriptions_sync.py` — exit 0 (AC-2).
2. `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_structure.py` — exit 0;
   neither covers `tools/TOOL_DESCRIPTIONS.md`, so they are run to confirm the file is not read as a docs
   target by the gate for this diff.
3. `uv run python tools/find_tool.py citation` — the behavior row is found (the rule text is searchable).
4. `git diff tools/TOOL_DESCRIPTIONS.md` shows two changed rows and nothing else (AC-2).

## Completion criteria

- Both rows state that decision-item citation forms compare as one citation and that an added attribution is
  a WARNING while a changed or removed one is an ERROR (AC-2).
- The wording matches the tool docstring written by procedure 01 and the `rules/tool-gates.md` row written by
  procedure 6 (AC-2).
- Tool-name cells unchanged, no row added or removed, and the sync checker passes (AC-2).

## Out of Scope

- The prose paragraphs at `tools/TOOL_DESCRIPTIONS.md:208` and `tools/TOOL_DESCRIPTIONS.md:211`, which are not
  rows and record invocation forms.
- Any other tool's row, and any row added for the citation rule.
- `rules/tool-gates.md` (row 6) and the gate itself (row 1).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Append the citation-rule clause to the two `check_adr_preservation.py` rows at `:110` and `:247` | Completed | 20261201-142437 | 20261201-142437 | REQ-002. Rows 173 B and 1016 B; file 159174 -> 159468 B. Same commit as procedures 01 and 6. Applied at :111 and :248: rows 289 B and 1194 B, file 159780 B; the tool-name cells unchanged. |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (`check_tool_descriptions_sync.py`, `check_docs_quality.py`, `check_docs_structure.py`) | Completed | 20261201-142437 | 20261201-142437 | AC-2. check_tool_descriptions_sync exit 0; find_tool.py citation finds the index row. |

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
- **Requirement ID**: `REQ-002` (the gate's description states the citation rule)
- **Source issue**: issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114516
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
