# Implementation Procedure: docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md

## Goal
- Editorial pass on this document: correct the `bearing tokens` typo to `Bearer tokens`, replace the fixed
  line-number references with file and symbol references, split the confirmed long prose paragraphs, and remove the
  `(new)` annotations and `former`-style history wording where governance does not require it (`REQ-001`, `REQ-002`,
  `REQ-003`, `REQ-005`, `REQ-007`). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-115438_dedupdocs002_dedup-replay-safety-docs.md` on this file:
  sequencing dependency — this pass runs after that Plan is implemented. Its rewrite already removes the `(new)`
  annotations, the `former` wording, and fixed line numbers, so this row is executed against the content that
  remains and becomes a verification-only no-change where the requirement is already satisfied (Plan Assumptions,
  UNK-01).
- Governance keeps the retired `execution_snapshots` section here, while the preceding plan requires no retired-table
  primary heading; both hold by keeping the section at the subordinate heading level the preceding plan's
  current-state structure uses.
- `legacy_or_unverified` and `schema_mismatch` are store-identity classification vocabulary, not migration wording,
  and must not be removed (Plan Out-of-Scope).
- Confirmed defect lines: `:113` typo, `:253` and `:262` fixed line numbers, long prose lines `:35`, `:158`,
  `:224`, `:227`, `:232`, `:262`, `(new)` at `:275` and `:281`, `former` at `:30` (re-verified 2026-12-02; lines
  move after the preceding rewrite). The two recorded source line numbers are out of bounds:
  `scripts/shared/mcp_dedup_ledger.py` is 399 lines, and the symbols are at `:355` (`purge_expired`) and `:198`
  (`reconcile_execution`), so the defect is a stale reference, not a number that needs updating.

## Design decisions
- Formatting and wording only; the redaction rule the typo sits in, the replay decision table, and every state code
  and error code stay unchanged (`REQ-001`, AC-004).
- Line-number references become file plus symbol references, not new line numbers (`REQ-002`).

## Alternatives considered
N/A: editorial pass with no technical meaning change; no design alternative.

## Implementation
### Target file
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`

### Procedure
- Re-run the Step 2 searches on this file and record which confirmed defects remain (step 1).
- Correct the typo; replace the two fixed line-number references in the document with file and symbol references
  (`scripts/shared/mcp_dedup_ledger.py` (`purge_expired`) and `scripts/shared/mcp_dedup_ledger.py`
  (`reconcile_execution)`); split the confirmed long prose paragraphs; remove the `(new)` annotations and the
  `former` wording where governance does not require it (step 2). The recorded references point outside the source
  file, so no line number is restored.

### Method
- Canonical spelling evidence: `scripts/mcp_servers/shell/shell_service_static_helpers.py:45` writes `Bearer tokens`
  (Reference File, read only, must not be modified).
- Symbol names for the replaced references come from `scripts/shared/mcp_dedup_ledger.py` (`purge_expired`,
  `reconcile_execution`), read only (`REQ-002`).
- Read `docs/00_governance/governance_03_issue-and-uncertainty-management.md` before removing history wording
  (`REQ-005`); do not modify it.

### Details
- Split at sentence boundaries only; do not reformat code blocks, tables, or front matter (`REQ-003`).
- Keep the retired-table section (governance-required history) and the store-identity classification vocabulary.
- Report the disconfirmed claims for this file (joined link at `:300` is valid Markdown) as no-change (`REQ-006`).

## Compatibility considerations
- Keep the store classification wording consistent with `docs/41_db/db_08_active_databases.md` (read only).
- No inbound heading anchors to this file were found in Step 2; re-check before renaming any heading (`REQ-004`,
  AC-003).

## Security considerations
N/A: documentation text only; the redaction rule itself is not changed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md` — pass
  (Validation plan row for this file, REQ-007).
- `uv run python tools/check_docs_content_policy.py`, `uv run python tools/run_validation_gates.py` — pass on the
  changed file (`rules/tool-gates.md` docs rows).
- Before/after search: `rg -n 'bearing tokens|:[0-9]{2,3}\b|\(new\)'` over the four target files — no confirmed
  defect remains (REQ-001, REQ-002, REQ-005).

## Completion criteria
- The typo reads `Bearer tokens` with the redaction meaning unchanged (AC-001).
- No fixed line-number reference remains; references name file and symbol (AC-002).
- No prose paragraph over 200 characters remains (AC-003); `(new)` and `former` wording is removed where governance
  does not require it and no contract term changed (AC-004).
- Disconfirmed claims reported as no-change and all validation commands pass (AC-005).

## Out of Scope
- Any replay, retention, or legal-hold behavior change; the rewrite structure owned by the dedup-replay plan.
- Governance files, `routing.md`, and `docs/00_index.md` (read-only references).
- Contract vocabulary removal (`replaced`, `lost`, `legacy_or_unverified`, `schema_mismatch`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | includes the step 1 re-verification |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | this document is the documentation change |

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
- **Requirement ID**: `REQ-001` (typo), `REQ-002` (line-number references), `REQ-003` (long paragraphs), `REQ-005`
  (history wording), `REQ-006` (disconfirmed claims reported via the plan-level report), `REQ-007` (preservation and
  gates)
- **Source issue**: `issues/20261201-180802_editdocs004_docs-editorial-cleanup.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-143154_editdocs004_docs-editorial-cleanup.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155044
- **Related target files**: `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
