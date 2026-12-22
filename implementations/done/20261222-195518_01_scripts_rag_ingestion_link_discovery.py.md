## Goal
- Add the `validate_url` scheme gate to `should_enqueue_link` after the single join, so non-http(s) hrefs (`javascript:`, `mailto:`, `data:`) are filtered under both `skip_external` settings and never consume queue slots, the scheduling budget, or produce a misleading "non-public destination" log at fetch time (REQ-001, REQ-002).

## Scope
**Release unit**: N/A: no release unit — Phase 1 and Phase 2 land in one validated change (Plan Release units).

## Assumptions
- Evidence freshness judgment: `check_evidence_freshness.py` exit 1 lists only the two archived issues (moved to `issues/done/` in commit 9e1443f38); all code/config evidence rows are `unchanged` at revision ce4c9bee2aba, and the `unchecked` citations were manually verified: `scripts/rag/ingestion/link_discovery.py:75-92` (no scheme check in `should_enqueue_link`), `tests/rag/ingestion/test_crawler_integration.py:524-591` (`TestLinkFiltering` drives `should_enqueue_link` directly), `config/crawler.toml:74` and `/opt/llm/config/crawler.toml:74` (both `skip_external = true`), `scripts/rag/utils.py:185-188` and `scripts/rag/ingestion/crawler_utils.py:25` (`validate_url` import binding).
- UNK-01 (non-blocking): the open ingestrev001 Plan touches orchestrator counters, not `link_discovery.py` or `should_enqueue_link`; this document proceeds with the Plan's recommended route and needs no owner decision.
- Latency note (resolved in the Plan): both repo and deployed `crawler.toml` set `skip_external = true`, so the pseudo-scheme enqueue defect is latent until a flag flip; the gate closes it for both settings.
- Cross-plan overlap judgment (`tests/rag/ingestion/test_crawler_integration.py` shared with the ingestrev001 and crawlrev002 Frozen Plans): compatible; this document's companion edits `TestLinkFiltering` (`:524`), crawlrev002 added a new test class for freshness re-lookup, ingestrev001 targets budget-counter tests — no shared class or test function.

## Design decisions
- Gate on the shared helper `validate_url` (`scripts/rag/utils.py:185-188`: http/https scheme plus non-empty netloc), consumed unmodified per the Plan's shared-helper route; import it through `rag.ingestion.crawler_utils` (`scripts/rag/ingestion/crawler_utils.py:25` already binds the name), matching `link_discovery.py`'s existing single import line for `normalize_url`/`same_origin` — no new cross-layer import edge.
- Do NOT use the crawler_utils URL validator that accepts `file://` (`scripts/rag/ingestion/crawler_utils.py:67` docstring contrast): link discovery feeds the HTTP fetch path only, so http(s)-only validation is the correct predicate.
- Silent filter (return None) matching the existing nofollow/external/robots filters; no new log line — the Plan's point is that these links stop reaching the fetch-side refusal log.

