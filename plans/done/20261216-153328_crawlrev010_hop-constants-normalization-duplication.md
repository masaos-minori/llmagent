## Goal
- Give the crawler's two redirect loops (the page loop in `HttpFetcher`, the `robots.txt` loop in `RobotsCache`) one shared hop vocabulary: one redirect-status set, one hop cap, one target resolver, and one named origin comparison, so a policy change is made in one place and cannot drift.

## Priority
Medium

## Scope
- **In-Scope**:
  - Shared hop vocabulary in `scripts/rag/ingestion/crawler_utils.py`: `REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS` (value 8 unchanged), `resolve_redirect_target(current_url, location)` built from `urljoin` + `urldefrag`, and one `origin_of` spelling helper.
  - `http_fetcher.py` and `robots.py` read the shared vocabulary; their private per-loop constants and the inline `_redirect_target` body are deleted; no `urldefrag` call remains outside `crawler_utils.py`.
  - One origin comparison: `same_host` is the single named comparison; `same_origin` becomes scheme equality plus `same_host`, and `redirect_allowed` and the hop decision point use it for the host part; the two `url_host != origin_host` hostname comparisons in `HttpFetcher._hop_policy` are replaced by `same_host` calls (Step 3a correction: the `fetch_html` pre-loop `origin_host` is a lookup key for the judged-address map, not a comparison, and stays).
  - `LinkDiscovery` computes the join once per anchor: `should_enqueue_link` returns the resolved URL or `None`, and `enqueue_links` enqueues that value.
  - New tests: defrag parity (failing-then-passing on the robots side), hop-cap parity, origin port case; re-pin the `should_enqueue_link` assertions to the value contract.
  - `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: the robots bullet names `_MAX_ROBOTS_HOPS`; it must name the single constant after consolidation.
- **Out-of-Scope**: which hops are allowed or refused and the `skip_external` gating (crawlrev001's decision); hop-cap value change; the two failure outcomes staying distinct (no unification); the robots-cache wiring (crawlrev008); the `max_depth` bound owners (crawlrev004); per-URL hop budget unification across the two loops; the `file://` predicate duplication and artifact-name collision; HTTP client configuration and header constants (crawlrev013).
- **Dependencies**: must land after crawlrev001 (recorded as the `Depends on` bullet below). Pairs with crawlrev008 (same neighborhood in `crawler_utils.py`), no ordering required. No dependency on `scripts/db/`, `scripts/shared/`, `scripts/mcp_servers/`, or config files.
  - **Depends on**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md | phase all | consolidating the hop parts before the allowed-hop set is decided bakes in the wrong rule; the origin test chosen here must match the decision point crawlrev001 established

## Background
The two hop loops carry copies of the same machinery: identical five-status `frozenset` literals, a hop cap of 8 spelled twice with two names, and the robots constant's own comment asserting a coupling the code does not enforce. Target resolution differs: the page loop resolves `join` + `defrag` + trailing-slash strip, which is exactly `normalize_url`'s body written inline; the robots loop resolves `join` only. Two origin comparisons coexist — `same_origin` compares `netloc`, `redirect_allowed` and the hop decision point compare `hostname` — and `same_origin`'s docstring itself says "scheme + hostname", contradicting its own code. Origin string derivation is spelled twice in `orchestrator.py` (normalized start anchor, raw per-URL robots key). `LinkDiscovery` computes the join and normalize twice per anchor: once inside `should_enqueue_link`, once again to build the queue entry.

