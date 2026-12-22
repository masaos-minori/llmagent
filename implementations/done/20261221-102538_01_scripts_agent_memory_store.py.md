## Goal
- Correct the `MemoryStore.__init__` docstring and the comment above `self._embed_dim` so they state the live role of `embed_dim` (REQ-001) instead of claiming that no consumer reads it.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `__init__` docstring and one inline comment in `scripts/agent/memory/store.py`.
- Plan: `plans/20261221-094622_memrev005_memory-stale-claims.md`, row 1.

## Assumptions
- Verified in the Plan: `ingestion.py` passes `embed_dim=self._store.embed_dim` to `save_event`, which forwards it to `_floats_to_blob(embedding, embed_dim)` in `mapper.py`, where it is the expected vector length (`expected_dim`, defaulting to `get_embedding_dims()`); the factory constructs the store with `embed_dim=get_embedding_dims()`. It is a validation length, not per-row provenance.
- Compatible overlap: the memrev006 Plan edits other regions of this file (it deletes `get_event` and `search_events` and removes the `nosec B608` waivers). Re-read the `__init__` region before editing; the edits do not share lines. Order between the two documents does not matter.
- Non-blocking caveat (Plan UNK-01): whether `generate_reference_table.py --check` reports drift after the edit is unknown; the generated page uses the class docstring, which is unchanged. Run the documentation gates and regenerate only if the check reports drift.

## Design decisions
- State the role in one sentence in each place: the expected embedding length that ingestion passes to `save_event`, which validates the vector against it.
- Keep the accessor description (`embed_dim` property) unchanged.

## Alternatives considered
N/A: wording correction.

## Implementation
### Target file
`scripts/agent/memory/store.py`

### Procedure
1. Rewrite the second paragraph of the `__init__` docstring (the text that begins "`embed_dim` stays as the accessor the companion test asserts") to say `embed_dim` is the expected embedding length: ingestion passes it to `save_event`, which validates each vector against it.
2. Rewrite the comment above `self._embed_dim = embed_dim` ("Kept as the accessor the companion test asserts; no retained write reads it.") to the same fact in one line.

### Method
- Verify the statement with `rg -n "embed_dim" scripts/agent/memory` before writing it.

### Details
- No code, signature, or import change.

## Compatibility considerations
N/A: docstring and comment text only; no behavior change.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_store.py -q`
- `uv run ruff check scripts/agent/memory/store.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- Neither the docstring nor the comment says that no consumer or write reads `embed_dim`, and both name the validation role.
- `tests/agent/memory/test_memory_store.py` still passes.

## Out of Scope
- Whether `embed_dim` should move out of `MemoryStore` (a design question), any behavior change, and the generated reference page.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `__init__` docstring and the inline comment | Completed | 20261222-065849 | 20261222-070010 | Files: scripts/agent/memory/store.py |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261222-071159 | 20261222-071159 | gates Pass; select_cycle_tests escalated to filtered full suite (blind-input .md): 20308 passed; awaiting batch end-of-batch coverage run; end-of-batch filtered full suite with --cov Pass; diff-cover Pass (base master); cycle-1 select_cycle_tests escalated filtered full suite: 20308 passed |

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
- **Requirement ID**: `REQ-001` (state the live role of `embed_dim`)
- **Source issue**: issues/20261221-022836_memrev005_memory-stale-claims.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094622_memrev005_memory-stale-claims.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-102538
- **Related target files**: `scripts/agent/memory/store.py`
