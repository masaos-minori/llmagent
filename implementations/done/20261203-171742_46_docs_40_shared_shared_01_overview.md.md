## Goal

Record the new `shared` capacity vocabulary module in the Shared layer overview: its responsibility and the import-direction note (REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/40_shared/shared_01_overview.md`.

## Assumptions
- The module is described by responsibility, not by its implementation details, per `skills/DESIGN.md` Docs content policy.
- Correction on the entry style: this file has no module list. Its per-layer sections carry an Ownership line, so the entry is the capacity vocabulary added to the Ownership line of section 4 plus one responsibility paragraph naming `shared/capacity_metrics.py`. The import-direction claim is already the section 6 rule (`shared/` → external libraries only), so the paragraph states that the module satisfies that rule as a vocabulary leaf rather than restating the rule.
- The paragraph keeps the caller boundary that the module's own docstring defines (measurements, the integrity condition, and thresholds come from the caller; an unconfigured threshold assigns no level), because that is the responsibility boundary REQ-001 records, not an implementation detail.

## Design decisions
- The overview records that the module is a pure vocabulary leaf that imports no layer module, which is the claim `lint-imports` enforces.
- No numeric threshold is stated here (AC-2); the values live in configuration.

## Alternatives considered
- N/A: one paragraph in the existing module list; no alternative document owns a `shared` module description.

## Implementation
### Target file
`docs/40_shared/shared_01_overview.md`
### Procedure
- Add the module entry with its responsibility and the import-direction note.
### Method
- Follow the existing entry style of the module list in this file.
### Details
- The entry names the classification and revalidation responsibilities; nothing else.
- What was written: the Ownership line gains "the capacity vocabulary", and the paragraph names the metric names, units, severity levels, the severity-direction rule, the warning and critical classification, and the revalidation state, plus the pure-leaf import claim, the caller-supplied measurement and threshold boundary, and the statement that no numeric value is recorded here (AC-2). Front Matter, Keywords, and Related Documents are unchanged.

## Compatibility considerations
- The file's Front Matter, Keywords, and Related Documents sections are unchanged; the structure checkers apply to the added text.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (docs quality, structure, content policy, consistency for the shared domain)

## Completion criteria
- The Shared layer overview names the module and states that it imports no layer module (REQ-001).

## Out of Scope
- The module code and the numeric values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Section 4 Ownership line gains the capacity vocabulary and one responsibility paragraph names shared/capacity_metrics.py and states it imports no layer module. Correction applied: the file has no module list, so the entry is the Ownership line plus the paragraph; the import-direction claim is section 6's rule, referenced not restated. No numeric value recorded (AC-2). |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-04 | 2026-12-04 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain shared, check_docs_japanese, check_metadata_field_policy, manage_frontmatter add-missing all pass; run_validation_gates passes for the changed files and detect_stale_references reports no mismatch on this document. |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/40_shared/shared_01_overview.md`