Step 2 corrections to the Issue's wording:
- The Issue's claim that "the same host can be keyed two different ways" is overstated: `normalize_url` cannot change `scheme` or `netloc`, so the two `orchestrator.py` derivations produce identical origin strings for the same URL; the consolidation here is single-spelling, not a key fix.
- `docs/21_rag/rag_05_04-error-handling-reference.md` does not document hop refusal classes; its Crawler section covers retry handling and the config-validation `ValueError`. The distinct refusal logs are recorded only in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`'s bullets.
- `test_robots.py` imports `_MAX_ROBOTS_HOPS` directly, so the robots-side characterization file cannot stay entirely unmodified: the import line changes, the assertions stay.
- The Issue's `Required Changes` phrase "one constant definition plus its two uses" for the underscored names cannot hold after consolidation; the shared constant is public in `crawler_utils.py` and the two private constants disappear, so the readback becomes: the status literal appears once, and the shared constant's definition plus its two loop uses appear, with zero hits for the old private names.
- The mypy baseline is 512 files at the evidence revision, not the Issue's 516-file figure.
- In `test_crawler_redirects.py`, the parametrized refusal table's docstring says the assertion "fails before the hop policy lands"; at the evidence revision every parameter in that table passes through the address policy or the same-host downgrade rule, so the table is green today and the docstring statement is stale.

## Problem
- The hop bound is one policy with two constants; editing one produces two behaviors for the same URL, and the robots comment asserts a coupling nothing enforces — no test compares the two caps.
- The two target resolutions produce different strings for the same `Location`; only the page-loop form is what `normalize_url` promises for queue and persist keys.
- `netloc` and `hostname` disagree on non-default ports, so the rule applied to a hop depends on which helper the call site chose; `same_origin`'s docstring contradicts its own implementation.
- The double join in `LinkDiscovery` must stay in sync for the enqueue decision to match the enqueued value, and nothing tests that they agree.

## Reason for Change
- crawlrev001 defers consolidation here in reverse: its constraints keep its own hop rule intact and this Plan expresses that rule with shared parts; landing order matters.
- crawlrev008 fixed the robots-cache wiring, and `crawler_utils.resolve_and_classify` is already the shared policy point both loops call, so the shared vocabulary has an obvious home next to it.
- The single-source-constant class is the one this review filed across every allocation; the crawler pair is the copy with a security-relevant behavior difference (SSRF scope).

## Implementation Intent
Add the shared vocabulary to `crawler_utils.py` first and make `http_fetcher.py` use it, running the two redirect test modules; then make `robots.py` use it and run the robots tests — the robots-side tests are the ones that show whether normalization changed a requested URL string. Resolve the origin comparison last, as its own commit, because it is the part that can change which links pass the enqueue prefilter; if crawlrev001 has not landed, stop after the constant and normalization consolidation. Keep the two failure outcomes and their distinct logs. Do not change the cap value.

## Requirements
- `REQ-001`: Add to `scripts/rag/ingestion/crawler_utils.py`: `REDIRECT_STATUSES` (the five codes), `MAX_REDIRECT_HOPS` (8), `resolve_redirect_target(current_url, location)` (`urljoin` + `urldefrag`), `origin_of(url)` returning the `scheme://netloc` string, and `same_host(url, base)` as the single named origin comparison. Delete the two private constants and the inline `_redirect_target` body; the loops call the shared symbols.
- `REQ-002`: State in `normalize_url`'s docstring its scope, resolving the open question: it is canonical for queue entries and persisted URLs, and the page loop applies its trailing-slash strip to hop targets; the shared resolver deliberately does not strip the slash, because on the robots path a trailing-slash change alters the request actually sent and the `robotparser` prefix-rule match (see Unknowns UNK-03).
- `REQ-003`: One origin comparison, recorded and taken (UNK-01): the single named comparison is `same_host(url, base)`, hostnames only, matching `same_origin`'s own docstring, `redirect_allowed`, and the hop decision point. `same_origin` becomes `scheme equality and same_host`; `redirect_allowed` keeps its scheme-upgrade rule and uses `same_host` for the host part; the two `url_host != origin_host` comparisons in `HttpFetcher._hop_policy` are replaced by `same_host` calls (the `origin_host` derivation stays: it keys the judged-address lookup in `fetch_html` and `_judge_hop_address`, which is not a comparison). `origin_of` keeps the `scheme://netloc` spelling, so the origin string used as the cache key and hop anchor still carries a non-default port while the comparison normalizes it away — stated in both docstrings. Consequence: a same-host non-default-port change becomes same-origin in the enqueue prefilter (`same_origin`'s only production consumer), pinned by one new test; hop behavior at the decision point stays unchanged, which is what crawlrev001's constraint requires.
- `REQ-004`: `LinkDiscovery` performs `urljoin` once per anchor: `should_enqueue_link` returns the resolved URL (`str | None`) instead of `bool`, and `enqueue_links` enqueues the value the decision was made on. The seven existing `should_enqueue_link` call sites in `tests/rag/ingestion/test_crawler_integration.py` and `tests/rag/ingestion/test_robots.py` that assert `is True`/`is False` are re-pinned to the value contract; the decisions themselves do not change.
- `REQ-005`: Preserve the distinct failure outcomes and logs: the page loop still yields `FetchFailed()` plus its refusal log, the robots loop still stores the disallow-all parser plus its cap log; consolidation must not flatten them.
- `REQ-006`: Keep the robots cache keyed by host; `origin_of` is used for the two `orchestrator.py` derivations as a single spelling, with no key behavior change (Step 2 correction above).
- `REQ-007`: Tests: defrag parity for `Location: /a/#frag` recorded as a failing-then-passing sequence on the robots side; hop-cap parity test (a 9-link chain stops at the same hop count in both loops, with the two distinct outcomes); origin port test (`http://example.com:8080/a` to `http://example.com/b` produces the chosen answer); the existing characterization pins in `test_robots.py`, `test_crawler_redirects.py`, and `test_crawler_network_policy.py` pass unmodified except `test_robots.py`'s import line.
- `REQ-008`: Documentation: update the constant name in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`'s robots bullet; confirm the two bullets describe one hop vocabulary; confirm `docs/21_rag/rag_05_01-configuration-reference.md` makes no per-loop hop claim (verified: none); note the `rag_05_04` correction (it documents retry and config-error classes, not refusal classes) without editing it.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Add the shared hop vocabulary (`REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS`, `resolve_redirect_target`, `origin_of`, `same_host`), make `same_origin` use `same_host` and `redirect_allowed` delegate its host test to it, state `normalize_url`'s scope in its docstring | REQ-001, REQ-002, REQ-003, REQ-006; AC-1, AC-2, AC-3 | Two identical status literals and two 8-valued constants verified at the evidence revision; `normalize_url` equals the page loop's resolver body; `same_origin` docstring contradicts its `netloc` comparison; module 12178 B under the 32768 B gate; coverage-excluded by `pyproject.toml`'s omit list | `tests/rag/ingestion/test_crawler_utils_hops.py` (new), `tests/rag/ingestion/test_crawler_redirects.py` | Verified |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Delete the private constant and the inline resolver body; call the shared vocabulary; replace the two `url_host != origin_host` comparisons in `_hop_policy` with `same_host` (the `origin_host` derivation stays as the judged-address lookup key) | REQ-001, REQ-003, REQ-005; AC-1, AC-2, AC-3, AC-5 | Verified: constants, loop, `_redirect_target` body, two origin-derivation sites; `test_default_port_normalized` pins hostname semantics, so the chosen comparison must be hostname-based | `tests/rag/ingestion/test_crawler_redirects.py`, `tests/rag/ingestion/test_crawler_network_policy.py` | Verified |
| `scripts/rag/ingestion/robots.py` | Modify | Delete the private constant; resolve hops through the shared resolver (defrag by construction); keep the disallow-all outcome and log | REQ-001, REQ-005; AC-1, AC-2, AC-5 | Verified: join-only resolver, cap comment asserting an unenforced coupling, outcome table; 100% coverage at the evidence revision | `tests/rag/ingestion/test_robots.py` | Verified |
| `scripts/rag/ingestion/link_discovery.py` | Modify | Single join per anchor: `should_enqueue_link` returns the resolved URL or `None`; `enqueue_links` enqueues that value | REQ-004; AC-4 | Verified: the double join (`should_enqueue_link` body and the enqueue statement); crawlrev009's frozen constraint leaves `enqueue_links`' signature untouched | `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_retry_boundary.py` | Verified |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Single origin spelling: both origin derivations call `origin_of`; no key behavior change | REQ-006; AC-3, AC-6 | Verified: two spellings (normalized anchor, raw per-URL key); Step 2 shows they are equivalent for the origin string, so this is defiliation only | `tests/rag/ingestion/test_crawler_integration.py` | Verified |
| `tests/rag/ingestion/test_robots.py` | Modify | Import the shared constant; re-pin the three `should_enqueue_link` assertions to the value contract; characterization pins keep their assertions | REQ-004, REQ-007; AC-5 | Verified: direct import of the private constant; the hop-refusal, hop-follow, missing-`Location`, and cap tests are the robots-side characterization | itself | Verified |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Re-pin the four `should_enqueue_link` `is True`/`is False` assertions to the value contract | REQ-004; AC-4 | Verified: four `is True`/`is False` pins in the enqueue-filter class | itself | Verified |
| `tests/rag/ingestion/test_crawler_utils_hops.py` | New | New tests: defrag parity, hop-cap parity, origin port case | REQ-007; AC-3, AC-7 | The Issue's Testing Expectations allow a new file; test files are exempt from the module-size gate | itself | Verified |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | The robots bullet names `_MAX_ROBOTS_HOPS`; rename to the shared constant and confirm the bullets describe one hop vocabulary | REQ-008; AC-8 | Verified: the bullet names the private constant; the refusal-log description stays as recorded | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_crawler_redirects.py` | The parametrized refusal table and the `redirect_allowed` pins (including the default-port pin that fixes hostname semantics) must pass unmodified | REQ-003, AC-5 |
| `tests/rag/ingestion/test_crawler_network_policy.py` | The cross-host hop pins must pass unmodified | REQ-005, AC-5 |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Confirmed at Step 2: no per-loop hop bound claim; stays unedited | REQ-008, AC-8 |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Confirmed at Step 2: documents retry and config-error classes, not hop refusal classes; the Issue's claim there is stale; stays unedited | REQ-008, AC-8 |
| `pyproject.toml` | `scripts/rag/ingestion/crawler_utils.py` is in the coverage omit list ("integration-tested separately"), so `diff-cover` measures nothing for this module's changed lines | REQ-007, AC-6 |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "301, 302, 303, 307, 308" scripts/rag/ingestion` returns exactly one hit, and the old private constant names return zero hits; the shared constant's definition plus its two loop uses read back.
- `AC-2` (REQ-001): `rg -n "urldefrag" scripts/rag/ingestion` reports only `crawler_utils.py`; `urljoin` appears only in `crawler_utils.py` and in `link_discovery.py`'s single join site.
- `AC-3` (REQ-003, REQ-006): the crawler names one origin comparison — `same_host`, hostname-based, matching `same_origin`'s docstring — and `same_origin` and `redirect_allowed` both use it; `test_default_port_normalized` passes unmodified; the new port test asserts the chosen answer (same-host port change is same-origin on the enqueue prefilter).
- `AC-4` (REQ-004): `LinkDiscovery` performs one join per anchor, and the seven re-pinned assertions pass against the value contract with unchanged decisions.
- `AC-5` (REQ-005): the page loop still produces `FetchFailed()` plus its refusal log and the robots loop still produces disallow-all plus its cap log; `test_robots.py`'s hop characterization and the refusal tables pass with unchanged assertions.
- `AC-6` (REQ-007): `uv run pytest tests/rag/ingestion -q` green; `uv run pytest tests/rag -q` passes the 1112 tests collected at HEAD `5e8a0d425` (Step 3a re-measure after crawlrev001-004 landed) unmodified plus the new file's tests; `uv run mypy scripts` green at the 508-file baseline of the same re-measure.
- `AC-7` (REQ-007): the defrag parity test fails before `robots.py` calls the shared resolver and passes after (recorded sequence); the cap-parity test shows both loops stop at the same hop count.
- `AC-8` (REQ-008): the robots bullet names the single constant; `rag_05_01` and `rag_05_04` are confirmed unedited, with the `rag_05_04` correction recorded in this Plan.

