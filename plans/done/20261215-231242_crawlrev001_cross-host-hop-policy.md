## Goal
- Make one function decide which redirect hops the crawler may follow, apply the `skip_external` rule to hops as well as to links, make the robots check on a hop read a loaded parser instead of an empty cache, and pin that rule with tests and documentation that agree with the code.

## Priority
High

## Scope
- **In-Scope**:
  - The hop decision point in `scripts/rag/ingestion/http_fetcher.py`: apply the origin rule to every hop when `skip_external` is true, and name the refused rule in the refusal reason.
  - `skip_external` as an input to the fetch path (read once in `HttpFetcher.__init__` from the config dict), so links and hops use the same flag.
  - Non-vacuous robots coverage for a hop whose host differs from the origin host: load that host's parser before `is_allowed` is consulted.
  - Tests that pin the chosen outcome (refused under `skip_external = true`, followed under `skip_external = false` with the hop host's parser loaded).
  - The `skip_external` comment in `config/crawler.toml` and the two documentation statements that currently contradict the code.
- **Out-of-Scope**:
  - Consolidating `_REDIRECT_STATUS`, the hop-count constants, and the hop-URL normalization spellings (issue `crawlrev010`).
  - Giving `RobotsCache` the configured allowlist; the empty default is a recorded design decision.
  - Removing the `RobotsCache.fetch_host` alias for `ensure_host` (the landed ragrev014 decision).
  - Robots enforcement at enqueue time in `scripts/rag/ingestion/link_discovery.py` (this Plan covers the request-time path only).
  - Changing `crawler_utils.resolve_and_classify`, `pinned_url`, or the `_request_with_retry` retry semantics.
  - Changing `_MAX_REDIRECT_HOPS` or the hop-loop bound behavior.
- **Dependencies**: Should land before `crawlrev010` (hop constants normalization and duplication), whose consolidation of the two hop loops is only safe once the allowed hop set is decided, and before `crawlrev009` (crawl session parameter plumbing), which is affected because this Plan adds inputs to the hop decision point. Both are open issues, not Plans. No dependency on `scripts/db/`, `scripts/shared/`, or `scripts/mcp_servers/`; no schema change.
  - **Depends on**: N/A: none (this Plan is a prerequisite for `crawlrev010` and `crawlrev009`, not a consumer of them)

## Background
The crawler disables automatic redirect following and resolves each hop itself. `skip_external` is a documented safety boundary: `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` lists "cross-origin" among the refused hops, and `docs/21_rag/rag_05_01-configuration-reference.md` records the fail-closed address policy. The code implements the origin rule only on the same-host branch, so the documented boundary is not enforced on the path that actually reaches a different host. `rules/coding.md`-level review treats a documented safety boundary as the intended behavior, so the divergence has to be resolved in one place rather than patched at a call site.

## Problem
- `HttpFetcher._hop_policy` calls `crawler_utils.redirect_allowed` only when the hop target host equals the origin host, so a hop to a different public host is followed even with `skip_external = true`; for that hop only the address policy and the robots test can refuse it.
- `RobotsCache.is_allowed` returns `True` when the host has no cached parser, and nothing loads the hop host's parser on that path, so the robots gate answers allow from an empty cache while appearing to have respected the host's rules.
- The accepted hop page is persisted under its own cross-host URL, so a document enters the store under a host whose `robots.txt` was never fetched and whose origin rule was never tested.
- `skip_external` is read in `scripts/rag/ingestion/crawler.py` and passed only to `LinkDiscovery`, so it never reaches the fetch path: an outbound link to another origin is refused, while a redirect to the same destination is followed.
- Because the documentation and the code disagree, the next change to either is judged against the wrong reference.

## Reason for Change
- This is the only finding in the crawler batch where a documented safety boundary is not implemented; issues `002`-`012` are duplication and dead-code cleanups that do not change behavior.
- The hop policy is already the subject of a landed change (ragrem008, recorded in `scripts/rag/ingestion/http_fetcher.py:103-116` and `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91`), which closed the same-host bypass for the address policy but left the origin comparison reachable only on the same-host branch.
- The decision is a precondition for `crawlrev010`, which consolidates the two hop loops.

## Implementation Intent
- Decide the rule in one function, state it in that function's docstring, and make the tests assert the stated rule.
- Chosen rule (per the owner instruction to proceed with the recommended option): `skip_external` gates hops as well as links. When it is true, every hop must satisfy the origin rule that `redirect_allowed` already expresses; when it is false, the address policy alone decides, as it does today. This keeps the documented behavior as the implemented behavior, and keeps the cross-host-follow capability available through the existing flag rather than through a new key.
- Make the robots gate non-vacuous: for a hop to a host other than the origin host, that host's parser must be loaded before `is_allowed` is consulted. Under the chosen rule with the flag on, the hop host is the origin host, whose parser is already loaded, so the gate stops being vacuous as a consequence of the rule; the loader is added for the flag-off path that can still reach another host.
- Keep the refusal outcome shape unchanged: `FetchFailed()` plus the distinct log, no request to the refused target, nothing persisted, nothing enqueued.
- Alternative kept open in Unknowns: document the flag as links-only and add the hop-host robots coverage (issue Option B). The repository evidence favors the chosen rule; see Design.

## Requirements
- `REQ-001`: The set of hops the crawler follows is decided by one function, `HttpFetcher._hop_policy`, and that function's docstring states the rule the tests assert.
- `REQ-002`: `skip_external` is an input to the fetch path: it is read once in `HttpFetcher.__init__` from the config dict, default `True`, and the hop decision uses it. No new config key is added.
- `REQ-003`: Every hop refusal names the rule that refused it in its reason (`cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, `robots denied`), and the refusal outcome shape (no request, no persist, no enqueue) is unchanged.
- `REQ-004`: The robots gate on a hop is non-vacuous: the hop host's parser is loaded through `RobotsCache.ensure_host` before `is_allowed` is consulted for a hop whose host differs from the origin host.
- `REQ-005`: Tests pin the chosen outcome for a public cross-host hop under `skip_external = true`, and pin the hop-host parser load when `skip_external = false` with robots enforcement on; the existing same-host upgrade characterization test stays green.
- `REQ-006`: `config/crawler.toml`'s `skip_external` comment and the documentation state the flag's real scope, including which host's `robots.txt` is fetched before a hop.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify (test addition, written before the rule exists) | No test hands a public cross-host hop target to a crawl with `skip_external = true`; the chosen outcome must be pinned by a new case and the existing parametrized refusal table extended | `REQ-005` / AC-2 | `test_cross_host_refused_by_origin` (`:106`) proves `redirect_allowed` refuses a different host at the function level, while the parametrized refusal table (`:194-240`) contains only loopback, metadata, RFC1918, named-loopback and same-host-downgrade cases — every one refused by the address policy except the downgrade param, which is refused by the origin rule on the same-host branch (re-verified in the plan-to-implementation-procedure cycle; the two crawler test files are green at HEAD, 47 passed), so no public cross-host param exists; the path-based `respx` routing helper (`:180-192`) is required because the connection is pinned to the judged address; `test_same_host_upgrade_followed_and_persisted_under_final_url` (`:242`) is the characterization guard; `test_robots_denied_hop_persists_nothing` (`:362`) is same-host, so it does not exercise the hop-host load (checked in Step 2) | itself | Verified |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify (re-pin existing assertions) | `test_hop_records_the_judged_address_for_the_request` asserts a cross-host hop is allowed, which is the behavior `REQ-001` changes; the test must state `skip_external = false` to keep testing the address-policy path, and the direct `_hop_policy` call sites must pass the client the hop-host load needs | `REQ-001`, `REQ-004` / AC-2 | `fetch_config` (`:43-51`) has no `skip_external` key, so the default applies; the test at `:398-423` asserts `(allowed, reason) == (True, "")` for `http://other.test/landing` from `http://example.com`; direct call sites at `:176`, `:182`, `:411`, `:418`; `test_cross_host_hop_refused_when_private` (`:223-243`) stays green because private resolution refuses independently of the origin rule (checked in Step 2) | itself | Verified |
| `scripts/rag/ingestion/http_fetcher.py` | Modify (single decision point) | `_hop_policy` applies the origin rule to every hop when the flag is on, names the refused rule in its reason, and loads the hop host's parser before consulting robots; `__init__` gains the flag as a fetch-path input | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` / AC-1, AC-3 | `:252` guards `redirect_allowed` with `url_host == origin_host`; `:266` consults `is_allowed` for the hop URL; `__init__` (`:74-93`) reads every other network-policy input from the config dict and `skip_external` is absent there (checked in Step 3); `scripts/rag/ingestion/crawler.py:92` reads the flag and passes it only to `LinkDiscovery` (`scripts/rag/ingestion/crawler.py:107`) (checked in Step 2); `radon cc` reports `_hop_policy` at C (16) and `fetch_html` at C (16) before any change (checked in Step 5) | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `config/crawler.toml` | Modify (comment only, no key change) | The comment block above `skip_external` must state whether the flag gates redirects as well as links, matching the rule the code implements | `REQ-006` / AC-3 | `skip_external = true` is at `:70` (the Issue's `:76` is stale, corrected in Step 2) and the flag has no comment at all; the neighboring address-policy keys carry policy comments, which is the pattern this row follows | N/A: configuration comment, no test asserts comment text | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify (two policy bullets) | The Redirect Handling bullet states a rule the code does not enforce, and the Robots.txt Policy bullet promises a hop-host fetch that does not happen | `REQ-001`, `REQ-004`, `REQ-006` / AC-3 | Redirect Handling bullet at `:92` and Robots.txt Policy bullet at `:90` verified as quoted in the Issue (checked in Step 2); the Address Policy bullet at `:91` is the fail-closed ADR-level statement that must not be weakened | `tests/rag/ingestion/test_crawler_redirects.py` (test names must read consistently with the doc) | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify (one key clause) | The flag's documented scope must say whether it gates redirects as well as links | `REQ-006` / AC-3 | `skip_external` is documented only as a clause inside the `max_pages` bullet at `:36`, not as its own key row; the empty-allowlist design decision the Issue cites at `:34` is confirmed at `:34` (checked in Step 2) | N/A: documentation only | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | `redirect_allowed` (`:121-138`) is the origin rule the decision point must call, and `resolve_and_classify` (`:171-206`) plus `pinned_url` (`:209-219`) are excluded from change by the Issue's constraints | `REQ-001`, `REQ-003`; `scripts/rag/ingestion/http_fetcher.py` |
| `scripts/rag/ingestion/robots.py` | `ensure_host` (`:65`) and `is_allowed` (`:112-117`) define the load-before-consult contract; `is_allowed` answering `True` from an empty cache is the vacuity being fixed, and the empty default allowlist must not change | `REQ-004` |
| `scripts/rag/ingestion/orchestrator.py` | The origin anchor (`:129-137`), the fetch-time robots guard (`:265-275`), and persist-under-final-URL behavior (`:294-327`) must stay as they are; the change must not add a second origin check here | `REQ-001`, `REQ-004`; AI Implementation Instruction |
| `scripts/rag/ingestion/crawler.py` | Shows that the config dict reaches `HttpFetcher` unchanged (`:102`), which is why `REQ-002` is satisfied inside `HttpFetcher.__init__` rather than by new wiring | `REQ-002` |
| `scripts/rag/ingestion/link_discovery.py` | The existing link-side use of `skip_external` (`:75-77`) is the behavior the flag must keep; its enqueue-time robots filter (`:78-81`) is out of scope | `REQ-002`; Out-of-Scope |
| `tests/rag/ingestion/test_robots.py` | Reference for the robots test style and for the already-covered same-host hop case; no change is required there | `REQ-004` |
| `tests/rag/ingestion/test_crawler_config_validation.py` | Confirms which crawler config keys are required at construction; `skip_external` is optional, so `REQ-002` must not turn it into a required key | `REQ-002` |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Its Crawler section documents failure granularity, not a per-refusal log-class table; the Issue's premise for the new reason string is not supported by that doc (checked in Step 2), so the reason vocabulary follows `refused redirect hop: %s (%s)` in `scripts/rag/ingestion/http_fetcher.py:181` | `REQ-003` |
| `docs/21_rag/rag_05_03-logging.md` | Records the crawler log levels and JSON-lines output; the new reason string must not change the log level or the log-file routing | `REQ-003` |
| `rules/toolchain-extras.md` | The `radon cc -s -n C` report and the 32768 B module-size gate bound how far the decision function may grow | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n "redirect_allowed" scripts/rag/ingestion` shows the call applied to every hop in `_hop_policy` under the flag, and the function's docstring states the rule; the call site and the stated scope agree.
- AC-2 (`REQ-005`): a test follows or refuses a public cross-host hop under the chosen rule and asserts the outcome, and a test asserts the hop host's parser is loaded when robots enforcement is on.
- AC-3 (`REQ-003`, `REQ-006`): each refusal reason names the refused rule, and the two documentation bullets plus the `config/crawler.toml` comment read consistently with the test names.
- AC-4 (`REQ-004`): no hop is judged by `is_allowed` while its host has no cached parser, or the coverage is documented as page-request only and the code contains no robots call for that hop.
- AC-5 (`REQ-002`): `skip_external` appears as a fetch-path input in `HttpFetcher` and the flag's default stays `True`; no crawler required-key set changes.
- AC-6 (constraint): `uv run pytest tests/rag -q` stays green, the new tests fail against the pre-change implementation, and the measured baseline `1050 passed` (verified at HEAD `d7e99d625b023b0a8c60392fed650058afff1efb`) is not reduced.

## Tests
- `REQ-005` (`tests/rag/ingestion/test_crawler_redirects.py`): add a `pytest.param` case for a public cross-host target (start `https://example.com/start`, target `https://other.example/page`, stubbed to a public address) to the parametrized refusal table, asserting `FetchFailed()`, that the hop route was never called, and that nothing was persisted. Add a robots case that seeds `RobotsCache` so the hop host has no parser, forces a cross-host hop with `skip_external = false`, and asserts `ensure_host` ran for the hop host before `is_allowed`. Reuse the existing `stub_dns` fixture and the path-based `respx` routing pattern, because the connection is pinned to the judged address.
- `REQ-001`, `REQ-004` (`tests/rag/ingestion/test_crawler_network_policy.py`): re-pin `test_hop_records_the_judged_address_for_the_request` to `skip_external = false` so it keeps testing the address-policy path, and pass the client to the direct `_hop_policy` call sites that now need it. Keep `test_cross_host_hop_refused_when_private` and the rebinding-guard tests unchanged and green.
- Characterization guard (`REQ-001`): `test_same_host_upgrade_followed_and_persisted_under_final_url` must stay green — the single http-to-https upgrade survives the chosen rule.
- Failure-path and refusal-shape tests (`REQ-003`): assert the refusal reason names the rule for a cross-origin hop, and that a refused hop issues no request, persists nothing, and enqueues nothing.
- Run `uv run pytest tests/rag/ingestion -q`, then `uv run pytest tests/rag -q`; the recorded baseline is `1050 passed` (re-measured in this cycle).

## Documentation Impact
- Required, driven by `REQ-006` (and `REQ-001`, `REQ-004` for the policy wording): the doc named by `docs/00_index.md` "Document References by Task" row `crawler.py changes / API reference` — the crawler pipeline doc, `Implementation Target Files` row 5 — must state the hop rule the code enforces, including which host's `robots.txt` is fetched before a hop, and whether the flag covers redirects.
- Also required by `REQ-006`: the configuration-reference doc named by the same table's `Ingestion pipeline run` row, `Implementation Target Files` row 6, where the flag's key clause must state its real scope.
- No other doc requires updating: `docs/21_rag/rag_05_04-error-handling-reference.md` has no per-refusal log-class table to extend (checked in Step 2), and `docs/21_rag/rag_05_03-logging.md` records only log levels, which do not change.

## Assumptions
- The recommended option is Option A of the Issue's two coherent options, taken on repository evidence: the documentation states cross-origin hops are refused, `skip_external` defaults to `true`, the crawler's stated posture is fail-closed at the request boundary, and the flag-off path preserves cross-host following for operators who need it. This is a judgment recorded per the owner instruction to proceed with the recommended option, not an owner confirmation.
- No configured target in `config/crawler.toml` currently redirects to a host outside its own origin, so the chosen rule is assumed not to change production crawl results. This is not verifiable from the repository (no recorded redirect behavior), and is recorded as Assumption, not evidence.
- `skip_external` stays an optional crawler key with default `True`; the change does not make it a required key, because `tests/rag/ingestion/test_crawler_config_validation.py` shows only the address-policy keys are required at construction.
- The refusal reason vocabulary follows the existing `refused redirect hop: %s (%s)` shape, because no per-refusal log-class table exists in the referenced doc.
- Phase 1's tests are written before the rule exists, so they fail first; this is the intended order, recorded as a release unit.
- Step 8b overlap judgment (compatible): the post-freeze overlap check reports one cross-plan target overlap on `docs/21_rag/rag_05_01-configuration-reference.md`, shared with two already Frozen Plans (piprev007 single-source RRF k and piprev009 sqlite default conflict). Their edits are the RRF key bullet and the validated-integer enumeration, and the SQLite timeout and precedence sentences; this Plan edits the `max_pages` bullet's `skip_external` clause at `:36`. The three designs do not contradict each other on that page, so the finding is judged compatible rather than a dependency, and the recorded line numbers shift once those Plans land, so each region is re-located by content at execution.
- plan-to-implementation-procedure cycle findings (re-verified at HEAD): the source issue has moved to `issues/done/`; the two crawler test files are green (47 passed), so the parametrized-table wording in row 1 was corrected (the downgrade param is refused by the origin rule, not the address policy); the bare `crawler.py` citation in row 3 was resolved to `scripts/rag/ingestion/crawler.py`. The three other cross-plan overlaps naming this Plan (the pipeline doc with crawlrev004/006/010/013, and the two crawler test files with crawlrev003/006/012) are judged compatible: the sibling Plans edit different bullets or different call sites, and this Plan lands first in the recommended order; recorded in the generated procedure documents' Assumptions.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is `skip_external` intended to gate redirect hops, or only discovered links? | No test pins either reading; the Issue reports the code and the doc disagree, and no owner decision is recorded | Recommendation recorded and taken per the owner instruction: the flag gates both paths (Option A). Confirm with the owner before the implementation commit; the commit message must name the option and the test that proves it | False |
| UNK-02 | Is a crawl of a site that redirects to a CDN or documentation host on a different domain an intended use of this crawler? | The repository contains no recorded redirect behavior for the configured targets; `config/crawler.toml`'s targets are same-host today but cannot be verified offline | Recommendation recorded: not a required use under the flag-on default; the flag-off path already provides cross-host following, so no new key is planned. Revisit if the owner confirms cross-domain redirects are required | False |
| UNK-03 | Should a hop host's `robots.txt` be fetched (one extra request per hop host), or is page-request-only coverage deliberate and only the docstring wrong? | No cost decision recorded; the doc already promises the lazy per-host fetch, the code does not perform it for a hop | Recommendation recorded: fetch it, matching the documented promise, for the flag-off path that can reach another host; the flag-on default cannot reach another host, so the gate stops being vacuous without an extra request | False |
| UNK-04 | Which reason string the new refusal should use, given the referenced error-handling doc | Disconfirming finding in this cycle: `docs/21_rag/rag_05_04-error-handling-reference.md` documents no per-refusal log classes for the crawler (checked in Step 2), so the Issue's premise for this question does not hold; `docs/21_rag/rag_05_03-logging.md` records log levels only | Recommendation recorded: `cross-origin hop refused`, following the existing parenthesized reason vocabulary at `scripts/rag/ingestion/http_fetcher.py:181`; no doc row is required for it | False |
| UNK-05 | `crawlrev010` (hop constants normalization and duplication) is still an open issue and consolidates the two hop loops, which requires this Plan's rule first | No plan exists for it yet (`plans/` and `plans/done/` searched in this cycle); the issue remains in `issues/` | Ordering is the reverse of a blocking dependency: this Plan must land first. Recorded as `False` because this Plan does not need it done before implementation | False |
| UNK-06 | `crawlrev009` (crawl session parameter plumbing) is still an open issue and is affected because this Plan adds inputs to the hop decision point | No plan exists for it yet; the issue remains in `issues/` | This Plan should land before it, so the plumbing change sees the final hop-decision signature. Recorded as `False` because this Plan does not need it done first | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/rag/ingestion/test_crawler_redirects.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `config/crawler.toml` | Modify | Low | 2 | High (100% single author) | existing cp line at deploy/deploy.sh:173; no change needed |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

Blast radius basis: `HttpFetcher` has 3 importing consumers (`scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`) and 49 construction candidates across 3 test files; `_hop_policy` has 5 direct test call sites, 2 of which assert the behavior this Plan changes. The test-file row is Medium because one of its assertions must change; the other rows are Low.

## Design
- Single decision point (`REQ-001`): `_hop_policy` remains the only place that decides a hop; no second origin check is added in `fetch_html` or in `scripts/rag/ingestion/orchestrator.py`. The origin rule, the address check, and the robots check are composed there, with the mechanical address resolution and the hop-host parser load in private helpers, because `radon cc` already reports `_hop_policy` at C (16) and adding the origin branch plus the load step to the same function would push it past the reported ceiling (`rules/toolchain-extras.md`). Alternative: keep everything inline in `_hop_policy`; compatibility impact: the complexity report grows and the function becomes the point where three policies are read together, which is what the Issue asks to avoid in practice.
- Flag input (`REQ-002`): `skip_external` is read in `HttpFetcher.__init__` from the config dict, matching `_allowlist` and `_max_body_bytes`, default `True`, and stays optional. Alternative: pass it as a constructor argument from `scripts/rag/ingestion/crawler.py`; compatibility impact: 49 existing test construction sites call `HttpFetcher(config=...)` and would break under a new required argument, while the config-dict read keeps them valid and keeps one wiring point. The consumer scan in this cycle found no other reader of the flag.
- Robots gate (`REQ-004`): the hop decision loads the hop host's parser through `RobotsCache.ensure_host` before `is_allowed`, for a hop whose host differs from the origin host, when enforcement is on. This requires the client at the decision point, so `_hop_policy` gains it; the 5 direct test call sites are affected. Alternative: remove `is_allowed` from the hop path and document the coverage as page-request only; compatibility impact: it contradicts the documented lazy per-host fetch at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` and leaves the flag-off path unpoliced. Cost: one `robots.txt` request per distinct hop host, only on the flag-off path.
- Refusal shape (`REQ-003`): unchanged — `FetchFailed()`, the distinct `refused redirect hop` log, no request to the refused target, nothing persisted, nothing enqueued. Only the reason text names the rule.
- Persisted URL: unchanged. The page is still persisted under its accepted final URL; under the chosen rule the accepted URL can no longer be a cross-origin page under the flag-on default, so the store's origin scope matches the documented policy.
- Validation quality baseline (Step 5, all four tools run): `radon cc` — `http_fetcher.py` C (16) at `fetch_html` and `_hop_policy`, `crawler_utils.py` C (11) at `resolve_and_classify`; `vulture --min-confidence 80` — 9 findings repository-wide, none in the crawler files; `bandit -c pyproject.toml` — 34 high and 8 medium repository-wide, none in the crawler files; `diff-cover` — the current diff has no covered lines, and the per-file line coverage of the Python targets is `http_fetcher.py` 98.8%, which must stay at or above the 90% threshold for newly changed lines (`rules/toolchain.md` section 7).
- Predictable fallout check: module size — `http_fetcher.py` is 14692 B against the 32768 B gate, so no split row is required by size, and the helper split above is bounded by the complexity report; skill size — N/A, no covered instruction file gains text; pinned counts — searched `tests/` for assertions on the crawler key set, the docs tree, and the refusal-reason inventory, no test pins a count (checked in Step 3); tool inventory — N/A, no tool added or removed; generated blocks — N/A, no generated-reference domain is touched. `tools/check_docstrings_baseline.txt` records `rag/ingestion/http_fetcher.py` as missing the docstring separator at its current content, so the helper split must not move the file onto the baseline's other side without re-running that checker.
- Import-layer contract: the change stays inside `rag.ingestion`; `lint-imports` reports 10 contracts kept, 0 broken at HEAD, and no new cross-layer import is introduced, so `.importlinter` needs no change. Operational dependency inspection: N/A — no port, no DB file, no persisted schema, no dependency upgrade is involved.

## Implementation steps
1. **Phase 1: Characterization and failing tests**
   - [ ] Add the public cross-host hop case and the hop-host `ensure_host` assertion to `tests/rag/ingestion/test_crawler_redirects.py` (REQ-005; File Path row 1), and confirm both fail against the current implementation before Phase 2.
   - [ ] Re-pin the cross-host hop assertion in `tests/rag/ingestion/test_crawler_network_policy.py` and pass the client to the direct `_hop_policy` call sites (REQ-001, REQ-004; File Path row 2). Keep the private-resolution and rebinding tests unchanged.
2. **Phase 2: Core logic implementation**
   - [ ] Read `scripts/rag/ingestion/http_fetcher.py:229-268` and `scripts/rag/ingestion/crawler_utils.py:121-138` again before editing, then implement the chosen rule in `scripts/rag/ingestion/http_fetcher.py`: read `skip_external` in `__init__` (REQ-002), apply the origin rule to every hop in `_hop_policy` under the flag (REQ-001), name the refused rule in the reason (REQ-003), and load the hop host's parser before `is_allowed` on the flag-off path (REQ-004); keep the decision function at or below its reported complexity grade by moving the address resolution and the parser load into private helpers. Do not implement a second origin check anywhere else.
3. **Phase 3: Documentation and configuration alignment**
   - [ ] Write the `skip_external` comment in `config/crawler.toml` so it states the flag's real scope (REQ-006; File Path row 4).
   - [ ] Rewrite the Redirect Handling and Robots.txt Policy bullets in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` so they describe the rule the code enforces and which host's `robots.txt` is fetched before a hop (REQ-006; File Path row 5).
   - [ ] State the flag's scope in the key clause of `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-006; File Path row 6).
