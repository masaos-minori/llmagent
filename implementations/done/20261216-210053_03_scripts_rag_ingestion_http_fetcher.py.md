## Goal
- Implement the single hop decision point the Plan chose: `skip_external` gates hops as well as links (REQ-001, one decision function), reaches the fetch path as a `__init__` input (REQ-002, flag input), names the refused rule in the reason (REQ-003, named refusal), and loads the hop host's robots parser before the robots gate is consulted (REQ-004, non-vacuous gate).

## Scope
**Release unit**: cross-origin hop policy pin

## Assumptions
- Chosen rule per Plan Assumptions (Option A, recommended option): `skip_external` gates hops as well as links; when false, the address policy alone decides, as today.
- Cross-plan overlaps on this file are compatible (plan Assumptions): crawlrev003 moves `config.get` fallbacks to named arguments without changing the hop decision; crawlrev006 removes the per-call DB open branch; crawlrev010 consolidates hop constants after this rule lands; crawlrev013 touches headers only. This Plan lands first in the recommended order.
- `tools/check_docstrings_baseline.txt` records this file as missing the docstring separator; the helper split must not move the file onto the baseline's other side without re-running `uv run python tools/check_docstrings_baseline.py`.

## Design decisions
- `_hop_policy` remains the only place that decides a hop (REQ-001); no second origin check is added in `fetch_html` or `orchestrator.py`.
- The decision function stays at or below its reported complexity grade (C (16) at `scripts/rag/ingestion/http_fetcher.py:229`) by keeping the origin decision inline and moving the mechanical address resolution and the hop-host parser load into private helpers, per `rules/toolchain-extras.md`.
- `skip_external` is read in `__init__` (`scripts/rag/ingestion/http_fetcher.py:74-93`) from the config dict, matching `_allowlist` and `_max_body_bytes`, default `True`, and stays optional (the required-key set in `tests/rag/ingestion/test_crawler_config_validation.py` must not change).

## Alternatives considered
- Keep everything inline in `_hop_policy`; rejected: `radon cc` already reports C (16) at `scripts/rag/ingestion/http_fetcher.py:229` and `scripts/rag/ingestion/http_fetcher.py:95`, and the origin branch plus the load step would push it past the reported ceiling.
- Pass the flag as a required constructor argument from `scripts/rag/ingestion/crawler.py`; rejected: 49 existing test construction sites call `HttpFetcher(config=...)` and would break, while the config-dict read keeps them valid.

## Implementation
### Target file
`scripts/rag/ingestion/http_fetcher.py`

### Procedure
- Read `scripts/rag/ingestion/http_fetcher.py:229-268` and `scripts/rag/ingestion/crawler_utils.py:121-138` again before editing.
- In `__init__`, read `skip_external` from the config dict into `_skip_external` (new), default `True` (REQ-002).
- In `_hop_policy`, when `_skip_external` is true, apply the origin rule (`redirect_allowed`) to every hop, not only to the same-host hop guarded at `scripts/rag/ingestion/http_fetcher.py:252`; when false, keep the address-policy-only decision.
- Name the refused rule in the reason: `cross-origin hop refused`, `same-host downgrade refused`, `non-public destination`, `robots denied` (REQ-003), keeping the `refused redirect hop: %s (%s)` log shape at `scripts/rag/ingestion/http_fetcher.py:181` and the existing log level.
- For a hop whose host differs from the origin host with robots enforcement on, load the hop host's parser through `RobotsCache.ensure_host` before `is_allowed` is consulted at `scripts/rag/ingestion/http_fetcher.py:266` (REQ-004); this requires the client at the decision point, so `_hop_policy` gains it as a parameter.

### Method
- Private helpers (new): the address resolution block (`scripts/rag/ingestion/http_fetcher.py:255-265`) and the hop-host parser load move out of `_hop_policy`; the decision (returning `(allowed, reason)`) stays in `_hop_policy` itself because the helpers do not decide.
- Keep the refusal outcome shape unchanged: `FetchFailed()`, distinct log, no request to the refused target, nothing persisted, nothing enqueued (REQ-003).

### Details
- Under the flag-on default the hop host is the origin host, whose parser is already loaded by the start-host eager fetch, so the load path runs only on the flag-off path (Plan Design cost note: one `robots.txt` request per distinct hop host, idempotent via `ensure_host`).
- The persisted URL behavior is unchanged; under the chosen rule an accepted final URL can no longer be cross-origin while the flag is on.
- `scripts/rag/ingestion/crawler.py:92` keeps reading the flag for `LinkDiscovery`; the fetch path reads the same config dict at construction, so no new wiring is added (REQ-002, `scripts/rag/ingestion/crawler.py:107`).

