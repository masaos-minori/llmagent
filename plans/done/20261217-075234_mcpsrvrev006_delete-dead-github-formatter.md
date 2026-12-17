## Goal
- Delete the dead, contradictory dry-run helper `scripts/mcp_servers/github/formatter.py` together with its test file and its `tools/check_docstrings_baseline.txt` line in one commit; the shipped github dry-run wording (the JSON form built by `github_service_dispatch_writes.py::_dry_run_preview`) and the three-style contract test stay untouched and become the single documented source for the concept.

## Priority
Medium

## Scope
- **In-Scope**: delete `scripts/mcp_servers/github/formatter.py` (335 B, 11 lines, one function `dry_run_preview`); delete `tests/mcp_servers/github/test_formatter.py` (4 tests); delete the single baseline row `mcp_servers/github/formatter.py` at `tools/check_docstrings_baseline.txt:146` (revalidation HEAD `6d83ce535`; `:147` at the original HEAD `377f13fd7` — see Assumptions).
- **Out-of-Scope**: `github_service_dispatch_writes.py` `:99-102` (`_dry_run_preview`, the JSON static method) and `:122` (its call site) — shipped contract; `tests/mcp_servers/test_dry_run_contract.py` — the wording-independent three-style authority; `scripts/mcp_servers/git/format_output.py` bracket wording (live, tested); the file servers' `Dry-run:` prefix wording; the `preview_capability` field set and `ExecutionMode.preview` semantics (`shared/tool_metadata.py`, `shared/execution_mode.py`); cicd dry-run wording (`tests/mcp_servers/cicd/test_cicd_mcp_service.py`).
- **Dependencies**: independent of other `mcpsrvrev` items functionally. It shares `tools/check_docstrings_baseline.txt` with `mcpsrvrev005` (already landed: it removed the `github_server_common.py` row at `:155` of HEAD `f6b52ff6c`), Frozen Plans `crawlrev011` (two `rag/ingestion/` rows) and `flowrev020` (two `agent/` rows), and the future `mcpsrvrev007` (four stub rows `:155-158` at the revalidation HEAD): this Plan removes row `:146`, all edits are token-located and mutually distinct. Landing 006 after 005 (memo1 order) means the row's live position is `:146` (the 017 commit moved it from `:147`; 005 removed a later row); each implementer locates the row by its module-path token, never a hard-coded number.

