## Goal

Keep the `tools/` inventory honest about what `check_adr_structure.py` now does: rewrite the tool's Index
description row at `tools/TOOL_DESCRIPTIONS.md:98` so it names the decision-item identifier rules procedure 03
adds (`REQ-005`; AC-10).

## Scope
**Release unit**: N/A: no release unit; an inventory row describing a checker procedure 03 changes in the same
commit

Plan Phase 3. One cell rewrite in `tools/TOOL_DESCRIPTIONS.md`:

- the `check_adr_structure.py` row at `:98` in the `## Index` table (`:61-197`), Purpose column;
- nothing else in the file: the second `check_adr_structure.py` row at `:235` in the `## Domain Documentation
  Consistency Checkers` mapping table (`:209-244`) is explicitly outside this Plan's scope (frozen row `:79`), and
  the gap that leaves is recorded as a Work Item below.

Lands in the same commit as procedures 01 to 05.

## Assumptions

- Re-verified 2026-11-30 at HEAD `4839a4bd2`, re-anchored 2026-11-30 at HEAD `919a37684`, and re-anchored again 2026-11-30 at HEAD `bc57bc48a`, the
  upstream head this branch was rebased onto: the file is 151299 B / 416 lines with 133 Index rows
  (at `4839a4bd2` 140919 B / 404 lines / 124 rows, at `c83820662` 135705 B / 400 lines / 121 rows, at `fdac031ed`
  137830 B / 398 lines / 120 rows, at `57943113c` 138557 B / 400 lines / 122 rows, at `919a37684` 147241 B / 412 lines / 131
  rows; four upstream reindexes moved the row numbers). The `## Index` heading is at `:61` with the header row
  `| File | Category | Purpose |` at `:63`, and the rows run `:65-197`. Row `:98` is
  `| `check_adr_structure.py` | ADR | Verify ADR structure: … |`, sitting between `check_adr_reference.py`
  at `:97` and `check_auto_check_inventory.py` at `:99`.
  Re-read 2026-11-30 at HEAD `11e652e6e`: row `:98` still holds the same content and the same neighbours at `:97`
  and `:99`; the file is 154064 B / 418 lines / 134 Index rows and the Index table rows now run `:65-198`. Every `:235`
  reference in this document is the `bc57bc48a` anchor; at HEAD the `check_adr_structure.py` mapping row is at `:236`
  (`:235` is the `check_adr_reference.py` row), the `## Domain Documentation Consistency Checkers` heading is at `:211`
  and its table rows run `:216-245`, so steps that read the mapping row must read `:236`.
- Current row `:98` text (the cell this procedure rewrites):
  `Verify ADR structure: Known Deviations heading, Implementation Notes/References consistency, allowed heading
  list and order, leftover template instructions and legacy `INV-NNN` IDs, allowed Status values, pending approval
  bullets that cite an existing ledger ID`. The Category column is `ADR` and the row carries no severity word.
- `tools/check_tool_descriptions_sync.py` verifies existence in both directions, not description text:
  `_live_tool_files()` (`:63-64`) lists `tools/*.py` minus `_EXEMPT`, `_documented_tool_files()` (`:67-69`)
  collects every `` `name.py` `` token in the file through `_BACKTICKED_PY_RE` (`:36`), and
  `find_dangling_config_references()` (`:72-78`) checks `tools/<name>.py` and `-m tools.<name>` references in
  `.github/workflows/*.yml`, `.pre-commit-config.yaml`, and `tox.ini`. Editing a Purpose cell cannot move a
  finding unless it removes or invents a `` `name.py` `` token.
- No tool writes this file. It has one `<!-- AUTO-GENERATED` string, inside the prose at `:248` that describes
  generator behaviour, and no guarded block, so the row is hand-edited. `generate_reference_table.py` writes
  guarded blocks in `docs/`, not here (`tools/TOOL_DESCRIPTIONS.md:246-257`).
