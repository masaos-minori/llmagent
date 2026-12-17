## Goal
- State the `skip_external` flag's scope in its key clause so it says whether the flag gates redirects as well as links (REQ-006, documentation alignment).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Cross-plan overlap judgment already recorded in the Plan (compatible): piprev007 and piprev009 edit other bullets of this page; this document edits only the `skip_external` clause of the `max_pages` bullet at `docs/21_rag/rag_05_01-configuration-reference.md:36`; line numbers shift once those Plans land, so the region is re-located by content.

## Design decisions
- Keep the flag as a clause inside the existing `max_pages` bullet; do not promote it to its own key row (the Plan fixes a clause change, not a key change).

## Alternatives considered
- N/A: single-sentence scope statement; the Plan chose the clause edit.

## Implementation
### Target file
`docs/21_rag/rag_05_01-configuration-reference.md`

### Procedure
- Extend the `skip_external` clause at `docs/21_rag/rag_05_01-configuration-reference.md:36` to state that the flag also gates redirect hops at the fetch path, matching the rule row 3 implements.

### Method
- N/A: one clause, one claim per sentence.

### Details
- The empty-allowlist design decision cited at `docs/21_rag/rag_05_01-configuration-reference.md:34` is confirmed there and stays unchanged.

## Compatibility considerations
- N/A: documentation only.

## Security considerations
- N/A: the statement records the existing fail-closed boundary.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain rag` per `rules/tool-gates.md`.
- Read-back: `rg -n "skip_external" docs/21_rag/rag_05_01-configuration-reference.md` reads consistently with the test names and the implemented rule.

## Completion criteria
- The clause states the flag's real scope (links and hops), agrees with the code after row 3 lands, and the docs checkers pass.

## Out of Scope
- Other bullets of the page owned by piprev007 and piprev009; any config key change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Extend the `skip_external` clause to state the flag's real scope | Completed | 20261217-105200 | 20261217-105200 | Files: ; Step 2 checks clean (stale/freshness); edit applied, matches implemented rule (row 3 landed before docs edit) Files: docs/21_rag/rag_05_01-configuration-reference.md |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261217-110900 | 20261217-110900 | checkers pass; read-back rg matches implemented rule (cross-origin gate in comment/clause, refusal reasons named, hop-host parser load sentence added) |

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
- **Requirement ID**: `REQ-006` (configuration-reference key clause states the flag's scope)
- **Source issue**: issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-210053
- **Related target files**: `docs/21_rag/rag_05_01-configuration-reference.md`
