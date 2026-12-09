## Goal
Rewrite the shell audit subsection so it states the single path, the redaction rules, and the completion-only boundary, and remove the dedicated-file and pre-audit-return claims (REQ-014, REQ-004, REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the one that owns the shell server's guard, postcondition, and audit statements. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- Re-verified against HEAD on 2026-12-09: the dedicated shell audit file is no longer named anywhere in the docs tree (`grep -rn shell_audit docs/` returns nothing), so the dedicated-file claims the issue lists are already gone; the stale statements that remain are the numbered audit item at `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92`, the logs and audit bullet at `:105`, and the audit bullet in the guard section at `:124` (the plan's `:92,101,108` positions shifted when the Result contract section was added by the archived plan's row 29).
- `:92` and `:105` describe two records for one call, which the deleted second writer (`scripts/mcp_servers/shell/shell_service.py`, plan row 4) no longer produces. `:124` states three things the current handler does not do: a disabled-tool rejection returns before the audit call and writes no record; `target` is the command truncated to 80 characters; and a refused append is counted and never propagates to the caller (`scripts/mcp_servers/shell/shell_server.py:277-355`, `:261-272`).
- The guard section at `:105` states the order the service enforces; the audit statement must match the handler, where a disabled tool is still rejected before dispatch but emits through the boundary.
- The outcome derivation rule is defined once in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (plan row 11), so this document references that rule instead of restating it.
- The archived plan `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 29 writes the same document's result-contract statements, which are a different section; this row writes only the audit statements, per the plan Assumptions.
- The shell detail keys named by the plan are `cmd`, `argv`, and `cwd`; the values are hashes or a root-relative identifier, so the document names the rule rather than the values.

## Design decisions
- State the boundary as one record per authenticated call produced at the call boundary, so the reader cannot infer a second destination anywhere in the section.
- Keep the shell-specific redaction rule in this document and the shared helper rule in the audit document, because the plan assigns the shared statement to plan row 11 and the per-server statement to this row.
- Describe the failure outcome as delivered on the result contract, since the plan states a refusal is not a counted warning for shell.

## Alternatives considered
- Keep a note that a dedicated file existed earlier: rejected, because AC-14 requires that no current documentation describes a dedicated shell audit file, and the quality gate forbids migration wording in an active section.
- Move the whole audit statement into the audit document: rejected, because `docs/00_index.md`'s task mapping assigns the shell server's audit subsection to this document.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Rewrite the numbered audit item (`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md:92`) as one typed record per authenticated call produced at the call boundary through the shared client and the exactly-once guard bound to the shell server key, on every path, with no dedicated audit file (REQ-014, AC-14).
2. Rewrite the logs and audit bullet (`:105`) so the audit destination is the single store and one record per call, keeping the application-log statement; the `tool_exec` records an Agent call produces are Agent-side and not written by this server (REQ-014, REQ-010).
3. Rewrite the guard-section audit bullet (`:124`): the single record is produced at the call boundary on every path, including a disabled-tool rejection, `target_type` is `command`, `target_id` is the allow-listed executable identity or its hash, the detail values are hashed or root-relative, and the 80-character truncation claim is removed with the retired path (REQ-004, REQ-005, AC-3).
4. Add the completion-only boundary in one sentence: shell contributes only the completion record, and the intent record for a shell call is the Agent-side one, which is the same rule the audit document states (REQ-010, AC-14).
5. Add the failure outcome in one sentence: a refused append is reported to the caller as its own code with `is_error` true, the write outcome is the value the mapping table gives that code, and the execution outcome is not reported as a plain success (REQ-008, AC-8, AC-14). The shared counter still counts the failure, so both statements are kept.

### Method
Source Markdown edits in an existing document; no generated block, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The document must match the code rows of the same plan at the same release unit; otherwise it asserts a path the handler does not implement.
- `tests/mcp_servers/test_audit_redaction.py` and the docs-tree regression tests read the shared redaction statements; the shell wording must not restate the shared rule in a way that could disagree with it.
- The same file is written by the archived plan's row 29 in a different section; apply that row's procedure first, in plan order.

## Security considerations
- The documented redaction rule is the statement that keeps command text, argument values, and absolute working directories out of the persisted record (AC-1, AC-2).

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The shell section describes one path, the redaction rules, the completion-only boundary, and the failure outcome, and no current documentation describes a dedicated shell audit file (REQ-014, AC-14).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The shared redaction and exactly-once statements, which are plan row 11.
- The `error_code` vocabulary statement, which is plan row 12.
- The configuration key's removal, which belongs to the final cutover.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-09 | 2026-12-09 | Executed against the corrected line positions (`:92`, `:105`, `:124`). The numbered audit item, the logs and audit bullet, and the guard-section audit bullet now state one record per authenticated call at the call boundary, the redaction rule, the completion-only boundary, and the failure outcome; the 80-character truncation claim and the never-propagates claim are removed. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-09 | 2026-12-09 | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-09 | 2026-12-09 | `check_docs_quality`, `check_docs_structure` (this file), `check_docs_content_policy`, `check_docs_consistency --domain mcp`, `detect_stale_references`, `generate_reference_table --check`, `check_docs_japanese`, `run_validation_gates` all pass. Coverage is measured at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-09 | 2026-12-09 | This row is the documentation change. |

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
- **Requirement ID**: REQ-014, REQ-004, REQ-005
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
