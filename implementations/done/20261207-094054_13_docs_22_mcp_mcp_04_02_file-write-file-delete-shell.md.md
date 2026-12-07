## Goal
Reword the file-write, file-delete and shell audit statements of the MCP file, delete and shell server document to the contract-record model and drop `server.audit_log_writable` from the delete posture sentence (REQ-001, REQ-003). Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit
One document. The shell configuration key `audit_log_path` is described as parsed and unused, not removed; its removal belongs to the legacy cutover Issue.

## Assumptions
- The contract-record model: every audit record is a contract event appended through the single client entry point to one store, owned by the Audit Writer (ADR-018); the Writer process is not implemented yet (SHARED-009) and the audit query interface is tracked by NC-004.
- Names of retired files are written without backticks in this document so the stale-reference checker does not read them as live path references.
- The Frozen intent-before-dispatch Plan (id `auditsql004`) also edited this document (the File intent-before-delete reference); its procedure for this document is Completed. Re-read the file before editing and keep those edits (compatible overlap, recorded in the Plan).
- Source facts checked in the Plan: `scripts/mcp_servers/file/write_service.py` and `scripts/mcp_servers/file/delete_service.py` append through the client in `_write_audit_log`; `scripts/mcp_servers/shell/shell_service.py` does the same and never reads its `_audit_log_path`; the delete audit path and its posture check are removed by the Phase 2 code rows.

## Design decisions
- Describe responsibilities (what is recorded and when), not file names; do not add a new inventory of files (`skills/DESIGN.md` "Avoid implementation-reference duplication").
- Keep the intent-phase fail-closed and completion-phase `applied_audit_failed` statements; only the destination wording changes.

## Alternatives considered
N/A: the Plan prescribes rewording to the contract-record model.

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
### Procedure
1. Re-read the file. File-write audit line (the Layer1 to Layer3 sentence): replace the Layer3 dedicated file clause with a statement that the write record is appended through the client by `WriteFileService._write_audit_log()` after the write and its postcondition check, carrying the before and after state and the user; keep the `tool_exec` and `mcp_tool_exec` mentions as records, without the Layer numbering.
2. File-delete audit line: remove the Layer3 delete audit file clause and the sentence that the audit destination is fixed in code; state that delete records are appended through the client and that there is no audit path setting.
3. Audit write failure policy bullet: replace the failed write of the delete audit file with the failed append of the intent record, keep the fail-closed `FileAuthorizationError` and the `applied_audit_failed` outcome, and check the completion-phase clause against `DeleteFileService._write_audit_log` (a refused completion append is counted through the shared counter) before keeping or adjusting it.
4. Postcondition verification bullet: replace not written to the delete audit file with no completion record is appended when the postcondition fails, and the completion record is appended only after verification passes.
5. Delete posture paragraph: remove `server.audit_log_writable` and its description from the list of delete checks; keep the base checks and `server.allowed_root_protected`.
6. Shell section: the `audit_log_path` bullet says the key is parsed and no audit file is written; the audit step, the log line and the audit bullet replace the shell_audit.log file statements with records appended through the client, keeping the 80-character target truncation and the disabled-tool statement.

### Method
Edit only the sentences named above; leave the document's other paragraphs, links and front matter unchanged.

### Details
- The statements to rewrite are on the file-write audit line, the file-delete audit and failure-policy lines, the postcondition line, the delete posture paragraph and four shell statements; a search for the retired file names and for `server.audit_log_writable` must return no match afterwards, except the unused shell key described as such.
- Each rewritten sentence keeps its Evidence label if it had one.
- Correction (adversarial verification): the `rg` validation as written also matches method names that the procedure itself keeps (`WriteFileService._write_audit_log()`, `DeleteFileService._write_audit_log()`) and the cited test name `tests/mcp_servers/file/test_delete_service.py::test_write_audit_log_creates_file_and_appends`. Read as retired file names, no match remains; the surviving matches are those live constructs.
- Finding: the cited test name still says "creates_file" although the test now asserts the client append; renaming it is outside this row (owned by Plan row 09, which is Completed).

## Compatibility considerations
N/A: prose only; no front matter, link target or contract changes.

## Security considerations
N/A: documentation text only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`.
- `rg -n -i -e "write_audit" -e "delete_audit" -e "shell_audit" -e "audit_log_writable" docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` returns no match.
- `git add -N` any new file, then `uv run python tools/run_validation_gates.py`; `git diff` shows only the named sentences changed.

## Completion criteria
- The document names no per-server audit file and no `server.audit_log_writable` check (REQ-001, REQ-003).
- The intent and completion behavior statements still hold against the code (REQ-001).
- Only the named sentences changed and the docs checkers pass (REQ-001).

## Out of Scope
- The shell configuration key itself and any code or config change.
- Other documents, including `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` (its own procedure).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | 20261207-104253 | Stale check clean; freshness: source issue archived in issues/done/ (archival move only, unrecorded=0). Verified before editing against source: write and delete writers append through the client, delete completion refusal goes through count_and_report, shell keeps an unused _audit_log_path assignment and appends through the client. The auditsql004 intent-before-delete sentence was kept. All 6 procedure steps applied; corrections recorded in Details (the rg check also matches live method and test names, and one cited test name is stale). |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | 20261207-104253 | check_docs_consistency --domain mcp: no issues; check_docs_structure: all checks passed. git diff shows 9 changed lines, only the named sentences. Docs content in English per rules/skill-runtime.md. |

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
- **Requirement ID**: REQ-001 (reword to the contract-record model) and REQ-003 (drop the removed delete posture check)
- **Source issue**: `issues/20261206-103411_auditsql003followup_recorded-follow-up-findings.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-093229_auditsql003followup_recorded-follow-up-findings.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-094054
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
