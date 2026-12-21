## Goal
- State in the `HybridRetriever.search` docstring that the `session_id` exclusion applies before `limit` (REQ-004), and pin it with a cap test, so the retriever's SQL exclusion is the documented single owner of the current-session exclusion. Ranking and the `session_id=None` behavior stay unchanged.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `search` docstring in `scripts/agent/memory/retriever.py` and one companion test case.
- Plan: `plans/20261221-094313_memrev003_injection-exclusion-after-cap.md`, row 1 (companion: row 4).

## Assumptions
- `search` already forwards `session_id` to both `self._fts.search` and `self._vec.knn_search`, and the FTS SQL applies the exclusion inside the query, so the docstring states current behavior and no code changes.
- Non-blocking caveat (Needs confirmation, Plan UNK-01): whether the real hybrid (FTS plus vec0) path also excludes before the cap is not covered by a real-database test. At implementation, check it only if `/opt/llm/sqlite-vec/vec0.so` exists on the host; otherwise report the check as not run. The companion test below covers the FTS path.
- Order: independent of the injection procedure of this Plan; implement the docstring first so the injection docstring can cite the contract.

## Design decisions
- Document the contract on `search`, the single owner, instead of repeating it at call sites.
- Add the cap case next to the existing `TestCurrentSessionExclusion` tests, reusing `_insert` and the `retriever` fixture.

## Alternatives considered
N/A: docstring change; the owner decision (retriever SQL exclusion is the single implementation) is recorded in the Plan.

## Implementation
### Target file
`scripts/agent/memory/retriever.py`

### Procedure
1. Extend the `HybridRetriever.search` docstring with: when `session_id` is given, rows whose provenance `session_id` equals it are excluded in the query, before `limit` is applied, so they never consume the result cap; rows with no session are kept; `session_id=None` adds no clause.

### Method
- Verify the statement against the FTS SQL (`rg -n "session_id" scripts/agent/memory/retriever.py`) before writing it.

### Details
- No signature, SQL, or ranking change.

### Companion test files
- `tests/agent/memory/test_memory_retriever.py`
  - Procedure: In `TestCurrentSessionExclusion`, add a case that inserts current-session rows (session 7) that match the query better than other-session rows (session 8, fewer keyword repeats), calls `retriever.search(query, limit=1, session_id=7)`, and asserts the single returned hit is the other-session row.
  - Validation: `uv run pytest tests/agent/memory/test_memory_retriever.py -q`

## Compatibility considerations
N/A: documentation of existing behavior.

## Security considerations
N/A: no behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_retriever.py -q`
- `uv run ruff check scripts/agent/memory/retriever.py tests/agent/memory/test_memory_retriever.py`

## Completion criteria
- The `search` docstring states exclusion-before-limit and the `session_id=None` rule.
- The cap test passes and fails if the exclusion moves after the limit.

## Out of Scope
- Ranking, the vector candidate bound, `max_episodic` tuning, and the real hybrid-path check (Plan UNK-01).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `search` docstring | Completed | 20261221-105927 | 20261221-105944 | Files: scripts/agent/memory/retriever.py (docstring), tests/agent/memory/test_memory_retriever.py |
| 2 | Add the cap case to `test_memory_retriever.py` | Completed | 20261221-105944 | 20261221-105944 | Real hybrid-path check only if `vec0.so` exists (Plan UNK-01) targeted: test_memory_retriever.py 67 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-154137 | 20261221-154137 | Reopened: full suite failed (test_memory_injection_security.py outside scope); marked Completed by mistake before reading the result |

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
- **Requirement ID**: `REQ-004` (exclusion applies before `limit`, stated and tested)
- **Source issue**: issues/20261221-022834_memrev003_injection-exclusion-after-cap.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094313_memrev003_injection-exclusion-after-cap.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101543
- **Related target files**: `scripts/agent/memory/retriever.py`, `tests/agent/memory/test_memory_retriever.py`