4. **Phase 4: Deployment & Verification**
   - [ ] Run the validation sequence for the changed `scripts/` Python target: `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run radon cc scripts/rag/ingestion/http_fetcher.py -s`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80`, `uv run bandit -r scripts/ -c pyproject.toml` (all Requirement IDs; File Path row 3).
   - [ ] Run `uv run pytest tests/rag/ingestion -q` then `uv run pytest tests/rag -q` against `scripts/rag/ingestion/http_fetcher.py` and the two test files; the new tests must pass and the pre-change-failing tests must have failed before Phase 2.
   - [ ] Run `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` (REQ-005; File Path row 3).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `config/crawler.toml` comment change (File Path row 4). Prerequisite: the change is committed and pushed first, and deploying is the user's decision (it has an approval gate). `deploy.sh` already copies `config/crawler.toml` at line 173, so no deploy line changes; no service restart is required for a comment-only config change.
   - [ ] Record in the commit message which option was taken and which test proves it (REQ-001; File Path row 3).

### Release units
**Unit**: cross-origin hop policy pin | **Phases**: 1, 2 | **Reason**: Phase 1's tests assert the rule that only exists after Phase 2, so Phase 1 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/http_fetcher.py` | Unit (decision point), integration (crawl_site through `respx` + `stub_dns`) | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q` | New cross-origin case and hop-host load case pass; the same-host upgrade characterization test stays green |
| `scripts/rag/ingestion/http_fetcher.py` | Static analysis and complexity | `uv run radon cc scripts/rag/ingestion/http_fetcher.py -s`, `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/ -c pyproject.toml`, `uv run vulture scripts/ --min-confidence 80` | No new bandit finding in the file, no vulture finding in the file, size below the 32768 B gate, `_hop_policy` not above its reported C grade |
| `tests/rag/ingestion/test_crawler_redirects.py` | Red-first check | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py -q` before Phase 2 | The new case fails against the pre-change implementation |
| `tests/rag/ingestion/test_crawler_network_policy.py` | Regression | `uv run pytest tests/rag/ingestion/test_crawler_network_policy.py -q` | Re-pinned assertion and the rebinding-guard tests pass with the flag stated explicitly |
| `scripts/rag/ingestion/http_fetcher.py` | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Changed lines at or above 90%; baseline recorded in Design (`http_fetcher.py` 98.8%, no covered lines in the current diff) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `config/crawler.toml` | Documentation consistency read-back | `rg -n "cross-origin" docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` and `rg -n "skip_external" config/crawler.toml docs/21_rag/rag_05_01-configuration-reference.md` | Wording matches the test names and the implemented rule |
| `scripts/rag/ingestion/http_fetcher.py` | Full suite | `uv run pytest tests/rag -q` | 1050 passed or more; no reduction against the baseline measured at HEAD `d7e99d625b023b0a8c60392fed650058afff1efb` |

