# test fixtures leak sqlite connections

## Goal
- Close every test-side leaked `sqlite3.Connection` (and replaced `DedupStore` handle) in the five top `ResourceWarning`-contributing test modules through fixture teardown, and record the residual-population decision in `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, without adding any warning-suppression setting.

## Priority
Medium

## Scope
- **In-Scope**: teardown closes in `tests/mcp_servers/test_mcp_dispatch.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/db/test_rag_consistency.py`, `tests/rag/ingestion/test_ingester.py`; before/after warning-count measurements (per-module and full-suite); one governance decision entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2 recording the residual population and the deferred `filterwarnings` gate question.
- **Out-of-Scope**: production-code changes (`scripts/`, `tools/`); any `pyproject.toml` `filterwarnings` setting (deferred owner decision, `UNK-01`); the remaining contributing modules outside the top five; the `taudit005` suppression-allowlist work.
- **Dependencies**: coordinate with the open `taudit002` Plan on `tests/rag/ingestion/test_ingester.py`; otherwise independent.
  - **Depends on**: plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md | phase all | Both Plans edit `tests/rag/ingestion/test_ingester.py` lines 1291-1394: `taudit002` rewrites placeholder assertions in that region and this Plan adds teardown closes to defs in the same region (tracemalloc creation frames at `tests/rag/ingestion/test_ingester.py:1297` and `:1318`); implementing this Plan's Phase 5 after `taudit002` completes keeps the enumeration reading the region's final def bodies.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-002; Task T-001) and re-measured at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` in this cycle. The filtered full-suite run `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=` now reports `20590 passed, 1 skipped, 1043 warnings` with 999 `ResourceWarning: unclosed database` lines (`grep -c 'ResourceWarning' <run output>`), against the audit's `20634 passed, 1 skipped, 1080 warnings` and 1036 `ResourceWarning` lines; the Issue itself instructs re-measurement because post-audit commits `23116acc1` and `526bf505d` removed tests (checked in Step 2). Top contributors at the current HEAD (warnings-summary file attribution, `sed -n '/warnings summary/,$p' | grep -B1 'ResourceWarning' | grep -E '^tests/' | sed 's/::.*//' | sort | uniq -c`): `tests/mcp_servers/test_mcp_dispatch.py` 94, `tests/rag/ingestion/test_ingester.py` 69, `tests/agent/test_agent_session.py` 61, `tests/agent/test_session_message_repo.py` 60, `tests/db/test_rag_consistency.py` 50 (sum 334; the audit-era sum was 345 with a different ranking). Per-module standalone runs with `--cov` measure 110, 80, 75, 64, 57 in the same five-file order (`uv run pytest <file> -q --cov=scripts --cov-report= | grep -c ResourceWarning`, checked in Step 2); the same runs without `--cov` report 0, so the count commands must carry `--cov` (checked in Step 2). `pyproject.toml` carries no `filterwarnings` setting (`grep -n filterwarnings pyproject.toml` reports no match, checked in Step 2), so warnings are surfaced, not suppressed. All connections route through the test conftest guard `tests/conftest.py:576` `return real_connect(database, *args, **kwargs)` (`guarded_connect`, the production-path guard), which redirects nothing and closes nothing. `tracemalloc` creation traces (`PYTHONTRACEMALLOC=10` per-module runs, checked in Step 2) localize the leaks to test-side opens: `tests/agent/test_session_message_repo.py` fixture `grouped_repo` connection (at `:574` at the evidence revision `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; `:427` after the Step 10 rebase, see below), `tests/agent/test_agent_session.py:53` (fixture `session`), `tests/db/test_rag_consistency.py:63` `conn = sqlite3.connect(":memory:")` (helper `_make_rag_db`, which returns `_FakeSQLiteHelper(conn)` with no close), `tests/rag/ingestion/test_ingester.py:151` (`_make_db`, 51 leaked conns plus creation frames at `:1297`, `:1318`, `:671`), and 98 traces in `tests/mcp_servers/test_mcp_dispatch.py` routed through `scripts/shared/mcp_dedup.py:154` `self._conn = sqlite3.connect(` via `scripts/mcp_servers/dispatch.py:222` (production lazy store open reached after test fixtures null or replace `dispatch_mod._dedup_store`; the eight `DedupStore(db_path...)` constructions at `:684,:725,:764,:1146,:1214,:1826,:1942,:2057` include replacements that no teardown closes, while `tests/mcp_servers/conftest.py:94-97` closes only the store it opened itself: `opened = dispatch_mod._dedup_store` / `opened.close()`). Step 10 rebase re-anchor (checked after `git pull --rebase` brought remote commits `1350d356b`, `af8d1d612`, `06d7176d1` into the history): `tests/agent/test_session_message_repo.py` shrank in `1350d356b` and at HEAD `06d7176d1` measures five unclosed `sqlite3.connect` sites (`:52,:199,:361,:381,:427`), 56 defs, and 58 standalone `--cov` `ResourceWarning` lines (down from 75 at `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`); `docs/00_governance/governance_03_issue-and-uncertainty-management.md` moved its `## Part 2: Needs Confirmation Inventory` heading from `:214` to `:194` and its first `#### NC-003` entry from `:255` to `:235` (commits `af8d1d612`, `06d7176d1`). All other cited files are untouched in that range, measured at `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` unchanged.

