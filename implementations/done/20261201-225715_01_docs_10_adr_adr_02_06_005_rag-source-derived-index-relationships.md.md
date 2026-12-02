## Goal

Replace the physical-impossibility sentence at `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md:103` with evidence-proportionate wording that names the actual controls (REQ-001, replace the overstated claim with issue wording).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the sentence at `:103` in `### 1. Primary Reason for Adoption — Data Integrity`; the `physical` audit re-run; editorial fixes in the edited section only (REQ-002, audit other `physical` uses, and REQ-004, terminology and editorial consistency).

## Assumptions

- The Step 2 audit found `:103` is the only occurrence of `physical` in the file (single match confirmed at procedure generation time); no other edit is expected, and the audit is re-run at execution time.
- Neither the original nor the replacement sentence contains an uppercase normative keyword, so the `check_adr_preservation.py` normative-keyword-count check is unaffected — falsifiable by running the tool at execution time.
- `## Rationale` is outside `_ERROR_SECTIONS` and `_WARNING_SECTIONS` (`tools/check_adr_preservation.py:86-92`), so this edit is not a flagged decision-item change.

## Design decisions

- The replacement states what the evidence supports: enforcement through supported write paths plus detection through static and consistency checks, matching the ADR-005 Verification section (`:204-236`), instead of database-level physical impossibility.
- The normative prohibition itself (INV-01, one-directional canonical-to-derived rule) stays untouched — the wording change separates requirement, enforcement mechanism, evidence coverage, and residual gap.

## Alternatives considered

N/A: the issue prescribes the replacement wording; no alternative wording is needed for a docs-only single-sentence change.

## Implementation
### Target file
`docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`

### Procedure
- Replace the sentence at `:103` with the issue's wording: "A clear canonical/derived boundary prevents reverse updates through the supported write paths and makes violations detectable through static and consistency checks."
- Re-run the `physical` audit (`rg -i "physical" docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`); the replacement removes the only occurrence, so no other edit is expected.
- Apply spelling, punctuation, article, and hyphenation fixes within the edited section only (REQ-004).

### Method
- The replacement names the controls recorded in the ADR-005 Verification section: supported write paths (no direct INSERTs into `chunks_fts`, trigger-synced), static checks, and the startup consistency check (`check_rag_consistency()`).
- Use `canonical`, `derived`, and `write path` consistently with the rest of the ADR; preserve INV-01 and the one-directional canonical-to-derived rule in the surrounding text.

### Details
- `:103` sits inside `## Rationale` (`### 1. Primary Reason for Adoption — Data Integrity`), outside the preservation gate's ERROR/WARNING section categories; only the normative-keyword-count rule applies to it. Do not introduce MUST / MUST NOT / SHOULD / SHOULD NOT / MAY.

### Verification findings (2026-12-02)

- Premises confirmed at this pass: `:103` was the only occurrence of `physical` in the file before the
  change (single `rg` match); after the replacement `rg -i "physical"` reports no match (`T-001`). The
  recorded Evidence revision `a96879a214c6` is a commit of this repository and
  `tools/check_evidence_freshness.py check` reports all four cited items unchanged (exit 0); this is the
  only procedure of the five whose recorded revision resolves.
- Citation drift: `_ERROR_SECTIONS` is at `tools/check_adr_preservation.py:86-87` and `_WARNING_SECTIONS`
  at `88-93`, so the procedure's cited range `86-92` is one line short at the end; `## Rationale` is
  outside both, as claimed.
- `T-002` comparison at this pass: the replacement names controls that the Verification section records —
  supported write paths (`chunks_fts` derived from `chunks`, no direct INSERTs, trigger-synced), static
  checks (the lint regression test), and the startup consistency check (`check_rag_consistency()`). The
  cited `:204-236` is the pre-change position; the section now spans lines 205-238.
- Gate results at this pass for this file: `check_adr_structure.py`, `check_adr_invariant_matrix.py`,
  `check_adr_reference.py`, `check_docs_structure.py`, `check_docs_quality.py` report no finding, and the
  fast gate set passes. `check_adr_preservation.py` run over the tree reports ERROR and WARNING only for
  `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, an uncommitted change belonging to
  another procedure; nothing is reported for this file, so the assumption that the edit is not a flagged
  decision-item change and adds no normative keyword holds.
- `REQ-004` produced no additional edit: the edited section is the single sentence, and no spelling,
  punctuation, article, or hyphenation defect was found in it. INV-01 and the one-directional
  canonical-to-derived rule were left untouched.

## Compatibility considerations

N/A: documentation wording change; no gate, invariant, test reference, or behavior is affected.

## Security considerations

N/A: prose-only change with no security impact.

## Rollback considerations

N/A: revert the commit.

## Validation plan

| Check | Command | Expected outcome |
|---|---|---|
| `T-001`: no physical-impossibility claim remains; audit all remaining uses of `physical` | `rg -i "physical" docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | No matches, or only non-overstated uses |
| `T-002`: replacement matches the direct-write and consistency-check Verification rows (`:204-236`) | manual comparison | Wording names the documented controls, no stronger claim |
| `T-004`: ADR gates | `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_preservation.py` | Pass (exit 0); no decision-item finding, no normative-keyword-count change |
| `T-004`: path-keyed docs gates | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Completion criteria

- ADR-005 no longer claims physical impossibility, still prohibits derived-to-canonical writes (INV-01 intact), and names supported write paths plus static and consistency checks as the controls (AC-001).
- No gate, invariant, test reference, or behavior changed and the file stays valid (AC-003).

## Out of Scope

- SQLite authorizer controls, repository permissions, or triggers; real-dictionary drill tests.
- Changing any RAG invariant to Blocking or Confirmed; changing any gate, invariant, test reference, or implementation behavior.
- Cited tests (`tests/agent/services/test_rag_index_integrity.py`) are reference only, not run or changed by this document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the sentence at `:103` and re-run the `physical` audit (REQ-001, REQ-002) | Completed | 20261202-104136 | 20261202-104136 | executed at this pass: line 103 replaced with the issue wording; the physical audit re-run reports no remaining occurrence |
| 2 | Run the docs/ADR checkers named in `rules/tool-gates.md` ("When to run which tool") and `T-001`, `T-002`, `T-004` (REQ-005) | Completed | 20261202-104136 | 20261202-104136 | executed at this pass: T-001 no match, T-002 wording names the recorded controls, ADR and docs gates pass for this file; the preservation findings are from another procedure's uncommitted ADR-008 change |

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
- **Requirement ID**: `REQ-001` (replace the overstated claim), `REQ-002` (`physical` audit), `REQ-004` (editorial consistency), `REQ-005` (gate verification)
- **Source issue**: issues/20261201-174100_adrdocs006_rag-adr-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-195121_adrdocs006_rag-adr-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-225715
- **Related target files**: `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`