## Compatibility considerations
- Blast radius: `HttpFetcher` has 3 importing consumers (`scripts/rag/ingestion/crawler.py`, `scripts/rag/ingestion/orchestrator.py`) and 49 construction candidates across 3 test files; the signature change affects 5 direct `_hop_policy` test call sites, updated by rows 1 and 2 in the same release unit.
- Module size: 14692 B against the 32768 B gate; no split row required by size.
- Import-layer contract: the change stays inside `rag.ingestion`; no new cross-layer import, `.importlinter` needs no change.

## Security considerations
- The change strengthens the fail-closed documented boundary: the origin rule is enforced on the path that reaches a different host, and the robots gate stops answering allow from an empty cache (REQ-004).
- No new network behavior is introduced on the flag-on default path; the extra `robots.txt` fetch runs only on the flag-off path.

## Rollback considerations
- Revert the commit; the flag-off path preserves the pre-change behavior for operators who need cross-host following, so no config migration is involved.

## Validation plan
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run radon cc scripts/rag/ingestion/http_fetcher.py -s`, `uv run python tools/check_module_size.py`, `uv run vulture scripts/ --min-confidence 80`, `uv run bandit -r scripts/ -c pyproject.toml` (all Requirement IDs).
- `uv run pytest tests/rag/ingestion/test_crawler_redirects.py tests/rag/ingestion/test_crawler_network_policy.py -q`: the row 1 case (red before this change) passes after it.
- Coverage: `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90`; per-file baseline `http_fetcher.py` 98.8%.
- Full suite `uv run pytest tests/rag -q` stays green and does not fall below the baseline count recorded in the Plan.

## Completion criteria
- `rg -n "redirect_allowed" scripts/rag/ingestion` shows the call applied to every hop in `_hop_policy` under the flag (AC-1); the docstring states the rule the tests assert; the tests from rows 1 and 2 pass; no new radon grade, bandit, or vulture finding in the file; `skip_external` stays optional with default `True` (AC-5).

## Out of Scope
- Consolidating `_REDIRECT_STATUS` and the hop-count constants (crawlrev010); `RobotsCache.fetch_host` alias removal; the enqueue-time robots filter in `scripts/rag/ingestion/link_discovery.py`; `resolve_and_classify`, `pinned_url`, `_request_with_retry`, `_MAX_REDIRECT_HOPS`; the docs and config comment changes (rows 4-6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read `scripts/rag/ingestion/http_fetcher.py:229-268` and `scripts/rag/ingestion/crawler_utils.py:121-138` again, then implement the chosen rule (flag input, origin rule, named reason, hop-host load via private helpers) | Completed | 20261217-104600 | 20261217-104900 | Files: scripts/rag/ingestion/http_fetcher.py; Step 2 checks clean (baseline row :212 re-verified current); anchors re-read: _hop_policy :229-268, crawler_utils.redirect_allowed :121-138, radon baseline C(16) x2 Implemented: _skip_external read in __init__ (default True, optional), origin rule gated by flag on every hop with named reason 'cross-origin hop refused', helpers _judge_hop_address + _load_hop_parser (load before is_allowed), client param optional |
| 2 | Tests from rows 1-2 must pass against this change (no new tests in this document) | Completed | 20261217-104900 | 20261217-104900 | rows 1-2 tests green after this change: 49 passed (the 4 red-first failures flipped); this row turned the recorded red states green |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-110900 | 20261217-110900 | full toolchain: ruff format/check pass, mypy clean, lint-imports 10 kept, radon _hop_policy C(16)->C(13) helpers A/B no new grade above baseline, module size OK, vulture no finding in file, bandit no finding in file, check_docstrings no new violations; coverage via end-of-unit batch run: diff-cover 100% on changed lines |
| 4 | Documentation, if in scope per Compatibility/Out of scope | Completed | 20261217-105729 | 20261217-105729 | release unit cross-origin hop policy pin closed; chosen rule Option A; red-first cases green after row 3 landed; end-of-unit run: full suite 19842 passed 1 skipped, diff-cover 100% on changed lines |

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
- **Requirement ID**: `REQ-001` (single decision point), `REQ-002` (flag input), `REQ-003` (named refusal), `REQ-004` (non-vacuous robots gate)
- **Source issue**: issues/done/20261214-221001_crawlrev001_cross-host-hop-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-231242_crawlrev001_cross-host-hop-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-210053
- **Related target files**: `scripts/rag/ingestion/http_fetcher.py`
