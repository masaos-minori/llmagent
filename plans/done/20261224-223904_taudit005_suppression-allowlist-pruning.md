## Goal
- Decide and execute a bounded reduction of `tools/check_suppression_justification.py`'s `DEFAULT_ALLOWLIST`: record a keep/justify/remove decision for all 40 entries, justify the 6 suppressions in `scripts/db/helper.py`, `scripts/eventbus/app.py`, and `scripts/rag/repository.py` whose reasons are verifiable, remove those three entries plus one zero-coverage entry, keep the three `scripts/` entries whose 6 suppressions have no verifiable reason (reported for a follow-up), and record the accepted-keep rule for the 33 test-file entries, reducing the allowlist from 40 entries (308 hidden suppressions) to 36 entries (302 hidden suppressions).

## Priority
Low

## Scope
- **In-Scope**: `tools/check_suppression_justification.py` (`DEFAULT_ALLOWLIST` entry removals and a rationale comment); adding an em-dash justification comment to the 6 suppression sites in `scripts/db/helper.py` (3), `scripts/eventbus/app.py` (2), and `scripts/rag/repository.py` (1), whose reasons are verifiable from the code; one recorded decision per entry (the mapping table in this Plan's Design section is the record for the 36 kept entries); a Suppression-governance paragraph in `rules/coding.md` stating when an allowlist entry is acceptable.
- **Out-of-Scope**: removing any suppression (no suppression is deleted; every exempted suppression keeps its marker); fixing the underlying lint/type findings behind the suppressions; changing the tool's detection rules, severity policy, or CLI; `tests/` suppression edits; re-litigating the 19 entries already pruned in the audit pass.
- **Dependencies**: N/A: none.

## Background
`tools/check_suppression_justification.py` reports `# noqa`, `# type: ignore`, `# nosec`, and
similar suppressions that carry no justification, with an allowlist that exempts files or lines the
maintainer accepted (`DEFAULT_ALLOWLIST`, line 42; `--allowlist PATH` at line 141 overrides it with a
file of one path per line). During the test-suite audit the allowlist was pruned from 59 entries to 40:
two entries pointed at files that no longer exist and 17 covered zero unjustified suppressions. At
HEAD `1ccb5881b` the list holds 40 entries, every entry names a file that still exists
(`ls` over the parsed `DEFAULT_ALLOWLIST` reports none missing), and the exemptions hide 309
suppressations: the tool reports "All checks passed" with the default allowlist and
"309 issue(s) found" with an empty one (`uv run python tools/check_suppression_justification.py
--allowlist <empty file>`). Re-measured at HEAD `eeafa7a2a` (2026-12-24): 40 entries, all naming
existing files, hiding 308 unjustified suppressions across 39 files; the entry
`tests/agent/shared/test_mcp_health_interpretation.py` now covers zero suppressions.

Verification update (plan-to-implementation-procedure Step 3a, 20261225): re-measured at HEAD `9d31185f6` with the empty allowlist: 310 findings, of which 308 are hidden by the 40 entries (plan time 307) and 2 are not allowlisted. The two are new unjustified `# type: ignore[arg-type]` suppressions added by the memory work after this Plan was written: `tests/agent/memory/test_memory_lifecycle.py:146` and `tests/agent/memory/test_memory_retriever.py:1027`; they make the default run report `2 issue(s) found` today, so the plan-time `All checks passed` baseline no longer holds. They are out of scope here (`tests/` suppression edits; AGENTS.md Global Rule 5) and are reported for a separate issue. Per-entry drift in the allowlist: `tests/agent/test_agent_session.py` 22 to 19 and `tests/db/test_db_maintenance.py` 19 to 23; the six `scripts/` files (12 sites), the zero-coverage entry, and the 33 kept entries are otherwise as recorded. The Plan's counts are corrected accordingly: 40 entries hide 308; after the change 33 entries hide 296. (Explicit in code)

The line numbers of the 12 sites moved since the Plan was written (`scripts/db/helper.py:549`; `scripts/eventbus/ack_route.py:88,191`; `scripts/eventbus/app.py:268,270`; `scripts/eventbus/route_helpers.py:15,171,217`) and one `route_helpers.py` site is a `# noqa: F401` under `TYPE_CHECKING`, not a deferred import; the tables above use the corrected values. `scripts/mcp_servers/github/github_server.py:65` and `scripts/rag/repository.py:58` are unchanged.

Scope correction (same update): the Plan narrows to the 6 suppressions whose reason is verifiable; the 6 others (`ack_route.py`, `route_helpers.py`, `github_server.py`) keep their allowlist entries (Design item 8). Result: 40 entries to 36, 308 hidden suppressions to 302, and the empty-allowlist count 310 to 304.

## Problem
Every allowlist entry is an accepted unjustified suppression with no recorded reason. A suppression
that is exempted cannot be reviewed later, and pruning the list is the only mechanism that turns an
accepted exemption into a documented decision. Whether the remaining 40 are worth converting into
justifications — and which of the 309 suppressions they hide — is a maintainer judgment, not a
mechanical cleanup.

## Reason for Change
The repository's lint and type gates read the allowlist, so its size directly bounds how much
unexplained suppression the gates tolerate.

## Implementation Intent
Two decisions in order: first, whether to reduce the list at all; second, for the entries kept, record at each suppression site the one-line reason the entry was accepted, so the entry can be
deleted without the gate failing. Only entries whose suppressions turn out to be removable by
fixing the underlying issue should lead to a code change.

## Requirements
- `REQ-001`: Record the entry-to-suppression mapping produced from the tool's own output: the Design section's bucket table is that record, measured at HEAD `eeafa7a2a` (308 unjustified suppressions over 39 files; 40 entries; 1 entry covers zero).
- `REQ-002`: Remove the zero-coverage entry `tests/agent/shared/test_mcp_health_interpretation.py` from `DEFAULT_ALLOWLIST`.
- `REQ-003`: Add a truthful em-dash justification (the format the tool accepts, as already used at `scripts/agent/startup_component_init.py:92` and `scripts/mcp_servers/server.py:87`) to each of the 6 suppression sites whose reason is verifiable at the implementation HEAD: the three `# nosec B608` f-string `PRAGMA` statements in `scripts/db/helper.py` (lines 45, 49, 549: `busy_timeout_ms` is an integer and `mode` is checked against `_CHECKPOINT_MODES` before use); the two `# noqa: PLC0415` imports in `scripts/eventbus/app.py` (268, 270: `_main()` is the launcher, and `uvicorn` is imported nowhere else in the module); and the `# type: ignore[attr-defined]` at `scripts/rag/repository.py:58`, whose trailing comment "self._tkn is object; sudachipy loaded lazily" already states a reason but not in the accepted format. The other 6 sites are not justified because no reason is verifiable (Design item 8): `scripts/eventbus/ack_route.py` (88, 191) and `scripts/eventbus/route_helpers.py` (171, 217) are `PLC0415` deferred imports with no import cycle (grimp finds no chain back to the importer) and no test patching them; `scripts/eventbus/route_helpers.py:15` (`F401`) and `scripts/mcp_servers/github/github_server.py:65` (`F821`) are obsolete markers that ruff does not report without them. No justification may be added without a verified reason (Issue Constraint), and no suppression is deleted (Scope).
- `REQ-004`: Remove the three `scripts/` entries `scripts/db/helper.py`, `scripts/eventbus/app.py`, and `scripts/rag/repository.py` from `DEFAULT_ALLOWLIST` only after `REQ-003`'s justifications make the empty-allowlist run report no finding for those three files. The entries for `scripts/eventbus/ack_route.py`, `scripts/eventbus/route_helpers.py`, and `scripts/mcp_servers/github/github_server.py` stay.
- `REQ-005`: Record the keep decision for the 36 remaining entries in two places: a bucket rationale comment above `DEFAULT_ALLOWLIST` in `tools/check_suppression_justification.py`, and one paragraph in `rules/coding.md`'s existing "Suppression governance" section stating the three accepted-entry classes — test-double private-attribute `type: ignore` suppressions in `tests/` files (32 entries, 285 suppressions), detector-input fixture literals in `tests/tools/test_check_suppression_justification.py` (1 entry, 11 suppressions), and `scripts/` entries held for lack of a verifiable reason (3 entries, 6 suppressions) — plus the rule that an entry is removed once its suppressions carry justifications or are gone.
- `REQ-006`: Keep `tests/tools/test_check_suppression_justification.py` unchanged and passing: the existing allowlist-behavior tests (`test_allowlisted_file_skipped`, `test_an_allowlisted_file_given_relatively_is_skipped`) cover the allowlist mechanism; the entry removals change no mechanism, so no allowlist-shape test is added.
- `REQ-007`: Keep the tool gate-compatible: its CLI, detection rules, and exit codes are unchanged, `uv run python tools/check_suppression_justification.py` reports no finding beyond the two pre-existing ones recorded in Background, and `tools/run_validation_gates.py` routing (`rules/tool-gates.md:43`) is untouched.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: B
**Implementation route**: procedure

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/helper.py` | Add em-dash justifications to the 3 `# nosec B608` PRAGMA sites. | Lines 45, 49, 549 report unjustified suppressions with an empty allowlist | REQ-003; AC-2 | `scripts/db/helper.py:45,49,549` | existing pins keep passing | Verified |
| `scripts/eventbus/app.py` | Add em-dash justifications to the 2 `# noqa: PLC0415` deferred imports. | Lines 268, 270 report unjustified suppressions with an empty allowlist | REQ-003; AC-2 | `scripts/eventbus/app.py:268,270` | existing pins keep passing | Verified |
| `scripts/rag/repository.py` | Reformat the trailing comment at the `# type: ignore[attr-defined]` site into the accepted em-dash justification format. | Line 58 reports "missing em-dash justification" although a reason comment already exists | REQ-003; AC-2 | `scripts/rag/repository.py:58` | existing pins keep passing | Verified |
| `tools/check_suppression_justification.py` | Modify: delete 4 entries from `DEFAULT_ALLOWLIST` (3 `scripts/` plus 1 zero-coverage) and add a bucket rationale comment above the block. | The list holds 40 entries hiding 308 unjustified suppressions with no recorded reason (re-measured 2026-12-25 at HEAD `9d31185f6`); 1 entry covers zero suppressions and 3 entries point at files whose 6 suppressions get justifications in this Plan | REQ-002, REQ-004, REQ-005; AC-1, AC-4, AC-5 | itself | `tests/tools/test_check_suppression_justification.py` | Verified |
| `rules/coding.md` | Extend the "Suppression governance" section with the allowlist rule: the three accepted-entry classes and the removal rule from `REQ-005`. | The section states "Suppressions without explanation are prohibited" with no statement of the allowlist mechanism that currently exempts 296 of them (`rules/coding.md:32-40` measured at HEAD `eeafa7a2a`) | REQ-005; AC-5 | `rules/coding.md:32-40` | none (rules file) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/tools/test_check_suppression_justification.py` | The allowlist-behavior tests that must keep passing; its 11 detector-input fixture literals are the `REQ-005` second accepted class. | REQ-005, REQ-006 |
| `rules/tool-gates.md` | The gate row (line 43) that runs this tool on suppression changes; its mapping must stay valid. | REQ-007 |
| `tools/TOOL_DESCRIPTIONS.md` | Rows 217 and 374 describe the tool; they carry no entry-count claim, so the removals must not make them stale. | REQ-007 |
| `scripts/agent/startup_component_init.py` | Example of an accepted justified suppression (`:92`) the new justifications must match in format. | REQ-003 |
| `tools/check_compat_shims.py` | Its comment at `:171` mentions the former static `DEFAULT_ALLOWLIST` of a different checker; a scan candidate that is not affected. | REQ-004 |

## Acceptance Criteria
- `AC-1` (`REQ-002`, `REQ-004`): the parsed `DEFAULT_ALLOWLIST` length is 36 and `rg -n 'test_mcp_health_interpretation' tools/check_suppression_justification.py` reports no match. Baseline: 40 entries, 1 match.
- `AC-2` (`REQ-001`, `REQ-003`): `uv run python tools/check_suppression_justification.py --allowlist /tmp/opencode/empty_allowlist.txt 2>&1` reports no finding line for `scripts/db/helper.py`, `scripts/eventbus/app.py`, or `scripts/rag/repository.py` and reports `304 issue(s) found`. Baseline at the implementation HEAD: `310 issue(s) found` (308 hidden plus the 2 findings of the verification update), 6 of them on those three files.
- `AC-3` (`REQ-006`, `REQ-007`): `uv run pytest tests/tools/test_check_suppression_justification.py -q` reports `14 passed`. Baseline: `14 passed in 0.30s` at plan time.
- `AC-4` (`REQ-002`, `REQ-004`, `REQ-007`): `uv run python tools/check_suppression_justification.py` reports no finding other than the two recorded in Background (verification update), with the reduced allowlist. Baseline at implementation HEAD: the same 2 findings with the 40-entry allowlist (`All checks passed` at plan time).
- `AC-5` (`REQ-005`): `tools/check_suppression_justification.py` carries a rationale comment above `DEFAULT_ALLOWLIST` naming the three accepted-entry classes, and `rules/coding.md`'s Suppression governance section names the allowlist mechanism, its three accepted-entry classes, and the removal rule. Baseline: no mention of the allowlist in `rules/coding.md` (`rg -c 'allowlist' rules/coding.md` reports 0).
- `AC-6` (`REQ-003`, `REQ-007`): `uv run ruff check scripts/`, `uv run mypy scripts/`, and `uv run python tools/run_validation_gates.py --full` report no new failure. Baseline: the gates pass at plan time for a `scripts/`-clean tree.

## Tests
- Existing unit set, unchanged: `uv run pytest tests/tools/test_check_suppression_justification.py -q` (14 defs), which keeps covering allowlist skipping behavior (Issue Required Changes bullet 4).
- No new test: the entry removals change no mechanism, so there is no allowlist-shape change to pin (Issue Testing Expectations condition "for any allowlist-shape change" does not apply; recorded as Design decision D3).
- Detector evidence: `AC-1` (1 match) and `AC-2` (310 findings, 6 on the three files) both fail before the fix and pass after it.
- Area gates for the `scripts/` comment edits: `uv run ruff check scripts/` and `uv run mypy scripts/` per the Issue Testing Expectations.

## Documentation Impact
No `docs/*.md` change, as the Issue's Documentation Impact states for a tools-only change. The recorded
rule lands in `rules/coding.md`'s existing "Suppression governance" section (`REQ-005`), which is where the
repository's suppression rules already live (`rules/coding.md:32-40`), not in a new document.

## Assumptions
- The maintainer accepts the recommended option (Design decision D1): reduce 40 to 36 rather than keep 40 as steady state; the Issue's Unresolved Questions are decided here per the workflow's owner-confirmation handling, and an owner override to "keep all 40" would stop at `REQ-001`'s mapping record.
- The 6 justified suppression reasons are derivable from the surrounding code: the `PRAGMA` statements interpolate an integer or a mode checked against `_CHECKPOINT_MODES`; the `app.py` imports sit in the launcher `_main()` and `uvicorn` is used only there; the `repository.py` site already states its sudachipy-lazy reason. The other 6 sites have no such reason (Design item 8).
- No test or tool-description row pins the entry count 40 (checked 2026-12-24: the tool's tests use `tmp_path` allowlists; `tools/TOOL_DESCRIPTIONS.md` names no count).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the maintainer accepts the 40-to-36 reduction (D1) or the keep-all-40 steady state (option a). | No recorded maintainer decision either way; the Issue's Unresolved Question 1 asks exactly this. | Recommended and adopted: option c (reduce 40 to 36 with recorded decisions). If the owner overrides, `REQ-002` to `REQ-005` are dropped and only the mapping record and the `rules/coding.md` rule paragraph remain. | False |
| UNK-02 | Which kept entries, if any, hide a suppression whose real fix would remove it (Issue Unresolved Question 2). | The lint/type findings behind the 285 test-file suppressions were not individually reproduced this cycle. | Recommended handling: the three recorded buckets classify every entry; a later fix issue takes any single entry (never a batch) when its underlying finding is worth fixing. Not re-opened here. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/check_suppression_justification.py` | 4 entry deletions + 1 comment | gate-only: read by the tool itself, its tests, and `run_validation_gates.py` routing (`rules/tool-gates.md:43`) | 3 | High | none |
| `scripts/db/helper.py` | 3 justification comments | comment-only; no behavior change | 10 | High | none |
| `scripts/eventbus/app.py` | 2 justification comments | comment-only | 5 | High | none |
| `scripts/rag/repository.py` | 1 comment reformat | comment-only | 6 | High | none |
| `rules/coding.md` | 1 added paragraph | documentation of policy only | 0 | High | none |

## Design
1. Path B classification: the recommended change touches 8 files (> 3) and the Issue leaves the core
   decision open. Path B analysis: architecture — every `scripts/` edit is comment-only, no import or call
   change, so `.importlinter` contracts and `lint-imports` are unaffected; dependency graph — the file list
   is exactly the eight target rows, and the consumer scan for `DEFAULT_ALLOWLIST` returns the tool itself
   (`tools/check_suppression_justification.py:42,162`), its tests (which build their own `tmp_path`
   allowlists and do not read `DEFAULT_ALLOWLIST`), a historical archived procedure, and the unrelated
   `tools/check_compat_shims.py:171` comment; none is affected by entry deletion; testmon records 3 executed
   tests against the tool. Historical analysis: churn per `Affected areas`; the 59-to-40 audit pruning is
   recorded history in the Issue and needs no re-verification. Operational inspection: N/A — no port,
   database, or dependency is involved. Persisted-schema check: N/A.
2. Decision D1 (reduce or keep; alternatives): option a, keep all 40 — cheapest, leaves 308 suppressions
   unreviewable and contradicts `rules/coding.md`'s "prohibited" sentence. Option b, justify all 308 in
   place — edits 34 test files in bulk, against the Issue Constraint against batching, and most test
   suppressions are the same repeated pattern, not individual decisions. Option c (recommended): reduce to
   36 — remove the 1 zero-coverage entry, justify the 6 production (`scripts/`) suppressions whose reason is
   verifiable, keep the 3 `scripts/` entries without one, and record the 33 test-file keeps as a class rule. Compatibility impact: the gate's
   tolerated suppression count drops 308 to 302; detection rules, CLI, and exit codes do not change
   (`REQ-007`).
3. Decision D2 (where keeps are recorded): `REQ-005` records them in `rules/coding.md`'s Suppression
   governance section (the existing home of suppression rules) plus a short bucket comment above
   `DEFAULT_ALLOWLIST`. Alternative rejected: a new document (Issue Documentation Impact forbids it);
   alternative rejected: 33 per-entry comments (bloats the tool file with one repeated reason).
4. Decision D3 (test posture): no new test. The existing 14 defs pin the allowlist mechanism (skipping a
   listed file, relative-path acceptance); removing entries while keeping the mechanism is inside the
   already-pinned behavior. Alternative rejected: a length-pinning test (pins a number, not a behavior, and
   would have to change on every future prune).
5. Entry-to-suppression mapping measured 2026-12-24 at HEAD `eeafa7a2a` (the `REQ-001` record; counts are
   unjustified suppressions per entry from the empty-allowlist run):
   - Bucket remove-zero (1 entry): `tests/agent/shared/test_mcp_health_interpretation.py` 0.
   - Bucket justify-then-remove (3 entries, 6 suppressions): `scripts/db/helper.py` 3; `scripts/eventbus/app.py` 2; `scripts/rag/repository.py` 1.
   - Bucket keep-held (3 entries, 6 suppressions): `scripts/eventbus/ack_route.py` 2 (`PLC0415`); `scripts/eventbus/route_helpers.py` 3 (`PLC0415` x2, `F401`); `scripts/mcp_servers/github/github_server.py` 1 (`F821`) — see Design item 8.
   - Bucket keep-test-double (32 entries, 285 suppressions): `tests/agent/commands/test_agent_cmd_session.py` 6; `tests/agent/commands/test_agent_rag.py` 4; `tests/agent/commands/test_cmd_context_refactor.py` 1; `tests/agent/memory/test_memory_layer.py` 9; `tests/agent/services/test_config_reload.py` 45; `tests/agent/test_agent_session.py` 19; `tests/agent/test_diagnostic_store.py` 2; `tests/agent/test_http_lifecycle_command_validator.py` 2; `tests/agent/test_http_lifecycle_integration.py` 2; `tests/agent/test_llm_client.py` 2; `tests/agent/test_llm_partial_completion.py` 1; `tests/agent/test_message_schema.py` 1; `tests/agent/test_orchestrator.py` 1; `tests/agent/test_repl.py` 9; `tests/db/test_db_maintenance.py` 23; `tests/db/test_rag_consistency.py` 52; `tests/eventbus/test_eventbus_publish.py` 1; `tests/integration/test_rag_llm_integration.py` 1; `tests/mcp_servers/file/test_file_write_mcp_service.py` 2; `tests/mcp_servers/test_mcp_dispatch.py` 1; `tests/rag/ingestion/test_ingester.py` 1; `tests/rag/ingestion/test_ingestion_freshness.py` 40; `tests/rag/test_rag_pipeline_stage.py` 10; `tests/shared/test_config_loader.py` 1; `tests/shared/test_llm_reconnect.py` 3; `tests/shared/test_llm_sse_stream.py` 2; `tests/shared/test_logger.py` 4; `tests/shared/test_mcp_config_validation.py` 3; `tests/shared/test_runtime_tool.py` 1; `tests/shared/test_tool_executor.py` 13; `tests/shared/test_tool_transport_invoker.py` 22; `tests/test_cli_view.py` 1.
   - Bucket keep-detector-fixtures (1 entry, 11 suppressions): `tests/tools/test_check_suppression_justification.py` 11 — its markers are detector input literals (e.g. `pytest.param("value = 1  # noqa", True, ...)`), not suppressions in the file's own logic; justifying them would alter the fixtures' asserted inputs.
   - Totals: 40 entries, 308 suppressions; after the change 36 entries, 302 hidden suppressions.
6. Ordering invariant: `REQ-003`'s justifications are verified with an empty allowlist before `REQ-004`'s
   entry removals, so no removal ever precedes the justification that makes it safe (Issue Required Changes
   bullet 3).
7. Step 8b overlap judgment: the three `scripts/` targets (`scripts/db/helper.py`, `scripts/eventbus/app.py`, `scripts/rag/repository.py`) are targeted by no other open Plan, so no overlap judgment is needed (`scripts/mcp_servers/github/github_server.py`, the file the original overlap note concerned, is no longer a target).
8. Sites held for lack of a verifiable reason (verification update, 20261225): `# noqa: PLC0415` is not an enabled rule (`pyproject.toml` excludes it on purpose), so those markers suppress nothing today and record a convention only. `scripts/eventbus/ack_route.py:88,191` and `scripts/eventbus/route_helpers.py:171,217` have no import cycle (grimp: no chain from the imported module back to the importer), no test patches them, and no comment states a reason, so a justification would be invented. `scripts/eventbus/route_helpers.py:15` (`F401`, a `TYPE_CHECKING` import used by the `get_broker` annotation) and `scripts/mcp_servers/github/github_server.py:65` (`F821`; `GitHubConfig` is imported at line 31) are obsolete: `ruff check --select F401,F821` passes with the marker removed. Deleting a marker is outside this Plan's Scope and an invented reason is forbidden, so the three entries stay, are recorded as the `keep-held` bucket, and are reported for a follow-up issue (removal of the obsolete markers and a decision on the four deferral sites).

## Implementation steps
1. **Phase 1: Preparation / Refactoring (if needed)**
   - [ ] Re-anchor at the implementation HEAD: re-run the empty-allowlist mapping and confirm 310 findings (308 hidden, 2 unlisted), the 12 `scripts/` sites, the zero-coverage entry, and that no test or `tools/TOOL_DESCRIPTIONS.md` row pins 40; if the mapping moved, update the Design table before editing (REQ-001; `tools/check_suppression_justification.py`)
2. **Phase 2: Core Logic Implementation**
   - [ ] Add the em-dash justifications to the 3 `scripts/db/helper.py` sites and confirm `AC-2` for that file, then remove its allowlist entry (REQ-003, REQ-004; `scripts/db/helper.py`)
   - [ ] Repeat the justify-verify-remove cycle for `scripts/eventbus/app.py` and `scripts/rag/repository.py`, one file per step (REQ-003, REQ-004; those two files and `tools/check_suppression_justification.py`)
   - [ ] Remove the zero-coverage entry `tests/agent/shared/test_mcp_health_interpretation.py` (REQ-002; `tools/check_suppression_justification.py`)
   - [ ] Add the bucket rationale comment above `DEFAULT_ALLOWLIST` and the allowlist rule paragraph in `rules/coding.md`'s Suppression governance section (REQ-005; `tools/check_suppression_justification.py`, `rules/coding.md`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run `AC-1` to `AC-6`: reduced-list length and `rg` detectors, the empty-allowlist `296 issue(s) found` count, the default `All checks passed` run, the 14-def tool test run, and `uv run python tools/run_validation_gates.py --full` with `uv run ruff check scripts/` and `uv run mypy scripts/` (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`, `REQ-005`, `REQ-006`, `REQ-007`; all target files)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tools/check_suppression_justification.py` | content detector | parse `DEFAULT_ALLOWLIST` and count entries | 36 entries after the change | 40 entries, none missing (2026-12-24) |
| `tools/check_suppression_justification.py` | content detector | `rg -n 'test_mcp_health_interpretation' tools/check_suppression_justification.py` | no match after the change | 1 match (2026-12-24) |
| three `scripts/` target files | detector run | `uv run python tools/check_suppression_justification.py --allowlist /tmp/opencode/empty_allowlist.txt 2>&1` | no finding for the three files; `304 issue(s) found` | `310 issue(s) found`, 6 findings on the three files (2026-12-25) |
| `tools/check_suppression_justification.py` | gate | `uv run python tools/check_suppression_justification.py` | no finding beyond the 2 recorded in Background | the same 2 findings at the implementation HEAD |
| `tests/tools/test_check_suppression_justification.py` | unit | `uv run pytest tests/tools/test_check_suppression_justification.py -q` | `14 passed` | `14 passed in 0.30s` (2026-12-24) |
| `rules/coding.md` | content detector | `rg -c 'allowlist' rules/coding.md` | at least 1 match after the change | 0 matches (2026-12-24) |
| `scripts/` area | static + gates | `uv run ruff check scripts/` and `uv run mypy scripts/` then `uv run python tools/run_validation_gates.py --full` | no new failure beyond `tools/known_test_failures_baseline.txt` | gates pass at plan time on the clean tree |

## Risks
- **Risk**: a justification states a reason the reviewer cannot verify, turning the gate into a rubber stamp → **Mitigation**: `REQ-003` requires each reason to be read from the surrounding code at the implementation HEAD, and the Issue Constraint forbids justifications without a real reason; the six `AC-2` verifications are per-file, so an unverifiable reason blocks its entry removal.
- **Risk**: removing an allowlist entry while its file still holds an unjustified suppression fails the gate late → **Mitigation**: the ordering invariant (Design item 6): verify with an empty allowlist before removing each entry.
- **Risk**: comment edits to churn-heavy files (`scripts/db/helper.py` 10 commits/30d) collide with parallel work → **Mitigation**: single-line comment diffs, one file per step, commit immediately after each verified file.
- **Risk**: the tool's justification regex rejects a correctly-intended justification format (e.g. the reformatted `scripts/rag/repository.py:58` site) → **Mitigation**: match the format of already-passing sites (`scripts/agent/startup_component_init.py:92`), and confirm per file with the empty-allowlist run before entry removal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-anchor the mapping at the implementation HEAD (`tools/check_suppression_justification.py`) | Completed | — | 20261225-154112 |  |
| 2 | Justify the 6 verifiable sites, remove the 4 allowlist entries, and record the rule (`scripts/db/helper.py`, `scripts/eventbus/app.py`, `scripts/rag/repository.py`, `tools/check_suppression_justification.py`, `rules/coding.md`) | Completed | — | 20261225-154112 |  |
| 3 | Run the acceptance checks and gates (all target files) | Completed | 2026-12-25 | 2026-12-25 | AC-1 to AC-6 verified: 36 entries, empty-allowlist run 304, 14 passed, ruff/mypy scripts clean, gates pass; default run reports only the 2 findings of other work |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-153808_01_scripts_db_helper.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-153808_02_scripts_eventbus_app.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-153808_03_scripts_rag_repository.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261225-153808_04_tools_check_suppression_justification.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261225-153808_05_rules_coding.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-111436_taudit005_suppression-allowlist-pruning.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-24
- **Evidence revision**: 9d31185f62df773b27f212f142e511a30a227a6b
- **Related target files**: `tools/check_suppression_justification.py`, `scripts/db/helper.py`, `scripts/eventbus/app.py`, `scripts/rag/repository.py`, `rules/coding.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes bullet 1; empty-allowlist run at HEAD `eeafa7a2a` | `tools/check_suppression_justification.py` | Phase 1 step 1 | AC-1 | Validation plan rows 1-2 | Confirmed by repository evidence |
| REQ-002 | Step 2 verification (zero-coverage entry) | `tools/check_suppression_justification.py` | Phase 2 step 3 | AC-1, AC-4 | Validation plan rows 1-2, 4 | Confirmed by repository evidence |
| REQ-003 | Required Changes bullet 2; tool findings at `scripts/db/helper.py:45,49,549`, `scripts/eventbus/ack_route.py:88,191`, `scripts/eventbus/app.py:268,270`, `scripts/eventbus/route_helpers.py:15,171,217`, `scripts/mcp_servers/github/github_server.py:65`, `scripts/rag/repository.py:58` | `scripts/db/helper.py` | Phase 2 step 2 | AC-2, AC-6 | Validation plan row 3, 7 | Confirmed by repository evidence |
| REQ-003 | same evidence | `scripts/eventbus/app.py` | Phase 2 step 2 | AC-2, AC-6 | Validation plan row 3, 7 | Confirmed by repository evidence |
| REQ-003 | same evidence | `scripts/rag/repository.py` | Phase 2 step 2 | AC-2, AC-6 | Validation plan row 3, 7 | Confirmed by repository evidence |
| REQ-004 | Required Changes bullet 3; Design item 6 ordering invariant | `tools/check_suppression_justification.py` | Phase 2 step 2 | AC-1, AC-4 | Validation plan rows 1, 3, 4 | Derived from confirmed evidence |
| REQ-005 | Documentation Impact; `rules/coding.md:32-40`; Design item 5 buckets | `tools/check_suppression_justification.py` | Phase 2 step 4 | AC-5 | Validation plan row 6 | Derived from confirmed evidence |
| REQ-005 | same evidence | `rules/coding.md` | Phase 2 step 4 | AC-5 | Validation plan row 6 | Derived from confirmed evidence |
| REQ-006 | Required Changes bullet 4; tests at `tests/tools/test_check_suppression_justification.py:65-119` | `tools/check_suppression_justification.py` | Phase 3 step 1 | AC-3 | Validation plan row 5 | Explicit in issue |
| REQ-007 | Constraints bullet 3; `rules/tool-gates.md:43` | `tools/check_suppression_justification.py` | Phase 3 step 1 | AC-4, AC-6 | Validation plan rows 4, 7 | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-153808 -->