## Tests
- New file `tests/rag/ingestion/test_crawler_utils_hops.py`: defrag parity (`Location: /a/#frag` resolves to the same string in both loops after the change, different before it — run failing-then-passing on the robots side); cap-parity test walking a 9-link chain for a page and for `robots.txt`, asserting the same hop count and the two distinct outcomes; origin port test.
- Re-pin, not delete: the four `is True`/`is False` pins in `tests/rag/ingestion/test_crawler_integration.py` and the three in `tests/rag/ingestion/test_robots.py` become assertions on the returned value (`resolved URL is not None` / `is None`), same inputs, same expected decision.
- Unmodified characterization: `test_robots.py`'s hop refusal/follow/missing-`Location`/cap tests, `test_crawler_redirects.py`'s parametrized table, `test_crawler_network_policy.py`'s cross-host pins, `test_enqueue_links_respects_max_depth` in `test_crawler_retry_boundary.py`.
- `crawler_utils.py` is coverage-omitted by `pyproject.toml`, so `diff-cover` measures nothing for its changed lines; the other Python targets must meet the `rules/toolchain.md` §7 threshold (http_fetcher 99%, robots 100%, link_discovery 95%, orchestrator 99% at the evidence revision).

## Documentation Impact
- `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`: edit the robots bullet to name the single shared constant and confirm the Address Policy and Redirect Handling bullets describe one hop vocabulary.
- `docs/21_rag/rag_05_01-configuration-reference.md`: no edit; confirmed to make no per-loop hop claim.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: no edit; the Issue's claim that it documents distinct hop refusal classes is not supported at the evidence revision — the refusal logs are recorded only in `rag_02_02`'s bullets.

