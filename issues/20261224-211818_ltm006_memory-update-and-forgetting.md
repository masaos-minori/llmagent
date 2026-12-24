# Give stored memories a way to be resolved, superseded, and forgotten

## Priority
Medium

## Summary
Outdated memories must be updated or expire instead of accumulating as unresolved.

## Background
Found in a review of the session and long-term memory implementation at HEAD `fb87250b3`.

- `Explicit in code`: only `RESOLUTION` events are created as resolved; every other type is created unresolved (`scripts/agent/memory/extract.py:227`), and no other code path updates the state.
- `Explicit in code`: retention deletes only rows in expiring states with no relation (`scripts/db/episodic_retention.py:32`).
- `Strongly implied by code`: duplicate relations therefore protect the duplicated rows from deletion, and retrieval does not use them.

## Problem
The per-type retention periods have no effect for most types, and old and new solutions are recalled side by side.

## Reason for Change
Recall quality degrades and the database grows without bound.

## Implementation Intent
Define the lifecycle: what resolves a failure, what supersedes an entry, and how duplicates are merged or demoted.

## Target Files or Areas
- `scripts/agent/memory/ingestion.py`
- `scripts/agent/memory/write_ops.py`
- `scripts/agent/memory/retriever.py`
- `scripts/db/episodic_retention.py`

## Required Changes
- Update the related failure when a resolution is stored.
- Introduce supersede or merge handling for duplicates.
- Make retention reach unresolved rows where intended.

## Constraints
N/A: none beyond the existing architecture boundaries.

## Acceptance Criteria
- A resolved failure changes state and can expire.
- A superseded entry is not injected.
- Retention removes eligible duplicate rows.

## Testing Expectations
A regression test that fails before the change and passes after it, against a temporary database; ruff, mypy, and the affected test packages pass.

## Documentation Impact
Document the memory lifecycle; a new state or relation may need an ADR.

## Out of Scope
Extraction classification.

## Dependencies
- Behavior-preserving refactor (work item `r2mem001`) touches the same area. It was uncommitted in another session's working tree when this issue was filed; re-verify this issue against current source after it lands. This issue does not depend on it.

## Unresolved Questions
Needs confirmation: whether protecting all related rows from deletion is intentional.

## AI Implementation Instruction
Write the lifecycle rules down before changing retention.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-211818
- **Related target files**: `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/retriever.py`, `scripts/db/episodic_retention.py`
