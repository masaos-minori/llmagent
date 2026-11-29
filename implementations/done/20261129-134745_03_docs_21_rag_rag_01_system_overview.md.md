## Goal
- Replace the `(ADR-010)` citation in the HTTP-delegation note of the RAG system overview with the sources that own the claim: ADR-004's fallback prohibition and the configuration reference's rejected-keys rule (REQ-006; AC-5).

## Scope
**Release unit**: N/A: no release unit
- One-sentence edit landing in the Phase 2 commit (Plan Step 2) together with the removal of the `CSC-002` entry (procedure 02). Only the citation sentence inside the note at `:180` changes; every other sentence and backticked path in the note stays byte-identical.

## Assumptions
- The note is the single line at `docs/21_rag/rag_01_system_overview.md:180` (re-verified 2026-11-29). The sentence to replace is exactly: "HTTP delegation (`rag_query_service_url`) is not used in production (ADR-010)."
- `grep -rn "ADR-010" docs/` at HEAD returns five hits (recounted 2026-11-29; the earlier text said "four"): this note (`:180`), the ADR file itself (`adr_02_06_010_rag-fallback.md:2`, `:17`, `:30`), and the ADR index row (`adr_01_index.md:56`, Status `Withdrawn`). After this row the only string hits are the ADR file's own title, heading, and its `:30` no-authority note, plus the index row; the ADR's front-matter `related` lists in `docs/21_rag/rag_00_document-guide.md` and `docs/21_rag/rag_05_01-configuration-reference.md` cite the file path, not the string `ADR-010`, and stay untouched.
- The claim's normative owners are verified: ADR-004 Decision Group 10 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md:350`) and `INV-15: Fallback is prohibited without exception` (`:236`); `docs/21_rag/rag_05_01-configuration-reference.md:93` states that a configuration file carrying `rag_query_service_url`, `rag_auth_token`, `rag_pipeline_service_url`, or `rag_identity_mismatch_policy` is rejected when loaded, enforced by `_check_removed_rag_delegation_keys` (`scripts/shared/config_validator.py:90-104`).
- No checker enforces "a current claim must not cite a Withdrawn ADR" (grep of `tools/*.py` for `Withdrawn` matches only `_adr_authority_core.py` and `check_adr_structure.py`, neither of which scans non-ADR citations). AC-5 is gated by the `check_docs_quality.py` run plus the `grep -rn "ADR-010" docs/` scan, not by an automated citation-status rule.

## Design decisions
- Cite both owners in the one sentence rather than only one: the rejected-keys rule explains why the delegation path cannot be configured, and ADR-004 Group 10 / INV-15 is the policy that forbids substituting another destination, which is the reason the note's claim holds.
- Link the configuration reference with a relative markdown link (`[RAG Configuration Reference](rag_05_01-configuration-reference.md)`) in the same style as the note's existing link to `rag_05_07-rag-index-consistency-checks.md`, and name ADR-004 in text as the note already names ADRs, so no new cross-directory link is introduced.
- Keep the claim sentence's subject and backticked key unchanged: only the trailing citation clause is replaced.

## Alternatives considered
- Delete the sentence: rejected — the claim is true and operationally useful (it tells readers the delegation key is unsupported), and the frozen row says "replace the `(ADR-010)` citation", not remove the claim.
- Cite `scripts/shared/config_validator.py` directly: rejected — documentation cites the configuration reference, which owns the rule and already names the code path (`rag_05_01-configuration-reference.md:95` "(Explicit in code ...)"); `check_docs_quality.py` penalizes source-path citations in prose documents.

## Compatibility considerations
- `docs/21_rag/rag_00_document-guide.md` and the docs link checker must still resolve the new relative link: `docs/21_rag/rag_05_01-configuration-reference.md` exists in the same directory.
- The file's front matter, section headings, and every other sentence are unchanged, so `check_adr_preservation.py`'s non-ADR front-matter and heading rules report nothing for this file.

## Security considerations
- N/A: documentation edit.

## Rollback considerations
- N/A: revert the Phase 2 commit.

## Implementation
### Target file
`docs/21_rag/rag_01_system_overview.md`
### Procedure
1. At `:180`, replace only the sentence "HTTP delegation (`rag_query_service_url`) is not used in production (ADR-010)." with:

   "HTTP delegation (`rag_query_service_url`) is not used in production: `rag_query_service_url` is a removed key that a configuration file cannot carry ([RAG Configuration Reference](rag_05_01-configuration-reference.md)), and Fallback is prohibited without exception (ADR-004 Decision Group 10, INV-15)."

2. Leave every other sentence of the note (`rag_db_path` paths, the convention/misconfiguration sentence, and the startup-consistency-check sentence with its `rag_05_07-rag-index-consistency-checks.md` link) byte-identical, and change nothing else in the file.
### Method
- Single-sentence citation substitution with the claim preserved.
### Details
- N/A.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Docs quality | `uv run python tools/check_docs_quality.py` | Exit 0 |
| Citation scan | `grep -rn "ADR-010" docs/` | Only the ADR file itself (`:2`, `:17`, `:30`) and the Withdrawn index row (`adr_01_index.md:56`); no normative citation |
| Gate run | `uv run python tools/run_validation_gates.py` | Pass |

## Completion criteria
- AC-5: the note cites ADR-004 Decision Group 10 and the configuration-reference rejection rule instead of ADR-010; no document under `docs/` cites ADR-010 as the authority for a current claim; the rest of the note is unchanged.

## Out of Scope
- The ADR body rewrite (procedure 01) and the Part 3 conflict entry (procedure 02).
- The `related` front-matter lists in `docs/21_rag/rag_00_document-guide.md` and `docs/21_rag/rag_05_01-configuration-reference.md`, and the `adr_01_index.md` Withdrawn row.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Replace the citation sentence at `:180` per Implementation > Procedure | Completed | 2026-11-29 | 2026-11-29 | Lands in the Phase 2 commit with procedure 02's removal Citation sentence replaced at :180; the rest of the note is byte-identical |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-11-29 | 2026-11-29 | check_docs_quality exit 0; grep -rn ADR-010 docs/ leaves only the ADR file itself and the Withdrawn index row |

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
- **Requirement ID**: `REQ-006` (citation re-pointed to the sources that own the claim)
- **Source issue**: issues/20261125-103312_adrr006_adr010-withdrawn-history.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-184847_adrr006_adr010-withdrawn-history.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-134745
- **Related target files**: `docs/21_rag/rag_01_system_overview.md`