## Assumptions
- Landing baseline is post-crawlrev001: the hop decision point is its single decision point with the refusal reason recorded there, and the origin comparison chosen here (hostname) matches the semantics that decision point already pins (`test_default_port_normalized`).
- Step 8b overlap judgments (post-freeze report, 8 findings): `scripts/rag/ingestion/orchestrator.py` is also targeted by crawlrev002, crawlrev003, crawlrev004, crawlrev005, crawlrev006, crawlrev008, and crawlrev009; `scripts/rag/ingestion/http_fetcher.py` by crawlrev001, crawlrev003, and crawlrev006; `scripts/rag/ingestion/crawler_utils.py` by crawlrev002; `scripts/rag/ingestion/link_discovery.py` by crawlrev004 and crawlrev005; `scripts/rag/ingestion/robots.py` by crawlrev008; `tests/rag/ingestion/test_crawler_integration.py` by crawlrev003, crawlrev004, crawlrev006, and crawlrev009; `test_robots.py` by crawlrev003, crawlrev004, and crawlrev008; `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` by crawlrev001, crawlrev004, and crawlrev006. All judged **compatible**: those plans change the refusal-reason text and the decision-point helper split, the language-guard source, the config-parse shape, the import blocks, the depth-bound owner, the session-connection lookup, and the robots-cache carrier — regions this Plan does not touch; this Plan adds the shared vocabulary and shrinks the per-loop copies. The `http_fetcher.py` overlap with crawlrev001 is the closest (both read the hop decision point); compatibility holds because crawlrev001's helper split stays the single decision point and this Plan only replaces its inline hostname pair with a `same_host` call. Compatibility does not remove the ordering requirement recorded in the `Depends on` bullet.
- `scripts/`, `tests/`, and `docs/` are rsynced whole by `deploy/deploy.sh` (`rules/skill-runtime.md` Change-impact table: `not applicable (rsynced)` for every target row).
- Testmon state is 3.3 days old; the impact set comes from the Step 3 consumer scan plus the recorded testmon counts, and the full `tests/rag` run at the final phase.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | What is the crawler's canonical "same origin": `scheme + netloc` or `scheme + hostname`? | No recorded decision in `docs/` or an ADR; `same_origin`'s docstring contradicts its code | Recommended: hostname. The majority rule at the hop decision point is hostname, `test_default_port_normalized` already pins hostname semantics, and the netloc option would change which hops are refused — crawlrev001's reserved decision. Aligning the implementation to its own docstring is the minimal change; the only behavior change is the same-host-port case on the enqueue prefilter, pinned by the new port test. Recorded in Design | False |
| UNK-02 | Is one hop budget per URL intended, or one per request type (today 8 + 8)? | No document states the intent; nothing measures load against an external site | Recommended: keep the two per-loop budgets; consolidation shares the constant, not the count. Recorded in Design | False |
| UNK-03 | Does `normalize_url`'s trailing-slash strip apply to hop targets? | The one-line docstring leaves it open; on the robots path a trailing-slash change alters the request sent and the prefix-rule match | Recommended: defrag by construction in the shared resolver; the slash strip stays scoped to queue/persist keys and the page loop, stated in the docstring. Full equality by construction is rejected because it would change hop refusals, which is not this Plan's scope | False |
| UNK-04 | Is the difference between the two cap outcomes (refusal vs disallow-all) intentional policy? | No document records the intent behind the difference; both are described as fail-closed | Recommended: treat as intentional, keep both outcomes and their distinct logs (pinned by existing tests); the Issue's assumption that `rag_05_04` documents refusal classes is corrected in Background | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | Modify | Medium | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/http_fetcher.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/robots.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/link_discovery.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/orchestrator.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_robots.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_integration.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_crawler_utils_hops.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |

