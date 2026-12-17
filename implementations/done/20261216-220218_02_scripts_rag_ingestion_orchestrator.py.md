## Goal
- Remove this file's second copy of the depth bound and its unreachable dequeue clause, and make the refetch guard ask the owner for the decision (REQ-002, REQ-003, REQ-007).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The deletion is safe because the queue holds only depths from the depth-0 seed at `scripts/rag/ingestion/orchestrator.py:111` and the owner's enqueue at depth + 1, so no dequeued depth can exceed the bound for a non-negative value (plan Background, re-confirmed in Step 2).
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 makes the eight config reads named constructor arguments including depth, which becomes unused here; crawlrev005 moves import blocks; crawlrev006 moves one deferred import and passes a connection at the call site; crawlrev008 adds a cache constructor argument; crawlrev009 reduces helper signatures; crawlrev010 calls the shared origin vocabulary; crawlrev013 deletes class-level copies. None of those regions is the dequeue clause, the refetch guard, or the field assignment this row changes. Recorded line numbers shift once those plans land, so regions are re-located by content.
- The `crawl_site` docstring at `scripts/rag/ingestion/orchestrator.py:101` is the line whose phrasing understates the visited depth by one; the def is at `:100`.

## Design decisions
- The guard asks the owner it already holds through `self._link_discovery` at `scripts/rag/ingestion/orchestrator.py:86`, so no new import edge and no new cycle appears (plan Design).
- No proof-of-unreachability comment is kept at the deletion site; the comment lives at the owner (plan Deletion-First).

## Alternatives considered
- Keeping the clause as a defense against a future caller that enqueues without the owner's predicate; rejected by the plan's Risks mitigation: a bypass is a change to the owner, which is where the rule now lives.

## Implementation
### Target file
`scripts/rag/ingestion/orchestrator.py`

### Procedure
- Delete the depth clause from the dequeue condition at `scripts/rag/ingestion/orchestrator.py:220`, keeping the visited check.
- Delete the field assignment at `scripts/rag/ingestion/orchestrator.py:91`, the file's own copy of the bound.
- Make the refetch guard at `scripts/rag/ingestion/orchestrator.py:341` call the owner's `depth_within_bound` (new, row 1) through `self._link_discovery`.
- Correct the `crawl_site` docstring so it states depths `0..max_depth` inclusive (REQ-007 / AC-5).

### Method
- Behavior is unchanged for every non-negative value: the same URLs are dequeued, and the same refetch decision is made, only expressed through the owner (REQ-003).

### Details
- The depth-0 seed at `scripts/rag/ingestion/orchestrator.py:111` stays; the invariant the comment at the owner states depends on it.
- `getattr(self._link_discovery, "_robots_cache", None)` at `scripts/rag/ingestion/orchestrator.py:135` is unaffected; the robots plumbing belongs to crawlrev008.

## Compatibility considerations
- No test pins the deleted clause, so the green `uv run pytest tests/rag/ingestion -q` run after the deletion is the evidence it was dead (AC-2).
- `vulture --min-confidence 80` reports nothing on this file at HEAD, which is why the guard survived the repository's dead-code gate; no automated gate records the deletion as dead-code removal, so the commit message records it.
- The constructor shape is shared with crawlrev003's row, which stops supplying the bound here; implementing in the reverse order would reintroduce a config read that plan forbids.
- The file is 14309 B, below the 32768 B gate; radon reports C (11) at `crawl_site`, and deleting a clause lowers that score without moving the grade.

## Security considerations
- N/A: no policy change.

## Rollback considerations
- N/A: revert the commit; the deleted clause had no test pin, so no behavior depended on it.

## Validation plan
- uv run pytest tests/rag/ingestion -q immediately after the deletion, then `uv run pytest tests/rag/ingestion/test_crawler_integration.py -q`: green at the recorded count, 514 passed in this cycle, including the pinned depth-0 case `test_304_at_depth_limit_makes_no_extra_request`.
- `rg -n "depth > self\._max_depth" scripts/rag/ingestion` reports no hit, and `rg -n "self\._max_depth" scripts/rag/ingestion` shows the assignment only in `scripts/rag/ingestion/link_discovery.py` (AC-1).
- `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` stays green; `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept.

## Completion criteria
- Exactly one comparison of depth against the bound remains in `scripts/rag/ingestion`, called from the enqueue path and the refetch path; the file holds no copy of the value; the docstring states the range the code implements.

## Out of Scope
- The predicate definition (row 1); the validator call and the constructor argument stop (row 3); the deferred import move crawlrev005 and crawlrev006 perform; the session dataclass (crawlrev009); the cache argument (crawlrev008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the clause and the copy, call the predicate at the guard, correct the docstring | Completed | — | — | Verification findings: cite drift, procedure cites :220 :91 :341 :101 :111 :135, current source is :227 :99 :348 :109 :118 :142; recorded size 14309 B is 14487 B at HEAD, below the 32768 B gate; radon stays C (11) at crawl_site. Applied: the depth clause is deleted from the dequeue condition keeping the visited check, the field copy is deleted, the refetch guard calls the owner's predicate, the docstring states depths 0..max_depth inclusive and names the owner. Extra beyond the procedure: the max_depth parameter in __init__ is part of the same copy, so it goes with the assignment because row 3's call site stops supplying the value |
| 2 | Run the characterization run that proves the clause was dead | Completed | — | — | No test pins the deleted clause, so the green run after the deletion is the evidence it was dead. Deadness argument re-checked at HEAD: the queue holds only the depth-0 seed and depths the owner approved, so a dequeued depth cannot exceed a non-negative bound. The pinned depth-0 case passes unmodified. Ingestion run 530 passed after the batch, 523 at HEAD before the change, recorded 514 |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | ruff clean, mypy green on 728 source files, lint-imports 10 contracts kept; rg for the deleted clause reports no hit and the assignment stays only in link_discovery.py, which is AC-1 and holds because row 3 also removed the parse point's attribute copy |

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
- **Requirement ID**: `REQ-002` (delete the dead clause and the second copy), `REQ-003` (behavior unchanged for non-negative values), `REQ-007` (documentation states the range the code implements)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `scripts/rag/ingestion/orchestrator.py`
