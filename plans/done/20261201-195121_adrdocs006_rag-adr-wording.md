# Plan: docs(rag-adrs): align enforcement and verification wording in ADR-005 and ADR-009

## Goal
- Replace ADR-005's "physically prevents" claim with evidence-proportionate wording, and make ADR-009's Manual Review text state that INV-05, INV-06, INV-08, and INV-11 have only partial automated coverage.

## Priority
Medium

## Scope
- **In-Scope**: the sentence at line 103 in `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`, the Manual Review bullets at lines 254-257 in `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`, an audit of every other use of `physical` in ADR-005, and terminology and editorial fixes in the edited sections.
- **Out-of-Scope**: SQLite authorizer controls, repository permissions or triggers, and real-dictionary drill tests; removing or formalizing `scripts/db/store_impl.py`; changing any RAG invariant to Blocking or Confirmed; changing any gate, invariant, test reference, or implementation behavior.
- **Dependencies**: `N/A: none`. Sequencing note: scheduled after the High-priority Plans `adrdocs001` to `adrdocs004`; none of them touches these two ADRs. The ADR Index rows this Plan compares against are unchanged by `adrdocs004` (which edits only the Pipeline Mapping Summary lines).

## Background
Step 2 verification (2026-12-01):
- ADR-005 line 103 reads "A clear separation between canonical and derived data ensures data consistency. It physically prevents the mistake of updating canonical data from a derived index." — confirmed as quoted, inside `## Rationale` (`### 1. Primary Reason for Adoption — Data Integrity`). The documented controls in the ADR-005 Verification section (`:204-236`) are supported write paths (no direct INSERTs into `chunks_fts`, trigger-synced), static checks (`tools/check_db_separation.py`-style checks and `check_rag_consistency()` at startup), and consistency checks; they do not establish database-level physical impossibility. The Step 2 audit found line 103 is the only use of `physical` in ADR-005, so the issue's "review every other use" audit has no additional edit to make.
- ADR-009 lines 254-257 (`### Manual Review` under `## Verification`) read: "INV-05, INV-06, INV-08 and INV-11 are covered by the automated rows above for the ingestion, rebuild, and storage paths", then list the remaining manual scope (a real Sudachi dictionary failure, a SplitMode or dictionary change, and the `scripts/db/store_impl.py` insert path that no production call site reaches) — confirmed as quoted. The ADR Index rows for ADR-009 INV-05, INV-06, INV-08 (lines 227-229) and INV-11 (line 230) are all `Partial` with matching unverified-scope statements, and the summary line 258 lists the four under `CI (pull request), Partial` — confirmed.
- Gate behavior resolved from `tools/check_adr_preservation.py`: neither edited passage is inside an ERROR or WARNING section category (`_ERROR_SECTIONS` = Known Deviations, Approval; `_WARNING_SECTIONS` = Decision, Failure Policy, Data Ownership and Persistence, Invariants at `:86-92`). `## Rationale` and `## Verification` are outside both lists, so neither edit is treated as a decision-item change; only the normative-keyword-count rule applies, and neither the original nor the replacement wording contains MUST / MUST NOT / SHOULD / SHOULD NOT / MAY, so the count is unchanged — falsifiable by running the tool at implementation time.

## Problem
ADR-005 states a stronger guarantee than its evidence supports; ADR-009's wording can be read as full coverage although the index records `Partial`.

## Reason for Change
Both are narrow wording fixes at the same RAG data-integrity boundary; one review can check that the text separates the normative requirement, the enforcement mechanism, the evidence coverage, and the residual gap. Priority Medium per the issue: no gate or status is wrong, only the prose.

## Implementation Intent
- ADR-005, Primary Reason for Adoption: replace line 103 with the issue's wording — "A clear canonical/derived boundary prevents reverse updates through the supported write paths and makes violations detectable through static and consistency checks." Keep INV-01 and the one-directional canonical-to-derived rule.
- ADR-009, Manual Review: state that INV-05, INV-06, INV-08, and INV-11 have partial automated coverage; that automated tests cover only the scenarios identified in the Automated Tests table; and that a real Sudachi dictionary failure, SplitMode or dictionary changes, and the currently unreachable `scripts/db/store_impl.py` insert path remain Non-Blocking manual-review scope.
- Use `canonical`, `derived`, `write path`, `Non-Blocking`, `SplitMode`, and `Sudachi` consistently; fix spelling, punctuation, articles, and hyphenation; preserve test paths, code identifiers, invariant IDs, and table structures.