## Alternatives considered
- Fetch-side-only rejection (today's `non-public destination` path): rejected in the Plan — it burns a queue slot, a scheduling point, and logs a misleading reason for malformed links. No further alternative applies to this row.

## Implementation
### Target file
`scripts/rag/ingestion/link_discovery.py`

### Procedure
- Extend the existing import line to `from rag.ingestion.crawler_utils import normalize_url, same_origin, validate_url`.
- In `should_enqueue_link`, immediately after `next_url = normalize_url(urljoin(current_url, str(href)))` (`:78`), add `if not validate_url(next_url): return None` — before the nofollow, origin, and robots filters, so a pseudo-scheme exits at the gate under both `skip_external` settings (REQ-002).

### Method
- One shared join already feeds both the decision and the enqueued value (docstring at `:71-73`); gating on the joined `next_url` keeps decision and value identical and puts scheme validation ahead of the costlier robots check.
- Relative hrefs join to the current page's http(s) origin and pass unchanged; only joined URLs with a non-http(s) scheme or empty netloc are dropped.

### Details
- Keep the function's None-means-filtered contract; no signature, docstring-visible behavior changes beyond the added filter (optionally one clause in the docstring naming the scheme filter alongside the existing rules).

### Companion test files
- `tests/rag/ingestion/test_crawler_integration.py`
  - Procedure: in `TestLinkFiltering` (`:524`), add per-pseudo-scheme exclusion tests — `javascript:alert(1)`, `mailto:x@example.com`, `data:text/html,x` hrefs each return None from `should_enqueue_link` under both `skip_external=True` and `skip_external=False` instances (Plan REQ-003); keep the existing http/https pins (nofollow, same-origin inclusion, cross-origin exclusion) unmodified.
  - Validation: `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_robots.py -q` (Plan Phase 2 keeps `test_robots.py` green).

## Compatibility considerations
- `should_enqueue_link` already returns None for filtered links; callers treat None as "do not enqueue", so no call-site change in `crawler.py`/`orchestrator.py` is needed.
- The doc's link-handling wording (Plan Phase 3 confirmation item): `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` link-handling text is a confirmation, not a target row — verify it stays accurate against the gate; edit only if the docs-consistency gate reports drift (this Plan has no doc target row).

## Security considerations
- Scheme filtering at discovery narrows what the fetch address policy must defend against, but the fetch-side refusals stay unchanged as defense-in-depth (Plan Out-of-Scope).

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_robots.py -q` (Plan Phase 2/3 targeted pair): pseudo-scheme cases return None under both settings; existing pins green.
- `uv run python tools/run_validation_gates.py`, then the `rules/toolchain.md` section 7 sequence (`pytest -n logical --cov=scripts`, `coverage xml`, `diff-cover --fail-under=90`).

## Completion criteria
- `javascript:`/`mailto:`/`data:` hrefs never enqueue under either `skip_external` setting (AC naming REQ-001/REQ-002/REQ-003 in the Plan's Requirement Traceability); existing link-filter and robots tests stay green; the doc's link-handling wording verified accurate.

## Out of Scope
- `validate_url` behavior itself (ingestrev004 work, consumed unmodified); relative-URL joining edge cases beyond scheme filtering; robots handling; `visited`/budget counter semantics (ingestrev001 Plan); fetch-side host refusals.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `validate_url` gate after the join in `should_enqueue_link` | Completed | — | 20261222-224500 | Changed files: scripts/rag/ingestion/link_discovery.py; all procedure claims verified against current source (no scheme check in should_enqueue_link, join at :78, validate_url bound in crawler_utils :25); issue archived path recorded scheme gate added after the single join (validate_url already bound via crawler_utils, no new import needed); docstring line extended to name scheme among the enqueue filters |
| 2 | Add the companion pseudo-scheme tests per Companion test files | Completed | — | 20261222-224700 | three per-pseudo-scheme tests added to TestLinkFiltering (javascript:, mailto:, data:) each run under both skip_external settings; existing http pins unchanged; targeted pair plus robots file 70 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | 20261222-230250 | fast gates Pass, diff-cover Pass (--fail-under 90); full filtered suite Pass on the rerun (first run had one audit_store capacity-state test fail, 6/6 standalone passes, judged flaky under -n logical plus random order and unrelated to this change); Phase 3 doc confirmation: no link-handling sentence conflicts with the new gate, no doc edit needed; mutation check for the gate removal was caught by the three new tests |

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
- **Requirement ID**: `REQ-001` (scheme gate after the single join), `REQ-002` (applied under both `skip_external` settings), `REQ-003` (per-pseudo-scheme tests, companion)
- **Source issue**: `issues/done/20261221-045557_crawlrev003_link-scheme-gate.md` (archived after generation; content identical to the cited revision)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/done/20261222-185927_crawlrev003_link-scheme-gate.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-195518
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`, `tests/rag/ingestion/test_crawler_integration.py`