Blast radius basis (author judgment, supplied to `tools/fill_affected_areas.py --blast` in this cycle): `crawler_utils.py` is Medium because its fan-in 8 makes the new vocabulary readable from both loops plus the policy point; `http_fetcher.py` and `robots.py` are Medium because a hop-string change is observable in logs, requested URLs, and cache-key inputs; `orchestrator.py` is Medium from the seven-plan overlap recorded by `check_plan_target_overlaps.py` plus the recorded testmon consumers; `link_discovery.py` is Low (one internal method contract, decision unchanged), and the three test rows plus the docs row are Low (assertion, import, and name changes only, no production contract). `scripts/`, `tests/`, and `docs/` are rsynced whole by `deploy/deploy.sh`. Churn, Bus Factor, and `deploy.sh Impact` are the tool's mechanical columns, measured at the evidence revision.

## Design
- Path B: six modification targets plus reference files, cross-module shared vocabulary, and two reserved-decision boundaries (crawlrev001's hop rule, crawlrev009's frozen `enqueue_links` signature); the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph (`tools/scan_import_graph.py`, the authority in this cycle because `pyan3` is not installed): no cycle; `rag.ingestion.crawler_utils` fan-in 8, fan-out 1; `rag.ingestion.http_fetcher` fan-in 2, fan-out 3 (already imports `crawler_utils`); `rag.ingestion.robots` fan-in 4, fan-out 1 (already imports `crawler_utils`); `rag.ingestion.link_discovery` fan-in 2, fan-out 2. Putting the vocabulary in `crawler_utils.py` adds no new import edge. Alternatives rejected: a new `hop_vocab.py` module (both loops already import `crawler_utils`, and the policy point that crawlrev008 pairs with lives there); keeping each loop's constant with an alias (fails the single-definition criterion). `lint-imports` contracts stay green because no contract names the new symbols.
- Consumer scan (`tools/scan_change_consumers.py`): the two private constants' consumers are their definitions, uses, and `test_robots.py`'s direct import (target row); `normalize_url`'s consumers are `link_discovery.py`, `orchestrator.py`, and the policy-adjacent test imports (reference rows, unchanged behavior); `same_origin`'s only production consumer is `link_discovery.py`'s enqueue prefilter — the single place the origin choice changes observable behavior, which is why the port test is required; `redirect_allowed`'s consumers are `http_fetcher.py`'s hop decision point and `test_crawler_redirects.py`'s pins. `should_enqueue_link` has seven test call sites with `is True`/`is False` pins (target rows). The new symbols (`REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS`, `resolve_redirect_target`, `origin_of`, `same_host`) have no candidates.
- Data ownership: the shared vocabulary owns the status set, the cap, and the join+defrag resolution; each loop keeps its own outcome and log; `LinkDiscovery` owns the single join; `same_origin` owns the origin test.
- Operational dependency inspection: not applicable — this change adds no dependency, upgrades none (`pip-audit` not run), and touches no DB or MCP-server module, so no socket, lock, or `fuser` check is required. Persisted schema check: not applicable (no DDL, no schema version, no migration).
- Predictable fallout checks: module size — all five Python targets under the 32768 B gate (12378/16801/7617/3148/14491 B, re-measured at `5e8a0d425`), and the deletion of two constants plus the inline body shrinks the files, so no baseline row moves; the new test file is test-only; `radon cc` at the evidence revision: `resolve_and_classify` C (11) (unchanged by this Plan), `fetch_html` C (16), `_hop_policy` C (16) — replacing the two hostname comparisons with `same_host` calls does not grow them; `should_enqueue_link` B (10) unchanged; new functions A (1-2); `vulture --min-confidence 80` reports nothing for the crawler files; `bandit` reports 0 findings; no covered instruction file gains text; no pinned test count is asserted by any test (`pyproject.toml` `select` includes `BLE001`, unchanged); no tool inventory or generated block is affected. Coverage at the evidence revision: http_fetcher 99%, robots 100%, link_discovery 95%, orchestrator 99%, `crawler_utils.py` excluded from the report by `pyproject.toml`'s omit list.