## Background
- All Issue claims verified at HEAD `377f13fd7` with two anchor corrections. `scripts/mcp_servers/github/formatter.py` is 335 B / 11 lines: a five-line docstring ("Presentation helpers extracted from service.py. / dry_run_preview: formats a dry-run operation preview string.") plus `dry_run_preview(preview: str) -> str` returning `f"[DRY RUN] The following would be executed:\n{preview}"` — matching the Issue snippet.
- Importers (`rg -n "github.formatter" scripts tests docs tools`): the module's own docstring (`:1`), the test file (`:3` docstring, `:13` import), and the baseline row (`:147`). Production importers: zero. Correction 1: the Issue cites the baseline row as `:150`; the live row is `tools/check_docstrings_baseline.txt:147` (`missing separator`).
- The shipped github dry-run path is verified: `github_service_dispatch_writes.py:100` `def _dry_run_preview(preview: str) -> str:` (`:99` is the `@staticmethod` decorator) returning `_json_dumps({"preview": preview, "dry_run": True})`, called at `:122` inside `_execute_with_dry_run` behind `self._assert_allowed_repo(...)`. `tests/mcp_servers/github/test_service_dispatch.py:559` (class region `:559-632`) locks the exact JSON form (`'{"dry_run":true,"preview":"Would update PR #4 in org/repo: ...'` asserted at `:575`).
- The three-style wording family is verified: `tests/mcp_servers/test_dry_run_contract.py:5-7` states the contract is wording-independent with "three different styles" (mcpai005 REQ-004/REQ-010); `FAMILIES` at `:26-30` pairs `("git_commit", "bracket")`, `("write_file", "prefix")`, and `(sorted(GITHUB_WRITE_TOOLS)[0], "json")`; `WORDINGS` at `:32-36` defines bracket `"[DRY RUN] {tool}: no change"`, prefix `"Dry-run: {tool} [no change]"`, and the json form. Correction 2: the Issue cites the enumeration region as `:26-36` and `:29` for the github pair — the live tables are `FAMILIES:26-30` / `WORDINGS:32-36` and the github pair sits at `:29`; substantively identical.
- `[DRY RUN]` literal footprint (`rg -l`): `git/format_output.py` (live bracket wording, `:217,226,260,441`), the dead `github/formatter.py`, `tests/mcp_servers/test_dry_run_contract.py` (bracket style), and git/github test files (`test_git_security_compliance.py`, `test_git_write_postconditions.py`, `test_format_output.py`, `test_mcp_git.py`, `test_formatter.py`); zero matches in `docs/` (Issue claim verified).
- The test file's own docstring admits the deadness (`test_formatter.py:5-6`: "dry_run_preview has no existing callers or test coverage ... during the 04_refactor.md sweep"), and its `:20-21` test name/docstring calls the bracket banner "the standard prefix" — a wording claim the cross-family contract test contradicts for the github family (json). 4 tests verified: `test_wraps_preview_with_standard_prefix`, `test_preserves_multiline_preview_verbatim`, `test_empty_preview`, `test_return_type_is_str`; `tests/mcp_servers/github/test_formatter.py` + `tests/mcp_servers/test_dry_run_contract.py` collect 16 (4 + 12) at HEAD.
- Substring footprint of `dry_run_preview` (`rg -n`): after the deletion, remaining matches are the shipped method and call (`github_service_dispatch_writes.py:100,122`) plus unrelated test-method-name substrings (`tests/mcp_servers/github/test_service_dispatch.py:559`, `tests/mcp_servers/shell/test_shell_mcp_service.py:837`, `tests/tools/test_finalize_plan.py:68` — the Plan tool's own dry-run preview, a different concept). No production module imports the deleted symbol.
- Baseline coupling and deploy behavior verified as in `mcpsrvrev005`: `tools/check_docstrings.py` fails on baseline entries naming missing modules, so file + row land in the same commit; `deploy/deploy.sh:76` rsyncs `scripts/` with `--delete`, removing the deployed copy automatically. No `registry/manifests` or `docs/` reference to the module (re-verified: `rg -l "github/formatter|github.formatter" docs` empty).

## Problem
- The module is dead and holds a second, contradictory implementation of a concept the repository has already decided is a three-style family with github pinned to `json`. Its name (`formatter.py`) and docstring make it the first thing a contributor reaches for when changing github dry-run output, and editing it changes nothing observable. Its 4 characterization tests make the dead module look maintained while asserting a bracket banner "standard prefix" that the shipped contract test contradicts for the same tool family — two tests document incompatible wording for github-mcp.

## Reason for Change
- Deletion, not consolidation: the surviving implementation is a static method on `WriteDispatchOps`, reachable only through the dispatch table that carries the audit and allowlist guards (`github_service_dispatch_writes.py:122` sits behind `_assert_allowed_repo`); moving `dry_run_preview` into the service would add a fourth wording style or duplicate the pinned JSON one, both contradicting the recorded three-style contract. Same zero-consumer deletion rule as `mcprev010` and `mcpsrvrev005`; this is the smallest, least ambiguous deletion case in the batch.

## Implementation Intent
- Delete the three paths in Scope in one commit; migrate nothing; leave the shipped JSON path and the contract test byte-identical. (`Issue AI Implementation Instruction`: "Delete the module, its test file, and the single baseline line in one commit. Do not merge the function into the service module, and do not touch the cross-family dry-run contract test.")

## Requirements
- `REQ-001`: `scripts/mcp_servers/github/formatter.py` and `tests/mcp_servers/github/test_formatter.py` are deleted; `dry_run_preview` is not re-homed into `github/`, `file/`, or any service module (Issue Implementation Intent bullets 1-2, Constraints bullet 3).
- `REQ-002`: the baseline row `mcp_servers/github/formatter.py` (`tools/check_docstrings_baseline.txt:146` at the revalidation HEAD; `:147` at the original HEAD) is removed in the same commit as the module deletion (Issue Required Changes bullet 3, Constraints bullet 1).
- `REQ-003`: untouched-file proof: `github_service_dispatch_writes.py` (`:99-102`, `:122`), `tests/mcp_servers/test_dry_run_contract.py`, `git/format_output.py`, the file-server prefix wording, and the cicd dry-run tests stay byte-identical; `git diff --stat` lists exactly the three Scope paths (Issue Constraints bullets 2/4/5, Out-of-Scope).
- `REQ-004`: acceptance statics: `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs` returns no match; `rg -n "github.formatter|github/formatter" scripts tests tools docs` returns no match; `rg -n "formatter" tools/check_docstrings_baseline.txt` no longer lists `mcp_servers/github/formatter.py` (other `formatter.py` rows — `mcp_servers/file/write_formatter.py` `:131`, `mcp_servers/file/delete_formatter.py` `:122` at the revalidation HEAD — must remain); `uv run python tools/check_docstrings.py` reports no new failure; `uv run python tools/check_module_size.py` ALL OK (Issue Required Changes bullets 1-2, Acceptance bullets 2-3, Dependencies bullet — delete only the intended row).
- `REQ-005`: regression proof: `uv run pytest tests/mcp_servers/test_dry_run_contract.py` passes unchanged (12 collected) — run first; `uv run pytest tests/mcp_servers/github -q` collects 4 fewer than its execution-time pre-commit count (HEAD baseline 656; 651 if `mcpsrvrev005` has already landed, so 647 in memo1 order — assert the delta, not the absolute); then `uv run pytest tests/mcp_servers`, then the full marker-filtered suite; static gates `uv run ruff check scripts tests`, `uv run mypy scripts` clean (Issue Testing Expectations).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/github/formatter.py` | Delete | Dead module whose wording contradicts the pinned github `json` style | REQ-001, REQ-004 | `rg "github.formatter"` = self + test + baseline row only | post-deletion suite runs | Verified |
| `tests/mcp_servers/github/test_formatter.py` | Delete | 4 tests characterizing a function nobody calls; wording claim contradicts the contract test | REQ-001, REQ-005 | `test_formatter.py:5-6` self-admits zero callers; 4 collected | n/a (file itself is the test) | Verified |
| `tools/check_docstrings_baseline.txt` | Modify: remove the one row at `:146` (revalidation HEAD; `:147` at the original HEAD) | Checker fails on baseline entries naming missing modules | REQ-002, REQ-004 | `tools/check_docstrings_baseline.txt:146` row `missing separator` | `tools/check_docstrings.py`, `tests/tools` docstrings-checker tests | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/github/github_service_dispatch_writes.py` | `:99-102` JSON `_dry_run_preview` + `:122` guarded call — the shipped contract that stays; proves no consumer exists for the deleted helper | REQ-003 |
| `tests/mcp_servers/test_dry_run_contract.py` | `:5-7` wording-independence, `FAMILIES:26-30` / `WORDINGS:32-36` pin github to `json`; must stay byte-identical and passes first | REQ-003, REQ-005 |
| `tests/mcp_servers/github/test_service_dispatch.py` | `:559-632` locks the exact JSON preview string (`:575`); unchanged | REQ-003, REQ-005 |
| `scripts/mcp_servers/git/format_output.py` | Live bracket wording (`:217,226,260,441`) — proves the bracket style already has its home; unchanged | REQ-003 |
| `tests/mcp_servers/git/test_format_output.py` | Asserts the git bracket wording; deleting the github formatter must not change git behavior | REQ-003, REQ-005 |
| `deploy/deploy.sh` | `:76` rsync `scripts/ --delete`: deployed copy removed automatically | Operational verification |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-004): `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs` is empty; `rg -n "github.formatter|github/formatter" scripts tests tools docs` is empty; both deleted paths staged as deletions.
- AC-2 (REQ-002, REQ-004): `rg -n "mcp_servers/github/formatter.py" tools/check_docstrings_baseline.txt` is empty while the `mcp_servers/file/write_formatter.py` and `mcp_servers/file/delete_formatter.py` rows survive; baseline file loses exactly one row (`wc -l` down by 1 from its execution-time pre-commit count); `uv run python tools/check_docstrings.py` clean; `uv run python tools/check_module_size.py` ALL OK.
- AC-3 (REQ-003): `git diff --stat` lists exactly the three Scope paths; `git diff -- scripts/mcp_servers/github/github_service_dispatch_writes.py tests/mcp_servers/test_dry_run_contract.py scripts/mcp_servers/git/format_output.py` is empty.
- AC-4 (REQ-005): `uv run pytest tests/mcp_servers/test_dry_run_contract.py -q` (12 collected) passes first; `uv run pytest tests/mcp_servers/github -q` passes with 4 fewer tests than its execution-time pre-commit count; `uv run pytest tests/mcp_servers` and the full marker-filtered suite pass; `uv run ruff check scripts tests` and `uv run mypy scripts` clean; `uv run python tools/run_validation_gates.py --full` green.