## Problem
Connections opened by test fixtures and def-local helpers are never closed, so the suite's pass signal cannot detect resource-management regressions in test code: a fixture that drops a needed close looks identical to one that keeps it. The 999-line warning noise buries any new warning a later cycle introduces.

## Reason for Change
The audit established the exact population and its top contributors; fixing the top five modules removes about a third of the measured warnings in one cycle and makes the warning count a measurable hygiene gate for later cycles.

## Implementation Intent
Per-site enumeration rather than bulk edits: at the implementation HEAD, enumerate each module's `sqlite3.connect` and `DedupStore(` sites whose objects outlive the def, then close each in fixture teardown (`try/finally` or teardown code after `yield`) without touching what any pin asserts. In `tests/mcp_servers/test_mcp_dispatch.py`, close the current `dispatch_mod._dedup_store` in each affected fixture's teardown before monkeypatch restoration, covering both test-built replacements and production lazy re-opens. Record the residual count and the decision for it in the governance document.

## Requirements
- `REQ-001`: For each of the five modules, enumerate at the implementation HEAD the `sqlite3.connect` sites (and, in `tests/mcp_servers/test_mcp_dispatch.py`, `DedupStore(` constructions and monkeypatched-store paths) whose connections are not closed, comparing `rg -n 'sqlite3.connect'` and `rg -n 'DedupStore('` output against close sites, and record each enumeration in the Execution Status Notes before editing.
- `REQ-002`: Add teardown closes for every enumerated leaked connection in the five modules — fixture teardown after `yield`, or `try/finally` around def-local opens — with fixture semantics unchanged: a pin that asserts against a still-open connection during the def keeps working, and each close is owned by the fixture or def that opened the connection (no cross-def shared close under `-n logical`).
- `REQ-003`: In `tests/mcp_servers/test_mcp_dispatch.py`, close test-replaced and production re-opened dedup stores: each affected fixture teardown closes the store currently bound to `dispatch_mod._dedup_store` (via its `close()`, `scripts/shared/mcp_dedup.py:368`) after the test body, before monkeypatch restoration, and explicit replacement sites either close the handle they replace or bind it to teardown.
- `REQ-004`: Re-run the per-module standalone `--cov` counts and the filtered full-suite run before and after; record all counts; the five modules' warnings-summary attribution must reach 0, and the suite-wide `ResourceWarning` count must drop from the measured baseline (999 at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`) by at least the five modules' measured sum (334).
- `REQ-005`: Record one decision entry in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2 for the residual population — with the measured residual count, the chosen disposition (keep reducing per-file in later cycles), and the deferred `filterwarnings = error::ResourceWarning` gate question — in the format the section's existing NC entries use (`#### NC-0xx` blocks, first block at `:235` at the Step 10 re-anchor HEAD `06d7176d1`).
- `REQ-006`: No production-code change, no `pyproject.toml` `filterwarnings` setting, no assertion or def-count change; `tools/check_conftest_integrity.py` and `tools/check_test_taxonomy.py` still report no findings; the filtered suite shows no new failure against `tools/known_test_failures_baseline.txt`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify: close test-replaced and re-opened dedup stores in affected fixture teardowns. | 94 filtered-run warnings trace to `DedupStore` handles replaced or lazily re-opened after fixture nulling, orphaned by monkeypatch restoration. | `REQ-001`, `REQ-003`, `REQ-004`; `AC-1`, `AC-2`, `AC-4` | tracemalloc creation frames `scripts/shared/mcp_dedup.py:154` `self._conn = sqlite3.connect(` via `scripts/mcp_servers/dispatch.py:222`, 98 traces (checked in Step 2); replacement sites `:764` and `:1214` `durable["mod"]._dedup_store = DedupStore(durable["db_path"])` with no close of the replaced handle (checked in Step 2) | itself | Verified |
| `tests/agent/test_agent_session.py` | Modify: add teardown closes for the leaked fixture and def-local `sqlite3.connect(":memory:")` connections. | Ten `sqlite3.connect` sites against one close hit in the file; the `session` fixture conn leaks 45 traced conns. | `REQ-001`, `REQ-002`, `REQ-004`; `AC-1`, `AC-2`, `AC-4` | `tests/agent/test_agent_session.py:53` `conn = sqlite3.connect(":memory:")` in fixture `session` (tracemalloc, 45 traces); def-local opens at `:204,:224,:415,:527,:598,:604,:629,:635,:649`; `rg -c 'sqlite3.connect'` 10 vs `rg -c '\.close\(\)'` 1 (checked in Step 2) | itself | Verified |
| `tests/agent/test_session_message_repo.py` | Modify: add teardown closes for every fixture connection. | Fixture and def-local `sqlite3.connect(":memory:")` sites with no close anywhere in the file (six at the evidence revision; five at the Step 10 re-anchor HEAD `06d7176d1`). | `REQ-001`, `REQ-002`, `REQ-004`; `AC-1`, `AC-2`, `AC-4` | `tests/agent/test_session_message_repo.py` `conn = sqlite3.connect(":memory:")` in fixture `grouped_repo` (tracemalloc creation frame, checked in Step 2); sites `:52,:199,:473,:508,:528,:574` at the evidence revision, `:52,:199,:361,:381,:427` at the Step 10 re-anchor HEAD `06d7176d1`; zero `\.close\(\)` hits (checked in Step 2) | itself | Verified |
| `tests/db/test_rag_consistency.py` | Modify: close the `_FakeSQLiteHelper` backing connection created by `_make_rag_db` in the fixtures that consume it. | The helper returns a wrapper over an open conn nothing closes; 57 traced conns. | `REQ-001`, `REQ-002`, `REQ-004`; `AC-1`, `AC-2`, `AC-4` | `tests/db/test_rag_consistency.py:63-69` `_make_rag_db` `conn = sqlite3.connect(":memory:")` … `return _FakeSQLiteHelper(conn)`; second site `:533`; zero close hits (checked in Step 2) | itself | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify: close the connections created by `_make_db` and def-local helper opens that outlive the def. | `_make_db` returns `(conn, _FakeSQLiteHelper(conn))`; 51 traced conns leak from its callers plus frames at `:1297,:1318,:671`. | `REQ-001`, `REQ-002`, `REQ-004`; `AC-1`, `AC-2`, `AC-4` | `tests/rag/ingestion/test_ingester.py:151` `conn = sqlite3.connect(":memory:", check_same_thread=False)` in `_make_db`; tracemalloc frames `:151` (51), `:1297` (14), `:1318` (9), `:671` (6) (checked in Step 2) | itself | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: append one Part 2 decision entry recording the residual warning population, its measured count, and the deferred `filterwarnings` gate question. | The Issue requires the residual-population decision recorded in the governance document. | `REQ-005`; `AC-5`, `AC-6` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md:194` `## Part 2: Needs Confirmation Inventory`, entry format `#### NC-003` onward from `:235` (line numbers re-anchored at the Step 10 post-rebase HEAD `06d7176d1`; `:214`/`:255` at the evidence revision) | `tests/tools/test_check_known_deviation_sync.py`, `tests/tools/test_check_issue_inventory_conformance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/conftest.py` | `:560-590` `guarded_connect` routes every non-exempt connection through `real_connect` and closes nothing; the Plan must not change this guard. | `REQ-006` |
| `tests/mcp_servers/conftest.py` | `:88-97` is the existing close precedent (`opened = dispatch_mod._dedup_store` / `opened.close()` / `dispatch_mod._dedup_store = None`) the Phase 1 teardowns copy. | `REQ-003` |
| `scripts/shared/mcp_dedup.py` | `:154` is the lazy-open creation site and `:368` `def close` the store API teardowns must call; the file itself is not modified. | `REQ-003` |
| `pyproject.toml` | Confirmed free of `filterwarnings`; must stay unchanged (`REQ-006`) and its absence is the reason warnings surface. | `REQ-006` |
| `tools/check_conftest_integrity.py` | Must still report no findings after fixture teardown edits. | `REQ-006` |
| `tools/check_test_taxonomy.py` | Must still report no findings after the five modules change. | `REQ-006` |
| `plans/20261224-223904_taudit005_suppression-allowlist-pruning.md` | Its frozen suppression-allowlist direction is why this Plan closes leaks instead of adding filters; policy input only, no shared lines. | `REQ-006` |
| `plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md` | Its Pending `test_ingester.py:1291-1394` rewrite lands first under the `Depends on` bullet; Phase 5 enumerates the region after that rewrite. | `REQ-002` |
| `docs/test_suite_audit_report.md` | Finding F-002 / Task T-001 hold the audit-era measurement this Plan re-confirms. | Background |