## Implementation steps
1. **Phase 1: Shared vocabulary in `crawler_utils.py`**
   - [ ] Add `REDIRECT_STATUSES`, `MAX_REDIRECT_HOPS`, `resolve_redirect_target`, `origin_of`, and the `normalize_url` docstring scope statement (REQ-001, REQ-002; `scripts/rag/ingestion/crawler_utils.py`). The origin comparison choice is not made in this phase.
2. **Phase 2: Page loop uses the vocabulary**
   - [ ] Delete `http_fetcher.py`'s private constants and the inline resolver body; call the shared symbols; run `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q` (REQ-001, REQ-005; `scripts/rag/ingestion/http_fetcher.py`).
3. **Phase 3: Robots loop uses the vocabulary**
   - [ ] Delete `robots.py`'s private constant; resolve hops through the shared resolver; run the failing-then-passing defrag parity test through `uv run pytest tests/rag/ingestion/test_robots.py -q` (REQ-001, REQ-005, REQ-007; `scripts/rag/ingestion/robots.py`, `tests/rag/ingestion/test_crawler_utils_hops.py`). Keep the disallow-all outcome and log.
4. **Phase 4: Single join in `LinkDiscovery`**
   - [ ] Change `should_enqueue_link` to return the resolved URL or `None` and enqueue that value; re-pin the seven assertion sites; keep `enqueue_links`' signature unchanged (REQ-004; `scripts/rag/ingestion/link_discovery.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_robots.py`).
5. **Phase 5: Origin comparison (own commit, gated on crawlrev001)**
   - [ ] Add `same_host` as the single named origin comparison, make `same_origin` use it, delegate `redirect_allowed`'s host test to it, and replace the two `url_host != origin_host` comparisons of the hop decision point `_hop_policy` with `same_host` calls; switch both `orchestrator.py` derivations to `origin_of`; run `tests/rag/ingestion/test_crawler_redirects.py`, `test_crawler_network_policy.py`, `test_crawler_integration.py`, plus the new port test (REQ-003, REQ-006, REQ-007; `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/orchestrator.py`). If crawlrev001 has not landed, stop here and report; the origin change is not attempted.
