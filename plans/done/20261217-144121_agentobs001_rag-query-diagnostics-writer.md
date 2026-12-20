## Goal
- Remove the dead `rag_query` read side of `SessionPersister` (the `rag_query_count` / `rag_stage_outcomes` aggregation and its `rag_summary` partial-section label), and the tests and documentation that pin it, so that no documented `session_summary` counter is structurally zero.

## Priority
Medium

## Scope
- **In-Scope**: delete `SessionPersister._rag_summary`, the `rag_query_count` and `rag_stage_outcomes` summary keys, the `rag_summary` entry of `partial_sections`, and the `rag_stage_outcomes` term of the sensitive-fields warning; update the tests that pin them; update the `rag_query` row and the `session_summary` field text in the agent observability doc.
- **Out-of-Scope**: restoring a writer (an owner feature decision, not taken); the diagnostic-store storage layer, including its `rag_stage_outcomes` redaction entry in `scripts/agent/diagnostic_store.py` and the default sensitive-field set in `scripts/agent/config_dataclasses.py`; pipeline diagnostics structure (`stage_results` and friends); `tests/agent/test_diagnostic_store.py` (the store accepts any `kind`, so its `rag_query` fixture still exercises redaction correctly); other `session_summary` counters.
- **Dependencies**: N/A: none open. The origin is the piprev010 stage-name vocabulary plan (archived); the same-day bounded-read change to the summary (commit `e94bb8753`) is already on master.

## Background
`SessionPersister` aggregates diagnostic-store entries of `kind == "rag_query"` into `session_summary`, and the agent observability doc lists the row. The only production writer, the `/rag search` command added in `aab75faa0` (2026-06-20), was removed on purpose with the unused `/rag` commands in `846dc93bd` (2026-07-14). The reader, the doc row, and the test fixtures stayed.

## Problem
No `scripts/` code writes a `rag_query` entry (`rg 'kind="rag_query"' scripts` is empty; the only writers are test fixtures), so `rag_query_count` is always 0 and `rag_stage_outcomes` always empty in production while the docs present them as live. Measured at HEAD `4f028d1cd`: the reader is `_rag_summary` at `scripts/agent/session_persister.py` lines 280-319, used at lines 442-449, 479-480 and 493-498. The Issue's cited lines (`:259-273`, `:396`, `:429`) are stale; commit `e94bb8753` (2026-12-17) also made the read side a bounded step with a `partial_sections` label, so more tests and doc text depend on it than the Issue lists.

## Reason for Change
A documented observability counter structurally pinned to zero misleads report consumers, and the test fixtures keep the reader green so no gate reports it. This is the consumer-less-vocabulary class that piprev004, piprev006 and piprev010 removed elsewhere.

## Implementation Intent
History check result (Issue Required Changes, first item): the writer existed and was removed deliberately 5 months ago, not recently, so the Issue's own rule selects removal. The owner confirmed removal of the read side for this Plan. Remove the read side, the keys, the `rag_summary` section label and the doc text in one change; keep the diagnostic-store API and the other counters unchanged. `partial_sections` stays and still names `workflow_counts` when that group is skipped.

