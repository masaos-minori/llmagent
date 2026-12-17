## Goal
- Delete the dead FastAPI-dependency module `scripts/mcp_servers/github/github_server_common.py` together with its characterization test file and its `tools/check_docstrings_baseline.txt` line in one commit; migrate nothing — the kv-log behavior `_info` wraps is already provided by `shared/formatters.fmt_kvlog` plus each module's own `Logger`, which is what `github_server.py` itself uses.

## Priority
Medium

## Scope
- **In-Scope**: delete `scripts/mcp_servers/github/github_server_common.py` (836 B, 29 lines); delete `tests/mcp_servers/github/test_server_common.py` (2686 B, 63 lines, 5 tests); delete the single baseline row `mcp_servers/github/github_server_common.py` at `tools/check_docstrings_baseline.txt:155` (revalidation HEAD `f6b52ff6c`; `:156` at the original HEAD `377f13fd7` — see Assumptions).
- **Out-of-Scope**: `scripts/mcp_servers/github/github_server.py` (its `_service` singleton at `:93` and `logger` at `:90` stay — used by the server itself and by `github_service_init.py`); the four empty `APIRouter` stub modules and `_include_routers()` (`mcpsrvrev007`); `scripts/mcp_servers/github/formatter.py` (`mcpsrvrev006`); `github/exception_handlers.py` (live, registered at `github_server.py:187`); any change to the github service singleton construction; `docs/` (nothing names the module).
- **Dependencies**: adjacent to `mcpsrvrev007` (which deletes the four router stubs this module was written for) with no import dependency either way today; landing 005 first makes 007's "no consumers" claim easier to verify, which matches memo1 order. Shared-file note: 005 deletes the baseline row at `tools/check_docstrings_baseline.txt:155`; the later `mcpsrvrev006` (formatter module row `:146` at the revalidation HEAD) and `mcpsrvrev007` (rows `:156-159` for the four stub modules) delete adjacent rows of the same file — they land as separate commits and each re-derives its row position from the post-previous file state.

## Background
- All Issue claims verified at HEAD `377f13fd7` with two anchor corrections, revalidated at HEAD `f6b52ff6c` (2026-12-17) with two anchor shifts recorded in Assumptions. `scripts/mcp_servers/github/github_server_common.py` is 836 B / 29 lines: a shebang + module docstring, `from typing import Any`, a top-level `from mcp_servers.github.github_service_dispatch import GitHubService`, and the two helpers `_get_service()` (`:16-20`, function-local import of `mcp_servers.github.github_server._service`) and `_info()` (`:23-27`, function-local imports of `shared.formatters.fmt_kvlog` and `github_server.logger`) — matching the Issue snippet.
- Reference sweep (`rg -n "github_server_common" scripts tests tools docs registry`): 5 matches total — the module's own docstring (`scripts/.../github_server_common.py:2`), the test file (`tests/.../test_server_common.py:3,7,19`), and the baseline row (`tools/check_docstrings_baseline.txt:155` at the revalidation HEAD). Correction 1: the Issue cites the baseline row as `:159` and counts "five matches" for scripts+tests only; the live row was `:156` at the original HEAD and `:155` after the 017 commit shifted it, and scripts+tests actually contain 4 matches. Zero production importers.
- `_get_service` consumers: `rg -n "_get_service" scripts tests` matches only the module (docstring `:7`, def `:16`) and its test (`:5,7,8,19,24,27,28,32,34` region). No `Depends(_get_service)` anywhere; `github_server.py` defines exactly three routes — `:211 @app.get("/health")`, `:284 @app.get("/v1/tools")`, `:316 @app.post("/v1/call_tool", response_model=CallToolResponse)` — and reads the singleton directly (`:93 _service: GitHubService = build_service(_cfg)`, `:269 _service.get_dispatch_table()`), logging through its own module-level logger (`:90 logger = Logger(__name__, "/opt/llm/logs/github-mcp.log")`). `_info` consumers: only the module def and the test import.
- The test's docstring claim (`test_server_common.py:5-7`, "consumed by all four domain server modules ... via `from mcp_servers.github.github_server_common import ...`") is checkably false: `github_server_file.py` (447 B), `github_server_issues.py` (452 B), `github_server_pull_requests.py` (521 B), `github_server_repository.py` (482 B) are 14-15 line stubs whose only executable statement is `router = APIRouter()`; none imports `github_server_common` (reference sweep contains no match in them). The stubs themselves are `mcpsrvrev007`'s deletion targets.
- Test file verified as described: 5 tests (`test_returns_the_module_singleton_instance`, `test_returned_object_is_a_github_service`, `test_logs_message_with_kv_formatted_kwargs`, `test_logs_message_with_no_kwargs`, `test_none_valued_kwargs_are_omitted`); `tests/mcp_servers/github/test_server_common.py` collects 5 of the 656 collected in `tests/mcp_servers/github`. Correction 2: the Issue's "keeps its 19 remaining test files" is wrong — the directory contains 23 test files at HEAD (all with `def test_`), so the post-deletion count is 22 test files and 651 collected tests.
- Baseline coupling verified as stated: the row records status "empty description" for the module; `tools/check_docstrings.py` fails on baseline entries naming a missing module (the same coupling the `mcprev010` batch recorded), so file deletion and row deletion must land in the same commit. No entry exists in `tools/check_module_size_baseline.txt` (empty file) or `registry/manifests/` (`rg` empty); no `docs/` file names the module (`rg -l ... docs` empty).
- Deploy behavior verified: `deploy/deploy.sh:76` rsyncs `scripts/` with `--delete`, so the deployed copy of the deleted module is removed automatically on the next deploy; no migration or cleanup step is needed.
- History context (Issue Background, confirmed by content): the module existed to back the four domain router groups that `mcpsrvrev007` deletes; with the routers gone the FastAPI-dependency layer lost every consumer. The safety argument for deletion-not-reservation also checks out: `_get_service` returns the singleton with no auth/readiness gate, so reusing it on a future route would bypass the audited `call_tool` path (`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md:76` describes that guarded path).

