# Inject memory content that carries the information, without repeated entries

## Priority
Medium

## Summary
The injected memory block must contain distinct, informative entries.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the summary is the first line of the content (`scripts/agent/memory/extract.py:169`), and injection prefers the summary over the content (`scripts/agent/memory/injection.py:77`).
- `Explicit in code`: one message yields one event per matched type with the same content (`scripts/agent/memory/extract.py:249`).
- `Operationally observed` (throwaway script): three injected entries were the same heading line.

## Problem
A message starting with a heading injects only the heading, and several types of the same message can fill all slots.

## Reason for Change
The memory feature spends context budget without returning cause or fix.

## Implementation Intent
Inject an informative bounded excerpt and de-duplicate by content at retrieval time.

## Target Files or Areas
- `scripts/agent/memory/injection.py`
- `scripts/agent/memory/extract.py`
- `scripts/agent/memory/retriever.py`

## Required Changes
- Choose what text is injected and bound its length.
- Remove entries with identical content before applying the slot limit.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- Entries in one block have distinct content.
- An event whose first line is a heading injects text beyond the heading.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the injection description.

## Out of Scope
The number of injection slots.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the existing redaction and neutralization on the injected text.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211816
- **Related target files**: `scripts/agent/memory/injection.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/retriever.py`
