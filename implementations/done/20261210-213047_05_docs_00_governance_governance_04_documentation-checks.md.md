## Goal
- Add a `### 23. Test Taxonomy Check (`check_test_taxonomy.py`)` subsection to the Automated Checks
  section of `docs/00_governance/governance_04_documentation-checks.md`, documenting what the checker
  verifies, including the new informational (report-only) unconditional-skip list.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: one new `### 23.` subsection inserted between `### 22. Cross-Area Reference Validation`
  and the `## Governance Verification Matrix` heading.
- Out of scope: the Governance Verification Matrix table (no new GV row — Plan Out-of-Scope); the
  `### Follow-up Work Needed` and `### Verification Gaps` sections; every existing subsection.

## Assumptions
- Numbering: `### 22.` is currently the last Automated Checks subsection (verified: the `##`
  immediately following it is `## Governance Verification Matrix`), so `### 23.` is the next free
  number; re-derive before editing in case another pass added a subsection.
- `tools/check_auto_check_inventory.py` verifies documented checks against the real tool inventory:
  the subsection names `check_test_taxonomy.py`, which exists in `tools/`, so it closes rather than
  opens an inventory gap.
- The subsection describes behavior only (what is checked, where enforced, blocking versus
  informational), matching the style of subsections 1-22, and carries no code-level implementation
  detail (docs content policy boundary).

## Design decisions
- Describe the two output classes separately in the subsection body (six hard findings; the
  informational unconditional-skip list) so the report-only contract is documented where a reader of
  the checks inventory expects it.
- State the enforcement point (CI lint step and pre-commit scope as recorded in `routing.md`) by
  reference to `routing.md` rather than restating the table, matching this document's own intro rule
  that the routing table is authoritative.

## Alternatives considered
- Appending the information to subsection 22: rejected — subsection 22 is cross-area reference
  validation, an unrelated checker.
- Adding only a matrix row without a subsection: rejected — the matrix maps rules to tools; the
  section inventory (subsections) is what `check_auto_check_inventory.py` cross-checks, and the Plan's
  row requires the subsection.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`

### Procedure
- Heading-ordered insert at an exact anchor (after subsection 22's body, before the
  `## Governance Verification Matrix` heading).

### Method
1. Anchor: the line `Verify cross-document links against the Link Rules in
   [governance_02_documentation-metadata.md](governance_02_documentation-metadata.md#link-rules).`
   (the body of `### 22.`, followed by a blank line and `## Governance Verification Matrix`).
2. Insert after it:
   ```
   ### 23. Test Taxonomy Check (`check_test_taxonomy.py`)

   Verify that every test module in a classified area carries a taxonomy marker or a baseline entry,
   that `contract` modules carry a requirement citation, that no module or test claims both kinds,
   that markers are registered in `pyproject.toml`, and that baseline entries shrink. Six finding
   categories are hard failures. The check additionally reports unconditional `skip` and
   `skipif(<literal true>)` markers at module, class, and function level as an informational printed
   list: that list never adds a finding and never changes the exit code. The rule and its
   classification semantics are in [governance_01_documentation-policy.md](governance_01_documentation-policy.md#test-taxonomy-contract-versus-characterization).
   ```
3. Do not renumber or edit subsections 1-22, and do not add a `| GV-0xx |` row to the matrix.

### Details
- The anchor link slug must match the heading in `governance_01` exactly (`Test Taxonomy (contract
  versus characterization)` -> `#test-taxonomy-contract-versus-characterization`); verify with the
  docs structure checker rather than hand-computing.
- Keep each source line within the file's wrapped-line style (subsections 20-22 use plain long lines;
  match the neighboring style).

## Compatibility considerations
- `check_docs_structure.py` validates heading hierarchy and link targets; `check_auto_check_inventory.py`
  cross-checks the named tool; `check_docs_consistency.py` (port/domain tables) is unaffected because
  no commands or ports are introduced.
- `docs/` files are not deployed targets; `deploy.sh` untouched.

## Security considerations
- None: documentation text only.

## Rollback considerations
- Delete the subsection; numbering leaves no gaps behind because it is the last subsection.

## Validation plan
- `uv run python tools/check_docs_structure.py`, `uv run python tools/check_docs_quality.py`,
  `uv run python tools/check_auto_check_inventory.py`, `uv run python tools/check_docs_content_policy.py`
- Companion pins: `uv run pytest tests/tools/test_check_docs_structure.py tests/tools/test_check_auto_check_inventory.py tests/tools/test_check_docs_consistency_port.py -q`
- Full `rules/toolchain.md` sequence.

## Completion criteria
- The Automated Checks section contains `### 23.` describing the checker's hard findings and its
  informational unconditional-skip list, with a working link to the Test Taxonomy section.
- All docs gates pass.

## Out of Scope
- Governance Verification Matrix rows; `### Follow-up Work Needed` and `### Verification Gaps` edits.
- The checker and governance_01 texts (procedures 01 and 04).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: docs/00_governance/governance_04_documentation-checks.md. Inserted ### 23. between ### 22. and ## Governance Verification Matrix; numbering 1-22 unchanged, no GV row added. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | N/A: no test change needed; companion pins pass (tests/tools/test_check_docs_structure.py, tests/tools/test_check_auto_check_inventory.py, tests/tools/test_check_docs_consistency_port.py). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. Docs gates pass; check_auto_check_inventory.py still clean. Deviation: check_docs_structure.py reports the pre-existing ADR size limit (adr_02_05_008, 68132 B vs 66597 B), unrelated to this edit. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | The documentation edit is this procedure's target (row 1); no other docs row matched. |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md` (Plan target-table
  row 5; its `Related Tests` cells (`tests/tools/test_check_docs_structure.py`,
  `tests/tools/test_check_auto_check_inventory.py`, `tests/tools/test_check_docs_consistency_port.py`)
  are shared across Plan rows, so per `tools/check_plan_target_rows.py` none is a companion and this
  document carries none)