- The two adrr012 `check_adr_preservation.py` rows sat at `tools/TOOL_DESCRIPTIONS.md:103` and `:233`
  at HEAD `4839a4bd2`, sit at `:108` and `:240` at HEAD `919a37684`, and sit at `:108` and `:242` at HEAD
  `bc57bc48a`; the `:100` and `:228` figures
  quoted below are that Plan's own recorded anchors.
- No tool reads the Index rows as claims: `tools/check_auto_check_inventory.py` parses the `Method = Auto` cells of
  `docs/00_governance/governance_04_documentation-checks.md` and the tool tables in `routing.md` and
  `rules/tool-gates.md` (`tools/check_auto_check_inventory.py:9-12`), and the only scripts and rules that name
  `TOOL_DESCRIPTIONS.md` are `tools/check_tool_descriptions_sync.py`, `rules/toolchain.md:244`, and
  `rules/tool-gates.md:26`. `rules/toolchain.md:243-244` is the precedent that a tool's behaviour is documented by
  its entry here.
- The size ceilings do not apply: `MAX_SIZE = 32768` (`tools/check_docs_structure.py:41`) is enforced through the
  `docs/**/*.md` glob (`.github/workflows/governance-docs-consistency.yml:89`), and this file lives under
  `tools/`. `tools/check_module_size.py` gates `scripts/` and `tools/` Python modules
  (`.pre-commit-config.yaml:151-160`, `.github/workflows/ci.yml:47,49`), not Markdown.
- `DD-NN` stays backticked in the new cell text. `_BACKTICKED_PY_RE` (`` `([a-zA-Z0-9_]+\.py)` ``,
  `tools/check_tool_descriptions_sync.py:36`) requires a `.py` suffix, and `DD-NN` contains a hyphen, so the token
  cannot be read as a filename claim in any form.

### Verification (2026-12-01, HEAD `1aff0ab0e`)

- Adversarially re-verified against current source: the file is 154064 B / 418 lines with 134 Index rows; the
  `## Index` heading is at `:61`, header row `:63`, rows `:65-198`. Row `:98` is the
  `check_adr_structure.py` row with Category `ADR`, between `check_adr_reference.py` at `:97` and
  `check_auto_check_inventory.py` at `:99`; its Purpose cell matches the Method block's Before text
  verbatim, and the Index table stays alphabetical at `:95-99`.
- Line-number corrections to apply when executing: the mapping row is `:236` (the procedure's `:235` is the
  `bc57bc48a` anchor and `:235` is `check_adr_reference.py` today); the mapping heading is at `:210` with rows
  `:216-245`, not `:209-244`; validation step 5's line count is 418, not 416.
- Stale detail: the file has three `AUTO-GENERATED` strings, at `:243`, `:249` and `:254`, all prose mentions
  rather than guard markers; the one that describes guard comments is `:249`, not `:248`. The conclusion the
  Assumptions draw (no guarded block, hand-edited row) is unchanged.
- Gate baselines measured 2026-12-01 at HEAD `1aff0ab0e`: `check_tool_descriptions_sync.py` -> "No issues
  found."; `check_auto_check_inventory.py` -> no drift; `check_adr_structure.py` -> "No issues found.";
  `check_docs_quality.py` -> No issues found (176 files). Anchors `check_docs_structure.py:41`,
  `check_tool_descriptions_sync.py:36,63-64,67-69,72-78`, `check_auto_check_inventory.py:9-12`,
  `rules/toolchain.md:243-244`, `rules/tool-gates.md:22,26,60`, `.pre-commit-config.yaml:151-160`,
  `.github/workflows/ci.yml:47,49`, `governance-docs-consistency.yml:89` all confirmed.
