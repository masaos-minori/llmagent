## Goal
- Make this file the single owner of the crawl depth bound: one predicate that states the inclusive rule, a required depth argument, and the enqueue guard rewritten to call the predicate (REQ-001, REQ-004).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The bound stays inclusive, per the plan's Assumptions: a page at depth equal to the bound is fetched and persisted and contributes no links; that reading is pinned by `tests/rag/ingestion/test_crawler_retry_boundary.py:300` and `tests/rag/ingestion/test_crawler_integration.py:936`.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev005 moves the import block at the top of this file, crawlrev010 changes `should_enqueue_link`'s join inside `:63-80`; neither region is the guard at `:53` or the constructor, so regions are re-located by content once those plans land.
- The depth argument's default is removed rather than kept with a stated reason (plan Assumptions, UNK-05 recommendation taken, not owner-confirmed).
- `tools/check_docstrings_baseline.txt:215` already baselines this file as missing separator, so the module header is not repaired here; the new method carries its own docstring.

## Design decisions
- The predicate is a method on the owner, not the issue's Option A free function in `crawler_utils.py`: that module is coverage-omitted (`pyproject.toml:175-176`), is defined as pure-function utilities, and cannot hold the bound value (plan Design).
- The predicate takes depth as its argument and reads the bound from the instance, so the value lives in one object (plan Design, REQ-001).
- A required keyword-only depth argument, no default: a construction without the value fails with the argument name (REQ-004).

## Alternatives considered
- Keeping the default with a stated reason; rejected by UNK-05's recommendation, because a component built without the value can then hold a bound different from the owner's.

## Implementation
### Target file
`scripts/rag/ingestion/link_discovery.py`

### Procedure
- Add the predicate method `depth_within_bound` (new) with a docstring stating the inclusive rule; it returns true for a depth below or equal to the bound and false above it.
- Make the depth argument required in `__init__` and delete the default at `scripts/rag/ingestion/link_discovery.py:36` and the assignment's dependency on it at `:41`; the assignment stays as a plain field assignment.
- Call the predicate at the enqueue guard `scripts/rag/ingestion/link_discovery.py:53` instead of comparing depth with the field directly.
- Add the comment that names this file the enforcement point and states that validation guarantees the invariant (REQ-002's comment lives here, at the owner).

### Method
- The enqueue behavior is unchanged for every non-negative bound: the guard keeps its early return, only the comparison moves behind the predicate (REQ-003).

### Details
- Links are still enqueued at depth + 1 at `scripts/rag/ingestion/link_discovery.py:61` after the guard, which is the invariant the comment states.
- The filter method at `:63-80` is untouched; it reads no depth.

## Compatibility considerations
- Eight constructions that omit the argument must supply it: four in `tests/rag/ingestion/test_crawler_integration.py` (`:504`, `:522`, `:539`, `:556`) and four in `tests/rag/ingestion/test_robots.py` (`:323`, `:339`, `:353`, `:368`), which are rows 8 and 9.
- The pinned boundary test passes unmodified; flipping the predicate to exclusive makes it fail, which is the mutation check recorded in the plan's Tests.
- The file is 2598 B, far below the 32768 B module-size gate.

## Security considerations
- N/A: no policy decision changes; only where the depth rule is stated.

## Rollback considerations
- N/A: revert the commit; the predicate has no external consumer beyond the orchestrator row.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_retry_boundary.py -q` after the change: green, with the added predicate cases and the existing boundary test.
- uv run pytest tests/rag/ingestion -q at or above the recorded ingestion count, 514 passed in this cycle.
- Full sequence per `rules/toolchain.md`: ruff on the changed file, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (730 source files measured at HEAD), `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept, `uv run python tools/check_docstrings.py` stays at 255 grandfathered entries, `uv run bandit -r scripts/ -c pyproject.toml` clean on this file.

## Completion criteria
- One comparison of depth against the bound remains in `scripts/rag/ingestion`, inside this file, called from the enqueue path and the refetch path (AC-1); the depth argument is required; the comment names this file the enforcement point; the recorded baseline stays green.

## Out of Scope
- The dequeue clause and the second copy of the value (row 2); the validator call (row 3); the predicate test cases (row 7); the join change crawlrev010 performs in `should_enqueue_link`; the import block crawlrev005 moves.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the predicate, make the depth argument required, call the predicate at the guard, add the comment | Completed | — | — | Verification findings: constructor/guard cites (:36, :41, :53, :61, :63-80) match HEAD; docstring baseline cite :215 is now :214; test_crawler_integration cites :504/:522/:539/:556 are :541/:559/:576/:593; the pinned integration test cite :936 is :1027. The predicate is called with depth + 1 at the enqueue guard so REQ-003 holds: at depth equal to the bound the guard must still return, the predicate itself stays inclusive as row 7 pins. Mutation check run in this cycle before implementation: flipping the raw comparison to exclusive fails test_enqueue_links_respects_max_depth, reverted. Applied: required keyword-only max_depth, depth_within_bound with the inclusive docstring, guard calls the predicate, enforcement-point comment names the validation guarantee at the guard. Module green: 10 passed |
| 2 | Add or update tests per Validation plan (row 7 predicate cases) | Completed | 20261217-130000 | 20261217-134500 | Predicate cases landed in this cycle through row 7 in seq order; module 13 passed. Recorded count 514 is 523 at HEAD and 530 after the batch's test additions |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Sequence run at end of batch: mypy 728 source files clean, lint-imports 10 contracts kept, check_docstrings 251 grandfathered with no new violation, bandit clean on this file, check_module_size and check_test_taxonomy no findings, full filtered suite 19886 passed 1 skipped, diff-cover 100 percent on this file. Recorded docstring count 255 is 251 at HEAD, below the recorded number and gate green regardless |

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
- **Requirement ID**: `REQ-001` (single owner, one predicate), `REQ-004` (required depth argument)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`
