## Goal

Attribute the two ADR-006 citations that point at ADR-008 item 22 (`REQ-004` — the dangling positional
citation), so they name the ADR they mean and stop resolving against ADR-006's own list.

## Scope
**Release unit**: adr-008-migration

Plan Phase 2. Two citation tokens in `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`:
`:76` and `:203`. No other line of the file, no other ADR, no other file.

## Assumptions

- Re-measured 2026-12-01 at HEAD `db2d8bd87`: the decision host is `## Decision` at `:64`, its span runs to
  `:116`, and it holds 20 top-level numbered items (`:68-78` and `:84-92`); `:76` is item 9 of that list,
  so a positional `#22` cannot resolve inside ADR-006. `:203` is the `INV-07` line.
- ADR-006 holds 13 citation sites on 11 lines at HEAD; only these two are rewritten, because REQ-004 names
  only them. The other 11 stay positional.
- The maintainer's decision of 2026-11-29 is that both cite ADR-008 item 22, the schema-mismatch rule at
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:138` (Plan Background).
- ADR-006's own list carries no `DD-NN` identifiers, and none is added here: the whole-list rule in
  `tools/_adr_decision_identifier_rules.py:211-224` fires only when another item of the same list already
  carries one, so a list with no identifiers produces no finding.
- The rewrite shrinks the file from 43033 B to 42973 B; the ceiling at `tools/_docs_size_exceptions.py:92`
  is not edited here (row 5 of the frozen table). Corrected 2026-12-01 at HEAD `f564e3e64`: 42973 B is the
  figure for all 13 sites. This row rewrites only the two, `Decision Detail #22` at `:76` and `:203`, each
  19 B becoming 13 B, so the file lands at 43021 B. Row 5 writes the value measured from the tree.
- `:76` and `:203` are the same sentence in two places (item 9 and `INV-07`), so the change report needs one
  sentence-level mapping covering both.

## Design decisions

- Rewrite the citation token only: `(Decision Detail #22)` becomes `(ADR-008 DD-22)`, with the parenthesised
  form and the rest of the sentence byte-identical.
- Keep the other 11 positional sites as they are: they resolve against ADR-006's own list, and REQ-004 does
  not ask for them.

## Alternatives considered

- Add `DD-NN` identifiers to ADR-006's 20 items: rejected, that is the other 13 ADRs' work the maintainer
  deferred, and it would make the two rewritten citations read as item identifiers of ADR-006's own list.
- Move the two sentences into ADR-008: rejected, the guarantee belongs to the EventBus ADR; only the
  reference is wrong.

## Implementation
### Target file
`docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`

### Procedure

1. At `:76`, replace `Decision Detail #22` with `ADR-008 DD-22`.
2. At `:203`, make the same replacement in the `INV-07` line.
3. Leave every other line of the file unchanged, and record one sentence-level mapping for the two lines in
  the change report.
4. Run the validation plan; the file lands in the same commit as row 3 and row 5 (unit
   `adr-008-migration`).

### Method

`N/A: two token replacements, no code.`

### Details

- The identifier must read `DD-22` with two digits, as `_DD_ID_RE` (`tools/_adr_decision_identifier_rules.py:39`)
  requires, and the attribution `ADR-008 ` must sit immediately before it (`_DD_ATTRIBUTION_RE`, `:40-42`).
- Both lines are citation lines, not item-identifier lines, so the identifier must stay inside the
  parentheses at the end of the sentence; `:76` is an item line but the identifier is not glued to the item
  number, so the checker reads it as a citation, which is the intended reading.
- The gate treats this as an added attribution (WARNING), not neutral, per the Plan's design decision;
  `governance_01:329` keeps an identifier-only or citation-only edit in the class that does not reopen
  approval, so no approval record changes.

## Compatibility considerations

`N/A: two citation tokens in an accepted ADR; no tool reads them as anything but a cross-ADR reference, and
the invariant manifest cites no ADR-008 item.`

## Security considerations

`N/A: documentation text change.`

## Rollback considerations

`N/A: revert the commit` — the file returns to the positional form, which no checker reads as a finding.

## Validation plan

1. `uv run python tools/check_adr_structure.py` — exit 0: `ADR-008 DD-22` resolves against ADR-008's
   identified items once row 3 lands (AC-4, AC-6). Run after row 3, since the citation resolves only when
   the target list carries `DD-22`.
2. `uv run python tools/check_adr_preservation.py docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
   on the migration diff — no ERROR (AC-6); the added attribution and the `Decision`/`Invariants` text change
   are reported as WARNINGs.
3. `uv run python tools/check_adr_reference.py` and `uv run python tools/check_docs_quality.py` — exit 0.
4. `uv run python tools/check_docs_structure.py` — exit 0 with the file at 43021 B (measured), which
   requires row 5's tightened ceiling in the same commit.
5. `git diff` shows two changed citation tokens and nothing else (AC-4).

## Completion criteria

- `:76` and `:203` read `ADR-008 DD-22` (AC-4).
- No other line of the file changed, and no positional citation was added or removed (AC-4).
- The ADR checkers pass with no ERROR on the diff (AC-6).

## Out of Scope

- ADR-006's own decision-item identifiers, and the other 11 positional citation sites in the file.
- The size ceiling for this ADR (`tools/_docs_size_exceptions.py`, row 5).
- ADR-008 itself (row 3) and the gate and its descriptions (rows 1, 6, 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Attribute `:76` and `:203` to `ADR-008 DD-22` (REQ-004) | Completed | 20261201-142437 | 20261201-142437 | Lands in the same commit as rows 3 and 5. Applied at :76 and :203; file 43033 -> 43021 B. |
| 2 | Run the ADR and docs checkers named in the Validation plan | Completed | 20261201-142437 | 20261201-142437 | AC-4, AC-6. `check_adr_preservation.py` is run by hand on the diff. check_adr_structure, check_adr_reference, check_docs_quality exit 0. The gate on the diff: 0 ERROR, 18 WARNING. |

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
- **Requirement ID**: `REQ-004` (the two ADR-006 citations name ADR-008 instead of dangling against its own list)
- **Source issue**: issues/done/20261129-092053_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-114516
- **Related target files**: `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