## Requirements
- `REQ-001`: Replace the ADR-005 sentence at line 103 with the issue's wording; the normative derived-to-canonical write prohibition (INV-01 and the one-directional canonical-to-derived rule) stays intact; the wording names supported write paths and static and consistency checks as the controls, matching the ADR-005 Verification section.
- `REQ-002`: Audit every other use of `physical` in ADR-005 for the same overstatement; the Step 2 audit found line 103 is the only occurrence, so no other file edit is expected; the audit is re-run at implementation time.
- `REQ-003`: Rewrite the ADR-009 Manual Review bullets (lines 254-257) to state partial automated coverage for INV-05, INV-06, INV-08, and INV-11, that automated tests cover only the scenarios identified in the Automated Tests table, and that the documented residual manual scope (real Sudachi dictionary failure, SplitMode or dictionary changes, the unreachable `scripts/db/store_impl.py` insert path) remains Non-Blocking manual-review scope; agree with the ADR Index rows 227-230.
- `REQ-004`: Terminology and editorial consistency in the edited sections: `canonical`, `derived`, `write path`, `Non-Blocking`, `SplitMode`, `Sudachi` used consistently; spelling, punctuation, articles, and hyphenation fixed without changing meaning; preserve test paths, code identifiers, invariant IDs, and table structures; the Automated Tests table keeps its original `Blocking` values.
- `REQ-005`: Run `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py` and report results; stop and report if any wording change would need a status change or if the preservation gate names a decision-item change (Step 2 established that neither passage is in the ERROR/WARNING categories).

## Implementation Target Files
**Freeze status**: Frozen (Step 8b validation passed for every row; see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan Freeze)).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | Modify: replace the sentence at `:103` with the issue's wording; audit the other uses of `physical`; editorial fixes in the edited section | The sentence claims physical impossibility while the documented controls are supported write paths, directional triggers, static checks, and consistency checks | `REQ-001`, `REQ-002`, `REQ-004`, `REQ-005` / `AC-001`, `AC-003` | Line 103 confirmed as quoted (Step 2); controls confirmed in the Verification section `:204-236` (Step 2); `rg` found line 103 as the only `physical` occurrence in the file (Step 2) | `tests/agent/services/test_rag_index_integrity.py::test_chunks_fts_is_trigger_synced`, `tests/agent/services/test_rag_index_integrity.py::test_consistency_check_detects_fts_gap` (cited by the Verification rows; reference only, not run or changed) | Verified |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify: rewrite the Manual Review bullets at `:254-257`; editorial fixes in the edited section | The bullets read as full coverage while ADR Index rows 227-230 record `Partial` for INV-05, INV-06, INV-08, INV-11 | `REQ-003`, `REQ-004`, `REQ-005` / `AC-002`, `AC-003` | Lines 254-257 confirmed as quoted (Step 2); index rows 227-230 all `Partial` with matching unverified scope, summary line 258 lists the four under `CI (pull request), Partial` (Step 2); `check_adr_preservation.py:86-92` section categories confirmed (Step 2) | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/test_fts_sync.py`, `tests/rag/ingestion/test_ingester.py` (cited by the index rows for INV-05, INV-06, INV-08, INV-11; reference only, not run or changed) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_01_index.md` | ADR-009 rows 227-230 and summary line 258 are the `Partial` status reference for the Manual Review rewrite; not modified by this Plan (its summary lines are updated by the `adrdocs004` plan, which does not touch these rows) | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` / `REQ-003` |
| `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` (Verification section) | The Verification rows are the evidence the replacement sentence must match (`T-002`) | `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` / `REQ-001` |
| `tools/check_adr_preservation.py` | Gate-behavior evidence for `REQ-005`: `## Rationale` and `## Verification` are outside the ERROR/WARNING section categories; only the normative-keyword-count rule applies | `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` / `REQ-005` |

## Acceptance Criteria
- `AC-001`: ADR-005 no longer claims physical impossibility, still prohibits derived-to-canonical writes, and names supported write paths and static and consistency checks as the controls (`REQ-001`, `REQ-002`).
- `AC-002`: ADR-009 says the four invariants have partial automated coverage, cannot be read as fully Confirmed, and keeps the documented remaining manual-review scope (`REQ-003`).
- `AC-003`: No gate, invariant, test reference, or behavior changed, and both files stay valid (`REQ-004`, `REQ-005`).

## Tests
- `T-001`: Search ADR-005 for `physically prevents` and review all remaining uses of `physical` (`REQ-001`, `REQ-002`).
- `T-002`: Compare the ADR-005 wording with its direct-write and consistency-check Verification rows (`REQ-001`).
- `T-003`: Compare ADR-009's wording with the ADR Index rows for INV-05, INV-06, INV-08, and INV-11 (assumed current at implementation time; re-read them), and confirm the Automated Tests table is unchanged (`REQ-003`, `REQ-004`).
- `T-004`: Run `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/check_adr_preservation.py`, and `uv run python tools/run_validation_gates.py`; report each result (`REQ-005`).

