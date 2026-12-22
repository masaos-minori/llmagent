# Delete the dead max-body-bytes default and its rollback claim

## Priority
Low

## Summary

`_DEFAULT_MAX_BODY_BYTES` in `http_fetcher.py` has no consumers, and its comment claims "the default keeps the rollback path (an old config file) running" — no longer true, because `crawler.py` `_REQUIRED_KEYS` makes `max_body_bytes` mandatory and a config without the key raises at the parse point before any default could apply.

## Background

`rg "_DEFAULT_MAX_BODY_BYTES"` returns only the definition site in `scripts/rag/ingestion/http_fetcher.py`. `scripts/rag/ingestion/crawler.py` lists `max_body_bytes` in `_REQUIRED_KEYS` and reads it as `int(cfg["max_body_bytes"])`, so the required-key contract (crawlrev003 landed) leaves no path where the constant is consulted. The comment beside the constant states the opposite contract.

## Problem

A dead constant plus an actively false comment: the next config change could assume old configs still load through the default.

## Reason for Change

Crawlrev003's required-vs-optional split made the default unreachable; the leftover constant and comment are its residue, and the repository tracks stale claim text as its own failure mode.

## Implementation Intent

Delete the constant and its comment; if any documented rollback story for old config files is still intended, restate the comment to the actual contract (required key, refusal at parse time) and point to where that refusal surfaces.

## Target Files or Areas

- `scripts/rag/ingestion/http_fetcher.py` (`_DEFAULT_MAX_BODY_BYTES`)
- `scripts/rag/ingestion/crawler.py` (`_REQUIRED_KEYS`, reference)

## Required Changes

- `rg "_DEFAULT_MAX_BODY_BYTES"` returns nothing, or the surviving comment states the true contract.

## Constraints

- `max_body_bytes` stays required (crawlrev003 landed).
- No behavior change: the constant is already unreferenced.

## Acceptance Criteria

- No dead default or false rollback comment remains in `http_fetcher.py`.

## Testing Expectations

None beyond lint and the existing config-validation tests. No pytest run needed.

## Documentation Impact

None expected; `rag_05_01` already documents `max_body_bytes` as required (confirm no "default" wording survives).

## Out of Scope

`issues/20261221-045558_crawlrev004_post-download-body-cap.md` owns how the bound is enforced; this issue only removes the dead default.

## Dependencies

- `issues/done/20261214-221003_crawlrev003_crawler-config-parse-duplication.md` (landed) — the required-key split that made the constant dead.

## Unresolved Questions

- None.

## AI Implementation Instruction

Single-constant deletion; one comment adjustment at most.

## Traceability

- **Workflow phase**: `python-code-review` (issue filing per `issue-creator`)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261221-045600
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