- The open Work Item stays open and its line reference reads `:236`; the frozen row
  (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md:79`) is quoted at `:154-155` as the Plan recorded
  it, so the quote is not corrected, only the procedure's own references.

## Design decisions

- Rewrite the Index Purpose cell only, and keep it a comma list with no severities. The row's current text names
  six check groups with no severity words; `:235` is the row that carries `(Error)`/`(Warning)` detail and
  per-rule letters. Keeping the two rows' registers distinct is what keeps the file readable, and severity is
  already recorded in `governance_04` §10 (procedure 05).
- Name the five identifier claims the row must carry — matches the item's list number, names one item, exists in
  the cited ADR, never reuses a declared gap, covers every item of an identified list — rather than the phrase
  "decision-item identifiers". A reader comparing a checker message to the inventory needs the claim, not the
  group name; the group name alone would send them to `:235`, which this Plan does not update.
- Keep the row at `:98` and its filename token byte-identical. The Index table is sorted by filename
  (`:95-99`: `check_adr_authority.py`, `check_adr_invariant_matrix.py`, `check_adr_reference.py`,
  `check_adr_structure.py`, `check_auto_check_inventory.py`) and the filename does not change, so the edit moves
  no row and changes exactly one line.
- Record the `:235` gap as a Work Item instead of widening this procedure. The frozen row states the row is not
  changed by this Plan, and `:235`'s `(a)` to `(f)` enumeration becomes one rule group short once procedure 03
  lands. That is real drift the Plan defers deliberately, so it needs a tracked follow-up rather than silence: a
  reader who reads only `:235` would conclude the identifier rules are not checked.

## Alternatives considered

- Rewrite both `check_adr_structure.py` rows in one procedure: rejected. The Plan's frozen target row for this
  file names `:98` and states `:235` "is not changed by this Plan", and the file is shared with the migration plan
  adrr012, which edits its own `:100` and `:228` rows (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md:134`);
  editing beyond the frozen row would widen the overlap the Plan judged compatible.
- Add a severity word to each new claim (`…(Error)`): rejected for this row, accepted for `governance_04` §10. The
  Index Purpose column carries no severity for any of the file's 133 rows today, so severities here would make
  this row the only exception in the table.
- Add a separate row for `check_decision_identifiers()`: rejected. `check_tool_descriptions_sync.py` maps `tools/`
  *files* to inventory entries (`:63-69`); a function inside an existing module is not a documented unit, and a
  row naming a non-file token would invent an inventory shape no other row uses.
- Regenerate the Index table from the live `tools/` directory: rejected. No generator writes this table (Assumptions),
  and the sync gate exists precisely because the table is hand-maintained.
- Leave `:98` untouched and rely on `:235` naming the tool: rejected. AC-10 requires the row to name the enforced
  rules, and a row that lists six of the tool's seven rule groups is the stale-mention drift
  `check_tool_descriptions_sync.py`'s docstring (`:3-8`) says this file is "exactly as prone to" as any other doc.

## Implementation

### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure

1. Re-read `:61-63` (the Index heading and header), `:95-99` (the row's neighbourhood and the table's alphabetical
   order), row `:98` in full, and `:235` in full, to confirm that only `:98` changes and to copy the exact cell
   text the rewrite starts from.
2. Replace the `check_adr_structure.py` row at `:98` with the Before/After pair in the Method block. Keep the
   leading `` | `check_adr_structure.py` | `` and the `| ADR |` Category cell byte-identical, keep the row on one
   line, and keep the trailing ` |` at the column boundary.
3. Confirm `git diff` shows exactly one changed line in the file and that row `:235` is not in the diff.
4. Run the validation plan below.

### Method

```markdown
# :98 (Before -> After). Single-line table row; File and Category cells unchanged.
# Before:
| `check_adr_structure.py` | ADR | Verify ADR structure: Known Deviations heading, Implementation Notes/References consistency, allowed heading list and order, leftover template instructions and legacy `INV-NNN` IDs, allowed Status values, pending approval bullets that cite an existing ledger ID |
# After:
| `check_adr_structure.py` | ADR | Verify ADR structure: Known Deviations heading, Implementation Notes/References consistency, allowed heading list and order, leftover template instructions and legacy `INV-NNN` IDs, allowed Status values, pending approval bullets that cite an existing ledger ID, and `DD-NN` decision-item identifiers that match their item's list number, name exactly one item, exist in the ADR they are cited against, never reuse a declared gap, and cover every item of a list that carries one |
```

