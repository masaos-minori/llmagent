## Goal
Record shell as following the generated-schema rule and state that no generated aggregate document carries a tool `inputSchema`, so the schema contract has one canonical statement in source Markdown (REQ-012).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the schema export policy. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- The shared-source rule is stated in the Design Constraints paragraph at `docs/22_mcp/mcp_07_tool_schema_export_policy.md:33-34` for servers that build `inputSchema` from their request models, and `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 is what keeps it true; shell is the exception today because its entry holds a hand-written dictionary (`scripts/mcp_servers/shell/shell_tools.py:23-54`), which plan row 4 removes.
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- No generated aggregate document carries a tool `inputSchema`: `tools/generate_reference_table.py --type mcp` generates the Server Catalog table with Server, Port, Tool Count, and Tool Names only (`docs/22_mcp/mcp_01_tool_ownership_matrix.md:97`), and `uv run python tools/generate_reference_table.py --check` reports no drift at the recorded revision (plan Corrections), so this statement is source Markdown only.
- The Tool Entry Contract paragraph at `docs/22_mcp/mcp_07_tool_schema_export_policy.md:44` states the `inputSchema` requirement the generated schema satisfies; the field list is not restated here.
- The strictness difference is recorded, not asserted: `ShellRunRequest` is a plain `BaseModel`, not the strict base (`scripts/mcp_servers/shell/shell_models.py:131`), so the published schema reflects the model as declared and declares no `additionalProperties: false`, while an extra field can still be accepted at the Agent boundary through `RuntimeTool.allow_extra_fields` (plan Risk).
- The same file is written by the frozen shellmcp001, shellmcp002, and shellmcp003 Plans; apply those rows in plan order and write only the shared-source paragraph and one sentence about the generated artifact here (plan Assumptions, Step 8b judgment).

## Design decisions
- Keep the canonical statement in this document and let the shell document reference it, so the schema contract is stated once and the shell chapter does not carry a duplicate rule.
- Record the strictness difference as a fact about the model as declared, because the plan records it as a decision rather than a defect (UNK-04), and asserting strictness here would state something the model does not declare.
- Name the enforcement point for the entry contract (`scripts/shared/resource_scope.py::validate_tool_schema_v2()`) as the existing one, so the row adds no new enforcement claim.

## Alternatives considered
- Add a shell-specific subsection: rejected, because `docs/00_index.md`'s task mapping assigns the schema-export scope to this document, and a second statement of the same rule is what the documentation consistency gate flags.
- Add the statement to a generated aggregate document: rejected, because no generated block carries a tool `inputSchema` and hand-editing a generated document would create generator drift (AC-9).

## Implementation
### Target file
`docs/22_mcp/mcp_07_tool_schema_export_policy.md`
### Procedure
1. Rewrite the shared-source paragraph (`docs/22_mcp/mcp_07_tool_schema_export_policy.md:33-34`) so shell is stated as following the rule: every server, shell included, builds `inputSchema` from its request model through `build_input_schema()` (`scripts/mcp_servers/request_contract.py:41-49`), which removes generated `title` keys only (REQ-012, AC-9).
2. Add one sentence stating that a model's declared bounds and required list are what the published schema carries, so the contract a client reads is the contract the model enforces at the wire and at the Agent boundary (REQ-008, AC-5).
3. Add one sentence stating that shell's request model is not the strict base, so the published schema reflects the model as declared, and that the extra-field behavior is decided by the request-model contract rather than by this paragraph (REQ-012).
4. Add one sentence stating that no generated aggregate document carries a tool `inputSchema`, so the schema statement lives in source Markdown only and the generator check must report no drift (REQ-012, AC-9).
5. Keep the model docstring statement as the recorded decision: the docstring is the generated schema's root `description`, and the tool-level `description` remains the `TOOL_LIST` entry; the two are not merged (REQ-007, UNK-04).

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document must match the code rows of the same plan at the same release unit; otherwise it states a source the tool entry does not use.
- `tests/mcp_servers/file/test_file_schema_consistency.py` Group 1 keeps the rule true for the file tools and is unaffected by this row; the shell equality assertion is plan row 8.
- `tools/generate_reference_table.py --check` must report no drift, so no generated document is hand-edited (AC-9).

## Security considerations
- The documented single source is the control that keeps a published contract from differing from the enforced one; the bounds enforcement point is the Agent-boundary validator (AC-5).

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/generate_reference_table.py --check` (plan Validation plan for this row).
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_07_tool_schema_export_policy.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shared-source paragraph names shell as following the rule, records the model-as-declared strictness difference, and states that no generated aggregate document carries a tool `inputSchema`, with the generator check reporting no drift (REQ-012, AC-9).

## Out of Scope
- The descriptions themselves, which plan row 3 declares on the model.
- The schema equality assertion, which plan row 8 writes.
- The field list of the Tool Entry Contract, which the Tool Entry Contract paragraph already owns.
- The shell Preview item, which plan row 13 writes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | Must match plan rows 3 and 4 at the same release unit. |
| 2 | Add or update tests per Validation plan | Pending | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | Generator check is this row's gate. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | This row is the documentation change; apply after the frozen shellmcp001, shellmcp002, shellmcp003 rows on the shared file. |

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
- **Requirement ID**: REQ-012
- **Source issue**: `issues/20261202-145118_shellmcp004_shell-preview-schema-parity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-101849_shellmcp004_shell-preview-schema-parity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-183002
- **Related target files**: `docs/22_mcp/mcp_07_tool_schema_export_policy.md`