## Documentation Impact
N/A: this Plan's target files are themselves the documentation change; no other document requires updating.

## Assumptions
- The ADR Index rows 227-230 are current at implementation time; re-read at implementation time per the issue's instruction.
- Neither replacement wording introduces or removes an uppercase normative keyword, so the `check_adr_preservation.py` normative-keyword-count check is unaffected — falsifiable by running the tool at implementation time.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tools/check_adr_preservation.py` treats the ADR-005 sentence as a decision-item change | None remaining: `## Rationale` and `## Verification` are outside `_ERROR_SECTIONS` and `_WARNING_SECTIONS` (`check_adr_preservation.py:86-92`), so neither edit is a flagged decision-item change; the only applicable rule is the normative-keyword count, which is unchanged | Resolved from tool source (checked in Step 2); confirm by running the tool at implementation time per the issue's instruction | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (rsynced) |

## Design
- Evidence-proportionate wording only: ADR-005 states the controls that exist (supported write paths, directional triggers, static and consistency checks) instead of physical impossibility; ADR-009 states coverage as `Partial`, matching the recorded index status, and keeps the residual manual scope. No status, gate, or behavior is changed. No design decision is left open.

## Implementation steps
1. **Phase 1: ADR-005 wording edit** (REQ-001, REQ-002)
   - [ ] Replace the sentence at `:103` in `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` with the issue's wording; re-run the `physical` audit.
2. **Phase 2: ADR-009 Manual Review rewrite** (REQ-003)
   - [ ] Rewrite the bullets at `:254-257` in `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` as the partial-coverage statement plus the residual manual scope.
3. **Phase 3: Editorial pass** (REQ-004)
   - [ ] Apply the terminology and editorial fixes in the edited sections of `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` and `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`; keep test paths, code identifiers, invariant IDs, and table structures.
4. **Phase 4: Verification** (REQ-005; both target files)
   - [ ] Run `T-001`–`T-004`; report each result; stop and report if a wording change needs a status change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | Text search | `rg -i "physical" docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | No physical-impossibility claim remains; only non-overstated uses, if any |
| `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | Manual comparison | `T-003` comparison with index rows 227-230 | Manual Review states partial coverage; Automated Tests table unchanged |
| Both target files | ADR structure gate | `uv run python tools/check_adr_structure.py` | Pass (exit 0) |
| Both target files | Matrix citation gate | `uv run python tools/check_adr_invariant_matrix.py` | Pass (exit 0) |
| Both target files | Preservation gate | `uv run python tools/check_adr_preservation.py` | Pass; no decision-item finding expected (Step 2), no normative-keyword-count change |
| Both target files | Path-keyed gates for the changed docs files | `uv run python tools/run_validation_gates.py` | Pass for all matched rows |

## Risks
- **Risk**: the ADR-005 replacement could weaken the enforcement description if read as removing the prohibition → **Mitigation**: keep INV-01 and the one-directional rule untouched; the replacement names the controls and detectability, and `T-002` compares it with the Verification rows.
- **Risk**: the `Partial` wording in ADR-009 could drift from the index rows if the index changes before implementation → **Mitigation**: re-read rows 227-230 at implementation time per the issue's instruction; stop if a status change would be required.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: ADR-005 wording edit (`docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`) | In Progress | — | — |  |
| 2 | Phase 2: ADR-009 Manual Review rewrite (`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`) | In Progress | — | — |  |
| 3 | Phase 3: editorial pass (both target files) | In Progress | — | — |  |
| 4 | Phase 4: verification (both target files) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded at plan generation | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-225715_01_docs_10_adr_adr_02_06_005_rag-source-derived-index-relationships.md.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261201-225715_02_docs_10_adr_adr_02_06_009_rag-fts5-text-separation.md.md | 2,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261201-174100_adrdocs006_rag-adr-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-195121
- **Evidence revision**: a96879a214c625996f797c1c7813076818e93f67
- **Related target files**: `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`, `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; line 103 as quoted, controls confirmed in `:204-236` (Step 2) | `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | 1 | AC-001 | T-001, T-002 | Confirmed by repository evidence |
| REQ-002 | Required Changes; `rg` audit found line 103 as the only `physical` occurrence (Step 2) | `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md` | 1 | AC-001 | T-001 | Confirmed by repository evidence |
| REQ-003 | Implementation Intent; lines 254-257 as quoted; index rows 227-230 `Partial` confirmed (Step 2) | `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md` | 2 | AC-002 | T-003 | Confirmed by repository evidence |
| REQ-004 | Constraints | both target files | 3 | AC-003 | T-003, T-004 | Explicit in issue |
| REQ-005 | Testing Expectations; gate categories confirmed from tool source (Step 2) | both target files | 4 | AC-003 | T-004 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-225715 -->
