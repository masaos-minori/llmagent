# Remove the deleted memory command from the audit consumer list in the MCP audit document

## Priority
Medium

## Summary
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` lists `scripts/agent/commands/cmd_memory.py` among the Agent-side audit consumers, but that file was removed with the legacy memory surface. Correct the list and re-verify the consumer statement it supports.

## Background
Source: the ADR consistency review of 2026-12-06 (handoff note, no separate file). Evidence labels follow `skills/DESIGN.md`.

- `Explicit in code`: `scripts/agent/commands/cmd_memory.py` does not exist in the repository. `uv run python tools/check_docs_consistency.py --domain mcp` reports the reference as a warning.
- `Documentation only`: the "Consumer inventory outcome" paragraph of `mcp_02_03_audit-logging-and-errors.md` names the Agent-side consumers `tool_audit.py`, `audit_event_emitter.py`, `tool_approval.py`, `tool_result_audit.py`, `cmd_memory.py` and `session_title.py`, and states that every writer in the consumer inventory reaches the store through the client. A path check found the other `scripts/` paths in that document exist.
- The removal came from the completed legacy memory removal (`plans/done/20261204-210831_amem008_legacy-memory-removal.md`). The audit emission migration (`plans/done/20261203-092459_auditsql003_audit-emission-migration.md`) wrote the list earlier, and the document was last changed on 2026-12-06 by the client-routing change without removing the entry.
- `Documentation only`: `cmd_memory` appears nowhere else under `docs/`, so this is the only stale mention found.

## Problem
The document states that a removed command is an active audit consumer. The sentence is also the evidence for "every writer in the consumer inventory reaches the store through the client", so an incorrect member weakens that claim.

## Reason for Change
It is a non-critical documentation and code mismatch: it misleads a reader about which commands emit audit events but does not cause a wrong operation. The checker warning also stays open until it is fixed, so it is Medium.

## Implementation Intent
Remove the deleted file from the consumer list, then re-verify the surrounding statement against the consumers that exist in code (a search for the client append entry points under `scripts/agent/` and `scripts/mcp_servers/`), and correct the list if any other member is missing or stale. Describe the responsibility, not an exhaustive file inventory, per `skills/DESIGN.md` "Avoid implementation-reference duplication".

## Target Files or Areas
- `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` ("Consumer inventory outcome" paragraph)

## Required Changes
- Remove `scripts/agent/commands/cmd_memory.py` from the Agent-side consumer list.
- Verify each remaining consumer path and the "every writer reaches the store through the client" statement against current source; adjust only what the evidence shows is wrong.
- Consider replacing the file-by-file list with a short statement of the rule and a pointer to the source of the inventory, if that keeps the claim verifiable without a hand-maintained list.
- Confirm the `--domain mcp` warning for this file is gone.

## Constraints
- Documentation follows `skills/DESIGN.md` "Docs content policy" and "Avoid implementation-reference duplication".
- Do not change the audit contract, the outcome vocabulary or the write policy stated in the document.
- Documents are written in English.

## Acceptance Criteria
- The document no longer names `cmd_memory.py`, and every `scripts/` path it names exists.
- The consumer statement is consistent with the consumers found in current source.
- `uv run python tools/check_docs_consistency.py --domain mcp` no longer reports the missing `cmd_memory.py` for this file.
- The docs checkers pass for the changed file.

## Testing Expectations
Documentation-only. Run `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` and `uv run python tools/run_validation_gates.py`; report exact results.

## Documentation Impact
Yes, limited to the consumer list and the statement it supports in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Record any consumer whose status cannot be confirmed as a `Needs confirmation` item per the governance rules, not as plain fact.

## Out of Scope
- The other checker warning (the stale governance line-number citation in `mcp_05_05`), which has its own issue.
- Changing audit emission code or the consumer set itself.
- The audit intent-before-dispatch work.

## Dependencies
- Overlap: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md` lists `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` as a Modify target (intent and completion phases, outcome vocabulary). Whichever change lands second must re-read the file and keep the other's edits. This issue is not a blocker for that plan, and the plan does not cover this stale entry.

## Unresolved Questions
- `Needs confirmation`: whether any other document under `docs/` lists the Agent-side audit consumers with a removed member in a form the `cmd_memory` search did not catch (for example by module name). Check before closing.

## AI Implementation Instruction
Edit only the consumer paragraph of `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`. Remove the deleted file, then verify the rest against source and change only what the evidence supports. Re-read the file before editing because an open plan also modifies it. Run the docs checkers and report exact results.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261206-115701
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