6. **Phase 6: Documentation, tests, verification, and deployment hand-off**
   - [ ] Add the cap-parity test; update the robots bullet in `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`; confirm the reference docs against AC-8 (REQ-007, REQ-008; `tests/rag/ingestion/test_crawler_utils_hops.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`).
   - [ ] Run the impact set from the consumer scan plus `uv run pytest tests/rag -q` (1112 existing unmodified plus the new tests), `uv run mypy scripts` (508-file baseline), and the full coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` §7).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: the change is committed and pushed first, and deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-001, REQ-008).

### Release units
**Unit**: origin comparison alignment | **Phases**: 5 | **Reason**: the origin decision changes which links pass the enqueue prefilter and is the part that can change hop refusals against crawlrev001's reserved decision, so it is committed and validated alone, per the Issue's AI Instruction; the earlier phases stay independently green.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/crawler_utils.py` | New unit tests plus readback | `rg -n "301, 302, 303, 307, 308" scripts/rag/ingestion`, `rg -n "urldefrag" scripts/rag/ingestion`, `uv run pytest tests/rag/ingestion/test_crawler_utils_hops.py -q` | One status-literal hit; `urldefrag` only in `crawler_utils.py`; parity, cap, and port tests pass |
| `scripts/rag/ingestion/http_fetcher.py` | Unmodified pins | `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q` | Green, including `test_default_port_normalized` |
| `scripts/rag/ingestion/robots.py` | Failing-then-passing defrag parity, then unmodified characterization | `uv run pytest tests/rag/ingestion/test_robots.py -q` | Green; the four hop characterization tests keep their assertions |
| `scripts/rag/ingestion/link_discovery.py` | Re-pinned value-contract tests | `uv run pytest tests/rag/ingestion/test_crawler_integration.py tests/rag/ingestion/test_crawler_retry_boundary.py -q` | Green with the seven re-pinned assertions |
| `scripts/rag/ingestion/orchestrator.py` | Unmodified pins | `uv run pytest tests/rag/ingestion -q` | Green |
| Whole change | Type contract and coverage | `uv run mypy scripts`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green at 508 files; threshold met on measured modules (`crawler_utils.py` is coverage-omitted) |

