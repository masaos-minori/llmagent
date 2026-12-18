## Goal

State in the `config/ingester.toml` section of `docs/21_rag/rag_05_01-configuration-reference.md` that the capacity keys have no reader in the ingester process until the wiring decision is made (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the page is unchanged since the evidence revision `632771286`; the `config/ingester.toml` section states "Used by: `ingester.py` only." and its keys bullet (`:55`) lists the operational keys (chunk directory, `rag_db_path`, `sqlite_vec_so`, timeouts, `embed_url`, `embed_retry`, `embed_workers`) — it names no capacity keys and no copies, so this row adds the capacity-key fact rather than amending an existing one (plan row corrected during 20261218 re-verification: the earlier wording claimed the page lists the capacity keys and the copies).
- Cross-plan: the ingestrev005 batch `20261218-111732` seq 06 appends its `embed_workers` sentence to the same keys bullet (`:55`); this row adds a separate bullet about the capacity keys after it — different sentences, compatible in any landing order; re-anchor by section heading.

## Design decisions
- One new bullet in the `config/ingester.toml` section: the capacity keys the file declares are read by no code path of the ingester process today — the config resolution maps an unsupplied key to no level, the deployed ingester builds no revalidation tracker, and the copies in the crawler and read-side configs exist for validation and their own readiness reporting only; the wiring and the values stay open decisions recorded with SHARED-006 (REQ-003).
- The "Used by: `ingester.py` only." line stays: it is true for the operational keys and the new bullet prevents the capacity keys from being misread as part of that use.
- Intent-level wording; no line numbers (docs content policy).

## Alternatives considered
- Listing each capacity key in the keys bullet: rejected — the page's stated convention is to record ownership and non-obvious semantics, not per-key inventories (`:27`).

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Add the new bullet after the keys bullet in the `config/ingester.toml` section (`:55-56` area, re-anchor by section heading); leave the embedding-dimension bullet and the `strict_artifact_validation` note untouched.

### Method
- Plan Phase 3.

### Details
- The bullet names no numeric threshold and does not duplicate the dormancy wording of `docs/41_db/db_08_active_databases.md` (seq 03) beyond the shared facts: the page's angle is "who reads these keys", the DB page's angle is "when does the refusal fire".

## Compatibility considerations
- AC-3 readback: the page reads as intent-level; docs gates pass. The only other open procedure on this page is the ingestrev005 batch seq 06 (different sentence).

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `docs/21_rag/rag_05_01-configuration-reference.md` | docs gates + stale-reference scan | `uv run python tools/run_validation_gates.py`; `uv run python tools/detect_stale_references.py docs/21_rag/rag_05_01-configuration-reference.md` | Pass (AC-3) |

## Completion criteria
- The page states that the ingester's capacity keys have no reader in the ingester process until the wiring decision is made, while the policy-owner and copy statements stay (REQ-003, AC-3).

## Out of Scope
- The docstrings (seq 01); the owner comment (seq 02); the DB page (seq 03); the tests (seq 05); the crawler copy and every value.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | implemented and validated 20261218 |
| 2 | N/A: doc-only row | N/A | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | implemented and validated 20261218 |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This document is the documentation update |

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
- **Requirement ID**: `REQ-003` (docs: capacity keys have no ingester-process reader)
- **Source issue**: issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-180311_ingestrev006_capacity-guard-inactive-production.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-113112
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
