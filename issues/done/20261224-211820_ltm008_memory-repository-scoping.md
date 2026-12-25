# Scope memories by repository so projects do not share them

## Priority
High

## Summary
Memories of one project must not be injected into another.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: the memory services are built with an empty repository (`scripts/agent/factory.py:213`); only the branch is resolved (`scripts/agent/factory.py:189`).
- `Explicit in code`: `config/agent.toml` points every project at one `session_db_path`.

## Problem
Memories from a branch with the same name in a different repository, such as `master`, are recalled. Conversely, memories made on a merged branch are not visible from the main branch.

## Reason for Change
Cross-project recall leaks information between projects and injects wrong context.

## Implementation Intent
Resolve a stable repository identity, filter by it, and treat the branch inside a repository as a ranking signal rather than a hard filter.

## Target Files or Areas
- `scripts/agent/factory.py`
- `scripts/agent/memory/retriever.py`
- `scripts/agent/memory/scoring.py`

## Required Changes
- Set the repository identity for ingestion and retrieval.
- Decide handling of existing rows with an empty repository.
- Decide whether the branch stays a hard filter.

## Constraints
Existing memories must not silently disappear.

## Acceptance Criteria
- A memory created in one repository is not returned in another.
- The treatment of legacy rows and merged branches is pinned by tests.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Update the memory scoping description.

## Out of Scope
Splitting the session database per project.

## Dependencies
N/A: none

## Unresolved Questions
Needs confirmation: whether an empty repository is an intentional decision, and what identifies a repository.

## AI Implementation Instruction
Check the memory ADRs for a scoping decision before changing filters.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211820
- **Related target files**: `scripts/agent/factory.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/scoring.py`