## Acceptance Criteria
- `AC-1` (`REQ-004`): in a filtered full-suite run after the edits, the warnings summary attributes 0 `ResourceWarning: unclosed database` lines to each of the five target modules.
- `AC-2` (`REQ-001`, `REQ-004`): the Execution Status Notes record each module's enumerated leaked sites and the exact before/after commands with counts; the suite-wide `grep -c 'ResourceWarning'` count drops from the recorded baseline (999 at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`) by at least 334.
- `AC-3` (`REQ-006`): the filtered full-suite run is green with no new failure against `tools/known_test_failures_baseline.txt`.
- `AC-4` (`REQ-002`, `REQ-003`): per-module `uv run pytest <file> --collect-only -q` def counts are identical before and after, and each per-module `--cov` run stays green with its `ResourceWarning` count at 0.
- `AC-5` (`REQ-006`): `uv run python tools/check_conftest_integrity.py` and `uv run python tools/check_test_taxonomy.py` report no findings, and `uv run python tools/run_validation_gates.py` passes.
- `AC-6` (`REQ-005`): `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 2 contains the new decision entry in the section's entry format, and `tests/tools/test_check_known_deviation_sync.py` and `tests/tools/test_check_issue_inventory_conformance.py` stay green.

## Tests
- `REQ-001`, `REQ-002`, `REQ-003`: no new test module; regression is per-module `uv run pytest <file> -q --cov=scripts --cov-report=` runs before and after, with `grep -c ResourceWarning` and `--collect-only -q` def counts recorded per module.
- `REQ-004`: the filtered full-suite run `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=` before and after, with warnings-summary file attribution recorded per module.
- `REQ-005`, `REQ-006`: `uv run python tools/check_conftest_integrity.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/run_validation_gates.py`, and the governance-pin tests named in `AC-6`.

## Documentation Impact
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`: one Part 2 entry recording the residual-population decision and the deferred `filterwarnings` gate question (Implementation Target Files row 6). No other `docs/` file changes; `docs/test_suite_audit_report.md` keeps the audit-era numbers as historical record and is not modified.

