## Goal

Record `tools/check_contract_drift.py` in `docs/00_governance/governance_04_documentation-checks.md` as an
automated check with its own Governance Verification Matrix row, and record the Markdown-linter decision as an
accepted limit (REQ-008, REQ-009).

## Scope
**Release unit**: N/A: not part of a release unit

- New numbered section `### 16. Contract Drift Check (\`check_contract_drift.py\`)` at the end of `## Automated
  Checks` (the last automated section is `### 15.` at `:222`, and `## Manual Checks` starts at `:228`), which
  requires renumbering the six `## Manual Checks` subsections `16`-`21` (`:232`, `:240`, `:253`, `:257`, `:276`,
  `:287`) to `17`-`22`.
- One new matrix row `GV-026` after `GV-025` (matrix header at `:303`, last row at `:330`).
- One new item in `## Accepted Limits` (items run `:340`-`:356`) recording the Markdown-linter state as an
  explicit decision.
- No existing rule row, section body, or Verification Gap entry is edited.

## Assumptions
- Row 23 lands first: a matrix row whose Status is `Existing` names a checker that must exist, and
  `tools/check_auto_check_inventory.py` parses this document's matrix (`DEFAULT_GOVERNANCE_DOC` at `:32`,
  `parse_governance_rows()` at `:114` selects rows with an `Auto` Method cell) and warns on a documented checker
  with no script.
- Numbered sections in this document are a single global sequence across `## Automated Checks` and
  `## Manual Checks` (`1`-`21`), so inserting an automated section 16 shifts the manual ones.
- Only sections `1`, `4`, and `13` are referenced by number in this document (`:41`, `:117`, `:356`); a grep over
  `docs/`, `rules/`, and `skills/` at HEAD `70d4833ce` finds no reference to sections `16`-`21` of
  `governance_04` anywhere in the repository, so the renumbering has no external references to fix.
- The matrix column set is `| Rule ID | Rule | Doc | Method | Tool/Review | Timing | Gate | Status | Follow-up |`
  (`:303`); the area code for this document is `Chk` (used by `GV-023`), ids must stay ascending, and a `Method`
  cell must read `Auto` for the inventory parser to see the tool token.
- The document is 33112 B against `tools/check_docs_structure.py`'s `MAX_SIZE` of 65536 (`:41`), so the added
  text has ample room and needs no entry in `tools/_docs_size_exceptions.py`.
- `REQ-009`'s Markdown-linter half is a decision, not a rule: the issue's claim was refuted (no `.markdownlint*`
  configuration, none in `.pre-commit-config.yaml` or CI) and the owner resolved it by recording the current state
  only.

## Design decisions
- `## Accepted Limits` is the home of the linter decision, not `## Non-Goals`: Accepted Limits entries carry the
  Owner, Rationale, and "Re-evaluate when" fields this decision needs, while `## Non-Goals` (`:387`) states what
  the document itself does not do, not what the repository's tooling does not cover.
- New matrix row `GV-026` with `Method = Auto` and `Gate = Blocking`: the checker exits 1 on drift and runs in the
  CI `lint` job (row 29), which is the shape of `GV-023`-`GV-025` rather than the warning-only shape of `GV-014`.
- One sentence per rule cell, phrased as the invariant rather than as the tool's implementation, matching the
  neighbouring rows (`GV-024`, `GV-025`).
- The numbered section is short (what it checks, what it reports, where it runs) and points at
  `tools/TOOL_DESCRIPTIONS.md` for invocation flags rather than duplicating them, per the document's existing
  convention of keeping invocation detail in the tool inventory.

## Alternatives considered
- Add only the matrix row and no numbered section — rejected: `GV-014`, the one matrix entry with no section, is a
  `Method = Manual` row; every `Method = Auto` docs-domain checker in this document has a numbered section
  (sections 1-15), and a blocking new checker documented only as a table row would read as an undeclared
  capability.
- Record the linter decision in `## Non-Goals` — rejected: that section lists the document's own remit limits,
  and a tooling decision without Owner or re-evaluation condition does not fit its shape.
- Append the checker to section 13 (Canonical Source Registry Checks) instead of a new section — rejected: the new
  checker compares source-of-truth code and configuration definitions, not the canonical-source registry that
  section 13 describes.

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`
### Procedure
- Insert `### 16. Contract Drift Check (\`check_contract_drift.py\`)` immediately before `## Manual Checks`
  (`:228`), with three short paragraphs: the three sub-checks and the sources each compares; that a finding names
  the mismatched key and both source files and exits 1; that the checker runs in the CI `lint` job and in
  `tools/run_validation_gates.py`, and that its domain mapping lives in `tools/_contract_manifests.py`.