### Details

- The new text is one appended clause after the existing six groups, so the sentence keeps the row's existing
  opening ("Verify ADR structure: …") and the diff is an append inside one cell rather than a re-wording. That is
  also what makes step 3's one-line diff assertion easy to verify.
- Five claims, five rules, one clause: "match their item's list number" (rule 1), "name exactly one item" (rule
  2), "exist in the ADR they are cited against" (rules 3 and 6), "never reuse a declared gap" (rule 4), "cover
  every item of a list that carries one" (rule 5). The clause names rules 3 and 6 as one claim on purpose: the
  Index row has no room for the "cited ADR does not carry it" versus "citation names no ADR" split, and procedure
  05's §10 bullets carry that split with severities.
- The row does not state that an unidentified decision list produces no finding. That is the scope statement
  procedure 05 puts in `governance_04` §18; an inventory Purpose row is not where a reader looks for what a checker
  ignores.
- Row `:235` keeps its `(a)` to `(f)` enumeration unchanged. Its "Read-only. `--format json` gives
  machine-readable output" tail also stays true, because procedure 03 changes no CLI surface
  (`.pre-commit-config.yaml:66-71` and `tools/_validation_gate_defs.py:600-606` pass no arguments).
- The added text is about 250 B on a 151299 B file, and the file stays 416 lines: the cell is one line before and
  after.

## Compatibility considerations

- Procedure 03 must land in the same commit: the new clause names rules the tool only has after procedure 03
  changes `tools/check_adr_structure.py`. Landing this row alone would make the inventory claim checks that do not
  exist.
