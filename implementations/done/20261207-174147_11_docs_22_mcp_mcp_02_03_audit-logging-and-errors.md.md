## Goal
Record the shell's `target_type` value, the shell redaction rules, the correlation fields, and the audit-write failure outcome in the document that owns the closed vocabularies and the per-server failure policy (REQ-004, REQ-008, REQ-011, REQ-014).

## Scope
**Release unit**: N/A: not part of a release unit

One source Markdown document, the single definition of the closed vocabularies, the field table, the redaction helpers, and the audit-write failure policy. Documentation-only; no generated block in this file (`grep -c generated` = 0).

## Assumptions
- Statements are written as current-state rules, not as change history, because `tools/check_docs_quality.py` reports Migration Notes content found in an active section (`migration_notes_in_active`).
- Re-verified against HEAD on 2026-12-09: the field rows are `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:48` (`target_type` kinds, which today says a boundary-emitting server leaves the kind empty) and `:49` (`target_id`, which today names a truncated command for shell). The plan's positions shifted for the paragraphs: the correlation paragraph is at `:61`, the derivation section at `:63-65`, the redaction paragraph at `:69`, the exactly-once paragraph at `:71-73`, and the audit-write failure policy paragraph at `:75`.
- The same exactly-once paragraph carries two further stale statements that this rewrite covers: `git-mcp does not audit a disabled-tool or schema-validation rejection`, which the current handler does audit (`scripts/mcp_servers/git/git_server.py:301-335`, `tool_disabled` and `validation_error` records), and `shell-mcp records the command truncated to 80 characters`, which the redaction module replaced.
- The shell join cannot use `args_hash`: the MCP-side builder takes no `args_hash` value, so a `mcp_tool_exec` record carries the empty value (`scripts/mcp_servers/audit.py:171-205`, `scripts/audit_store/events.py:221`), while the Agent pair computes it (`scripts/agent/tool_preparation.py`, `scripts/agent/tool_result_audit.py`). The join the shell event can support is the hashed logical call id plus `session_id` and `request_id`, which is what `tests/integration/test_shell_audit_correlation.py` asserts; the plan AC-11 wording that names `args_hash` is recorded as a finding in the archived procedure 09's Blocker Log, so this document states the join that holds rather than the one that does not.
- The intent/completion pair is stated in the correlation paragraph as written by the Agent bridge; the shell statement must say the shell contributes only the completion record and that its intent record is the Agent-side one, which is the same rule, not an exception to it (plan Assumptions, the wording condition Step 8b recorded).
- The archived plan `plans/done/20261207-072139_shellmcp002_shell-typed-outcome-contract.md` row 30 writes this document's vocabulary row, the results table, the result-fields sentence, and the write-outcome table; this row writes the field table, the redaction paragraph, and the failure-policy paragraph, so the two rows edit different parts of the same file and must be applied in plan order.
- The failure-policy paragraph names the servers that propagate a refusal and the servers that count it; shell joins the propagating list, and the code name it uses is the member plan row 1 registers.

## Design decisions
- State the shell kind as one entry in the existing `target_type` row rather than adding a shell-specific table, so the field table stays the single definition of the vocabulary.
- Keep the shared helper definitions in the redaction paragraph and add only the shell-specific consequence (the caller hashes the argument list), because `carry_value()` hashes only path-shaped or URL-shaped strings (`scripts/audit_store/events.py:291-320`).
- Describe `target_id` for shell as the allow-listed executable identity or its hash, and remove the truncated-command case for shell while leaving the truncation rule for the servers that still use it.