## Assumptions
- Owner-confirmation item, proceeded with the recommended option: no `filterwarnings` setting is added this cycle; the question `filterwarnings = error::ResourceWarning` for audited directories is recorded as the deferred decision inside the new governance Part 2 entry (`UNK-01`). Suppression would hide the class instead of removing it, against the frozen `taudit005` allowlist direction (`plans/20261224-223904_taudit005_suppression-allowlist-pruning.md`).
- Owner-confirmation item, proceeded with the recommended option: the residual disposition recorded in the governance entry is "keep reducing per-file in later cycles" rather than accepting the residual count permanently, because 334 of 999 warnings are removed in this cycle and the remainder is small enough to enumerate per module later.
- Overlap judgment for `tests/agent/test_agent_session.py` and `tests/agent/test_session_message_repo.py` against the `ctxasm001` Plan (frozen, Pending) and the executed `cmdrm001` Plan (Step 8b post-Freeze check): compatible. `cmdrm001`'s edits are already contained in HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` and its measurements; `ctxasm001` edits context-assembly paths, and this Plan's REQ-001 re-enumerates connect sites at the implementation HEAD, so a `ctxasm001` landing first cannot invalidate the enumeration procedure.
- Overlap judgment for `docs/00_governance/governance_03_issue-and-uncertainty-management.md` against the `ctxasm001` and `cmdrm001` Plans (Step 8b post-Freeze check): compatible. `ctxasm001`'s row modifies the Part 1 entry `AGENT-014` (`plans/20261224-230139_ctxasm001_agent-context-assembly-reduction.md` target row: "Modify: close AGENT-014") and `cmdrm001` is already executed; this Plan appends one new Part 2 entry, in a different part of the document, sharing no entry with either.
- Overlap judgment for `tests/mcp_servers/test_mcp_dispatch.py` against the `mcpsrv006` Plan (frozen, Pending; Step 8b post-Freeze check): compatible. That Plan's target row cites `tests/mcp_servers/test_mcp_dispatch.py:945-963` (helper extraction) and its own `test_mcp_dispatch_concurrency.py`; this Plan's Phase 1 edits fixture teardowns (`:684-710` region and replacement sites `:764,:1214`), sharing no symbol or line with it.
- Overlap judgment for `tests/rag/ingestion/test_ingester.py` against the `taudit002` Plan: sequencing dependency on the shared 1291-1394 region, recorded in `Scope` as a structured `Depends on` bullet; Phase 5 re-enumerates after that rewrite.
- The Issue's example leak site `tests/mcp_servers/test_mcp_dispatch.py:97` is already closed: the def reads `conn = sqlite3.connect(store.db_path)` and its `finally:` block runs `conn.close()` (`tests/mcp_servers/test_mcp_dispatch.py:97-108`, checked in Step 2). The Issue's "no close" claim for that line is corrected; the file's actual leaks are the replaced/re-opened store handles described in Background (Corrected against repository evidence).
- Fixture teardown order safety: pytest tears down fixtures in reverse setup order, so a fixture that requests `monkeypatch` runs its post-`yield` teardown before `monkeypatch` restores patched attributes, making the `REQ-003` close-before-restoration ordering achievable without touching `tests/mcp_servers/conftest.py`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the audited directories later add `filterwarnings = error::ResourceWarning` as a gate. | No owner decision exists; adding the setting is explicitly gated on an owner decision by the Issue's Constraints. | Recorded as the deferred question inside the new governance Part 2 entry (`REQ-005`); an owner decision later lands through a separate Plan. | False |
| UNK-02 | Whether any of the 999 warnings persist after the five modules' teardowns (for example handles whose ownership cannot be assigned to a single fixture under `-n logical`). | Post-implementation warnings-summary attribution is not yet measurable; only the pre-change population is measured. | The governance entry records the measured residual count; if attribution still names test files, file a follow-up Issue per `skills/issue-creator`. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_dispatch.py` | Modify | Low | 12 | High | not applicable (rsynced) |
| `tests/agent/test_agent_session.py` | Modify | Low | 10 | High | not applicable (rsynced) |
| `tests/agent/test_session_message_repo.py` | Modify | Low | 9 | High | not applicable (rsynced) |
| `tests/db/test_rag_consistency.py` | Modify | Low | 4 | High | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low | 14 | High | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Medium | 63 | High | not applicable (rsynced) |

