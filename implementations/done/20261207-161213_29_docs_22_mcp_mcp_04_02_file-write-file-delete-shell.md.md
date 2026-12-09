## Goal
State the shell result contract in the canonical shell document: the typed process result, the single mapping from it to the outcome and the code, the shell code set, and the audit outcome derivation (REQ-001, REQ-004, REQ-006, REQ-009, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the canonical definition of shell-mcp's execution and result behavior. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- The document already states that exit-code classification is a result check only (the Postcondition verification bullet at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:111`), so this row does not restate that fact; it names what the result check produces, which the current sentence leaves as reporting.
- The Execution contract items 1-9 (`:84-92`) are the fail-closed policy document's scope (plan `20261207-022245_shellmcp001_shell-fail-closed-policy.md`, row 25) and are not rewritten here; the result contract is added as its own statement, so the two rows do not collide.
- The Guard and postcondition coverage section (`:107-112`, heading at `:107`, bullets at `:109-112`) keeps its structure; only the sentences that name the result values change.
- The code set, the mapping table, and the derivation rule are defined by the code rows of this plan (`scripts/mcp_servers/shell/shell_error_codes.py`, `scripts/mcp_servers/shell/shell_outcome_mapping.py`, and the closed vocabulary and the derivation rule in `scripts/shared/error_codes.py`, plan amendment row 35); this document states them and points to the vocabulary document for the closed sets, so no rule is invented here.
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` owns the closed vocabularies and the write-outcome table (its Record shape and Vocabularies rows at `:27-28`), so the shell document cites it rather than restating the sets (plan row 30 writes the sets themselves).

## Design decisions
- Add a `### Result contract` subsection rather than extending an execution-contract item: the execution contract answers whether a call runs, and the result contract answers what a completed or terminated run reports; keeping them separate preserves the cross-document references to "the Execution contract".
- State the display-text separation in the result contract, because the formatter text is what the document already pins as display and the code is the machine-readable fact.
- Keep the audit bullet's `target` and record-count statements unchanged, since only the outcome source changes.

## Alternatives considered
- Put the result contract in the audit document: rejected, because the audit document owns the vocabularies and the record shape, not the shell-specific conditions that produce a value; the derivation rule itself belongs to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (row 30).
- Record the change as a Migration Notes entry: rejected, because the document owns the canonical contract and must describe the enforced behavior, and the quality gate forbids migration wording inside an active section.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Add `### Result contract` after the Execution contract items (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92`): the process result is the typed record with the termination kind, the exit evidence, the recorded kill steps, the bounded partial output, and the code (`scripts/mcp_servers/shell/subprocess_runner.py`, `scripts/mcp_servers/shell/shell_models.py`).
2. State the single decision point: the mapping table turns the process result into the write outcome, the code, and the audit outcome, and no consumer decides them on its own (REQ-006).
3. State the conservative rule as a rule: a run that spawned is never reported as proof that nothing landed; a completed zero exit is `applied`, a completed non-zero exit is `partially_applied` (REQ-006), a timeout or partial output is `partially_applied`, and an unconfirmed termination is `termination_unconfirmed` (REQ-006, AC-3).
4. State the code set as a shell subset of the registry with its location, and the exception-to-code mapping (REQ-009, AC-5).
5. State the derivation rule in one sentence with the pointer to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (row 30), and state that the display text stays separate from the code (REQ-004, AC-5).
6. Update the postcondition bullet (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:111`) so the result-check sentence names the values it produces, and the audit bullet (`:112`) so the record's outcome is read as derived from the code.

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references; the removed public kill method is named as a behavior, not as a symbol.
- Cross-document references must keep working: `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` refer to this document.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document is the single definition callers rely on; the code rows of the same plan must match it at the same release unit, otherwise the documentation asserts behavior the service does not enforce.
- The shell tool row inside the generated port-tool-reference block is not hand-edited (`docs/22_mcp/mcp_01_tool_ownership_matrix.md:84,97`); the tool's `inputSchema` statement in this document is source prose, so `generate_reference_table.py --check` must pass unchanged.
- The response-shape statement in `docs/22_mcp/mcp_02_01_endpoints-and-transport.md` and the dispatch statement in `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` are separate rows (31, 32), so the code set is stated once here and referenced there.

## Security considerations
- The documented result contract is what an operator reads as the safety guarantee for an execution that cannot be replayed; a statement that a completed failure is reported as a clean result is the condition AC-3 protects.

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shell document states the typed process result, the single mapping, the conservative rule, the code set as a registry subset, and the derived audit outcome, and the display-text separation is stated (REQ-001, REQ-004, REQ-006, REQ-009, REQ-014, AC-1, AC-2, AC-3, AC-5, AC-12).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The vocabularies and the derivation rule statement in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (row 30).
- The Execution contract items 1-9 (plan `shellmcp001`, row 25).
- The response-shape and dispatch statements (rows 31, 32).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-09 | 2026-12-09 | Step 3b recorded before implementation; citations corrected. Requirement and AC citations were removed from the prose because `config/doc_quality_rules.json` `history_marker_in_active_doc` reports `REQ-\d{3}` in an active document; the requirement names are kept only in this row's Notes and the prose states the behavior as a current rule. Inserted `### Result contract` before the Guard and postcondition coverage heading, and extended the postcondition bullet to name what the result check produces and the audit bullet to state the derived outcome. Written from the implemented source, not from the plan wording. |
| 2 | Add or update tests per Validation plan | N/A | — | — | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-09 | 2026-12-09 | The four documentation checkers pass, plus `detect_stale_references.py`, `generate_reference_table.py --check` and `check_docs_japanese.py`. `run_validation_gates.py` passes with `git add -N`. No test suite run: this row is not part of a release unit and changes no runtime behavior. The one `detect_stale_references.py` finding (`source_missing: /health`) is a false positive present on the pre-change file as well, so it is not introduced by this row. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | This row is itself the documentation change; no other document is in scope. Row 30 owns `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, rows 31 and 32 own the response-shape and dispatch statements, so this row links to them instead of restating the vocabulary. |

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
- **Requirement ID**: REQ-001, REQ-004, REQ-006, REQ-009, REQ-014
- **Source issue**: `issues/20261202-145116_shellmcp002_shell-typed-outcome-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-072139_shellmcp002_shell-typed-outcome-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-161213
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