## Risks
- **Risk**: The chosen rule refuses hops that the current code follows, so an existing test that asserts a cross-host hop is allowed fails → **Mitigation**: Phase 1 re-pins that test to `skip_external = false` explicitly, which keeps the address-policy path under test and makes the flag's effect visible in the test itself.
- **Risk**: If a production target site redirects to a different domain, the flag-on default stops ingesting it (UNK-02) → **Mitigation**: the flag-off path keeps the current behavior for that site; the assumption is recorded as unverified, and the owner decision is recorded in Unknowns before the implementation commit.
- **Risk**: `radon cc` already reports `_hop_policy` at C (16); adding the origin branch and the parser load can push it past the reported ceiling → **Mitigation**: measure before editing and keep the decision function thin by moving the address resolution and the parser load into private helpers; the single-decision-point requirement is preserved because the helpers do not decide.
- **Risk**: Adding a hop-host `robots.txt` fetch costs one request per distinct hop host and can slow a crawl → **Mitigation**: it runs only on the flag-off path that can reach another host, and `ensure_host` is idempotent per host, so it costs nothing for a host already loaded.
- **Risk**: `_hop_policy`'s signature change (the client at the decision point) breaks direct test call sites that currently pass no client → **Mitigation**: Phase 1 updates all 5 call sites in the same change; no production caller passes through `fetch_html`, which already holds the client.
- **Risk**: The documentation change could weaken the recorded fail-closed ADR-level statement at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:91` → **Mitigation**: the address policy bullet is not edited; only the Redirect Handling and Robots.txt Policy bullets change, and they must state that a refused hop issues no request.
- **Risk**: `tools/check_docstrings_baseline.txt` records `rag/ingestion/http_fetcher.py` as missing the docstring separator, and a helper split can change what that checker sees → **Mitigation**: run `uv run python tools/check_docstrings_baseline.py` for the changed file in Phase 4 and keep the baseline entry unchanged unless the file's shape actually changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the failing cross-origin hop and hop-host load tests; re-pin the cross-host assertion | Completed | — | 20261217-105729 |  |
| 2 | Implement the single hop decision point and the flag input in `scripts/rag/ingestion/http_fetcher.py` | Completed | — | 20261217-105729 |  |
| 3 | Align `config/crawler.toml` and the two documentation statements with the implemented rule | Completed | — | 20261217-105729 |  |
| 4 | Run the validation sequence, targeted and full pytest, diff-cover, and hand off deploy | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261216-210053_01_tests_rag_ingestion_test_crawler_redirects.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261216-210053_02_tests_rag_ingestion_test_crawler_network_policy.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261216-210053_03_scripts_rag_ingestion_http_fetcher.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261216-210053_04_config_crawler.toml.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261216-210053_05_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261216-210053_06_docs_21_rag_rag_05_01-configuration-reference.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-231242
- **Evidence revision**: d7e99d625b023b0a8c60392fed650058afff1efb
- **Related target files**: `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py`, `scripts/rag/ingestion/http_fetcher.py`, `config/crawler.toml`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/21_rag/rag_05_01-configuration-reference.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes; `redirect_allowed` is called only on the same-host branch at `scripts/rag/ingestion/http_fetcher.py:252` (checked in Step 2) | `tests/rag/ingestion/test_crawler_network_policy.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-004 | Problem; `is_allowed` answers allow for an uncached hop host (`scripts/rag/ingestion/robots.py:112-117`), so the cross-host hop assertion at `tests/rag/ingestion/test_crawler_network_policy.py:398-423` must state the flag and pass the client (checked in Step 2) | `tests/rag/ingestion/test_crawler_network_policy.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes; `_hop_policy` (`scripts/rag/ingestion/http_fetcher.py:229-268`) is the single decision point the issue asks for, and it is the only place that decides a hop (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 2, 4 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-002 | Problem; `skip_external` is read at `scripts/rag/ingestion/crawler.py:92` and passed only to `LinkDiscovery` (`:107`), so it never reaches the fetch path; `HttpFetcher.__init__` (`:74-93`) reads the config dict (checked in Step 3) | `scripts/rag/ingestion/http_fetcher.py` | 2, 4 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes; each refusal reason must name the rule; the reason vocabulary is the parenthesized reason of `refused redirect hop` at `scripts/rag/ingestion/http_fetcher.py:181`, because the referenced log-class table does not exist (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 2, 4 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Derived from confirmed evidence |
| REQ-004 | Problem; nothing loads the hop host's parser before `is_allowed` is consulted for the hop URL (`scripts/rag/ingestion/http_fetcher.py:266`) (checked in Step 2) | `scripts/rag/ingestion/http_fetcher.py` | 2, 4 | AC-1, AC-3 | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; no test hands a public cross-host hop target to a crawl with `skip_external = true`, and the parametrized refusal table (`tests/rag/ingestion/test_crawler_redirects.py:194-240`) contains only address-policy and same-host-downgrade cases (checked in Step 2) | `tests/rag/ingestion/test_crawler_redirects.py` | 1 | AC-2 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; `config/crawler.toml`'s `skip_external` is at `:70` and carries no policy comment, while the neighboring address-policy keys do (the issue's `:76` is stale, corrected in Step 2) | `config/crawler.toml` | 3, 4 | AC-3 | N/A: configuration comment, no test asserts comment text | Explicit in issue |
| REQ-001 | Documentation Impact; the Redirect Handling bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:92` states cross-origin hops are refused while the code follows them (checked in Step 2) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 3 | AC-3 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact; the Robots.txt Policy bullet at `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md:90` promises a lazy `ensure_host()` before another host's first page request, which a hop does not get (checked in Step 2) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 3 | AC-3 | `tests/rag/ingestion/test_crawler_redirects.py` | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; the flag must state whether it covers redirects; the issue asks for this as documentation, not a key change (checked in Step 2) | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 3 | AC-3 | `tests/rag/ingestion/test_crawler_redirects.py` | Explicit in issue |
| REQ-006 | Documentation Impact; `skip_external` appears only as a clause of the `max_pages` bullet at `docs/21_rag/rag_05_01-configuration-reference.md:36`, not as its own key row (checked in Step 2) | `docs/21_rag/rag_05_01-configuration-reference.md` | 3 | AC-3 | N/A: documentation only | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261216-210053 -->