## Problem
- The module is a FastAPI-dependency layer for routes that no longer exist: zero production importers, and both helpers reach into `github_server` module globals (`_service`, `logger`) through function-local imports — private-name coupling kept alive only by a test. The test locks that coupling while protecting no production path (`test_server_common.py:30` asserts `result is github_server._service`), and its docstring actively misinforms: it tells a maintainer four modules depend on the helpers, which is false and would discourage the deletion or invite re-adding the empty router stubs.

## Reason for Change
- Repository convention: a module with zero production consumers is removed together with its tests and its baseline line rather than kept as a placeholder (the rule applied to the `mcprev010` signpost deletions). Here the stale docstring is actively misleading and `_get_service` is an unsafe pattern to reserve (it bypasses the audited `call_tool` guards), so keeping it costs more than deleting it.

## Implementation Intent
- Delete the three files/rows named in Scope in one commit and verify by grep + `tools/check_docstrings.py`; migrate nothing. (`Issue AI Implementation Instruction`: "Delete the module, its characterization test file, and the single check_docstrings_baseline.txt line in one commit. Do not migrate the helpers anywhere.")

## Requirements
- `REQ-001`: `scripts/mcp_servers/github/github_server_common.py` and `tests/mcp_servers/github/test_server_common.py` are deleted; no replacement, re-home, or migration of `_get_service`/`_info` is created (Issue Implementation Intent bullets 1-2, 4).
- `REQ-002`: the baseline row `mcp_servers/github/github_server_common.py` (`tools/check_docstrings_baseline.txt:155` at the revalidation HEAD) is removed in the same commit as the module deletion, because `tools/check_docstrings.py` fails on a baseline entry naming a missing module (Issue Required Changes bullet 2, Constraints bullet 1).
- `REQ-003`: acceptance statics: `rg -n "github_server_common|_get_service" scripts tests tools` returns no match; `rg -n "github_server_common" tools/check_docstrings_baseline.txt` empty; `uv run python tools/check_docstrings.py` reports no new failure; `uv run python tools/check_module_size.py` ALL OK; `tools/check_docstrings_baseline.txt` keeps its remaining 250 rows in original order (Issue Acceptance bullets 1-3).
- `REQ-004`: untouched-file proof: `git diff` shows no change to `github_server.py`, `github_service_dispatch.py`, `exception_handlers.py`, or the 22 remaining `tests/mcp_servers/github/` files (Issue Constraints bullets 2-4, Required Changes bullet 3).
- `REQ-005`: regression proof: `uv run pytest tests/mcp_servers/github -q` collects 651 (656 minus the 5 deleted) and passes; `uv run pytest tests/mcp_servers`, then the full marker-filtered suite; static gates `uv run ruff check scripts tests`, `uv run mypy scripts` clean (Issue Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server_common.py` | Delete | Dead FastAPI-dependency layer with zero production importers | REQ-001, REQ-003 | `rg -n github_server_common` = self + test + baseline row only | deletion proven by the post-delete suite runs | Verified |
| `tests/mcp_servers/github/test_server_common.py` | Delete | Characterization test whose subject and docstring justification are dead/false | REQ-001, REQ-005 | 5 collected tests at `tests/mcp_servers/github/test_server_common.py`; docstring `:5-7` false vs the 14-15-line router stubs | n/a (file itself is the test) | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the one row at `:155` (revalidation HEAD; `:156` at the original HEAD) | Checker fails on baseline entries naming missing modules | REQ-002, REQ-003 | `tools/check_docstrings_baseline.txt:155` row `empty description` | `tests/tools` docstrings-checker tests, `tools/check_docstrings.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_server.py` | The module the deleted helpers reached into: `:90` logger, `:93` `_service`, `:211/:284/:316` routes with no `Depends(_get_service)` — proves zero consumers; must stay unchanged | REQ-001, REQ-004 |
| `scripts/mcp_servers/github/github_server_file.py` | Sample router stub (14 lines, only `router = APIRouter()`): disproves the test docstring's four-importer claim | Background verification |
| `scripts/mcp_servers/github/github_service_dispatch.py` | The module the deleted file imported `GitHubService` from; must stay unchanged | REQ-004 |
| `scripts/mcp_servers/github/exception_handlers.py` | Live handlers registered at `github_server.py:187` — explicitly not part of this deletion | Out-of-Scope proof |
| `tests/mcp_servers/github/test_github_server_endpoints.py` | Exercises the three real routes; must keep passing unchanged | REQ-004, REQ-005 |
| `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md` | `:76` documents the audited `call_tool` path that a reserved `_get_service` route would bypass — the delete-don't-reserve rationale | Reason for Change |
| `deploy/deploy.sh` | `:76` rsync `scripts/` with `--delete`: deployed copy is removed automatically, no extra cleanup step | Operational verification |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-003): `rg -n "github_server_common|_get_service" scripts tests tools` is empty; `rg -n "github_server_common" tools/check_docstrings_baseline.txt` is empty; both deleted paths are gone from `git status` (staged deletions).
- AC-2 (REQ-002): `uv run python tools/check_docstrings.py` exits clean (no baseline-entries-for-missing-modules failure) and the baseline file contains its remaining 250 rows in original order (`wc -l` = 250, down from 251 at the revalidation HEAD); `uv run python tools/check_module_size.py` ALL OK.
- AC-3 (REQ-004): `git diff --stat` lists exactly the three Scope paths; `tests/mcp_servers/github/` still holds 22 test files and `test_github_server_endpoints.py` passes.
- AC-4 (REQ-005): `uv run pytest tests/mcp_servers/github -q` collects 651 and passes (656 at HEAD minus 5; re-capture at execution time if earlier batch commits changed the baseline); `uv run pytest tests/mcp_servers` and the full marker-filtered suite pass; `uv run ruff check scripts tests` and `uv run mypy scripts` clean; `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No new tests (deleting an unreachable module removes no reachable coverage — Issue Testing Expectations final bullet). Sequence: `uv run pytest tests/mcp_servers/github -q` before and after (656 -> 651 collected at HEAD; the only delta is the 5 tests of the deleted file), then `uv run pytest tests/mcp_servers`, then `uv run pytest` (marker-filtered per `rules/toolchain.md` section 7).
- Execution-order note: `mcpsrvrev001`-`004` land before 005 (memo1 order); 002 removes 12 collected tests in `tests/mcp_servers` but none in `tests/mcp_servers/github`, so the github collect baseline stays 651 unless a sibling changed it — re-capture, do not hard-assert.

## Documentation Impact
None: `rg -l "github_server_common" docs` is empty at HEAD and no docs file is edited, so the `rules/tool-gates.md` docs checkers are not run for edit reasons. The `docs/22_mcp/mcp_04_01_web-search-file-read-github.md` router paragraph belongs to `mcpsrvrev007`, not this Plan (Issue Documentation Impact). The standing `run_validation_gates.py --full` still covers docs consistency.

## Assumptions
- Owner-confirmation items proceeded with the recommended option (delete, do not reserve), recorded for override: (1) Issue Question 1 — no evidence in `docs/`, `registry/`, or tests records a plan to restore the four domain route groups as FastAPI routes; `mcp_04_01` documents github tools only through `/v1/call_tool`; additionally reserving `_get_service` is actively unsafe (ungated singleton exposure bypassing the audited `call_tool` guards). If routes ever return, the dependency will be written against the live design, not restored from history (Issue Reason for Change, last bullet). (2) Issue Question 2 — `_info`'s `fmt_kvlog` format is not a unique contract: the same kv-log idiom is already used via `shared.formatters.fmt_kvlog` plus module-level `Logger` objects in `github_server.py` and other servers, so the helper is duplicated sugar, not a contract to document; the surviving primitives are already documented in the `shared` docs domain.
- Verification corrections recorded against the Issue: baseline row is at `:156` (not `:159`); scripts+tests reference matches are 4 (not 5 — the 5th match is the baseline row itself, which the Issue's own Target Files already lists); post-deletion `tests/mcp_servers/github/` keeps 22 test files (not 19 — the directory holds 23 test files at HEAD). All substantive claims (zero production importers, false test docstring, three real routes with no `Depends(_get_service)`, baseline coupling, no manifest/docs references) re-verified and hold.
- Revalidation at HEAD `f6b52ff6c` (2026-12-17, Step 3a of this conversion) recorded two evidence shifts, both anticipated by the Risks row-lookup rule: (1) the 017 commit `6d8aa4f64` deleted the `mcp_servers/cicd/cicd_service.py` baseline row (`:113`), moving this Plan's row to `:155` (file total 251 rows, 250 after this Plan's deletion); (2) the 001 commit `05cf7ef40` shortened `github_server.py` by two lines, shifting its anchors (`:90` logger, `:93` `_service`, `:187` `setup_exception_handlers(app)`, routes `:211`/`:284`/`:316`, `:269` `get_dispatch_table()`). The `github_server_common.py` internal anchors (`:7`, `:16-20`, `:23-27`) and the sweep/test-file anchors (`test_server_common.py:3,7,19`; assert at `:30`) were re-confirmed unchanged, and `uv run pytest tests/mcp_servers/github --collect-only` collects 656 at this HEAD.
- Step 8b overlap judgment at freeze: the post-freeze overlap report lists 1 finding — `tools/check_docstrings_baseline.txt` is targeted by 3 Frozen Plans at once: `plans/20261216-161542_crawlrev011_merge-crawler-wrapper-modules.md`, `plans/20261216-211934_flowrev020_move-port-below-commands.md`, and this Plan. Judgment: compatible — the three Plans edit mutually distinct rows of one file: crawlrev011 removes the two `rag/ingestion/` rows, flowrev020 renames the `agent/commands/output_port.py` row and removes the `agent/services/io_ports.py` row (`:18`/`:59` region), and this Plan removes the `mcp_servers/github/github_server_common.py` row (`:156` at HEAD). No `Depends on` ordering exists between them; each lands as its own commit and each implementer locates rows by their module-path token, so row deletions by other Plans do not invalidate the lookup. Forward exclusion recorded: the future `mcpsrvrev006` (row for `mcp_servers/github/formatter.py`, `:146` at the revalidation HEAD) and `mcpsrvrev007` (rows `:156-159` at the revalidation HEAD, the four router stubs) will also delete rows of this file adjacent to this Plan's edit; same rule — separate commits, token-located rows, memo1 order. Also (2026-12-17, `mcpsrvrev008`): `plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md` removes the `shared/action_result.py` row (HEAD `:232`) of the same file — distant, distinct rows, compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the four github domain route groups are meant to return as FastAPI routes someday (Issue Question 1) | No maintainer statement; docs/registry/tests contain no such plan | Proceed with deletion per recommendation; a future route group designs its own gated dependency against the audited call_tool path | False |
| UNK-02 | Whether `_info`'s kv-log wording is a log-format contract that should be documented (Issue Question 2) | No maintainer statement | Proceed with deletion; the surviving `fmt_kvlog` + `Logger` primitives already express the format and are documented in the shared docs domain | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/github_server_common.py` | Delete | Low: zero production importers (verified sweep) | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_server_common.py` | Delete | Low: removes 5 tests of an unreachable module | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: one row removal kept in lockstep with the module deletion | 12 | High (100% single author) | not applicable (not rsynced) |

## Design

This task is classified as **Path A** (small task): three files, deletion-only plus one baseline row removal, zero behavior change, no live symbol touched. Path B machinery is unnecessary — every claim is greppable and the untouched-file proof is a diff-scope check.

Key design decisions:
1. **Delete, do not re-home**: `_info` is sugar over `shared.formatters.fmt_kvlog` + the module's own `Logger` — the exact combination `github_server.py:92` already uses — so migration would duplicate an existing primitive (Issue Implementation Intent bullet 4; Assumptions Q2).
2. **Delete, do not reserve** `_get_service`: it exposes the singleton with no auth/readiness gate, unsafe to reserve for hypothetical routes; no artifact in the repo records such a plan (UNK-01).
3. **Atomicity rule**: module + test + baseline row land in one commit because `tools/check_docstrings.py` fails on a baseline entry naming a missing module — the same coupling recorded for `mcprev010`. Splitting would break the checker for any intermediate commit.
4. **Baseline edit is row deletion only**: remove line `:155` (token-located by module path), leave the remaining 250 rows byte-identical and in order; no status changes elsewhere. The tools baseline file is not a docs file, so docs gates stay out of scope.

Historical analysis: the module was written to back the four domain router groups; `mcpsrvrev007` (the sibling Issue) deletes the stubs and documents why consumers vanished. 005-before-007 order (memo1 order) removes the helpers first, making 007's zero-consumer claim for the stubs even easier to verify. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: the suite currently covers the module only through its own 5 characterization tests (the sweep shows no other test imports the module); deleting it removes zero coverage of reachable behavior. `tests/mcp_servers/github/test_github_server_endpoints.py` and the auth/security suites keep pinning the three real routes, so the reachable github-mcp surface remains fully covered after the deletion.

Operational dependency inspection: `deploy/deploy.sh:76` rsyncs `scripts/` with `--delete`, so the stale deployed copy is removed automatically; tests/tools paths are not deployed; no config key, migration, or service behavior change. No user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: Delete module, test, and baseline row in one commit**
   - [ ] Delete `scripts/mcp_servers/github/github_server_common.py` and `tests/mcp_servers/github/test_server_common.py`; remove the single row `mcp_servers/github/github_server_common.py` from `tools/check_docstrings_baseline.txt` (row `:155` at the revalidation HEAD `f6b52ff6c`; token-located, re-derive from the current file). Run `rg -n "github_server_common|_get_service" scripts tests tools` (expect empty), `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run ruff check scripts tests`, `uv run mypy scripts`, and `uv run pytest tests/mcp_servers/github -q` (651 collected). Stage the three paths and commit as one change (the baseline coupling forbids splitting; see Release units). (REQ-001 to REQ-004)
2. **Phase 2: Full validation and report**
   - [ ] Run `uv run pytest tests/mcp_servers -q`, the full marker-filtered suite, AC-1 to AC-4 checks (`git diff --stat` scope = exactly the three paths; baseline `wc -l` 251; 22 remaining github test files), then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02 dispositions. (AC-1 to AC-4)

### Release units
**Unit**: module + test + baseline row | **Phases**: 1 | **Reason**: `tools/check_docstrings.py` fails on any commit that deletes the module but keeps its baseline row (or vice versa); the three paths are only valid together, so a finer split would ship a checker-breaking intermediate state. Phase 2 is validation/report only. This commit is separate from `mcpsrvrev001`-`004` and `mcpsrvrev007` (memo1 order; shared-baseline-file hygiene with 006/007).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Absence proof | Static | `rg -n "github_server_common|_get_service" scripts tests tools` | Empty (AC-1) |
| Docstrings checker | Static | `uv run python tools/check_docstrings.py` | Clean — no baseline entry naming a missing module (AC-2) |
| Baseline integrity | Static | `rg -n "github_server_common" tools/check_docstrings_baseline.txt`; `wc -l tools/check_docstrings_baseline.txt` | Empty; 250 rows (down from 251 at the revalidation HEAD) (AC-2) |
| Diff scope | Static | `git diff --stat` for the commit | Exactly the three Scope paths (AC-3) |
| Github suite delta | Unit | `uv run pytest tests/mcp_servers/github -q` before/after | 656 -> 651 collected, all pass (AC-4) |
| Server packages | Unit | `uv run pytest tests/mcp_servers -q`; `uv run pytest` (marker-filtered) | Execution-time baselines green (AC-4) |
| Static gates | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run python tools/check_module_size.py`; `uv run vulture scripts/ --min-confidence 80` | Clean / ALL OK / no new finding |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: a hidden consumer references the module dynamically (string import, plugin manifest). **Mitigation**: four-tree sweep (`scripts tests tools docs registry`) found only self/test/baseline matches; `registry/manifests` checked explicitly; the github server package imports (`tests/mcp_servers/github`) all execute in the suite, so a missed import fails immediately at collection.
- **Risk**: baseline row deletion order shifts due to earlier batch commits editing the same file. **Mitigation**: 005 is the first batch Plan to edit the baseline; 006/007 inherit the re-derivation rule from this Plan's Step 8b note. The row is located by its module path token, not by hard-coded line number.
- **Risk**: the deletion tempts removing `github_server.py`'s `_service`/`logger` as "now unreferenced". **Mitigation**: REQ-004 diff-scope check — they are used at `github_server.py:271` etc. and stay; the commit touches exactly three paths.
- **Residual**: UNK-01/UNK-02 proceed on recommended deletion; a future domain-route redesign builds a gated dependency fresh, not a restoration.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete module + test + baseline row (one commit) | Completed | — | 20261217-153339 | REQ-001 to REQ-004 |
| 2 | Full validation and report | Completed | — | — | AC-1 to AC-4 Full validation 2026-12-17: tests/mcp_servers 4791 passed + 4 skipped; full suite 19986 passed + 10 skipped; run_validation_gates.py --full all Pass; AC-1 sweep empty, AC-2 baseline 250 rows + checker clean, AC-3 diff scope 3 paths, AC-4 github suite 651; UNK-01/UNK-02 proceed on recommended deletion |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-144713_01_scripts_mcp_servers_github_github_server_common.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-144713_02_tests_mcp_servers_github_test_server_common.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-144713_03_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174005_mcpsrvrev005_delete-dead-github-common.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-074829
- **Evidence revision**: f6b52ff6cfeced48cbb14d876ef072f71db0f3d0
- **Related target files**: `scripts/mcp_servers/github/github_server_common.py`, `tests/mcp_servers/github/test_server_common.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent bullets 1-2/4, AI Implementation Instruction | `scripts/mcp_servers/github/github_server_common.py`, `tests/mcp_servers/github/test_server_common.py` | 1 | AC-1 | Absence proof row | Explicit in issue |
| REQ-002 | Issue Required Changes bullet 2, Constraints bullet 1 | `tools/check_docstrings_baseline.txt` | 1 | AC-2 | Docstrings checker / baseline integrity rows | Explicit in issue |
| REQ-003 | Issue Acceptance bullets 1-3 | all three targets | 1, 2 | AC-1, AC-2 | Static rows | Explicit in issue |
| REQ-004 | Issue Constraints bullets 2-4, Required Changes bullet 3 | N/A: no edit — preservation rows in Reference Files | 1, 2 | AC-3 | Diff scope row | Explicit in issue |
| REQ-005 | Issue Testing Expectations | N/A: existing tests | 1, 2 | AC-4 | Github suite delta row | Explicit in issue (file-count claim corrected 19 -> 22) |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-144713 -->
