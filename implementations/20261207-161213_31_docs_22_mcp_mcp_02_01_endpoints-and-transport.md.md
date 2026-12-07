## Goal
Add the code field to the response-body shape and to the shared response-model statement, so the response the Agent reads names the field the code travels on (REQ-010, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that names the response fields the Agent reads. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The response-body example (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72`) and the `CallToolResponse` sentence (`:75`) list `result`, `is_error`, `dedup_state`, `execution_mode`, `side_effect_applied`, and `write_outcome`; the field is added by plan row 9, so this row documents it, and the Request and Response Models section (`:83-85`) is the second place the field list appears.
- The document already points to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` for the error vocabulary (`:85`), so the code meaning is stated there (plan row 30) and referenced here, not restated.
- `is_error` keeps its current meaning, so the field list stays a list of response shapes with the code added beside `write_outcome`; no field is redefined.

## Design decisions
- Show the field in the example as an empty string for the success case, matching the style of `write_outcome` in the same example, so a reader sees that the field is present and empty when the server reports nothing.
- State the fallback values in one short clause and point to the vocabulary document, so the two documents do not hold two versions of the same classification.

## Alternatives considered
- Document the code only in the vocabulary document: rejected, because this document is the one that names the response fields, and a field the Agent reads must appear in the shape the reader uses.

## Implementation
### Target file
`docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
### Procedure
1. Response-body example (`docs/22_mcp/mcp_02_01_endpoints-and-transport.md:72`): add `error_type` with its empty success value, keeping the field order of the example readable.
2. `CallToolResponse` sentence (`:75`): add the code field to the list the Agent reads.
3. Request and Response Models section (`:83-85`): state that `CallToolResponse` carries `error_type` as the code the server decided, with `tool`, `transport`, and `routing` as the fallbacks when the server reports nothing, and keep the pointer to the error vocabulary document (REQ-010, AC-4, AC-5).

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- The generated port-tool-reference block in `docs/22_mcp/mcp_01_tool_ownership_matrix.md` is not touched by this row, so `generate_reference_table.py --check` must pass unchanged.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- `scripts/mcp_servers/models.py` must carry the field at the same release unit (plan row 9), otherwise the documented response shape is not the shape the server produces.
- `tests/mcp_servers/shell/test_shell_server_endpoints.py` (plan row 22) asserts the response body and the code, so the documented shape and the asserted shape must agree.
- The Agent-side reader is `scripts/shared/transport_dto.py` (plan row 13), whose documented field list is stated in the same plan.

## Security considerations
- A closed-vocabulary code in the response is what keeps raw exception text and secrets out of what a consumer reads (AC-5).

## Rollback considerations
N/A: revert the commit; the document and the response-model row of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_01_endpoints-and-transport.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The response-body example and the response-model statement both name the code field with its fallback values, and the field list points to the vocabulary document (REQ-010, REQ-014, AC-4, AC-5, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The code vocabulary and the derivation rule, which are plan row 30.
- The dispatch-side handler result, which is plan row 32.
- The `result_code` column semantics, which are plan row 33.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Documentation-only row; must be written from the same owner decision as plan row 9. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This row is the documentation change. |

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
- **Requirement ID**: REQ-010, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/22_mcp/mcp_02_01_endpoints-and-transport.md`
