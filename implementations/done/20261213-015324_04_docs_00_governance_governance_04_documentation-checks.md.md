## Goal
- State the corrected scan scope and the `### Approval Record` exclusion in the governance document, so `GV-022`'s
  whole-corpus dangling-ID rule is true of the tool as it is implemented (REQ-009; AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `GV-022` rule section of `docs/00_governance/governance_04_documentation-checks.md` (the scan-scope
  sentence), and one entry in the `## Accepted Limits` section stating the excluded region.
- Out of scope: the rule matrix row's severity wording, every other rule's text, the matrix columns, the Follow-up
  Work Needed section, and any document the scan flags.

## Assumptions
- The exclusion is the recommended option the Plan adopts to proceed (UNK-01); the alternative — amending the protected
  `SHARED-007` citation inside the historical record — needs an owner approval with an `AAL-` entry, so this document
  records the exclusion as an accepted limit and the plan asks the owner to confirm. If the owner chooses the
  alternative, this row becomes a document-fix row.
- `docs/00_governance/governance_01_documentation-policy.md` treats historical content such as an ADR Approval Record as
  content a cleanup never removes, which is the rationale the entry states; the tool's other readers
  (`tools/check_adr_structure.py` and `tools/_adr_decision_identifier_rules.py`) do not read approval bodies, so the
  exclusion matches the existing convention.
- Cross-plan overlap on this file with the adrval001 Plan is judged compatible: that Plan describes the matrix parser,
  the link check, and the narrowed quality-rule exemptions; this row writes the `GV-022` scan scope and the Accepted
  Limits entry. Whichever lands second must re-read the file.
- At revision `329a048b09b3db9a600515ad5f93bbbe059c33fc` the corrected scan reports one ERROR, `SHARED-007` inside the
  ADR-008 `### Approval Record`; the second finding the issue measured is already closed. After the exclusion lands the
  live run reports no finding, which is the state the entry describes.

## Design decisions
- Record the exclusion as an Accepted Limits entry with its owner and rationale, in the section's existing entry form,
  rather than as a follow-up item, since it is a deliberate limit rather than open work.
- Keep the `GV-022` rule statement as a factual scope sentence: canonical documents are the ledger documents, and every
  other document under `docs/` is scanned for dangling IDs outside the excluded region.

## Alternatives considered
- Stating the exclusion only in `tools/TOOL_DESCRIPTIONS.md`: rejected, the governance document is the rule owner and
  the accepted-limit record lives there.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure
- In the `GV-022` rule section, state that the canonical set is the ledger documents found by the
  `_CANONICAL_SUFFIX` name plus the consolidated governance ledger, and that the dangling-reference scan covers every
  other document under `docs/`.
- Add one entry to `## Accepted Limits` stating that the `### Approval Record` region of an ADR is a historical record
  excluded from the dangling-reference scan, with its owner and rationale, following the section's entry form.
- Do not change the severity levels, the matrix row's enforcement column, or any other rule's text.
- Re-read the file immediately before editing, since the adrval001 Plan writes other sections of it.

### Method
- Factual present-tense statement of current behavior, no change history, no claim about a pending owner decision in
  the rule text itself.

### Details
- The document is 37 KB (37903 B re-verified at HEAD `fab008110`; 33 KB at the recorded revision) and gains one entry;
  the docs quality checkers read this section as rule text.

## Compatibility considerations
- `check_docs_quality.py` and `check_docs_content_policy.py --strict` pass at the recorded revision, so any new finding
  is caused by this edit.
- No document cites this section by line number, so no citation moves.

## Security considerations
- N/A: documentation-only change.

## Rollback considerations
- Revert the commit; the governance text then states a scope the tool does not implement, which is the discrepancy this
  change removes.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_consistency.py --domain governance`
- `uv run python tools/run_validation_gates.py`
- Live re-run after the exclusion lands: `uv run python -m tools.check_known_deviation_sync` reports no finding, and the
  excluded instance is recorded as a follow-up item in the change report

## Completion criteria
- The rule section states the corrected scan scope, the Accepted Limits section carries the excluded-region entry with
  its owner and rationale, and the documentation gates pass.

## Out of Scope
- Amending the protected `### Approval Record` content, and generalizing `cross_check()`'s anchor.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the file and write the scan-scope sentence and the Accepted Limits entry | Completed | 2026-12-13 | 2026-12-13 | Section 11 scope sentence + Accepted Limits entry (Approval-record exclusion) |
| 2 | Run the documentation checkers and the live re-run | Completed | 2026-12-13 | 2026-12-13 | `check_docs_quality.py` exit 0; the procedure's `check_docs_consistency.py --domain governance` is not a valid choice at HEAD (no `governance` domain) — the gate suite's docs gates ran instead, all Pass; live re-run exit 0 |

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
- **Requirement ID**: `REQ-009` (`GV-022` Accepted Limits entry for the excluded region)
- **Source issue**: issues/20261211-104221_kdsync001_known-deviation-sync-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-190041_kdsync001_known-deviation-sync-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-015324
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