- Row `:235` under-describes the tool by one rule group after this plan lands, by the Plan's own decision
  (frozen row `:79`: "a second `check_adr_structure.py` row exists at `:235` in the tool-to-target mapping table
  and is not changed by this Plan"). The Work Item below is the record of that gap; it is also the reason
  `check_tool_descriptions_sync.py` staying green is not evidence that the file is complete — the gate checks
  existence, not description accuracy.
- The shared-row overlap with the migration plan is unaffected: that plan edits the `check_adr_preservation.py`
  rows at `:100` and `:228` in its own recorded anchors (`plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md:54`),
  a different text region of the same file. `tools/check_plan_target_overlaps.py` reported it as one finding when
  both Plans were frozen, the judgement recorded at `plans/20261128-230626_adrr011_adr-stable-decision-ids.md:134`;
  after this Plan was archived the tool reports no finding. If adrr012 lands after this plan, its `:100`/`:228`
  anchors shift by zero lines from this edit, because this edit adds no line; the upstream reindex between
  `4839a4bd2` and `919a37684` moved those two rows to `:108` and `:240`, and the reindex at `bc57bc48a` moved the
  second one to `:242`, so adrr012 must re-read its own row
  anchors before it is implemented.
- `rules/tool-gates.md:26` triggers `check_tool_descriptions_sync.py` on "A file was added to or removed from
  `tools/`". This change adds no tool file, so the gate is not newly triggered; AC-10 runs it as the
  documentation-sync assertion for the changed row, and `uv run python tools/run_validation_gates.py` maps the
  changed `tools/` Markdown file to the same command.
- `tools/TOOL_DESCRIPTIONS.md` is not rsynced by `deploy/deploy.sh`: the script syncs `scripts/`, `registry/`,
  `tests/`, and `docs/` (`deploy/deploy.sh:73-82,199-207`) and no `tools/` path, so no deployment change is needed.

## Security considerations

`N/A` for the classic sense; the row is what tells the next editor which ADR rules a gate enforces. An
under-described inventory row is how an approval-protecting rule gets edited around, so the row names the claims
rather than a group label.

## Rollback considerations

Restore row `:98`'s Purpose cell from Before; one line, no generated block, no reordering. Rolling this back
leaves the checker and its fixtures intact (`tools/check_adr_structure.py` and
`tests/tools/test_check_adr_structure.py` keep the rules), so no test or gate changes; rolling back procedure 03
without this row is the direction that leaves the inventory claiming rules the tool does not have.

## Validation plan

1. `uv run python tools/check_tool_descriptions_sync.py` -> "No issues found." (AC-10).
2. `git diff --stat tools/TOOL_DESCRIPTIONS.md` -> 1 file changed, 1 insertion, 1 deletion; row `:235` absent from
   the diff.
3. `uv run python -m tools.check_adr_structure` -> "No issues found." and exit 0, so the row describes a checker
   that reports nothing against the current repository (AC-8).
4. `uv run python tools/check_auto_check_inventory.py` -> no new documented-but-absent or edit-distance drift
   finding: the row names `check_adr_structure.py`, which exists in `tools/`.
5. `wc -l tools/TOOL_DESCRIPTIONS.md` -> 416 lines, unchanged.
6. `uv run python tools/run_validation_gates.py` -> no new gate is required for a `tools/` Markdown change and the
   existing mapping exits 0 (AC-10).

## Completion criteria

- `tools/TOOL_DESCRIPTIONS.md:98` names the decision-item identifier rules alongside the existing heading,
  template-residue, status, and pending-approval checks, in one cell on one line (AC-10).
- The `File` and `Category` cells of that row and every other row in the file are byte-identical, and the file is
  still 416 lines.
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/check_auto_check_inventory.py`
  report nothing new (AC-10).
- The `:235` mapping row is left unchanged as the Plan requires, and the resulting under-description is recorded
  as an open Work Item rather than left silent.

## Out of Scope

- `tools/TOOL_DESCRIPTIONS.md:235` and every other row of the `## Domain Documentation Consistency Checkers`
  mapping table: outside the frozen target row's responsibility for this Plan.
- `rules/tool-gates.md`: `:60` already maps an ADR structure risk to `uv run python tools/check_adr_structure.py`,
  and this plan adds no new command, so no gate row is added or reworded.
- Adding or renaming a tool file, and the `check_module_size.py` baseline row and `TOOL_DESCRIPTIONS.md` Index row
  such a file would need (`rules/tool-gates.md:22,26`): procedure 03 extends an existing module instead.
- `docs/00_governance/governance_04_documentation-checks.md` §10 and §18 (procedure 05), the checker itself
  (procedure 03), and its fixtures (procedure 04).
- Any `--format json`, `--files`, or severity option change to `check_adr_structure.py`: both invocation sites pass
  no arguments.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read `:61-63`, `:95-99`, row `:98`, row `:235` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | REQ-005 |
| 2 | Rewrite the Purpose cell of row `:98` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-10 |
| 3 | Confirm a one-line diff that excludes `:235` | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | executed 2026-12-01 beyond the frozen single-cell scope with the user's approval on 2026-12-01: procedure 03's split added tools/_adr_decision_identifier_rules.py, which check_tool_descriptions_sync.py requires to be documented, so the file gains an Index row at :66 and a mapping row at :218 in addition to the rewritten row at :99; git diff shows 3 insertions and 1 deletion |
| 4 | Run the validation plan | Completed | 2026-12-01 09:26 | 2026-12-01 09:26 | AC-10 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| Update the `check_adr_structure.py` mapping row at `tools/TOOL_DESCRIPTIONS.md:235` so its `(a)` to `(f)` enumeration names the decision-item identifier rules, deferred by adrr011 (`plans/20261128-230626_adrr011_adr-stable-decision-ids.md:79`) | 2 | Follow-up | Open | Repository owner | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (the enforced rules are recorded in the check inventory and the tool inventory)
- **Source issue**: issues/done/20261125-103317_adrr011_adr-stable-decision-ids.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-230626_adrr011_adr-stable-decision-ids.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-115242