## Design
Path B classification rationale: the Plan has six modification-target files (above the Path A 3-file bound), spans five independent test modules plus a gated governance document, and its teardown-close mechanism must respect per-fixture ownership under `-n logical`. Recorded as a change from the provisional classification.

- Design decision D1 (fix by closing, not suppressing). Alternatives: a `filterwarnings` setting in `pyproject.toml` (hides the class, conflicts with the frozen `taudit005` allowlist direction and the Issue's Constraints) or per-site teardown closes (removes the leak class at its source). Chosen: per-site teardown closes; the gate question stays open as `UNK-01`. Compatibility impact: fixture defs and assertions are untouched; only teardown code and `try/finally` wrappers are added.
- Design decision D2 (dispatch-store close point). Alternatives: closing replaced handles at each replacement site (12 explicit edits, fragile against future replacements) or one teardown close of the currently bound `dispatch_mod._dedup_store` per affected fixture (covers lazily re-opened and test-replaced handles uniformly, mirroring `tests/mcp_servers/conftest.py:94-97`). Chosen: teardown close of the bound store, extended to close the replaced handle where a def re-binds mid-test. Compatibility impact: `tests/mcp_servers/conftest.py` already closes the store it opened; fixture-level closes act on test-rebound handles only, so no double-close across conftest and test fixtures — a teardown sets `dispatch_mod._dedup_store = None` after closing, the same pattern the conftest uses.
- Design decision D3 (governance record). Alternatives: record the disposition in the Plan's Execution Status Notes only (invisible to the governance inventory the Issue targets) or as a Part 2 entry in `governance_03` in the existing `#### NC-0xx` format. Chosen: the governance entry (`REQ-005`), because the Issue's Acceptance Criteria name the governance document as a touched file and the Part 2 inventory is where undecided questions are tracked. Compatibility impact: the entry must satisfy the inventory conformance checks (`tests/tools/test_check_issue_inventory_conformance.py` reads the inventory format).
- Architecture analysis: the five target files are leaf test modules; no module imports them. Their touched collaborators are `scripts/shared/mcp_dedup.py` (`DedupStore.close` at `:368`, called, not modified), `scripts/agent/session_store_repo.py`, and `tests/conftest.py` `guarded_connect` (read-only). `.importlinter` contracts list `source_modules` over `scripts/` packages only, so no contract covers `tests/` (checked in Step 2). `lint-imports` and the heavier graph tools (`grimp`, `pyan3`, `networkx`, `pydeps`) were not run: the consumer set was fully enumerated with `rg` and tracemalloc traces, so no import-graph computation was needed; the lightweight `rg` fallback was used per `rules/skill-runtime.md` Tool availability guard.
- Dependency graphing (consumer list built with `rg` and tracemalloc): the warning population's creation sites are enumerated per module in Background; consumers of the `DedupStore` handle are `scripts/mcp_servers/dispatch.py` (lazy open) and the two conftest fixtures; consumers of `pyproject.toml` `filterwarnings` are none (setting absent). Exactly six files require changes.
- Historical analysis: 30-day churn per target `12 / 10 / 9 / 4 / 14 / 63` commits (`test_mcp_dispatch.py` 12, `test_agent_session.py` 10, `test_session_message_repo.py` 9, `test_rag_consistency.py` 4, `test_ingester.py` 14, `governance_03` 63; checked in Step 2); the governance row is high-churn, so its citations carry quoted content. The post-audit commits `23116acc1`/`526bf505d` already invalidated the audit-era per-file counts, which is why `REQ-001` re-enumerates at the implementation HEAD. `git-fame` and `git bisect` not used: no regression to localize and no authorship dispute.
- Operational dependency inspection: N/A: no port, socket, database-file, or dependency change; `pip-audit` not applicable (no dependency upgrade); `ss` checks not run (no runtime target).
- Consumer scan: N/A: no persisted schema, public API, shared constant, mocked method, or symbol removal; `tools/scan_change_consumers.py` not run.
- Predictable fallout check: module size — not affected: `tools/check_module_size.py` gates `scripts/` and `tools/` files only, and no `scripts/` or `tools/` file gains code; the five test modules (2429, 741, 991, 1591, 2075 lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`) gain only teardown lines. Skill size — not affected: no `rules/` or `skills/` file changes; the governance document is not gated by `tools/check_skill_size.py`. Pinned counts — no test references `ResourceWarning` at all (`rg -n 'ResourceWarning' tests/` reports no match, checked in Step 2), so AC-2's baseline is documentation-only; `tools/known_test_failures_baseline.txt` (7 entries) names none of the five modules, so closes cannot hide a baselined failure. Tool inventory — not affected: no `tools/*.py` added or removed. Generated blocks — not affected: the governance Part 2 section is hand-written, not a generated-reference output.
- Validation quality analysis: N/A: no `scripts/` Python target (the `rules/toolchain.md` section 7 baseline is not run); all targets are test and docs files validated by the suite itself and the governance pin tests named in `AC-6`.

## Implementation steps
1. **Phase 1: `tests/mcp_servers/test_mcp_dispatch.py` teardown closes**
   - [ ] Enumerate the unclosed `DedupStore` constructions and monkeypatched-store paths at the implementation HEAD and record the enumeration in the Execution Status Notes (`REQ-001`; `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Record the module's baseline `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q --cov=scripts --cov-report=` `ResourceWarning` count (`REQ-004`; `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Add teardown closes of the currently bound `dispatch_mod._dedup_store` to the affected fixtures, following the `tests/mcp_servers/conftest.py:94-97` pattern, and close handles replaced mid-test (`REQ-003`; `tests/mcp_servers/test_mcp_dispatch.py`)
   - [ ] Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count (`AC-1`, `AC-4`; `tests/mcp_servers/test_mcp_dispatch.py`)
2. **Phase 2: `tests/agent/test_agent_session.py` teardown closes**
   - [ ] Enumerate the ten `sqlite3.connect` sites against close sites at the implementation HEAD and record the result (`REQ-001`; `tests/agent/test_agent_session.py`)
   - [ ] Record the module baseline warning count with the `--cov` command (`REQ-004`; `tests/agent/test_agent_session.py`)
   - [ ] Add teardown closes for the `session` fixture conn and every def-local open that outlives its def, without changing assertions (`REQ-002`; `tests/agent/test_agent_session.py`)
   - [ ] Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count (`AC-1`, `AC-4`; `tests/agent/test_agent_session.py`)
3. **Phase 3: `tests/agent/test_session_message_repo.py` teardown closes**
   - [ ] Enumerate the fixture and def-local `sqlite3.connect` sites against close sites at the implementation HEAD and record the result (five sites at the Step 10 re-anchor HEAD `06d7176d1`; `REQ-001`; `tests/agent/test_session_message_repo.py`)
   - [ ] Record the module baseline warning count with the `--cov` command (`REQ-004`; `tests/agent/test_session_message_repo.py`)
   - [ ] Add teardown closes to every fixture that opens a connection, including `grouped_repo` (`REQ-002`; `tests/agent/test_session_message_repo.py`)
   - [ ] Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count (`AC-1`, `AC-4`; `tests/agent/test_session_message_repo.py`)
4. **Phase 4: `tests/db/test_rag_consistency.py` teardown closes**
   - [ ] Enumerate the `sqlite3.connect` sites (`_make_rag_db` and `:533`) against close sites and record the result (`REQ-001`; `tests/db/test_rag_consistency.py`)
   - [ ] Record the module baseline warning count with the `--cov` command (`REQ-004`; `tests/db/test_rag_consistency.py`)
   - [ ] Close the `_FakeSQLiteHelper` backing conn in the fixtures that consume `_make_rag_db` after the test body (`REQ-002`; `tests/db/test_rag_consistency.py`)
   - [ ] Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count (`AC-1`, `AC-4`; `tests/db/test_rag_consistency.py`)
5. **Phase 5: `tests/rag/ingestion/test_ingester.py` teardown closes**
   - [ ] After the `taudit002` region rewrite has landed, re-enumerate `_make_db` callers and def-local opens in the 1291-1394 region at the implementation HEAD and record the result (`REQ-001`; `tests/rag/ingestion/test_ingester.py`)
   - [ ] Record the module baseline warning count with the `--cov` command (`REQ-004`; `tests/rag/ingestion/test_ingester.py`)
   - [ ] Add teardown closes for every leaked `_make_db` connection and def-local open (`REQ-002`; `tests/rag/ingestion/test_ingester.py`)
   - [ ] Re-run the module and confirm 0 `ResourceWarning` lines and an unchanged def count (`AC-1`, `AC-4`; `tests/rag/ingestion/test_ingester.py`)
6. **Phase 6: suite recount, governance entry, gates**
   - [ ] Run the filtered full suite before/after comparison (the after run; the before run is recorded in the Validation plan baseline) and record suite-wide `ResourceWarning` counts plus the five modules' warnings-summary attribution (`REQ-004`; `tests/mcp_servers/test_mcp_dispatch.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/db/test_rag_consistency.py`, `tests/rag/ingestion/test_ingester.py`)
   - [ ] Append the Part 2 decision entry to `docs/00_governance/governance_03_issue-and-uncertainty-management.md` in the section's entry format, recording the measured residual count, the keep-reducing disposition, and the deferred gate question (`REQ-005`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Run `uv run python tools/check_conftest_integrity.py`, `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/run_validation_gates.py`; confirm no findings (`AC-5`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Confirm no `pyproject.toml` or `scripts/` file changed and record that no `skills/deploy` hand-off is required (`REQ-006`; `pyproject.toml`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/test_mcp_dispatch.py` | Regression (per-module warnings) | `uv run pytest tests/mcp_servers/test_mcp_dispatch.py -q --cov=scripts --cov-report=` | 0 `ResourceWarning` lines; def count unchanged | 110 `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/agent/test_agent_session.py` | Regression (per-module warnings) | `uv run pytest tests/agent/test_agent_session.py -q --cov=scripts --cov-report=` | 0 `ResourceWarning` lines; def count unchanged | 80 `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/agent/test_session_message_repo.py` | Regression (per-module warnings) | `uv run pytest tests/agent/test_session_message_repo.py -q --cov=scripts --cov-report=` | 0 `ResourceWarning` lines; def count unchanged | 75 `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; 58 lines at the Step 10 re-anchor HEAD `06d7176d1` after commit `1350d356b` removed leaked connections |
| `tests/db/test_rag_consistency.py` | Regression (per-module warnings) | `uv run pytest tests/db/test_rag_consistency.py -q --cov=scripts --cov-report=` | 0 `ResourceWarning` lines; def count unchanged | 64 `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/rag/ingestion/test_ingester.py` | Regression (per-module warnings) | `uv run pytest tests/rag/ingestion/test_ingester.py -q --cov=scripts --cov-report=` | 0 `ResourceWarning` lines; def count unchanged | 57 `ResourceWarning` lines at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/` suite-wide | Regression (filtered full suite) | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=` then `grep -c 'ResourceWarning'` | Count drops from 999 by at least 334; five modules attributed 0 | `20590 passed, 1 skipped, 1043 warnings`; `grep -c 'ResourceWarning'` = 999; attribution 94/69/61/60/50 at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Fixture def counts | Regression (collection) | `uv run pytest <file> --collect-only -q` per module | Identical def counts before and after | `521 tests collected` for the five modules combined at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Integrity and taxonomy tools | Regression (gate) | `uv run python tools/check_conftest_integrity.py`; `uv run python tools/check_test_taxonomy.py` | No findings | No findings at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` (both tools report clean at the audit run) |

## Risks
- **Risk**: a teardown close runs while another def in the same xdist worker still uses a shared connection, breaking a green test → **Mitigation**: the Issue's Constraint pins per-fixture ownership; every close targets a connection created inside the same fixture or def, and `AC-3`'s filtered full-suite green run detects any violation; fixture-scoped conns (`:memory:`) are structurally per-fixture.
- **Risk**: per-file warning attribution drifts between `-n logical` runs and standalone runs (94 vs 110 for `test_mcp_dispatch.py` measured in Step 2), so a single-command AC could misjudge → **Mitigation**: `REQ-004` pins both the per-module `--cov` command and the filtered xdist run, and both must reach the expected outcome.
- **Risk**: the four open Plans touching the same test files (`mcpsrv006`, `ctxasm001`, `cmdrm001`, `taudit002`) land between freezing and implementing this Plan and shift line numbers or def bodies → **Mitigation**: `REQ-001` and each Phase 1-5 first step re-enumerate sites at the implementation HEAD instead of trusting frozen line numbers; the `taudit002` region carries a structured `Depends on` bullet.
- **Risk**: closing a store handle a production path still references (dispatch lazy re-open after close) changes test behavior from clean run to re-open churn → **Mitigation**: the teardown sets `dispatch_mod._dedup_store = None` after closing, matching `tests/mcp_servers/conftest.py:94-97`; production code re-opens lazily by design (`scripts/mcp_servers/dispatch.py:222`), and the module stays green under `AC-4`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | `tests/mcp_servers/test_mcp_dispatch.py` teardown closes | Pending | — | — | |
| 2 | `tests/agent/test_agent_session.py` teardown closes | Pending | — | — | |
| 3 | `tests/agent/test_session_message_repo.py` teardown closes | Pending | — | — | |
| 4 | `tests/db/test_rag_consistency.py` teardown closes | Pending | — | — | |
| 5 | `tests/rag/ingestion/test_ingester.py` teardown closes | Pending | — | — | |
| 6 | Suite recount, governance entry, gates | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-091735
- **Evidence revision**: daebd8cdcb0e3063cbf72c5e401afc84f51b0c05
- **Related target files**: `tests/mcp_servers/test_mcp_dispatch.py`, `tests/agent/test_agent_session.py`, `tests/agent/test_session_message_repo.py`, `tests/db/test_rag_consistency.py`, `tests/rag/ingestion/test_ingester.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; Background per-module counts and re-measurement instruction | `tests/mcp_servers/test_mcp_dispatch.py` | 1, 6 | AC-1, AC-2, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Explicit in issue |
| REQ-003 | Background tracemalloc creation traces for the dispatch module | `tests/mcp_servers/test_mcp_dispatch.py` | 1, 6 | AC-1, AC-2, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet 2; Acceptance Criteria bullets 1 and 2 | `tests/mcp_servers/test_mcp_dispatch.py` | 1, 6 | AC-1, AC-2, AC-4 | `tests/mcp_servers/test_mcp_dispatch.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 1; Background per-module counts and re-measurement instruction | `tests/agent/test_agent_session.py` | 2, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-002 | Required Changes bullet 1; Constraints bullets 3 and 4; AI Implementation Instruction | `tests/agent/test_agent_session.py` | 2, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-004 | Required Changes bullet 2; Acceptance Criteria bullets 1 and 2 | `tests/agent/test_agent_session.py` | 2, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_agent_session.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 1; Background per-module counts and re-measurement instruction | `tests/agent/test_session_message_repo.py` | 3, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-002 | Required Changes bullet 1; Constraints bullets 3 and 4; AI Implementation Instruction | `tests/agent/test_session_message_repo.py` | 3, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-004 | Required Changes bullet 2; Acceptance Criteria bullets 1 and 2 | `tests/agent/test_session_message_repo.py` | 3, 6 | AC-1, AC-2, AC-4 | `tests/agent/test_session_message_repo.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 1; Background per-module counts and re-measurement instruction | `tests/db/test_rag_consistency.py` | 4, 6 | AC-1, AC-2, AC-4 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-002 | Required Changes bullet 1; Constraints bullets 3 and 4; AI Implementation Instruction | `tests/db/test_rag_consistency.py` | 4, 6 | AC-1, AC-2, AC-4 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-004 | Required Changes bullet 2; Acceptance Criteria bullets 1 and 2 | `tests/db/test_rag_consistency.py` | 4, 6 | AC-1, AC-2, AC-4 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 1; Background per-module counts and re-measurement instruction | `tests/rag/ingestion/test_ingester.py` | 5, 6 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-002 | Required Changes bullet 1; Constraints bullets 3 and 4; AI Implementation Instruction | `tests/rag/ingestion/test_ingester.py` | 5, 6 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-004 | Required Changes bullet 2; Acceptance Criteria bullets 1 and 2 | `tests/rag/ingestion/test_ingester.py` | 5, 6 | AC-1, AC-2, AC-4 | `tests/rag/ingestion/test_ingester.py` | Explicit in issue |
| REQ-005 | Required Changes bullet 3; Documentation Impact | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 6 | AC-5, AC-6 | `tests/tools/test_check_known_deviation_sync.py`, `tests/tools/test_check_issue_inventory_conformance.py` | Explicit in issue |
| REQ-006 | Constraints bullets 1 and 2; Testing Expectations | N/A: verification only, no file row | 6 | AC-3, AC-5 | Validation plan Integrity and taxonomy tools row | Explicit in issue |
