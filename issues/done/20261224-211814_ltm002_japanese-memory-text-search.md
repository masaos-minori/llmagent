# Make full-text memory search work for Japanese

## Priority
High

## Summary
Full-text retrieval of memories must match Japanese terms inside a sentence.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the FTS tables use `tokenize='unicode61'` (`scripts/db/schema_sql.py:63`, `scripts/db/schema_sql.py:156`).
- `Operationally observed` (in-memory FTS5 table): a sentence containing the Japanese word for timeout returns 0 rows when searched for that word.

## Problem
An unsegmented Japanese run is one token, so only an exact whole-run match succeeds. In FTS-only and degraded modes Japanese memories are effectively unreachable.

## Reason for Change
The operator works in Japanese, so most stored content is affected.

## Implementation Intent
Use a tokenization that supports substring or segmented matching, following the separation already decided for RAG full-text search where applicable.

## Target Files or Areas
- `scripts/db/schema_sql.py`
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/retrieval_helpers.py`

## Required Changes
- Choose trigram or segmented indexing and record why.
- Handle query terms shorter than the index unit.
- Rebuild the index for existing data.

## Constraints
English retrieval must not regress; existing databases need a defined rebuild path.

## Acceptance Criteria
- A Japanese term inside a sentence is found in FTS-only mode.
- A two-character Japanese term has a defined result.
- English queries in the existing tests still pass.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Record the tokenization decision and the rebuild step.

## Out of Scope
Embedding model changes.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it. The other refactor moves `retrieval_helpers.py`; check the current file layout first.
- Related decision: `docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`.

## Unresolved Questions
Needs confirmation: trigram versus morphological segmentation; this may need an ADR.

## AI Implementation Instruction
Propose the tokenization choice before changing the schema.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211814
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/retrieval_helpers.py`
