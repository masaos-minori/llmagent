# Implementation Procedure: docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md

## Goal
- State the `ToolDefinition` contract as the fields with a current consumer (`name`, `server_key`) and remove the
  reserved-field sentence, so the shared-types document matches the dataclass after the fields are removed
  (`REQ-004`). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md` on this file:
  compatible, sequencing dependency — that plan's row on this file establishes the reference-seed wording this row
  must keep; this Plan implements after it.
- Evidence at `:66` is unchanged since the recorded revision `4cda37ed954e` (freshness check exit 0, 2026-12-02), so
  the claim is used as verified; re-read the row at implementation time because the preceding rewrite may move it.
- No inbound heading anchor to this file was found (Plan Affected areas); re-check before renaming any heading.
  Step 1 re-verification 2026-12-02: the row at `:66` was unchanged since the recorded revision; the row was rewritten
  as required — field list `name` and `server_key`, reserved-field clause removed (the fields are no longer declared
  after the Plan's code row, executed first per this Assumptions), TOOL_LIST sentence and the routing-authority
  wording kept. The 376-character row exceeded the house-style 100-column wrap, so the rewritten row is wrapped at
  sentence boundaries. No heading renamed; inbound file links only (no anchors). `agent_safety_tier` confirmed as the
  declared field read on `RuntimeTool` in `shared/tool_routing_validation.py`, not added to the row.
- The field removal itself is another row of this Plan (`scripts/shared/tool_registry.py`); this document must not
  describe a field that the code no longer declares, so the row is implemented after that row.

## Design decisions
- No replacement purpose statement: the row states the field list only (`REQ-004`, Plan Risk).

## Alternatives considered
N/A: the row's content is fixed by the Plan's Implementation Intent; no alternative wording.

## Implementation
### Target file
`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`

### Procedure
- Rewrite the `ToolDefinition` row so the field list is `name` and `server_key` and the reserved-field sentence is
  gone.

### Method
- Evidence location in the current file: `:66` (re-verified, unchanged since `4cda37ed954e`).
- Confirm the field list against `scripts/shared/tool_routing_validation.py` (reads `name`, `server_key`, and the
  declared `agent_safety_tier`) and `scripts/shared/runtime_tool_registry.py` (the metadata authority) before writing
  (Reference Files, read only). Keep the shared-layer document identity per `docs/40_shared/shared_01_overview.md`.

### Details
- Keep the `ToolRegistry` responsibility and drift-validation wording produced by the routing-authority plan
  unchanged.

## Compatibility considerations
- Inbound file links from `docs/40_shared/shared_00_document-guide.md`, `shared_02_01`, `shared_02_03`, `shared_03_04`;
  the row change must stay consistent with `docs/22_mcp/mcp_03_02_tool-registry.md` (the Plan's other documentation
  row) so the field contract reads identically in both.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py
  --strict` — pass with no new warning (Validation plan row for this file, REQ-004, REQ-009).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py` (`rules/tool-gates.md`
  docs rows).
- Impact-based reference: `tests/tools/test_check_docs_consistency_checks.py` (row's Related Tests) — pass unchanged,
  no test additions.

## Completion criteria
- The row lists only fields with a current consumer and contains no reserved-field sentence (AC-004).
- The validation commands pass for the changed file (AC-007).

## Out of Scope
- Any other row or section of this document.
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md` (generated from `registry/manifests/`, never hand-edited).
- The code-side field removal (another row of this Plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-193500 | 20261202-194500 | Row at :66 confirmed unchanged since recorded revision; rewritten: field list name/server_key, reserved-field clause removed (fields already removed by the Plan code row executed first), TOOL_LIST and routing-authority wording kept; wrapped at sentence boundaries (house style 100). |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | 20261202-194500 | 20261202-195000 | check_docs_consistency.py --domain shared pass; check_docs_content_policy.py --strict pass, no new warning (pre-existing out-of-scope warning at 22_mcp/mcp_04_03:85); check_docs_quality.py pass; check_docs_structure.py pass; tests/tools/test_check_docs_consistency_checks.py 16 passed unchanged; run_validation_gates.py pass. |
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
- **Requirement ID**: `REQ-004` (field list `name`, `server_key`; reserved-field sentence removed), `REQ-009`
  (validation sequence)
- **Source issue**: `issues/20261202-000706_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-155546
- **Related target files**: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