## Tests
- No new tests (Issue Testing Expectations final bullet pattern as in 005: deleting an unreachable module removes no reachable coverage). Sequence per the Issue: `uv run pytest tests/mcp_servers/test_dry_run_contract.py -q` first (the wording contract the deletion protects), then `uv run pytest tests/mcp_servers/github -q` before/after (delta: exactly -4 collected, one fewer file), then `uv run pytest tests/mcp_servers`, then `uv run pytest` (marker-filtered per `rules/toolchain.md` section 7).
- Execution-order note: 005 lands before 006 (memo1 order), so the execution-time github collect baseline is 651 pre-commit / 647 post-commit; the acceptance asserts the delta (-4), not the absolute count.

## Documentation Impact
None: no `docs/` file references the module or the `[DRY RUN]` wording (`rg -l ... docs` empty for both patterns); nothing is edited, so the `rules/tool-gates.md` docs checkers are not run for edit reasons. The Issue's Question 2 (whether to add a documented three-style list to `docs/22_mcp/`) is deliberately not acted on here — speculative documentation is out of the Issue's Implementation Intent; recorded as UNK-02 for a separate owner decision.

## Assumptions
- Owner-confirmation items proceeded with the recommended option, recorded for override: (1) Issue Question 1 — the bracket wording was not a reserved github wording: the shipped path (`github_service_dispatch_writes.py:100-102`), the pinned contract test (`FAMILIES:29` pairs github with `json`), and `test_service_dispatch.py:575` all say JSON; the "extracted from service.py" docstring is a fossil of the pre-split service layout (the service was later split into `github_service_*` modules and the extracted helper lost its caller). Delete; if the owner ever intends bracket wording for github, that is a behavior change with its own contract-test update, not a restoration. (2) Issue Question 2 — do not add a docs list of the three dry-run wordings in this Plan: the family is already encoded authoritatively in `test_dry_run_contract.py` (docstring + tables), the Issue's Implementation Intent names no docs edit, and AGENTS.md forbids speculative documentation; UNK-02 tracks the separate owner decision.
- Verification corrections recorded against the Issue: baseline row is at `:147` (not `:150`); the `@staticmethod` line is `:99` and the def is `:100`; the contract-test tables are `FAMILIES:26-30` / `WORDINGS:32-36` (Issue's `:26-36`/`:29` region confirmed with corrected table spans). All substantive claims (zero production importers, two incompatible wordings for github, pinned JSON form, no docs/manifest references, baseline coupling) re-verified and hold.
- Step 8b overlap judgment at freeze: `tools/check_docstrings_baseline.txt` is shared with Frozen Plans `mcpsrvrev005` (row `:156`), `crawlrev011` (two `rag/ingestion/` rows), and `flowrev020` (two `agent/` rows). Judgment: compatible — mutually distinct rows in one file, each located by module-path token, each paired with its own module deletion in its own commit; no ordering added. Forward exclusion: the future `mcpsrvrev007` removes rows `:157-160` (four router stubs) — adjacent to 005's `:156` and below this Plan's `:147`; same rule. The Issue's own Dependencies note (`:150`, `:159`, `:160-163`) reflects stale anchors; the live HEAD rows are `:147`, `:156`, `:157-160` and the "delete only the intended rows" requirement survives as AC-2. Also (2026-12-17, `mcpsrvrev008`): `plans/20261217-080758_mcpsrvrev008_delete-unwired-action-result.md` removes the `shared/action_result.py` row (HEAD `:232`) of the same file — distant, distinct rows, compatible.
- Revalidation at HEAD `6d83ce535` (2026-12-17, Step 3a of this conversion): all substantive claims re-verified and hold (formatter 335 B / 11 lines / one function; test file 45 lines / 4 tests with the self-admitting docstring at `:5-6`; sweeps name only self/test/baseline matches; `github_service_dispatch_writes.py` `:100` def / `:122` guarded call unchanged; `test_service_dispatch.py:559`/`:575` unchanged; `test_dry_run_contract.py` `FAMILIES:26`/`WORDINGS:32` with the github-json pair at `:29`, 12 collected; `format_output.py:217,226,260,441` unchanged). Two anchor shifts: (1) the 017 commit `6d8aa4f64` removed a row above this Plan's, moving it from `:147` to `:146` (file total 250 rows after 005's removal); (2) 005 landed first as planned, so its `:155` row is gone and 007's four stub rows now sit at `:155-158`; `shared/action_result.py` (mcpsrvrev008's target) is at `:230`. Measured baselines at this HEAD: `tests/mcp_servers/github` collects 651 (647 expected after this deletion, delta -4 as planned), `tests/mcp_servers/test_dry_run_contract.py` collects 12.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the bracket wording was meant to become the github wording in an unfinished plan (Issue Question 1) | No maintainer statement; shipped code + contract test say JSON | Proceed with deletion; a future bracket-wording change is a behavior change with its own contract-test update | False |
| UNK-02 | Whether the repository wants a documented list of the three dry-run wordings in `docs/22_mcp/` (Issue Question 2) | No maintainer statement | Do not create speculative docs here; file it as a separate documentation decision if the owner wants it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/github/formatter.py` | Delete | Low: zero production importers (verified sweep) | 0 | High (75% single author) | not applicable (rsynced) |
| `tests/mcp_servers/github/test_formatter.py` | Delete | Low: removes 4 tests of a function nobody calls | 0 | High (100% single author) | not applicable (rsynced) |
| `tools/check_docstrings_baseline.txt` | Modify | Low: one row removal kept in lockstep with the module deletion | 12 | High (100% single author) | not applicable (not rsynced) |

## Design

This task is classified as **Path A** (small task): three files, deletion-only plus one baseline row removal, zero behavior change. Path B machinery is unnecessary — every claim is greppable and the contradiction is pinned by an existing test.

Key design decisions:
1. **Delete, do not consolidate**: consolidating `dry_run_preview` anywhere would add a fourth style or duplicate the pinned `json` style, both contradicting the three-style contract (`test_dry_run_contract.py:5-7`); the shipped static method sits behind the dispatch guards and already is github's formatter (Issue Reason for Change).
2. **Atomicity rule**: module + test + baseline row land in one commit because `tools/check_docstrings.py` fails on a baseline entry naming a missing module (same coupling as `mcpsrvrev005`/`mcprev010`).
3. **Row-precise baseline edit**: remove only the `mcp_servers/github/formatter.py` row (`:146` at the revalidation HEAD), verified against neighbor rows `mcp_servers/file/write_formatter.py` and `mcp_servers/file/delete_formatter.py` that must survive — the same-file batch traffic (005/007/crawlrev011/flowrev020) makes token-located edits the rule.
4. **Contract test runs first**: `test_dry_run_contract.py` is the artifact that makes this deletion safe rather than risky — it pins github to `json` independent of the deleted module, and its unchanged pass is the behavior-preservation proof.

Historical analysis: the module is a fossil of an earlier `github/service.py` extraction sweep (its docstring and the test docstring both reference the `04_refactor.md` sweep era); the service was later split into `github_service_business/dispatch` modules whose `WriteDispatchOps._dry_run_preview` became the shipped JSON path, orphaning the extracted helper. Churn/bus-factor values are tool-computed in the Affected areas table.

Validation quality analysis: the deletion removes 4 tests covering an unreachable function only. The reachable dry-run surface stays covered by `test_dry_run_contract.py` (12 collected: cross-family preview/lease/ledger contract) and `test_service_dispatch.py:559-632` (exact JSON strings) — both untouched. No coverage gap.

Operational dependency inspection: `deploy/deploy.sh:76` rsyncs `scripts/` with `--delete`, removing the stale deployed copy; tests/tools paths are not deployed; no config key, migration, or service behavior change. No user-visible change.

Persisted schema check: N/A. No table, index, or stored-format change.

## Implementation steps
1. **Phase 1: Delete module, test, and baseline row in one commit**
   - [ ] Delete `scripts/mcp_servers/github/formatter.py` and `tests/mcp_servers/github/test_formatter.py`; remove the single row `mcp_servers/github/formatter.py` from `tools/check_docstrings_baseline.txt` (row `:146` at the revalidation HEAD `6d83ce535`; locate by module-path token, not number). Run `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs` (empty), `rg -n "github.formatter|github/formatter" scripts tests tools docs` (empty), `uv run python tools/check_docstrings.py`, `uv run python tools/check_module_size.py`, `uv run ruff check scripts tests`, `uv run mypy scripts`, `uv run pytest tests/mcp_servers/test_dry_run_contract.py -q` (12), and `uv run pytest tests/mcp_servers/github -q` (execution-time baseline minus 4). Stage the three paths and commit as one change (baseline coupling forbids splitting). (REQ-001 to REQ-004)
2. **Phase 2: Full validation and report**
   - [ ] Run `uv run pytest tests/mcp_servers -q`, the full marker-filtered suite, AC-3 diff-scope checks, baseline `wc -l` delta = -1 with neighbor formatter rows intact, then `uv run python tools/run_validation_gates.py --full`; report counts and the UNK-01/UNK-02 dispositions. (AC-1 to AC-4)

### Release units
**Unit**: module + test + baseline row | **Phases**: 1 | **Reason**: `tools/check_docstrings.py` fails on any commit that deletes the module but keeps its baseline row (or vice versa); the three paths are only valid together. Phase 2 is validation/report only. Separate commit from 005/007 and the crawlrev/flowrev baseline-row Plans (shared-file hygiene; each removes its own token-located rows).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Static) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Dry-run wording contract | Unit (run first per the Issue) | `uv run pytest tests/mcp_servers/test_dry_run_contract.py -q` | 12 collected, all pass, file unchanged (AC-4) |
| Absence proof | Static | `rg -n "\[DRY RUN\] The following would be executed" scripts tests docs`; `rg -n "github.formatter\|github/formatter" scripts tests tools docs` | Both empty (AC-1) |
| Docstrings checker | Static | `uv run python tools/check_docstrings.py` | Clean — no baseline entry naming a missing module (AC-2) |
| Baseline integrity | Static | `rg -n "mcp_servers/github/formatter.py" tools/check_docstrings_baseline.txt`; `wc -l` before/after | Row gone; neighbor `file/write_formatter.py`/`file/delete_formatter.py` rows intact; delta -1 row (AC-2) |
| Diff scope | Static | `git diff --stat`; `git diff -- scripts/mcp_servers/github/github_service_dispatch_writes.py tests/mcp_servers/test_dry_run_contract.py scripts/mcp_servers/git/format_output.py` | Exactly three Scope paths; second diff empty (AC-3) |
| Github suite delta | Unit | `uv run pytest tests/mcp_servers/github -q` before/after | -4 collected, all pass (AC-4) |
| Server packages | Unit | `uv run pytest tests/mcp_servers -q`; `uv run pytest` (marker-filtered) | Execution-time baselines green (AC-4) |
| Static gates | Static | `uv run ruff check scripts tests`; `uv run mypy scripts`; `uv run vulture scripts/ --min-confidence 80` | Clean / no new finding |
| Whole batch | Static + Unit | `uv run python tools/run_validation_gates.py --full` | Green |

## Risks
- **Risk**: removing the wrong baseline row in a file edited by four other active Plans. **Mitigation**: token-located edit (`mcp_servers/github/formatter.py` exact module path), AC-2 checks the two neighbor formatter rows survive and the `wc -l` delta is exactly -1.
- **Risk**: a hidden consumer imports the module dynamically or via a manifest. **Mitigation**: sweep across `scripts tests docs tools registry` found only self/test/baseline matches; the whole github test package imports execute in the suite.
- **Risk**: deleting the tests loses the only "documentation" of a bracket wording someone intended for github. **Mitigation**: the intent is contradicted by three live artifacts (shipped method, FAMILIES table, `test_service_dispatch.py:575`); UNK-01 proceeds on the pinned JSON contract and the wording is recoverable from git history.
- **Residual**: UNK-01/UNK-02 proceed on recommended deletion / no speculative docs; owner can revisit either without invalidating this Plan's mechanics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete module + test + baseline row (one commit) | Completed | — | 20261217-162322 | REQ-001 to REQ-004 |
| 2 | Full validation and report | Completed | — | — | AC-1 to AC-4 Full validation 2026-12-17: tests/mcp_servers 4787 passed + 4 skipped; full suite 19994 passed + 10 skipped; run_validation_gates.py --full all Pass; AC-1 sweeps empty, AC-2 baseline 249 rows with neighbor formatter rows intact + checker clean, AC-3 diff scope 3 paths, AC-4 contract 12 then github 647 delta -4; UNK-01/UNK-02 proceed on recommended deletion / no speculative docs |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-154018_01_scripts_mcp_servers_github_formatter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-154018_02_tests_mcp_servers_github_test_formatter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261217-154018_03_tools_check_docstrings_baseline.txt.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261214-174006_mcpsrvrev006_delete-dead-github-formatter.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-075234
- **Evidence revision**: 6d83ce535ae43230ed2409f68da9a6f349d827e1
- **Related target files**: `scripts/mcp_servers/github/formatter.py`, `tests/mcp_servers/github/test_formatter.py`, `tools/check_docstrings_baseline.txt`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Validation Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent bullets 1-2, AI Implementation Instruction | `scripts/mcp_servers/github/formatter.py`, `tests/mcp_servers/github/test_formatter.py` | 1 | AC-1 | Absence proof row | Explicit in issue |
| REQ-002 | Issue Implementation Intent bullet 3, Constraints bullet 1 | `tools/check_docstrings_baseline.txt` | 1 | AC-2 | Docstrings checker / baseline integrity rows | Explicit in issue (row anchor corrected `:150` -> `:147`) |
| REQ-003 | Issue Constraints bullets 2/4/5, Out-of-Scope | N/A: no edit — preservation rows in Reference Files | 1, 2 | AC-3 | Diff scope row | Explicit in issue |
| REQ-004 | Issue Required Changes, Acceptance bullets 2-3, Dependencies | all three targets | 1, 2 | AC-1, AC-2 | Absence / baseline integrity rows | Explicit in issue |
| REQ-005 | Issue Testing Expectations | N/A: existing tests | 1, 2 | AC-4 | Contract / github delta rows | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-154018 -->
