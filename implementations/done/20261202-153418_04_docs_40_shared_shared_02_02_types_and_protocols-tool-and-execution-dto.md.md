# Implementation Procedure: docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md

## Goal
- Update the `ToolSpec` and `ToolDefinition` sections so the four concepts and their owners are stated, with no reserved-for-future wording (`REQ-003`: scheduler projection and metadata authority; `REQ-006`: shared-layer alignment; `REQ-009`: current field contract). Documentation only.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan cross-plan overlap with `plans/20261202-144241_tooldef001_remove-the-unused-tooldefinition-description-and-input_schema-fields.md` on this file: compatible, sequencing dependency — this document states the current contract (the fields validation reads); `tooldef001` removes the fields later and updates this text then.
- Release-unit default applies: the Plan lists no release unit.

## Design decisions
- State the four concepts separately with one owner each, consistent with the Plan's Design section and `scripts/shared/tool_spec.py`'s reworded docstring (step 1 of the Plan).

## Alternatives considered
N/A: wording-only change; no design alternative.

## Implementation
### Target file
`docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`

### Procedure
- `ToolSpec` section: add the scheduler-projection role and `RuntimeTool` as the metadata authority (REQ-003).
- `ToolDefinition` section: replace the reserved-for-future sentence with the current contract, the fields validation reads (REQ-006, REQ-009).

### Method
- Evidence locations in the current file: `:40` (`ToolSpec` section), `:66`, `:68` (`ToolDefinition` boundary-condition sentence) (re-verified 2026-12-02).
- The current contract wording must match `docs/22_mcp/mcp_03_02_tool-registry.md`'s corrected field sentence (Plan row 8) so the two documents read consistently (Plan Risk).

### Details
- No new claim beyond what current code confirms: validation reads `name` and `server_key` (`scripts/shared/tool_routing_validation.py`).

## Compatibility considerations
- 31 files reference this path; keep the section vocabulary consistent with `docs/40_shared/shared_01_overview.md`.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain shared`, `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_structure.py` — pass with no warning (Validation plan row for this file).
- `uv run python tools/check_docs_quality.py` (`rules/tool-gates.md` docs rows).
- Word search: `reserved` must return no current-section occurrence in the changed rows (AC-002, AC-010).

## Completion criteria
- The `ToolSpec` section names the scheduler projection and `RuntimeTool` as the metadata authority (AC-005).
- The section describes the four concepts as separate with one owner each (AC-006).
- All validation commands pass.

## Out of Scope
- Removal of `description` / `input_schema` (issue `tooldef001`).
- Any other section of the document not named by REQ-003, REQ-006, REQ-009.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261202-171034 | 20261202-171034 | Files: docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md (sections 7a and 7e). Step 3a finding: the existing sentence attributed the per-call ToolSpec build to agent/tool_runner.py; current code builds it in agent/tool_preparation.py via RuntimeToolRegistry.tool_spec_for_call(), so the wording now names that path (no new claim). Field sentence written as the current contract; `reserved` no longer appears in the file. |
| 3 | Run the validation sequence (`rules/tool-gates.md` documentation checkers named in Validation plan) | Completed | — | — | End-of-batch full-suite run (single run for the batch): 17375 passed, 4 skipped, 1 failed, coverage TOTAL 96%; diff-cover coverage.xml --compare-branch=master --fail-under=90 = 100% (1 measurable changed diff line). The failure is pre-existing and environment-caused, not produced by this batch: tests/tools/test_inprocess_checks.py globs plans/*.md and plans/ contains only plans/done at HEAD (git ls-tree HEAD plans/ shows plans/done only). One earlier impact-based-run failure, tests/agent/test_repl_input_controller.py::TestMultiline::test_empty_line_and_eof_end_the_continuation, is classified flaky: it failed in the testmon run and passed on re-run and in the full suite. Validation results for this row: check_docs_consistency --domain shared clean; check_docs_structure pass; check_docs_content_policy --strict: no finding in this file; check_docs_quality clean; word search: no `reserved` in this file; documentation-only cycle, no test run (replaced by run_validation_gates.py). |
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
- **Requirement ID**: `REQ-003` (scheduler projection), `REQ-006` (shared-layer alignment), `REQ-009` (current field contract)
- **Source issue**: `issues/20261201-180759_routedocs001_tool-routing-authority-docs.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-001250_routedocs001_tool-routing-authority-docs.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-153418
- **Related target files**: `docs/40_shared/shared_02_02_types_and_protocols-tool-and-execution-dto.md`
