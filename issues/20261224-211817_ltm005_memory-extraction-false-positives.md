# Reduce false memories from keyword-based extraction and measure extraction quality

## Priority
Medium

## Summary
Negated statements, questions, and proposals must not be stored as facts, and extraction quality must be measurable.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: event types are assigned by keyword patterns (`scripts/agent/memory/extract.py:68`, `scripts/agent/memory/extract.py:149`).
- `Operationally observed` (throwaway script): a message stating that no error occurred and nothing failed was stored as `failure`.
- `Documentation only`: `docs/23_agent/agent_11_01_memory-overview-and-modes.md` states that assistant-generated proposals are not persisted as durable rules (`Needs confirmation` whether this also covers episodic events).

## Problem
Wrong entries are recalled into later prompts as past observations, including text quoted from tool or web results by the assistant.

## Reason for Change
A false memory can steer later answers and is hard to notice.

## Implementation Intent
Build a small labelled evaluation set first, then improve classification against it (negation and question filtering, or structured LLM extraction).

## Target Files or Areas
- `scripts/agent/memory/extract.py`
- `tests/agent/memory/`

## Required Changes
- Add labelled Japanese and English cases with expected results.
- Improve classification and report precision before and after.

## Constraints
Extraction runs during shutdown under a deadline; an LLM-based approach must respect it.

## Acceptance Criteria
- The evaluation set includes negation, question, and proposal cases.
- Precision on the set improves and is recorded.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Align the documented persistence rules with the implemented ones.

## Out of Scope
Retrieval and ranking.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
Needs confirmation: whether LLM-based extraction is acceptable for cost and latency.

## AI Implementation Instruction
Do not replace the extractor before the evaluation set exists.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211817
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/`
