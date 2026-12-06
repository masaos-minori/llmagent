# Implementation procedure for docs/00_governance/governance_04_documentation-checks.md

## Goal

Document the new Part 5 ledger checks and the reverse-reference check in the two checker
sections, with remediation guidance, so the documentation CI's coverage matches the checkers
after seq 01 and seq 03 land (REQ-007, checker documentation for the Part 5 and reverse checks).

## Scope
**Release unit**: N/A: not part of a release unit

Modify only `docs/00_governance/governance_04_documentation-checks.md`. Write in English per
`rules/skill-runtime.md` Output language.

## Assumptions

- Section numbering does not change; the new items are bullets/sentences inside the existing
  `### 10. ADR Structure Check` and `### 14. Issue Inventory Conformance Check` sections.
- The GV-007 matrix row already attributes the inventory checker; its rule description text is
  the only matrix content this procedure may extend, in that row's scope.

## Design decisions

- Each new check item is stated as one bullet (matching the existing bullet style of the
  checker sections) attributed to the checker that implements it: the four Part 5 checks to
  §14, the reverse reference and the recorded-approval check to §10.
- Remediation guidance names the content action the policy already requires (complete the six
  fields, remove duplicate or out-of-order entries, remove an entry once its approval is
  recorded, add the pending-bullet citation), not a tool behavior.

## Alternatives considered

- N/A: single-section documentation location is fixed by `docs/00_index.md`'s task mapping.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure

1. In `### 14. Issue Inventory Conformance Check`: add the Part 5 check items — six-field
   completeness with heading match, duplicate `AAL` IDs, ascending order, recorded
   Approver/Date in an Active Items entry (Error) — as one sentence or bullets matching the
   section's existing style.
2. In `### 10. ADR Structure Check`: add two bullets — every active ledger entry must be cited
   by a `Current Decision Approval (pending)` bullet in the ADR it names (Error), and a ledger
   ID cited in a non-pending `### Approval Record` bullet while the entry is still listed is an
   approved-but-active entry (Error).
3. Add the remediation sentence (one per section, or one shared sentence under §14) stating
   the content fix for each violation class.
4. Update the GV-007 row's rule description to name the Part 5 checks in that row's scope; do
   not add a new matrix row (the checks stay under the existing GV-007 rule).

### Method

- N/A: documentation-only; wording must match the checker docstrings written by seq 01 and
  seq 03 so `check_tool_descriptions_sync.py` (via the tool rows) stays consistent.

### Details

- Follow `skills/DESIGN.md` Docs content policy (no implementation-location mappings).

## Compatibility considerations

- N/A: no generated-block or cross-reference text references these sections by name beyond the
  matrix row updated here.

## Security considerations

- N/A: policy documentation.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

| Step | Command | Expected outcome |
|---|---|---|
| Docs gate | `uv run python tools/check_docs_quality.py` | Pass (no new warning) |
| Workitem gate | `uv run python tools/run_validation_gates.py` | Pass for the changed `docs/` file |

## Completion criteria

- §10 lists the reverse-reference and recorded-approval items; §14 lists the four Part 5
  checks; both sections carry remediation guidance (AC-07).
- The docs-quality gate passes and the GV-007 row matches the implemented scope.

## Out of Scope

- Changing `governance_03` content (ledger entries or policy text); `governance_03` is a
  Reference file for the Plan.
- Adding a new Governance Verification Matrix row.
- `tools/TOOL_DESCRIPTIONS.md` rows (seq 06).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the §14 Part 5 check items, the §10 reverse-reference and recorded-approval items, remediation sentences, and the GV-007 row description | Pending | — | — | |
| 2 | Run the documentation checkers (`check_docs_quality.py`, `run_validation_gates.py`) | Pending | — | — | |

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
- **Requirement ID**: REQ-007 (documentation of the new checks and remediation guidance)
- **Source issue**: issues/20261127-085939_amem011_approval-ledger-checks.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261206-164638_amem011_approval-ledger-checks.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-171307
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