- Renumber the six manual-check headings `16`-`21` to `17`-`22` (heading text unchanged).
- Add the matrix row after `GV-025`:
  `| GV-026 | Tool-catalog \`owned_tools\`, documented configuration keys, and artifact writer and reader key sets
  stay in sync with the definitions they mirror; each drift reports the mismatched key and both source files |
  Chk | Auto | \`check_contract_drift.py\` | PR | Blocking | Existing | None |`
- Add one Accepted Limits item: `**Markdown-linter coverage (markdownlint)**: no Markdown linter is configured in
  this repository (no \`.markdownlint*\` file, and none in \`.pre-commit-config.yaml\` or \`.github/workflows/ci.yml\`);
  the document-structure and document-quality checks are the document gate. Owner: Repository owner (reviewed
  quarterly). Rationale: the existing checks already gate the structural rules the repository enforces, and a
  linter would add a second, overlapping rule set. Re-evaluate when: a formatting class of defect appears that
  \`check_docs_quality.py\` and \`check_docs_structure.py\` do not detect.`
### Method
One new numbered section, six heading renumberings, one matrix row, one Accepted Limits item.
### Details
- Every added table row must stay on one physical line with the header's column count; the matrix row's `Tool/Review`
  cell names the checker with its `.py` suffix so `tools/check_auto_check_inventory.py` resolves it by basename.
- Do not write `issues/`-or-`plans/` `done/` paths, `REQ-NNN` identifiers, or a `Traceability` heading in the added
  text: `check_docs_quality.py` rejects those change-history forms in active documents (documented at `:41`).
  Name requirements as prose ("the contract-drift requirement"), not as `REQ-008`.
- Keep the section heading's tool token inside backticks, matching the other headings' shape, because the parser
  extracts tool tokens from the document's tables and headings.

## Compatibility considerations
- `docs/` change: `uv run python tools/run_validation_gates.py` selects `check_docs_quality.py` and
  `check_docs_structure.py` for it (AC-009), and `docs/00_index.md` already maps the "Documentation Checks" task
  row to this document (read-only reference row of the Plan).
- The renumbering is internal: no other file cites `governance_04` sections `16`-`21` at HEAD (Assumptions).
- `tools/check_auto_check_inventory.py` and `tools/check_docs_content_policy.py` must stay green; the added text
  introduces no `NC-`/`UNK-` marker and no historical-context form.

## Security considerations
N/A: documentation-only change.

## Rollback considerations
Revert the section, the six heading numbers, the `GV-026` row, and the Accepted Limits item in the same commit as
the checker (row 23) and the gate rows (rows 26, 28, 29, 34), so no governance row advertises a checker that is
absent — the condition `GV-014`'s inventory check flags.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Structure | `uv run python tools/check_docs_structure.py docs/00_governance/governance_04_documentation-checks.md` | All checks passed |
| Quality | `uv run python tools/check_docs_quality.py` | no finding for this file |
| Inventory cross-check | `uv run python tools/check_auto_check_inventory.py` | no documented-but-absent or name-drift finding for `check_contract_drift.py` |
| Numbering | `grep -n '^### ' docs/00_governance/governance_04_documentation-checks.md` | sections `1`-`22` unique and ascending, with automated `1`-`16` and manual `17`-`22` |
| Gate | `uv run python tools/run_validation_gates.py` | clean on the changed file |

## Completion criteria
- `GV-026` exists with `Method = Auto`, `Gate = Blocking`, and the checker named in its `Tool/Review` cell
  (AC-008).
- The Markdown-linter state is recorded as an accepted limit with Owner, rationale, and a re-evaluation condition
  (AC-009).
- Section numbering is unique and ascending, and both document gates pass on the changed file (AC-009).

## Out of Scope
- `tools/check_contract_drift.py` (row 23) and the registration rows 25, 26, 28, 29, 34.
- `docs/00_index.md` — read-only reference row; its task-scope mapping already names this document.
- Adding any Markdown linter or linter configuration (Plan Out-of-Scope, owner decision).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Insert the numbered section and renumber the manual sections | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 2 | Add the GV-026 matrix row | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 3 | Add the Accepted Limits item | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |
| 4 | Run the docs gates and the inventory cross-check | Completed | 20261210-015418 | 20261210-015418 | Closed 2026-12-10 in memo3 batch: Phase 5 landed; all six registration edits green (sync, inventory, gate drift 54 mapped, docs gates); Invocation forms row placed in the Domain Documentation Consistency Checkers table per the procedure citation; ROUTING_GATES patterns widened to scripts/mcp_servers/** because the Phase 4 mapping covers all ten catalog servers; tool-gates trimmed by comparable size to stay under the 20480 B ceiling |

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
- **Requirement ID**: REQ-008 (register the checker in the governance tool table), REQ-009 (record the
  Markdown-linter decision)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
