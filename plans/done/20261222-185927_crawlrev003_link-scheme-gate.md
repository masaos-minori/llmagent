# crawlrev003: Gate link discovery to http and https schemes

## Goal
- Reject non-http(s) scheme hrefs (`javascript:`, `mailto:`, `data:`) at link discovery so they never consume queue slots or the scheduling budget and never reach `fetch_html` to produce a misleading "non-public destination" log line.

## Priority
Medium

## Scope
- **In-Scope**: the scheme gate in `should_enqueue_link` applied to the joined URL under both `skip_external` settings; the per-pseudo-scheme tests; the confirmation that the doc's link-handling wording stays accurate.
- **Out-of-Scope**: `validate_url`'s own behavior (settled by the ingestrev004 work — the shared-helper route consumes it unmodified); relative-URL joining edge cases beyond scheme filtering; robots handling; the visited/budget counter semantics (open ingestrev001 issue); the fetch-side host refusals (unchanged defense-in-depth).
- **Dependencies**: ragrev012 (landed) — the fetch-side refusal this Plan moves earlier for malformed links; no ordering need.
  - **Depends on**: none — no open Plan or Issue changes a file or contract this Plan's target rows depend on (adjacent open ingestrev001 touches the orchestrator counters, not `link_discovery.py`).

## Background
Verified at current source (`ce4c9bee2`):
- `scripts/rag/ingestion/link_discovery.py` `should_enqueue_link` returns `normalize_url(urljoin(current_url, str(href)))` after the nofollow, skip-external, and robots filters, with no scheme test (`:75-92`, checked in Step 2).
- Reproduction with the real `LinkDiscovery` (script `/tmp/opencode/repro_crawlrev003.py`): `skip_external=False` enqueues `javascript:void(0)`, `mailto:a@b.com`, `data:text/html,x` alongside the http links; `skip_external=True` filters the pseudo-schemes only incidentally, via `same_origin`'s scheme mismatch (`crawler_utils.py:186-187`, checked in Step 2/3).
- `scripts/rag/ingestion/orchestrator.py` `_drain_queue_to_tasks` records `session.visited.add(url)` and charges the scheduling bound before any fetch (`:210-219`), and `scripts/rag/ingestion/http_fetcher.py` `fetch_html` rejects the pseudo-URL later at the `host is None` check with "refused destination: ... (non-public destination)" (`:124-130`) — confirming the budget/log waste the Issue describes (checked in Step 2).
- `scripts/rag/utils.py` `validate_url` returns True only for `scheme in ("http", "https")` with a non-empty netloc (`:185-188`) and already imports into the ingestion layer: `crawler_utils.py:25` imports it and calls it at `:345` (checked in Step 3).
- Operational read resolving the Issue's `Needs confirmation`: both `config/crawler.toml:74` and the deployed `/opt/llm/config/crawler.toml:74` set `skip_external = true`, so today's real-world exposure is latent (the flag flip would expose it); Priority stays Medium (checked in Step 3).
- Adversarial check on the doc: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` link-handling wording (`:41-58`) describes depth, `skip_nofollow`, and robots rules and nowhere claims pseudo-scheme enqueues, so it stays accurate unmodified (checked in Step 3).

## Problem
With `skip_external = false`, crawls waste queue and budget slots on unfetchable pseudo-URLs and log "non-public destination" entries that look like network-policy refusals but are malformed links.

## Reason for Change
Rejecting at discovery keeps budget accounting and logs honest without changing any fetch decision, aligning discovery with the fetch-side scheme/host refusal policy (ragrev012).

## Implementation Intent
Filter to the http/https schemes inside `should_enqueue_link` via `scripts/rag/utils.py` `validate_url` applied to the joined URL, keeping the single-join invariant the docstring states and `skip_external` semantics unchanged.

## Requirements
- `REQ-001`: `should_enqueue_link` returns None for any href whose joined, normalized URL fails the accepted-scheme test; `javascript:`, `mailto:`, and `data:` hrefs never enter the queue under either `skip_external` setting.
- `REQ-002`: The gate reuses `scripts/rag/utils.py` `validate_url` unmodified (shared-helper route); the single-join invariant (decision and enqueued value from the same `urljoin` computation, per the docstring) is preserved; `skip_external` semantics are unchanged.
- `REQ-003`: Tests pin each pseudo-scheme's exclusion under both `skip_external` settings, and the existing `should_enqueue_link` behavior pins stay green.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | Modify | Add the `validate_url` scheme gate to `should_enqueue_link` after the single join | REQ-001, REQ-002 | no scheme test in `should_enqueue_link` (`:75-92`); pseudo-schemes enqueued with `skip_external=False` (repro in Step 2) | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Add per-pseudo-scheme exclusion tests to `TestLinkFiltering` | REQ-003 | `TestLinkFiltering` at `:524-591` already drives `should_enqueue_link` directly (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/utils.py` | `validate_url` is the accepted-scheme contract this Plan consumes without modifying (out-of-scope per the Issue's Constraints) | `scripts/rag/ingestion/link_discovery.py` / REQ-002 |
| `scripts/rag/ingestion/crawler_utils.py` | `normalize_url` and `same_origin` stay in place; `same_origin` today filters pseudo-schemes only incidentally and `validate_url` is already imported here (`:25`), proving the import route | `scripts/rag/ingestion/link_discovery.py` / REQ-001 |
| `scripts/rag/ingestion/orchestrator.py` | `_drain_queue_to_tasks` visited/budget accounting stays unchanged; pseudo-URLs simply stop arriving | `scripts/rag/ingestion/link_discovery.py` / REQ-001 |
| `tests/rag/ingestion/test_robots.py` | Calls `should_enqueue_link` at `:328-361`; its robots pins must stay green | `scripts/rag/ingestion/link_discovery.py` / REQ-003 |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Link-handling wording (`:41-58`) confirmed accurate unmodified (Issue's Documentation Impact) | — |

## Acceptance Criteria
- `AC-1`: The reproduction HTML yields only http/https queue entries under both `skip_external` settings (REQ-001).
- `AC-2`: One added test per pseudo-scheme pins its exclusion; the existing `TestLinkFiltering` cases and `tests/rag/ingestion/test_robots.py` `should_enqueue_link` pins stay green (REQ-003).
- `AC-3`: The gate consumes `validate_url` unmodified, sits after the single join so decision and enqueued value come from the same computation, and the existing cross-origin `skip_external` pins stay green (REQ-002).

## Tests
- `REQ-003`: targeted pytest on `tests/rag/ingestion/test_crawler_integration.py` and `tests/rag/ingestion/test_robots.py`; no full-suite run beyond the validation gates' coverage pass. New tests in `TestLinkFiltering` drive `should_enqueue_link` with `javascript:void(0)`, `mailto:a@b.com`, and `data:text/html,x` hrefs at `skip_external` False and True and assert None for each, plus one assertion that an http href and a relative href still enqueue unchanged under both settings.
- Regression pins: the nofollow and cross-origin `TestLinkFiltering` cases and the `test_robots.py` enqueue-decision cases keep their current assertions; the gate must not change http(s) filtering.

## Documentation Impact
None expected: the confirmation the Issue asks for was performed in Step 3 — `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` `:41-58` describes depth, `skip_nofollow`, and robots rules and contains no claim contradicted by the gate, so no doc row is targeted; the docs-consistency gate covers any residual claim drift.

## Assumptions
- The Step 8b overlap report flags `tests/rag/ingestion/test_crawler_integration.py` as shared with the crawlrev002 Plan; judged compatible: that Plan adds a two-run redirect 304 case beside `TestNotModifiedLinkDiscovery`, this Plan adds pseudo-scheme filter cases to `TestLinkFiltering` — different test classes, no shared fixture or assertion.
- The gate is placed after the `urljoin` + `normalize_url` computation and before the nofollow, skip-external, and robots filters, so a malformed URL never reaches the robots cache and the single-join invariant holds.
- `validate_url`'s netloc requirement additionally rejects joined degenerate URLs like `http://` (empty netloc) at discovery; this matches the `fetch_html` `host is None` refusal (`:126`) and is treated as intended alignment, not scope creep.
- The fetch-side host/robots refusals stay in place as defense-in-depth (redirect hop targets and any non-queue entry path are not this Plan's scope).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Adjacent open dependency ingestrev001 (redirect budget counters) | Its issue stays open in `issues/` | No file or contract this Plan targets depends on it; `issues/20261221-043850_ingestrev001_redirect-budget-inflation.md` | False |

Resolved during planning: the Issue's `Needs confirmation` on deployed `skip_external` exposure — both repo and deployed `crawler.toml` set `skip_external = true` (evidence in Background), so the defect is latent until a flag flip; Priority stays Medium.

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | Modify | Low: one filter added inside `should_enqueue_link`; its only production caller is `enqueue_links` in the same module | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low: added test cases only | 7 | High (100% single author) | not applicable (rsynced) |

## Design
Path A classification (2 target rows, no interface-signature or schema change). Direct-verification inspection:
- Route decision (Issue's open choice, resolved per its AI Implementation Instruction and the shared-helper evidence): gate via `scripts/rag/utils.py` `validate_url` inside `should_enqueue_link`. Alternative — an explicit scheme set local to link discovery — rejected: `validate_url` already encodes the accepted-scheme contract, is already imported and called in the same package (`crawler_utils.py:25`, `:345`), and a second scheme set would duplicate the contract the ingestrev004 work settled. Import-layer check: `rag.ingestion → rag.utils` imports are existing practice and the `.importlinter` contracts (rag must not import agent/mcp_servers; no rule against intra-rag imports) are unaffected; `uv run lint-imports` was green at Step 5 of crawlrev002 (`ce4c9bee2`, 10 kept / 0 broken) and this Plan adds no cross-layer import.
- Behavior delta at `skip_external=True`: pseudo-schemes are filtered today only incidentally via `same_origin`'s scheme mismatch (verified by repro in Step 2); the explicit gate pins the reason and additionally covers `skip_external=False`. `skip_external` semantics for http/https links are untouched.
- Predictable fallout check (Step 3): `link_discovery.py` is 3124 B (far below the 32768 B gate); no test asserts a pseudo-scheme enqueues (`rg` for `javascript|mailto|data:` over `tests/` matches none); `should_enqueue_link` callers are its own `enqueue_links` (`:62`), `tests/rag/ingestion/test_robots.py`, and `TestLinkFiltering` — all keep green pins; `registry/manifests/invariant_coverage.yaml` has no link-discovery rows — not affected.
- Validation quality baseline (recorded at `ce4c9bee2` with the crawlrev001 cycle): full parallel suite with the section 7 marker filter and `--cov=scripts` — 20326 passed, 1 skipped; coverage TOTAL 97%; `diff-cover coverage.xml --compare-branch=master` reports no changed lines on the clean tree. The `--fail-under=90` gate applies to the implementation diff.

## Implementation steps
1. **Phase 1: Core Logic**
   - [ ] Add the `validate_url` scheme gate after the single join in `should_enqueue_link` in `scripts/rag/ingestion/link_discovery.py` (REQ-001, REQ-002; `scripts/rag/ingestion/link_discovery.py`)
2. **Phase 2: Regression Test**
   - [ ] Add per-pseudo-scheme exclusion tests (both `skip_external` settings) plus unchanged-http pins to `TestLinkFiltering` in `tests/rag/ingestion/test_crawler_integration.py` and keep `tests/rag/ingestion/test_robots.py` green (REQ-003; `tests/rag/ingestion/test_crawler_integration.py`)
3. **Phase 3: Verification**
   - [ ] Run the targeted pytest pair, then `uv run python tools/run_validation_gates.py` and the `rules/toolchain.md` section 7 diff-cover sequence; deploy check: no `deploy.sh` change needed (the changed `scripts/` file is rsynced); confirm the doc's link-handling wording still matches behavior (REQ-001-REQ-003; `scripts/rag/ingestion/link_discovery.py`, `tests/rag/ingestion/test_crawler_integration.py`)

### Release units
N/A: no release unit — Phase 1 and Phase 2 land in one validated change and Phase 1 alone passes validation.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/link_discovery.py` | Unit through `should_enqueue_link` and repro script | `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_robots.py -q` | New pseudo-scheme tests pass (AC-1, AC-2); existing `TestLinkFiltering` and robots pins green (AC-3) |
| All changed files | Static gates and diff coverage | `uv run python tools/run_validation_gates.py`, then `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | ruff/mypy clean; docs consistency clean for the RAG domain; diff-cover at least 90% on changed `scripts/` lines (baseline 97% TOTAL recorded in Design) |

## Risks
- **Risk**: the gate filters a URL some caller expected enqueued (e.g. an operator relying on pseudo-URLs reaching fetch logs) → **Mitigation**: the fetch-side refusal already discards these URLs with a misleading log; the gate only moves the decision earlier and both `skip_external` settings are pinned by tests; repo and deployed configs currently set `skip_external = true`, so no current config behavior changes at all.
- **Risk**: `validate_url` is shared with other consumers and a future change there could silently alter discovery filtering → **Mitigation**: the Issue pins `validate_url`'s behavior out-of-scope (settled by ingestrev004) and the new tests pin discovery-side outcomes directly, so a contract change would surface as a test failure.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: `should_enqueue_link` scheme gate | Completed | — | 20261222-230311 |  |
| 2 | Phase 2: per-pseudo-scheme tests | Completed | — | 20261222-230311 |  |
| 3 | Phase 3: targeted pytest and gates | Completed | — | 20261222-230311 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-195518_01_scripts_rag_ingestion_link_discovery.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-045557_crawlrev003_link-scheme-gate.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-185927
- **Evidence revision**: ce4c9bee2aba9ebf9eef5b2d75835f809f6ff2b7
- **Related target files**: `scripts/rag/ingestion/link_discovery.py`, `tests/rag/ingestion/test_crawler_integration.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; no scheme test verified at `scripts/rag/ingestion/link_discovery.py:75-92` and pseudo-scheme enqueue confirmed by repro in Step 2 | `scripts/rag/ingestion/link_discovery.py` | 1, 3 | AC-1 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-002 | Constraints + AI Implementation Instruction; `validate_url` verified at `scripts/rag/utils.py:185-188` and its existing ingestion import at `scripts/rag/ingestion/crawler_utils.py:25` `:345` (checked in Step 3) | `scripts/rag/ingestion/link_discovery.py` | 1, 3 | AC-3 | `tests/rag/ingestion/test_crawler_integration.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes + Testing Expectations; harness verified at `tests/rag/ingestion/test_crawler_integration.py:524-591` (checked in Step 3) | `tests/rag/ingestion/test_crawler_integration.py` | 2, 3 | AC-2 | `tests/rag/ingestion/test_crawler_integration.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-195518 -->