## Alternatives considered
- Add a shell paragraph with its own field list: rejected, because the field table is the single definition callers read, and a per-server duplicate would let the two lists disagree (AC-14).
- Record the failure outcome as a Migration Notes entry: rejected, because the quality gate forbids migration wording inside an active section and the policy paragraph is the active statement.

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
### Procedure
1. Rewrite the `target_type` row (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:48`) to name the shell kind as `command`, keeping the existing kinds for the other servers (REQ-004, AC-3).
2. Rewrite the `target_id` row (`:49`) so shell is described as the allow-listed executable identity or its hash, and remove the truncated-command case for shell while keeping the per-server truncation statement for the servers that still use it (REQ-004, AC-3).
3. Add the shell redaction rules to the redaction paragraph (`:69`): the command and the argument list enter as the 16-hex hash, the working directory as the root-relative identifier, and the argument list is hashed by the shell module because `carry_value()` hashes only path-shaped or URL-shaped strings (REQ-003, AC-1, AC-2).
4. Rewrite the exactly-once paragraph (`:71-73`) so shell is covered by the single boundary and a disabled-tool rejection emits through it, remove the claim that shell returns before the audit call and the claim that shell stores the command truncated to 80 characters, and correct the git-mcp claim in the same sentence, which the current handler contradicts (REQ-006, AC-5).
5. Add shell to the audit-write failure policy paragraph (`:75`) as a server that reports the refusal on the result contract as `audit_unavailable` with `is_error` true and the write outcome the mapping table gives that code, and state which condition `audit_unavailable` and `audit_persist_failed` each answer, so the paragraph does not read as if shell emits `audit_persist_failed` (REQ-008, AC-8; owner decision of 2026-12-09 recorded in the plan Blocker Log and this procedure's Blocker Log).
6. Add the shell correlation statement to the correlation paragraph (`:61`): shell contributes only the completion record, its intent record is the Agent-side one, the shell event joins through the hashed logical call id plus `session_id` and `request_id` because `args_hash` stays empty on a server-side record, and `operation_id` stays empty for a shell event (REQ-011, AC-11, AC-14).

### Method
Source Markdown edits in an existing document; no generated block, no hand-edited generated table, no new document, so `check_docs_structure.py` size, H1, Front Matter, and Keywords rules apply to the existing file.

### Details
- Retired behaviors are named without backticked paths so `tools/detect_stale_references.py` does not read them as live references.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.
- The document stays in English per `rules/skill-runtime.md` Output language.

### Companion test files
N/A: documentation-only row.

## Compatibility considerations
- The archived plan's row 30 must be applied first in plan order; this row must not redefine the vocabulary row, the results table, or the derivation rule that row already states.
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (plan row 10) references the rule stated here, so the wording must be settled before that row is written.
- `tests/mcp_servers/test_audit_redaction.py` and the docs-tree regression tests read this document's tables; the rewritten rows must keep the table shape the checkers parse.

## Security considerations
- The documented redaction rule is the statement that keeps raw command text, argument values, absolute paths, and secrets out of a persisted record (AC-1, AC-2); the trust boundary statement is in `docs/91_security/security_01_architecture-and-trust-boundaries.md`.

## Rollback considerations
N/A: revert the commit; the document and the code rows of the same plan must roll back together.

## Validation plan
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_docs_consistency.py --domain mcp`.
- `uv run python tools/detect_stale_references.py` for this document, `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_japanese.py`.
- `git add -N` for new files, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The field table names the shell kind and identity, the redaction paragraph states the shell rules, the exactly-once paragraph covers shell on the single boundary, the failure policy names shell as a propagating server, and the correlation paragraph states the completion-only boundary (REQ-004, REQ-008, REQ-011, REQ-014, AC-3, AC-8, AC-11, AC-14).
- No generated block is hand-edited and the documentation gates pass.

## Out of Scope
- The shell server's own audit subsection, which is plan row 10.
- The `error_code` vocabulary statement in the audit store document, which is plan row 12.
- The write-outcome table and the derivation rule, which the archived plan's row 30 states.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-09 | 2026-12-09 | Executed against the re-verified positions (`:48`, `:49`, `:61`, `:69`, `:71-73`, `:75`). The `git-mcp` claim in the same exactly-once paragraph was stale against `scripts/mcp_servers/git/git_server.py:301-335` and was removed with the rewrite, and the shell join is stated on the key that holds (`idempotency_key_hash` plus `session_id` and `request_id`) because a server-side record carries no `args_hash` value. Blocker resolved by the owner decision recorded in the plan. |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-09 | 2026-12-09 | Documentation-only row, no test. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-09 | 2026-12-09 | `check_docs_quality`, `check_docs_structure` (this file), `check_docs_content_policy`, `check_docs_consistency --domain mcp`, `detect_stale_references`, `generate_reference_table --check`, `check_docs_japanese`, `run_validation_gates` pass. Coverage is measured at batch close. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 2026-12-09 | 2026-12-09 | This row is the documentation change. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | The failure-policy paragraph will name two audit-failure codes across this batch: the code this Plan registers for a Writer that cannot be reached and the code the archived plan registers for a refused persist. The paragraph must state which condition each name answers before it is read as one policy. Needs owner confirmation. | Yes | 2026-12-09 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-004, REQ-008, REQ-011, REQ-014
- **Source issue**: `issues/20261202-145117_shellmcp003_shell-audit-writer-events.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-091718_shellmcp003_shell-audit-writer-events.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-174147
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
