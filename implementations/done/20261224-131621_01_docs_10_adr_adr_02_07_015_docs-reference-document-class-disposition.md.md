## Goal
Remove the document and manifest name lists from ADR-015 Notes and fix the dependent text (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Implementation Notes lists, the Out of Scope sentence naming the Notes list, and the Completion Checklist item.

## Assumptions
- Read the Notes, Out of Scope, and checklist first.

- All eight guarded documents declare `class: Reference` (checked at plan time).

## Design decisions
- Four wording edits in one file.

## Alternatives considered
- Keeping the lists: rejected in the Plan Design.

## Implementation
### Target file
`docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`

### Procedure
- Replace the paragraph `Documents carrying a generated guarded block (...)`, its seven bullets, and `See Implementation References for the tool list.` by: `The documents carrying a generated guarded block are those named by `DOMAIN_DOCS` in `tools/generate_reference_table.py`; `uv run python tools/generate_reference_table.py --check` verifies them (Explicit in code).`
- Replace the `- Fact manifests: ...` bullet by: `- Fact manifests are the contract manifests under `registry/manifests/` that the guarded blocks are rendered from.`
- In Out of Scope replace `Implementation Notes lists the documents currently generated.` by `the documents currently generated are named by `DOMAIN_DOCS` in `tools/generate_reference_table.py`.`
- Replace the checklist item `The documents listed in Implementation Notes declare `class: Reference` in their front matter` by `Every document carrying a generated guarded block declares `class: Reference` in its front matter`.

### Method
- Use Edit per item, reading each target first.

### Details
- Keep the rendering-manifest, `component_mandatoriness`, `adr_authority`, `architecture_assumptions` bullets and the Entry field contract.

## Compatibility considerations
- Documentation only; no Decision Detail wording, INV, or Approval Record bullet changes.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_adr_reference.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No document or fact-manifest name list remains and the decision bullets and field contract are intact.

## Out of Scope
- Everything else in the document.

- Decision, INV-01, the Approval Record, the generator, generated documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Source issue**: issues/20261224-130738_adrnxt002_adr015-notes-inventory-trim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-131117_adrnxt002_adr015-notes-inventory-trim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-131621
- **Related target files**: `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md`
