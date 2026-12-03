# Correct the File write and delete protection documentation

## Priority
High

## Summary
Replace the stale File write and delete protection assessments in the canonical File MCP document with the controls that are already implemented and tested, without changing runtime behavior.

## Background
Filed from the local note `memo-issue.md` (Issue 2). Verified against current master on 2026-11-30:
- Confirmed (`Explicit in docs`): `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` still states that the write command-specific guard is only partly implemented (no byte-limit check or atomic write for `edit_file`), that write postcondition verification is not implemented, that the delete allowed-root protection runs only for recursive deletion, and that delete postcondition verification is not implemented.
- Confirmed (`Explicit in code`): `write_service.py` writes through a temporary file and `os.replace`, and verifies size after a write and existence after a move; `delete_service.py` checks the allowed root before the dry-run branch and writes the intent audit before the destructive call (failing closed) and a completion audit afterwards.
- The delete service reports an applied deletion whose completion audit failed as `applied_audit_failed`; its propagation to the Agent is tracked separately in issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md.
These controls were added by `issues/done/20261119-140516_mcpai009_file-mcp-hardening.md`, after which the document's layered-protection section was not updated.

## Problem
The same canonical document contradicts the implementation (and its own other sections) on controls that exist, so an operator or implementer reading it makes wrong assumptions about the File write and delete safety posture.

## Reason for Change
Documentation/code mismatch on safety controls can lead a reader to add redundant controls or distrust protections that exist. No code change is needed. Priority High: critical documentation mismatch on safety rules (`workflow.md` Phase 7).

## Implementation Intent
Make the canonical File MCP document internally consistent: describe the implemented guards, atomic write, postconditions, root protection, and audit behavior as they are, distinguish the write best-effort dedicated audit from the delete intent/completion audit, and cite concrete existing tests as evidence. Describe responsibilities, not implementation listings.

## Target Files or Areas
- docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md
- Evidence to read: scripts/mcp_servers/file/write_service.py, scripts/mcp_servers/file/delete_service.py, tests/mcp_servers/file/

## Required Changes
- Update the file-write layered-protection subsection: UTF-8 byte limits, atomic writes, write and edit size postconditions, move postconditions, shared audit, and dedicated audit.
- Update the file-delete subsection: allowed-root protection for all modes, deletion postconditions, fail-closed intent audit, completion audit, and shared audit.
- Remove the contradictory missing-control and partial-success claims.
- Keep the distinction between service response state and final tool output until issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md lands.

## Constraints
- Documentation only; no behavior change.
- Cite only test nodes that exist and pass.
- Follow `skills/DESIGN.md` Docs content policy (no line numbers, no concrete configuration values, no implementation counts).

## Acceptance Criteria
- [ ] The document has no contradictory implemented/not-implemented statements for File write or delete.
- [ ] The documented order of delete operations (allowed-root check, intent audit, deletion, completion audit) is accurate.
- [ ] The different write and delete audit policies are explicit.
- [ ] Every cited test node exists and passes.

## Testing Expectations
Not required for behavior (documentation-only). Run the cited File write and delete tests, Markdown lint, internal-link checks, and `uv run python tools/check_docs_consistency.py --domain mcp`.

## Documentation Impact
Documentation must be updated: the File write and delete layered-protection sections. Record intent, boundaries, and failure behavior.

## Out of Scope
- Regenerating or modifying the combined `22_mcp_all` document.
- Any runtime change.
- Final `applied_audit_failed` wording (owned by issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md).

## Dependencies
- May run in parallel with issues/20261130-093453_filemcp001_file-tool-request-contract.md; coordinate the `applied_audit_failed` wording with issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md.
- Edits the same document as issues/20261130-093453_filemcp001_file-tool-request-contract.md, issues/20261130-093456_filemcp004_file-posture-config-docs.md, and issues/20261130-093457_filemcp005_audit-docs-write-policy.md; serialize or rebase.
- No open issue or in-flight plan touches this document (checked on 2026-11-30).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Verify each statement against the current code and tests before rewriting it, and cite only tests that exist. Keep the change to the listed document. Do not invent behavior; if code and the note disagree, report it rather than guessing. Report changed files, commands, results, and any criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-093454
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `scripts/mcp_servers/file/write_service.py`, `scripts/mcp_servers/file/delete_service.py`
