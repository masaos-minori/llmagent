## Goal
- State the visited depth range in the units the code uses, name the single owner, and record that the constructor rejects an out-of-range value (REQ-007).

## Scope
**Release unit**: N/A: the plan declares no release unit

## Assumptions
- The inclusive reading is the one the code and the pinned tests implement, so the documentation is brought to the code's units rather than the code moved to the doc's (plan Assumptions, UNK-02 recommendation taken, not owner-confirmed).
- Cross-plan overlaps on this page are compatible (plan Assumptions): crawlrev001 edits the Redirect Handling and Robots.txt Policy bullets, crawlrev006 adds one clause to the Conditional GET bullet, crawlrev010 renames the constant named in the robots bullet, crawlrev011 keeps the Language Detection wording, crawlrev013 edits the request-boundary sentence; this row edits the depth-range sentence, the depth configuration paragraph, and the validation paragraph. Recorded line numbers shift once those plans land, so regions are re-located by content.
- `docs/00_index.md` names this page for crawler changes, so the edit is in scope for the documentation gate.

## Design decisions
- The page states `0..max_depth` inclusive instead of "up to `max_depth` levels", which currently understates the visited depth by one at `:35`.
- The validation paragraph at `:70-76` is extended from presence-only to presence-and-range, matching what row 3 executes.

## Alternatives considered
- Leaving the phrasing and adding only the owner name; rejected, AC-5 requires the same range stated in the page and in `orchestrator.py`'s docstring, which is row 2's change.

## Implementation
### Target file
`docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Procedure
- Rewrite the sentence at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:35` to state depths `0..max_depth` inclusive.
- Name `scripts/rag/ingestion/link_discovery.py` as the owner of the bound in the configuration-parameters section (`:39-46`), where the enqueue filter is already named at `:65`.
- Extend the validation section (`:70-76`) to record that the constructor also rejects an out-of-range value naming the key.

### Method
- The not-modified rule at `:89` stays as written; it is consistent with the inclusive reading.

### Details
- No other claim on this page changes; the redirect, robots, language, and request-boundary sentences belong to the sibling plans.

## Compatibility considerations
- The page must still agree with `orchestrator.py`'s `crawl_site` docstring, which row 2 corrects; AC-5 compares the two.
- No document states the exclusive reading after this change (AC-5).

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` after `git add -N` on this file, per `rules/tool-gates.md`; the documentation checkers named by `docs/00_index.md` apply to this page.
- Read-back against `scripts/rag/ingestion/link_discovery.py` and `scripts/rag/ingestion/orchestrator.py` (AC-5, AC-6).

## Completion criteria
- The page states the range the code implements, names the owner, records the rejected value, and agrees with the docstring row 2 writes.

## Out of Scope
- The Redirect Handling, Robots.txt Policy, Language Detection, and request-boundary sentences other plans own; `config/crawler.toml`, which stays unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the depth-range sentence, name the owner, extend the validation paragraph | Completed | — | — | Verification findings: the sentence cite :35 is the class-overview sentence at :35, the configuration-parameters section cite :39-46 is :37-49 at HEAD, the validation section cite :70-76 is :73-80; the sibling-plan regions named in Assumptions are still present and were not touched. Applied: the range is stated as depths 0..max_depth inclusive, the owner is named with the inclusive reading the predicate docstring states, and the validation paragraph records that the constructor also rejects an out-of-range value naming the key, with the missing-key part first |
| 2 | Read back the page against the code and run the documentation gates (`rules/tool-gates.md`) | Completed | — | — | Read back against the code: the page's range matches the crawl_site docstring row 2 wrote and the predicate docstring row 1 wrote, so AC-5 holds and no document states the exclusive reading. Gates pass: docs quality, content policy, frontmatter, metadata field policy, Japanese check, stale references. The Not-modified rule sentence is unchanged and remains consistent with the inclusive reading |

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
- **Requirement ID**: `REQ-007` (documentation states the range, the owner, and the rejected value)
- **Source issue**: issues/done/20261214-221004_crawlrev004_max-depth-bound-owners.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-010030_crawlrev004_max-depth-bound-owners.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-220218
- **Related target files**: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`
