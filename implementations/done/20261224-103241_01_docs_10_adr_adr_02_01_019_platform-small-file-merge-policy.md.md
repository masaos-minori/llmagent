## Goal
Reduce ADR-019 to its rule and rationale and record the Decision 3 and 5 rewording as pending (`REQ-001`, `REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Summary, Context, Assumptions, Decisions 3 and 5, Exceptions, Verification, Implementation Notes (both), Review Triggers, Implementation References, Completion Checklist, and one pending bullet.

## Assumptions
- The graph scan is reproducible on demand with `tools/scan_import_graph.py`, so no scan result needs to be stored in the ADR.

- Decisions 3 and 5 are approved decision text; rewording them is a decision-text change, so it is written as a `Current Decision Approval (pending)` bullet tied to a ledger entry, and the 2026-12-20 approval bullets are not edited.
- Cross-plan: the store-count Plan and this Plan both edit the ADR document guide, on different lines (compatible).

## Design decisions
- Keep Decisions 1, 2, 4, INV-01, INV-02, Rationale, Alternatives, Consequences; remove measurements, tables, dated paragraphs, and the duplicate heading.

## Alternatives considered
- Withdrawing ADR-019 now, or keeping the inventory: rejected in the Plan Design (no benefit measurement; the inventory goes stale at every commit).

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
- Summary: delete the sentence 'The ADR records the verified candidate inventory and the per-candidate approval gate; it executes no merge and changes no source file.' and replace it by 'The ADR records the rule and the per-candidate approval gate; it executes no merge and changes no source file.'
- Context: delete the Inventory bullet (the 2026-12-20 HEAD measurement), the sentence 'The plan-time scan values that this record corrects are recorded in Implementation Notes.', and the lint-imports baseline bullet with its '10 contracts' count.
- Assumptions: delete the bullet 'The table counts are the implementation-time AST scan; ...'.
- Decision 3: end after 'a merge needs an importer module as its target.' (drop the sentence naming the three Issue modules).
- Decision 5: replace by 'Importer counts are graph evidence read with `tools/scan_import_graph.py` when a candidate is reviewed; the ADR records no inventory.'
- Exceptions: change 'Package-identity files: 15 `__init__.py` files are exempt.' to 'Package-identity files: every `__init__.py` is exempt.' and drop the '(1 production importer, ...)' clause of the first bullet.
- Verification: change 'expected 10 contracts kept and 0 broken' to 'expected all contracts kept'.
- Implementation Notes: keep one heading with the first paragraph only; delete the second heading, its duplicate paragraph, and the 'Verification notes recorded at implementation' list.
- Implementation References: delete everything from 'Verified inventory at implementation time' through the dated Dead-code paragraphs, keeping a short pointer sentence ('Candidate modules are read from the import graph; see Decision 5.') and the 'Exemption sets' list with the counts removed.
- Completion Checklist: change the last line to 'The ADR is registered in the ADR index and the ADR Document Guide'.
- Approval Record: append `- **Current Decision Approval (pending)**: ADR-019 Decisions 3 and 5 are reworded so that they no longer name specific modules or a recorded inventory; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.` after the 2026-12-20 bullet; do not edit the existing approval bullets.

### Method
- Perform the edits top to bottom with Edit; delete the Implementation References block with one Edit whose old text is the whole block (read it first with `uv run python tools/view_md_sections.py` on its heading).

### Details
- After the edit the file is about 120 lines; confirm no `HEAD` hash, no dated 'Re-verified' paragraph, and exactly one `## Implementation Notes` heading remain (`rg -n "HEAD|Re-verified|^## Implementation Notes"`).
- `check_adr_preservation.py` always errors on Approval changes; review the diff by hand (UNK-02: run it once and record its output).

## Compatibility considerations
- Documentation only. Invariant IDs INV-01 and INV-02 and the decision numbers stay; no tool or test reads the removed inventory (no consumer found outside archived plans).

## Security considerations
N/A: documentation only; no approval text is written, the approval bullets are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_invariant_matrix.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The ADR carries no measurement, table, dated paragraph, or duplicate heading; Decisions 3 and 5 are reworded and covered by the pending bullet.

## Out of Scope
- Rationale, Alternatives Considered, and Consequences wording.

- Withdrawing ADR-019 (UNK-01), any merge or deletion of a module, and the dead-code decisions about `tool_models.py` and `workflow/validate.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261224-095255_adrrev007_adr019-shrink-register.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100821_adrrev007_adr019-shrink-register.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103241
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
