## Goal

Rewrite the Manual Review bullets at `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md:254-257` to state partial automated coverage for INV-05, INV-06, INV-08, and INV-11, matching the ADR Index rows (REQ-003, align Manual Review with the `Partial` index status).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the Manual Review bullets at `:254-257`; editorial fixes in the edited section only (REQ-004, terminology and editorial consistency).

## Assumptions

- The ADR Index rows 227-230 are current at execution time; re-read them per the issue's instruction before comparing (confirmed `Partial` with matching unverified scope at procedure generation time; summary line 258 lists the four under `CI (pull request), Partial`).
- Neither the original nor the replacement wording contains an uppercase normative keyword, so the `check_adr_preservation.py` normative-keyword-count check is unaffected — falsifiable by running the tool at execution time.
- `## Verification` is outside `_ERROR_SECTIONS` and `_WARNING_SECTIONS` (`tools/check_adr_preservation.py:86-92`), so this edit is not a flagged decision-item change.

## Design decisions

- The rewrite states coverage as `Partial` — automated tests cover only the scenarios identified in the Automated Tests table — rather than "covered by the automated rows above", which can be read as full coverage while the index records `Partial`.
- The residual manual scope stays documented as Non-Blocking manual-review scope; no status, gate, or behavior is changed.

## Alternatives considered

N/A: the issue prescribes the partial-coverage wording; no alternative is needed for a docs-only bullets rewrite.

## Implementation
### Target file
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Procedure
- Rewrite the bullets at `:254-257` as: INV-05, INV-06, INV-08, and INV-11 have partial automated coverage; automated tests cover only the scenarios identified in the Automated Tests table; a real Sudachi dictionary failure, a SplitMode or dictionary change, and the currently unreachable `scripts/db/store_impl.py` insert path remain Non-Blocking manual-review scope.
- Keep the two preceding Manual Review bullets (`:252-253`) unchanged.
- Apply spelling, punctuation, article, and hyphenation fixes within the edited section only (REQ-004).

### Method
- Compare the rewritten wording with the ADR Index rows for INV-05, INV-06, INV-08, INV-11 (`docs/10_adr/adr_01_index.md:227-230`, reference only, re-read at execution time per T-003).
- Use `canonical`, `derived`, `write path`, `Non-Blocking`, `SplitMode`, and `Sudachi` consistently; preserve test paths, code identifiers, invariant IDs, and table structures; the Automated Tests table keeps its original `Blocking` values.

### Details
- `:254-257` sit under `### Manual Review` inside `## Verification`, outside the preservation gate's ERROR/WARNING section categories; only the normative-keyword-count rule applies. Do not introduce MUST / MUST NOT / SHOULD / SHOULD NOT / MAY.

### Verification findings (2026-12-02)

- Premises confirmed at this pass before the edit: the bullets at `:254-257` read as quoted ("are covered
  by the automated rows above for the ingestion, rebuild, and storage paths"); the two preceding bullets
  at `:252-253` were left unchanged; the Automated Tests table rows for INV-05, INV-06, INV-08, and INV-11
  were not touched and keep their `Blocking` values (`No`), so `T-003` holds.
- `T-003` index re-read at execution time: rows 227-230 of `docs/10_adr/adr_01_index.md` record the four
  invariants as Non-Blocking `Partial` with unverified scopes — a real Sudachi dictionary failure, a
  SplitMode or dictionary change, and the `scripts/db/store_impl.py` insert path — and summary line 258
  lists them under `CI (pull request), Partial`. The rewrite matches that status. The index carries
  uncommitted changes from the sibling `adrdocs004` plan, so
  `tools/check_evidence_freshness.py check` reports that file as uncommitted; the cited rows still read as
  claimed.
- The `store_impl.py` statement was kept as the ADR stated it: the module is imported at
  `scripts/agent/memory/store.py:32` and `scripts/db/maintenance.py:37`, so the claim is about the insert
  path no production call site reaches, not about the module being unreferenced.
- Citation drift, same as the sibling procedure: `_ERROR_SECTIONS` is at
  `tools/check_adr_preservation.py:86-87` and `_WARNING_SECTIONS` at `88-93`, so the cited range `86-92`
  is one line short at the end; `## Verification` is outside both, as claimed.
- Gate results at this pass for this file: `check_adr_structure.py`, `check_adr_invariant_matrix.py`,
  `check_adr_reference.py`, `check_docs_structure.py`, `check_docs_quality.py` report no finding, and the
  fast gate set passes. `check_adr_preservation.py` run against `HEAD` reports ERROR and WARNING only for
  `adr_02_04_006`, `adr_02_04_013`, and `adr_02_05_008`, uncommitted changes of earlier cycles; nothing is
  reported for this file, so no decision-item change and no normative-keyword-count change here.
- `REQ-004` produced no additional edit beyond the rewrite itself: no other spelling, punctuation,
  article, or hyphenation defect was found in the edited section.

## Compatibility considerations

N/A: documentation wording change; the Plan does not modify `docs/10_adr/adr_01_index.md` (its summary lines are updated by the sibling `adrdocs004` plan, which does not touch rows 227-230).

## Security considerations

N/A: prose-only change with no security impact.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| `T-003`: compare the rewrite with the index rows 227-230; confirm the Automated Tests table is unchanged | manual comparison, index re-read at execution time | Manual Review states partial coverage; cannot be read as fully Confirmed; Automated Tests table unchanged |
| `T-004`: ADR gates | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_preservation.py` | Pass (exit 0); no decision-item finding, no normative-keyword-count change |
| `T-004`: path-keyed docs gates | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Completion criteria

- ADR-009 says the four invariants have partial automated coverage, cannot be read as fully Confirmed, and keeps the documented remaining manual-review scope (AC-002).
- No gate, invariant, test reference, or behavior changed and the file stays valid (AC-003).

## Out of Scope

- Removing or formalizing `scripts/db/store_impl.py`; changing any RAG invariant to Blocking or Confirmed; changing any gate, invariant, test reference, or implementation behavior.
- `docs/10_adr/adr_01_index.md` is a reference file, not a modification target.
- Cited tests (`tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/test_fts_sync.py`, `tests/rag/ingestion/test_ingester.py`) are reference only, not run or changed by this document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the Manual Review bullets at `:254-257` (REQ-003) | Completed | 20261202-104338 | 20261202-104338 | executed at this pass: bullets rewritten to partial-coverage wording; the two preceding bullets kept unchanged |
| 2 | Run the docs/ADR checkers named in `rules/tool-gates.md` ("When to run which tool") and `T-003`, `T-004` (REQ-005) | Completed | 20261202-104338 | 20261202-104338 | executed at this pass: T-003 index rows 227-230 and summary line 258 re-read and match; Automated Tests table unchanged; ADR and docs gates pass for this file; the preservation findings are from other procedures' uncommitted ADR changes |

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
- **Requirement ID**: `REQ-003` (Manual Review partial-coverage rewrite), `REQ-004` (editorial consistency), `REQ-005` (gate verification)
- **Source issue**: issues/20261201-174100_adrdocs006_rag-adr-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-195121_adrdocs006_rag-adr-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-225715
- **Related target files**: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`
