## Goal
- Implement `REQ-001` (remove the undefined `Specification` class value from the metadata document's allowed-values list) for the target file.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Compatible overlap (Plan Step 8b): none for this file — `governance_02` is not targeted by any other Frozen Plan.
- The six-value target order follows `governance_01` Document Classification (Governance, Guide, Reference, Operations, Note, Known Issues).

## Design decisions
- Remove `Specification` from the allowed-values line only; do not add a superset note (the Plan adopts option (b): eliminate the divergence, not document it — the `area`-field precedent at :28 stays untouched because the `area` superset is separately documented and valid).

## Alternatives considered
- N/A: rejected in the Plan's Design (option (a): define `Specification` in `governance_01`); see Plan.

## Implementation
### Target file
`docs/00_governance/governance_02_documentation-metadata.md`

### Procedure
1. Edit the `class` "Allowed values" line (currently :72) to remove `` `Specification` ``, keeping the remaining six values in `governance_01` order.

### Method
- Single-line text edit; no other line in the file references `Specification` (verified: `grep -n "Specification"` on the file matches only the :72 allowed-values line).

### Details
- Current line (:72): "- Allowed values: `Governance`, `Guide`, `Specification`, `Reference`, `Operations`, `Note`, `Known Issues`"
- Target line: "- Allowed values: `Governance`, `Guide`, `Reference`, `Operations`, `Note`, `Known Issues`"
- The deferral sentence (:66-67, "see `governance_01_documentation-policy.md`'s Document Classification") is unchanged and then resolves to the identical six-value set.

## Compatibility considerations
- N/A: prose list only; no code reads this line (no test or tool parses it; verification runs the schema-compliance checkers).

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/**/*.md" --schema schemas/doc_front_matter.json` — expected: the only finding remains the pre-existing `adr_02_05_008` size-ceiling finding (finding set, not exit code; baseline recorded in the Plan).
- `uv run python tools/run_validation_gates.py` — expected: all gates pass.

## Completion criteria
- The allowed-values line enumerates exactly the six classes `governance_01` defines, with no `Specification`; the file's front matter and all other lines are unchanged (`git diff` shows one modified line).

## Out of Scope
- The `area` superset note (:28); the `status`/`area` field rules; `governance_01`; the schema enum (covered by seq 02's document); the pre-existing `adr_02_05_008` size finding.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the `class` allowed-values line to remove `Specification` | Completed | 20261224-130453 | 20261224-130453 | Files: docs/00_governance/governance_02_documentation-metadata.md Step 5: N/A: no docs/00_index.md task-scope mapping for docs/00_governance/governance_02_documentation-metadata.md; Step 6 skipped per Step 5 (no doc edits to validate); gates in 3e cover the edit |
| 2 | Run the validation sequence (schema-compliance check, validation gates) | Completed | 20261224-134157 | 20261224-134157 | Docs-only: no test step 3e: run_validation_gates all Pass; check_docs_structure --schema finding set = baseline (adr_02_05_008 size only). Tests: N/A: documentation-only change; replaced by run_validation_gates.py; full suite run1: 20565 passed/4 failed; run2: 20566 passed/3 failed. Attribution: test_check_adr_structure TestLedgerIds + test_run_cited_adr_tests citation-count fail identically on clean HEAD 094e37c27 (pre-existing, upstream AAL/ADR edits, out of scope); eventbus ack_nack x2 (run1) and rag crawl_persister x1 (run2) pass in isolation and in other runs (flaky under -n logical). Targeted trio 114 passed; diff-cover N/A (no scripts/ change); owner approved proceeding |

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
- **Requirement ID**: `REQ-001` — remove `Specification` from the metadata document's class allowed-values list
- **Source issue**: issues/20261224-114611_govdoc001_class-value-set-divergence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122632_govdoc001_class-value-set-divergence.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-124834
- **Related target files**: `docs/00_governance/governance_02_documentation-metadata.md`