## Risks
- **Risk**: the origin choice flips port-case enqueue scope — the only behavior change in this Plan → **Mitigation**: the port test pins the chosen answer; the hop decision point's behavior is unchanged because the chosen rule matches the existing pins (`test_default_port_normalized`); the alternative that would change hop refusals was rejected in UNK-01.
- **Risk**: applying the full `normalize_url` (including slash strip) to robots hop targets would change the wire request and `robotparser` prefix-rule matching, violating the "do not change which hops are allowed" constraint → **Mitigation**: the shared resolver resolves join + defrag only; the slash strip stays page-loop-scoped (UNK-03), documented in the docstring.
- **Risk**: landing before crawlrev001 would express an undecided rule → **Mitigation**: `Depends on` bullet; Phase 5 stops if it has not landed; `tools/compute_plan_dependency_order.py` gates this Plan until it lands.
- **Risk**: `test_robots.py` cannot stay entirely unmodified because it imports the private constant → **Mitigation**: only the import line changes; the constraint applies to assertions, which stay.
- **Risk**: `crawler_utils.py` is coverage-omitted, so the `diff-cover` gate cannot measure its new lines → **Mitigation**: the new unit tests cover the behavior directly; the gate is met on the measured modules, and the omission is recorded in Tests.
- **Risk**: testmon state is 3.3 days old, so selection may miss a consumer → **Mitigation**: the impact set is the consumer-scan candidate list plus the full `tests/rag` run at Phase 6.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Shared vocabulary in `crawler_utils.py` | Completed | 20261217-233254 | 20261217-233254 | rows 1; hop vocabulary landed in crawler_utils.py. Taken UNKs: UNK-01 hostname-based same_host pinned by test_default_port_normalized; UNK-02 per-loop hop budgets; UNK-03 shared resolver defrag-only with no trailing-slash strip; UNK-04 distinct cap outcomes preserved |
| 2 | Page loop uses the vocabulary | Completed | 20261217-233254 | 20261217-233254 | row 2; the private constants are deleted and the shared vocabulary is imported |
| 3 | Robots loop uses the vocabulary | Completed | 20261217-233254 | 20261217-233254 | row 3; robots uses the shared set and cap, the cache key stays parsed.netloc |
| 4 | Single join in `LinkDiscovery` | Completed | 20261217-233254 | 20261217-233254 | row 4; should_enqueue_link returns str \| None with one join |
| 5 | Origin comparison (own commit) | Completed | 20261217-233254 | 20261217-233254 | row 5; both origin derivations replaced by origin_of() and the unused urlparse import removed; landed as its own commit per the plan |
| 6 | Documentation, tests, verification, and deployment hand-off | In Progress | — | — | Procedures generated 20261217-154343_01..09; implementation pending rows 1-9; pins converted: test_robots 32 passed, four test_crawler_integration enqueue pins moved to the value contract, new test_crawler_utils_hops 12 passed; fast gates green and tests/rag/ingestion 538 passed; full validation sequence green on every gate except pytest, which failed only on tests/eventbus/test_eventbus_startup.py::test_main_post_start_verification_binds_loopback because its assertion message reads a live subprocess stdout and deadlocked (the test passes standalone, so the failure is unrelated to this change set); diff-cover passes against the 90 gate; crawl_utils.py is in the coverage omit list so its changed lines measure nothing. Deploy hand-off not run: scripts/ is changed and deploy.sh rsyncs it, so it modifies shared infrastructure and needs user confirmation. re-run after the eventbus read-deadlock fix: the filtered suite is green (19901 passed, 1 skipped) and diff coverage is 98 percent against the 90 gate, the one uncovered changed line being the non-str href guard in should_enqueue_link, which no test exercises |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-154343_01_scripts_rag_ingestion_crawler_utils.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261217-154343_02_scripts_rag_ingestion_http_fetcher.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261217-154343_03_scripts_rag_ingestion_robots.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261217-154343_04_scripts_rag_ingestion_link_discovery.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-154343_05_scripts_rag_ingestion_orchestrator.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261217-154343_06_tests_rag_ingestion_test_robots.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-154343_07_tests_rag_ingestion_test_crawler_integration.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261217-154343_08_tests_rag_ingestion_test_crawler_utils_hops.py.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261217-154343_09_docs_21_rag_rag_02_02_ingestion_pipeline-crawler.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-221010_crawlrev010_hop-constants-normalization-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261216-153328
- **Evidence revision**: 5e8a0d425cb2961c6f591ca5d2d01fb474251f63
- **Related target files**: `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py`, `scripts/rag/ingestion/link_discovery.py`, `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_robots.py`, `tests/rag/ingestion/test_crawler_integration.py`, `tests/rag/ingestion/test_crawler_utils_hops.py`, `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent first bullet; confirmed at Step 2: identical status literals, two 8-valued constants, `normalize_url` equals the page-loop resolver body | `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py` | 1, 2, 3 | AC-1, AC-2 | `rg` readbacks plus the targeted test runs per phase | Confirmed by repository evidence |
| REQ-002 | Unresolved Questions third bullet; the one-line docstring and the robots join-only resolver confirmed at Step 2 | `scripts/rag/ingestion/crawler_utils.py` | 1 | AC-2, AC-8 | docstring scope statement; the defrag parity test | Confirmed by repository evidence |
| REQ-003 | Unresolved Questions first bullet; `same_origin`'s docstring contradicts its code (Step 2 finding); `test_default_port_normalized` pins hostname semantics | `scripts/rag/ingestion/crawler_utils.py`, `scripts/rag/ingestion/http_fetcher.py` | 5 | AC-3 | the new port test; `test_default_port_normalized` unmodified | Confirmed by repository evidence |
| REQ-004 | Problem fifth bullet; the double join confirmed at Step 2; the seven `is True`/`is False` pins in the two test files confirmed by consumer scan | `scripts/rag/ingestion/link_discovery.py` | 4 | AC-4 | the seven re-pinned assertions plus `test_enqueue_links_respects_max_depth` unmodified | Confirmed by repository evidence |
| REQ-005 | Constraints, second bullet; distinct outcomes and logs confirmed; the `rag_05_04` support claim corrected in Background | `scripts/rag/ingestion/http_fetcher.py`, `scripts/rag/ingestion/robots.py` | 2, 3 | AC-5 | the unmodified characterization pins | Confirmed by repository evidence |
| REQ-006 | Constraints, fifth bullet; `test_robots.py`'s direct import confirmed at Step 2; the two `orchestrator.py` derivations confirmed and shown equivalent for the origin string | `scripts/rag/ingestion/orchestrator.py`, `tests/rag/ingestion/test_robots.py` | 5, 3 | AC-3, AC-6 | the import-line change; hop characterization green | Confirmed by repository evidence |
| REQ-007 | Testing Expectations, first and second bullets; no existing test compares the two caps, confirmed at Step 2 | `tests/rag/ingestion/test_crawler_utils_hops.py` | 3, 6 | AC-6, AC-7 | the failing-then-passing defrag sequence, cap-parity test, port test | Confirmed by repository evidence |
| REQ-008 | Documentation Impact; the robots bullet naming `_MAX_ROBOTS_HOPS` confirmed at Step 2; `rag_05_01` no-claim and `rag_05_04` claim confirmed | `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md` | 6 | AC-8 | post-change doc read-back | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-154343 -->
