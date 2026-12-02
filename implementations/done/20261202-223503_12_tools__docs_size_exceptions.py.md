# Implementation Procedure: tools/_docs_size_exceptions.py

## Goal
- Re-record the `adr_01_index.md` ceiling at the size the file reaches after the extended citation makes the
  matrix row longer, so `tools/check_docs_structure.py` keeps passing (REQ-006, AC-006).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`;
  `check_evidence_freshness.py` reports this file unchanged since that revision.
- Step 3a correction (2026-12-03): `SIZE_EXCEPTIONS["adr_01_index.md"]` is 51608 at
  `tools/_docs_size_exceptions.py:192` (the plan recorded 51470 at line 185, before auditsql001 grew the index)
  and equals the file's accepted size, so any further growth fails `tools/check_docs_structure.py`. The citation
  edit in procedure 11 lengthens the ADR-006 INV-19 row, so growth is certain, not conditional.
- The file header states that each ceiling equals the file's accepted size and that a new ceiling is recorded
  with a dated comment naming the procedure that accepted it; the existing comment at lines 189-191 is the
  style to follow.
- Step 3a correction (2026-12-03): this file is 20882 B (the plan recorded 20342 B), under the 24576 B `tools/`
  module-size gate (`rules/tool-gates.md` row 22), and has no entry in
  `tools/check_module_size_tools_baseline.txt`, so adding the comment does not fail that gate.
- The overlap with the plan `auditsql001` (`plans/done/20261202-210050_auditsql001_audit-domain-writer-boundary.md`)
  on `docs/10_adr/adr_01_index.md` is judged compatible per Step 8b: that plan adds rows for a new ADR and its
  invariants, this Plan extends the citations of an existing row. If both are implemented, the ceiling is
  re-recorded by whichever plan implements later, and this row covers the growth this Plan causes.
- The ceiling value is the measured size after procedure 11's edit, so it is not known at generation time; it
  must be measured, not estimated.

## Design decisions
- Re-record the ceiling only for the growth this Plan causes, and name this procedure in the comment, rather
  than raising the ceiling by a margin: the recorded value must equal the accepted size exactly.
- Do not change `MAX_SIZE` or any other entry in the table; `MAX_SIZE` stays in `tools/check_docs_structure.py`.

## Alternatives considered
- Shortening another matrix row to keep the file at 51470 B: rejected, that would remove recorded evidence for
  an unrelated invariant.

## Implementation
### Target file
`tools/_docs_size_exceptions.py`

### Procedure
- Replace `SIZE_EXCEPTIONS["adr_01_index.md"] = 51608` with the measured size after procedure 11's edit, and
  add the dated comment above it naming this procedure (`amem004`, procedure `20261202-223503_12`).

### Method
- Measure with the same tool that gates the file: run `uv run python tools/check_docs_structure.py` after the
  edit, and record the size it reports, so the recorded ceiling and the accepted size cannot disagree.
- Comment wording follows the existing entries: `# Re-accepted at <size> (<date>, amem004 procedure
  20261202-223503_12): <what grew>`, in English, line length at most 88 characters.

### Details
- The comment must name the cause (the extended ADR-006 INV-19 citation list), not only the new number, which
  is what makes the exception traceable.
- The edit is in the same commit as procedure 11, so the gate never sees the file over its recorded ceiling.

## Compatibility considerations
- `tools/check_docs_structure.py` imports `SIZE_EXCEPTIONS` unchanged, and
  `tests/tools/test_check_docs_structure.py` reads the table, so the entry key and value format must stay as is.
- `tests/tools/test_check_docs_structure.py` is the validation companion named by the Plan row 12.

## Security considerations
N/A: a size-exception table; no runtime behavior beyond the docs checker's threshold.

## Rollback considerations
N/A: revert the commit together with procedure 11, which restores the file to 51470 B and the recorded ceiling.

## Validation plan
- `uv run python tools/check_docs_structure.py` — passes with the new ceiling and the edited index row (AC-006).
- `uv run pytest tests/tools/test_check_docs_structure.py -q` — passes.
- `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`
  — passes, file stays under 24576 B.

## Completion criteria
- The recorded ceiling equals the measured size of `docs/10_adr/adr_01_index.md` after the citation edit, the
  comment names this procedure, and the docs structure checker reports no finding (AC-006).

## Out of Scope
- Any other entry in `SIZE_EXCEPTIONS`, and `MAX_SIZE` in `tools/check_docs_structure.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-record the `adr_01_index.md` ceiling with a dated comment naming this procedure | Completed | 20261203-003700 | 20261203-003755 | Plan Phase 3; REQ-006; same commit as procedure 11; Files: tools/_docs_size_exceptions.py; adr_01_index.md ceiling re-recorded 51608 -> 51851, the size measured by check_docs_structure.py after procedure 11's edit, with a dated comment naming amem004 procedure 20261202-223503_12 in the existing comment style |
| 2 | Run the docs structure checker and its tests | Completed | 20261203-003700 | 20261203-003755 | rules/tool-gates.md docs rows; check_docs_structure.py all checks passed at the new ceiling; tests/tools/test_check_docs_structure.py 59 passed; module-size tools gate passes (file stays under 24576 B) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-006` (extend the invariant-coverage citations)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `tools/_docs_size_exceptions.py`
