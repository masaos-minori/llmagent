# Do not lose original messages and memories when history is compressed

## Priority
High

## Summary
Compression must shrink the prompt without destroying the stored conversation or preventing memory extraction from it.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: `replace_messages` deletes all rows of the session and inserts the compressed snapshot (`scripts/agent/session_message_repo.py:133`).
- `Explicit in code`: memory extraction is called only from session persistence at exit or session switch (`scripts/agent/session_persister.py:325`), and the extractor ignores `system` messages, which is the role of the summary.
- `Strongly implied by code`: the summarizer input is truncated per message and omits `tool_calls`.

## Problem
Once compressed, the earlier part of a session cannot be loaded or exported, and it never reaches long-term memory. A crash before exit loses all extraction.

## Reason for Change
The longest sessions, which hold the most knowledge, lose the most.

## Implementation Intent
Separate what is sent to the LLM from what is stored: keep original rows marked as compressed, and extract memories before they leave the history.

## Target Files or Areas
- `scripts/agent/session_message_repo.py`
- `scripts/agent/history.py`
- `scripts/agent/session_persister.py`
- `scripts/db/schema_sql.py`

## Required Changes
- Decide the storage form for compressed rows.
- Extract memories from messages before compression removes them from history.
- Include tool call names and arguments in the summary input.

## Constraints
Load, undo, and export semantics must be decided for retained rows. Retention must still bound database growth.

## Acceptance Criteria
- Original messages remain retrievable after compression.
- Facts stated before a compression appear in extracted memories.
- Loading a compressed session sends the compressed form to the LLM.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the data-layer and memory documentation; the storage change may need an ADR.

## Out of Scope
The compression selection policy.

## Dependencies
- Behavior-preserving refactor (work item `r2session001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.
- Related issue: issues/20261224-211822_ltm010_memory-extraction-position-persistence.md (extraction position); design them together.

## Unresolved Questions
Needs confirmation: whether deleting originals is an intentional privacy or size decision.

## AI Implementation Instruction
Present the storage design before implementing it.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211815
- **Related target files**: `scripts/agent/session_message_repo.py`, `scripts/agent/history.py`, `scripts/agent/session_persister.py`, `scripts/db/schema_sql.py`