## Requirements
- `REQ-001`: `SessionPersister` no longer reads `rag_query` entries: `_rag_summary` is deleted, `session_summary` carries neither `rag_query_count` nor `rag_stage_outcomes`, and `partial_sections` can no longer name `rag_summary`.
- `REQ-002`: The sensitive-fields warning in `persist_session_diagnostics` is raised for non-empty `artifacts` only, with its message and arguments reduced accordingly.
- `REQ-003`: The tests of the removed behavior are deleted or reduced, and a regression pins that the removed keys are absent; no other `session_summary` assertion changes.
- `REQ-004`: The observability doc no longer lists the `rag_query` row or the `rag_query_count` / `rag_stage_outcomes` fields, and states no structurally-zero counter.
- `REQ-005`: The history check result and the removal decision are recorded in the doc change rationale (this Plan's Implementation Intent and the commit body).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_session_persister.py` | Update the expected summary key set, reduce the spent-deadline and read-order tests to the workflow group, delete the rag fetch-error and malformed-payload tests, add an absent-keys regression (modify) | Lines 333-334 pin the two keys, 536-541 and 562-585 pin the `rag_summary` label and the `_rag_summary` call, 830-872 test the rag read failure and malformed payload (checked in Step 2) | `REQ-001`, `REQ-003` / AC-1, AC-3 | `test_spent_deadline_skips_both_read_groups_and_labels_the_summary`, `test_read_groups_are_checked_before_starting_not_inside_a_query`, `test_fetch_error_labels_rag_summary_and_logs_once`, `test_malformed_payload_counts_and_is_reported` in this file (checked in Step 2) | itself | Verified |
| `tests/agent/test_repl.py` | Delete the rag_stage_outcomes warning test and drop the rag-count assertions and `fetch` mocks of the artifacts and no-warning tests (modify) | Lines 744, 747-776 assert `args[2]` as the `rag_stage_outcomes` count and feed a `rag_query` entry (checked in Step 2) | `REQ-002`, `REQ-003` / AC-2, AC-3 | `test_warns_when_rag_stage_outcomes_present` and the neighbouring warning tests around lines 722-790 (checked in Step 2) | itself | Verified |
| `scripts/agent/session_persister.py` | Delete `_rag_summary`, the two summary keys, the `rag_summary` partial-section pair and the `rag_stage_outcomes` warning term (modify) | `_rag_summary` at lines 280-319 reads entries no production code writes; call site at lines 442-449, keys at 479-480, warning at 493-498 (checked in Step 2) | `REQ-001`, `REQ-002` / AC-1, AC-2 | `rag_entries = [e for e in entries if e.get("kind") == "rag_query"]` at line 297; `rg 'kind="rag_query"' scripts` empty (checked in Step 2) | `tests/agent/test_session_persister.py`, `tests/agent/test_repl.py` | Verified |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Remove the `rag_query` row and the RAG aggregates from the `session_summary` field text and the `partial_sections` bullet (modify) | Line 119 documents the row, line 123 names the fields, line 126 describes the unparseable-payload behavior (checked in Step 2) | `REQ-004`, `REQ-005` / AC-4 | Lines 119, 123, 126 of this doc (checked in Step 2) | N/A: documentation row, checked by the docs gates | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/diagnostic_store.py` | Store `fetch` / `save` API and the `rag_stage_outcomes` redaction entry that stay unchanged | `REQ-001` |
| `scripts/agent/config_dataclasses.py` | Default sensitive-field set that keeps `rag_stage_outcomes` (out of scope) | `REQ-001` |
| `tests/agent/test_diagnostic_store.py` | Store-level `rag_query` fixture at line 298 that stays valid | `REQ-003` |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Line 82 describes `partial_sections` generically and stays accurate | `REQ-004` |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Line 116 describes store-level redaction of `rag_stage_outcomes` and stays accurate | `REQ-004` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg -n "rag_query|rag_stage_outcomes|_rag_summary|rag_summary" scripts/agent/session_persister.py` returns nothing, and the stored summary of a session carries neither key.
- AC-2 (`REQ-002`): the warning fires for non-empty `artifacts` with a message and arguments that name `artifacts` only, and stays silent when `artifacts` is empty.
- AC-3 (`REQ-003`): `uv run pytest tests/agent -q` passes; a new assertion pins that `rag_query_count`, `rag_stage_outcomes` and a `rag_summary` partial section are absent.
- AC-4 (`REQ-004`, `REQ-005`): the observability doc lists no `rag_query` row and no RAG aggregate field, and `uv run python tools/run_validation_gates.py` has no Fail.

## Tests
- `REQ-001`, `REQ-003`: key-set test updated and an absent-keys regression added in `tests/agent/test_session_persister.py`; the deadline test now expects `["workflow_counts"]`.
- `REQ-002`: the artifacts warning test in `tests/agent/test_repl.py` asserts the reduced message arguments; the rag_stage_outcomes warning test is deleted.

## Documentation Impact
Update `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` (lines 119, 123, 126) per `REQ-004`. The matching `docs/00_index.md` task-scope row for the agent observability domain is the one that names this doc.

## Assumptions
- Removal is the chosen path (owner decision recorded in this cycle); restoring a writer would be a separate feature with its own Plan.
- Keeping `rag_stage_outcomes` in the store's redaction set is harmless defense in depth: it only redacts a field no summary writes any more.
- Overlap judgment (Step 8b), compatible: the flowrev005 item touches only the summary `timestamp` line of `session_persister.py` and its round-trip test, a region this Plan does not edit; the flowrev018 item touches the workflow-store registration test in `test_repl.py`, while this Plan edits only the sensitive-fields warning tests. Either order works; whichever lands second re-reads line numbers by content.
- Stored `session_summary` rows written before this change keep the two keys; the reader of old rows is the store API, which stays unchanged (checked in Step 3: no code reads these keys back).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the vestigial `rag_stage_outcomes` entries in the store redaction set and the default sensitive-field config should also go | Owner decision; the Issue puts the storage layer out of scope | Separate follow-up Issue after this change | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_session_persister.py` | Modify | Low: tests of one module | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_repl.py` | Modify | Low: warning tests of one method | 16 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | Medium: `session_summary` key set read by tests and docs only; no code reads the removed keys | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Modify | Low: one doc | 12 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (4 files). Architecture: `session_persister.py` only drops a diagnostic-store read; the import set shrinks or stays, and the layer contract is unaffected (`lint-imports` re-run at implementation). Consumer scan (`tools/scan_change_consumers.py --seed rag_query_count`, `--seed _rag_summary`): docs candidates are lines 119, 123, 126 of the observability doc (target row); scripts candidates are all inside `session_persister.py` (target row); tests candidates are `tests/agent/test_session_persister.py` (target row) and the `_rag_summary` hits in `tests/agent/workflow/test_session_diagnostics_wiring.py` and `tests/integration/test_capacity_policy_invariant.py`, which only import `SessionPersister` (not affected: no rag summary assertion). `tests/agent/test_repl.py` is a target row found by the `rag_stage_outcomes` text search.
- Predictable fallout: module size (file shrinks, no gate risk); no skill or tool inventory change; pinned counts: the expected summary key set in `tests/agent/test_session_persister.py` is a target row; generated blocks: `scripts/agent/session_persister.py` change needs `generate_reference_table.py --check` at implementation (a docs reference table may list its methods).
- Persisted schema check: `session_summary` is a JSON payload inside the diagnostic store, not a SQLite DDL or schema version, so `rules/persisted-schema-change.md` does not apply; only the JSON key set of new rows changes.
- Validation baseline (checked in Step 5): `radon` `persist_session_diagnostics` C (18) and `_rag_summary` B (7); `vulture` and `bandit` report no findings on the file.

## Implementation steps
1. **Phase 1: Update the persister tests first**
   - [ ] Update the key set and the deadline and read-order tests, delete the rag read-failure and malformed-payload tests, add the absent-keys regression (`REQ-001`, `REQ-003`; `tests/agent/test_session_persister.py`)
2. **Phase 2: Update the REPL warning tests**
   - [ ] Delete the rag_stage_outcomes warning test and reduce the remaining warning assertions to `artifacts` (`REQ-002`, `REQ-003`; `tests/agent/test_repl.py`)
3. **Phase 3: Remove the read side**
   - [ ] Delete `_rag_summary`, the summary keys, the `rag_summary` partial-section pair and the `rag_stage_outcomes` warning term (`REQ-001`, `REQ-002`; `scripts/agent/session_persister.py`)
4. **Phase 4: Update the documentation**
   - [ ] Remove the `rag_query` row and the RAG aggregate wording (`REQ-004`, `REQ-005`; `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`)
5. **Phase 5: Verification and hand-off**
   - [ ] Run `uv run pytest tests/agent -q`, `uv run python tools/run_validation_gates.py` and the full validation sequence of `rules/toolchain.md` (`REQ-001`..`REQ-004`). Deploying `scripts/` is the user's later decision via `skills/deploy/SKILL.md`, after the change is committed and pushed.

### Release units
**Unit**: session-summary-rag-removal | **Phases**: 1, 2, 3 | **Reason**: the tests of phases 1 and 2 assert behavior that exists only after phase 3, and phase 3 breaks the tests until phases 1 and 2 are updated, so the three cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/session_persister.py` | Unit | `uv run pytest tests/agent -q` | All pass |
| `scripts/agent/session_persister.py` | Static | `uv run ruff check .`, `uv run mypy scripts`, `uv run lint-imports`, `uv run bandit -r scripts/agent/session_persister.py -c pyproject.toml` | Clean |
| `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | Docs gates | `uv run python tools/run_validation_gates.py` | No Fail |
| `scripts/agent/session_persister.py` | Coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` per `rules/toolchain.md` section 7 | At least 90% on changed lines |

## Risks
- **Risk**: another test or doc silently depends on `rag_query_count` / `rag_stage_outcomes` and fails after removal → **Mitigation**: consumer scan results are recorded above and `uv run pytest tests/agent -q` runs before the change and after it.
- **Risk**: the same-day bounded-read change (`e94bb8753`) is partly reverted for the rag group → **Mitigation**: only the `rag_summary` label and its read are removed; the `workflow_counts` bounded-read contract and `partial_sections` stay and keep their tests.
- **Risk**: old stored `session_summary` rows still carry the two keys → **Mitigation**: nothing reads them back; the diagnostic-store API is unchanged and rows expire by retention.
- **Risk**: a restoration is wanted later → **Mitigation**: the history (`aab75faa0`, `846dc93bd`) is recorded in this Plan, and restoration is a separate feature Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the persister tests | Completed | — | 20261217-153221 |  |
| 2 | Update the REPL warning tests | Completed | — | 20261217-153221 |  |
| 3 | Remove the read side | Completed | — | 20261217-153221 |  |
| 4 | Update the documentation | Completed | — | 20261217-153252 |  |
| 5 | Verification and hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261217-151419_03_scripts_agent_session_persister.py.md | 1, 2, 3 | Procedure | Completed | — | — |
| implementations/20261217-151419_04_docs_23_agent_agent_10_05_operations-and-observability-monitoring.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261216-195218_agentobs001_rag-query-diagnostics-writer.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-144121
- **Evidence revision**: 4f028d1cd3950250ee5da8c6219a36526b1ea57b
- **Related target files**: `tests/agent/test_session_persister.py`, `tests/agent/test_repl.py`, `scripts/agent/session_persister.py`, `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (removal); Acceptance Criteria 2 | `tests/agent/test_session_persister.py` | 1 | AC-1, AC-3 | `tests/agent/test_session_persister.py` | Explicit in issue |
| REQ-003 | Issue Testing Expectations; Acceptance Criteria 3 | `tests/agent/test_session_persister.py` | 1 | AC-1, AC-3 | `tests/agent/test_session_persister.py` | Explicit in issue |
| REQ-002 | Derived: removal leaves the warning's rag term unreachable | `tests/agent/test_repl.py` | 2 | AC-2, AC-3 | `tests/agent/test_repl.py` | Derived from confirmed evidence |
| REQ-003 | Issue Testing Expectations; Acceptance Criteria 3 | `tests/agent/test_repl.py` | 2 | AC-2, AC-3 | `tests/agent/test_repl.py` | Explicit in issue |
| REQ-001 | Issue Required Changes (removal); Acceptance Criteria 2 | `scripts/agent/session_persister.py` | 3 | AC-1, AC-2 | `tests/agent/test_session_persister.py`, `tests/agent/test_repl.py` | Explicit in issue |
| REQ-002 | Derived: removal leaves the warning's rag term unreachable | `scripts/agent/session_persister.py` | 3 | AC-1, AC-2 | `tests/agent/test_session_persister.py`, `tests/agent/test_repl.py` | Derived from confirmed evidence |
| REQ-004 | Issue Documentation Impact; Acceptance Criteria 2 | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 4 | AC-4 | N/A | Explicit in issue |
| REQ-005 | Issue Acceptance Criteria 1; Required Changes first item | `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md` | 4 | AC-4 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261217-151419 -->
