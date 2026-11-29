## Goal
- Make `eventbus.sqlite` the only EventBus event store by removing the `events.jsonl` append in the publish route and the `eventbus_jsonl_append_failure_total` metric, adding integration and repository-scan evidence for ADR-006 INV-18, and closing Known Issue `EVENTBUS-001`, as the approved Decision Details 15 to 17 and INV-18 (approval record covering AAL-040) require.

## Priority
Medium

## Scope
- **In-Scope**: removal of the JSONL append block and its counter in `scripts/eventbus/publish_route.py`; updates to the three publish test files plus a new repository-scan test; evidence registration in ADR-006, the ADR index, ADR-008's INV-22 status text, and the invariant manifest; closure of `EVENTBUS-001`; removal of the "current code still appends" citations from the EventBus docs that name the Known Issue.
- **Out-of-Scope**: retention and replay (covered by the adrr004 Plan); the security audit log (`scripts/eventbus/audit.py`), which stays unchanged and non-authoritative; the `storage_dir` config key, which remains for the directory the EventBus already creates at startup; any ADR decision or approval record text.
- **Dependencies**: Coordinate with the adrr004 Plan where both edit `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and `docs/10_adr/adr_01_index.md` rows for different Known Issues — implement this Plan after that Plan and rebase the governance and index edits (sequencing note, no ordering dependency). The ADR-008 INV-22 repository-scan evidence also covers the Agent-memory JSONL half owned by issue adrr010; this Plan completes only the EventBus half and keeps `SHARED-003` untouched. No ordering dependency on another Plan or Issue.

## Background
Verified against master on 2026-11-28 (HEAD 704137d8f); line citations re-verified
2026-11-29 against HEAD f1a7cb720 after the adrr004 Plan executed (shifted ADR-006,
governance, and test line numbers corrected below; no target row changed):
- Confirmed: `scripts/eventbus/publish_route.py` defines the counter at `:26-29` and appends `events.jsonl` after the commit for inserted events at `:84-98` (`os.fsync` at `:93`); three test files reference the file (`tests/eventbus/test_eventbus_phase1.py:65`, `tests/eventbus/test_eventbus_publish_contract.py:265`, `tests/eventbus/test_eventbus_publish.py:70,88,173,308,324-348,458,473`).
- Confirmed: ADR-006 carries the approval (`:360`, task `memo-issue.md`, previously `AAL-040`) covering Decision Details 15 to 17 and INV-17, INV-18, INV-21; the Known Issue line is at `:321`; `docs/10_adr/adr_01_index.md:208` lists INV-18 as `Not verified`.
- Confirmed: no other code path reads `events.jsonl` — the only `scripts/`, `tests/`, `deploy/`, `tools/`, and `config/` references are the publish route and the three test files (grep 2026-11-28); `scripts/eventbus/audit.py` and `scripts/eventbus/dlq.py` contain no JSONL event paths. The Issue's open question about operational scripts outside `scripts/` is resolved: `deploy/` and `tools/` show none.
- Confirmed: five EventBus docs cite the open `EVENTBUS-001` (`docs/24_eventbus/eventbus_00_document-guide.md:73`, `eventbus_01_system-overview.md:61`, `eventbus_03_dlq_operations.md:59`, `eventbus_06_persistence_schema_and_replay.md:59`, `eventbus_09_publish_durability.md:21`) and must change when the Known Issue closes; `docs/10_adr/adr_01_index.md:222` and `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:361` state that ADR-008 INV-22 stays `Not verified` partly because of `EVENTBUS-001`.

## Problem
The publish route writes an incomplete event replica that ADR-006 forbids (INV-18) and that could be mistaken for a backup or recovery source, while a Prometheus metric advertises the forbidden path.

## Reason for Change
The approved design (`ADR-006:357`) and the implementation disagree; the replica has no consumer; Known Issue `EVENTBUS-001` (Medium, open) tracks the mismatch.

## Implementation Intent
Delete the append block and its counter, keep the broker-notification counter and the audit log untouched, replace the append-behavior tests with no-file assertions, add a repository-scan test that fails if any EventBus JSONL path returns, and register the evidence before closing `EVENTBUS-001`.

## Requirements
- `REQ-001`: `POST /publish` writes only to `eventbus.sqlite`; no `events.jsonl` file is created under `storage_dir`, and the append block and `eventbus_jsonl_append_failure_total` counter are removed from `scripts/eventbus/publish_route.py` (INV-18).
- `REQ-002`: the security audit log, the broker-notification counter, and every other publish behavior (conflict 409, retry semantics, commit-decides-success) stay unchanged.
- `REQ-003`: tests assert (a) a publish creates no `events.jsonl`, (b) the repository contains no EventBus JSONL write path, and (c) the removed append-failure tolerance tests are replaced, not kept; existing audit-log regression tests pass.
- `REQ-004`: ADR-006 (verification status and Known Issue line), `docs/10_adr/adr_01_index.md` (INV-18 row; ADR-008 INV-22 row updated to name only `SHARED-003` for the remaining gap), `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` (status prose), and `registry/manifests/invariant_coverage.yaml` record the new evidence; no decision or approval text changes.
- `REQ-005`: Known Issue `EVENTBUS-001` is closed in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` citing the passing tests, and the five EventBus doc citations of the open Known Issue are updated.

## Implementation Target Files
**Freeze status**: Frozen (Implementation Target Files Validation passed at Step 8:
one row per file, every row `Verified`, `tools/audit_plan_target_paths.py` reports 0 findings).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/eventbus/publish_route.py` | Modify: delete the post-commit `events.jsonl` append block and the `_jsonl_append_failure_counter` counter with its now-unused imports; keep the handler docstring first line, the 409 conflict path, and `_broker_notify_failure_counter` | INV-18 forbids the replica the route writes | `REQ-001`, `REQ-002`; AC-1, AC-2 | append block at `:84-98`, counter at `:26-29`, `os.fsync` at `:93` (re-verified 2026-11-29) | `tests/eventbus/test_eventbus_publish.py` | Verified |
| `tests/eventbus/test_eventbus_publish.py` | Modify: remove the JSONL-content assertions and the two append-failure/metric tests, and add a publish test asserting no `events.jsonl` is created under `storage_dir` | These tests pin the forbidden behavior | `REQ-001`, `REQ-003`; AC-1, AC-3 | JSONL references at `:70,88,173,308,324-348,458,473` (checked in Step 3) | `tests/eventbus/test_eventbus_publish.py` | Verified |
| `tests/eventbus/test_eventbus_phase1.py` | Modify: replace the `events.jsonl` content assertion with the SQLite-only assertion | The test reads the file the route no longer writes | `REQ-003`; AC-3 | `:65` reads `(tmp_path / "storage" / "events.jsonl")` (checked in Step 3) | `tests/eventbus/test_eventbus_phase1.py` | Verified |
| `tests/eventbus/test_eventbus_publish_contract.py` | Modify: remove `test_publish_succeeds_if_jsonl_append_fails` and assert instead that no JSONL path is taken | The contract test pins the append-failure tolerance | `REQ-003`; AC-3 | `:265-272` defines the test with an `events.jsonl` patch (checked in Step 3) | `tests/eventbus/test_eventbus_publish_contract.py` | Verified |
| `tests/tools/test_no_eventbus_jsonl_paths.py` | Create: repository scan test that fails if any file under `scripts/`, `deploy/`, `tools/`, or `config/` contains an EventBus `events.jsonl` write or read path | ADR-008 INV-22 names a repository scan as the expected evidence for the EventBus half | `REQ-003`; AC-3 | No such scan test exists (`ls tests/tools/` has no JSONL scan file; checked in Step 3) | `tests/tools/test_no_eventbus_jsonl_paths.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify (after evidence passes): close Known Issue `EVENTBUS-001` with the closing evidence citing the new tests | The issue is open pending this implementation | `REQ-005`; AC-5 | `EVENTBUS-001` entry at `:194-213` (re-verified 2026-11-29) | `N/A: governance row, checked by governance checkers` | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify: remove the `EVENTBUS-001` Known Issue line, update the INV-18 verification status with the new test evidence, and add the no-JSONL test to the Automated Tests table | The ADR records the deviation and the Not-verified state | `REQ-004`; AC-4 | Known Issue line at `:321`, verification line at `:305` (re-verified 2026-11-29) | `N/A: documentation row, checked by ADR checkers` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: update the ADR-006 INV-18 row with the new evidence and the ADR-008 INV-22 row so the remaining gap names only `SHARED-003` | Both rows cite `EVENTBUS-001` as open | `REQ-004`; AC-4 | Rows at `:208` and `:222` (checked in Step 3) | `N/A: documentation row, checked by ADR checkers` | Verified |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify: update the INV-20 to INV-23 status prose so the EventBus JSONL absence is implemented-evidence-backed and only the Agent-memory half stays open under `SHARED-003`; no decision text changes | The prose states both halves are open, one under `EVENTBUS-001` | `REQ-004`; AC-4 | Status prose at `:361` (checked in Step 3) | `N/A: documentation row, checked by ADR checkers` | Verified |
| `registry/manifests/invariant_coverage.yaml` | Modify: update the ADR-006 INV-18 entry with the test paths and the ADR-008 INV-22 entry's EventBus-half note | The manifest mirrors the ADR rows | `REQ-004`; AC-4 | INV-18 entry at `:236` (checked in Step 3) | `N/A: manifest row, checked by coverage checkers` | Verified |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Modify: drop the `EVENTBUS-001` citation from the Known-Issue sentence | The guide cites the closed issue as current | `REQ-005`; AC-5 | Citation at `:73` (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_01_system-overview.md` | Modify: drop the `EVENTBUS-001` citation from the known-issues sentence | Same stale citation | `REQ-005`; AC-5 | Citation at `:61` (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify: drop the "the current code still appends one (EVENTBUS-001)" clause | Same stale citation | `REQ-005`; AC-5 | Citation at `:59` (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify: drop the "current code still appends" sentence | Same stale citation | `REQ-005`; AC-5 | Citation at `:59` (re-verified 2026-11-29) | `N/A: documentation row, checked by docs checkers` | Verified |
| `docs/24_eventbus/eventbus_09_publish_durability.md` | Modify: drop the "current code still appends" sentence | Same stale citation | `REQ-005`; AC-5 | Citation at `:21` (checked in Step 3) | `N/A: documentation row, checked by docs checkers` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/audit.py` | Confirms the security audit log is separate from the removed path and stays unchanged | `scripts/eventbus/publish_route.py`; `REQ-002` |
| `scripts/eventbus/app.py` | Startup creates `storage_dir` (`:92`) for other EventBus artifacts; the key stays | `scripts/eventbus/publish_route.py`; `REQ-002` |
| `registry/manifests/eventbus_api.yaml` | Generated summary of the `publish()` handler; the docstring first line must stay unchanged so it does not drift | `scripts/eventbus/publish_route.py` |
| `tests/eventbus/eventbus_helpers.py` | Publish test fixtures and `storage_dir` setup the new assertions reuse | `tests/eventbus/test_eventbus_publish.py`; `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): after a successful publish, no `events.jsonl` exists under the test `storage_dir`; `_jsonl_append_failure_counter` and the append block no longer exist in `scripts/eventbus/publish_route.py`.
- AC-2 (`REQ-002`): conflict 409, identical-retry, commit-failure, and broker-notification tests pass unchanged; `scripts/eventbus/audit.py` is untouched and its regression tests pass.
- AC-3 (`REQ-003`): the new no-file publish test, the scan test, and the rewritten phase1 and contract tests pass; no test in `tests/` still patches or reads `events.jsonl`.
- AC-4 (`REQ-004`): ADR-006, the index rows, ADR-008 status prose, and the manifest record the evidence; `check_adr_structure.py`, `check_adr_invariant_matrix.py`, `check_docs_quality.py`, and the coverage checker pass; no decision or approval text changed.
- AC-5 (`REQ-005`): `EVENTBUS-001` is closed citing the passing tests; no EventBus doc still cites `EVENTBUS-001` as current code behavior.

## Tests
- `REQ-001`/`REQ-003`: no-`events.jsonl` publish integration test in `tests/eventbus/test_eventbus_publish.py`; repository scan test in `tests/tools/test_no_eventbus_jsonl_paths.py`; rewritten assertions in `tests/eventbus/test_eventbus_phase1.py` and `tests/eventbus/test_eventbus_publish_contract.py`.
- `REQ-002`: existing conflict, retry, commit-failure, broker-notification, and audit-log regression tests as the unchanged-behavior gate.
- `REQ-004`/`REQ-005`: the ADR, docs, and coverage checkers plus the governance structure checks.

## Documentation Impact
- Yes. `REQ-004` and `REQ-005` drive the ADR-006 evidence update, the ADR index and ADR-008 status prose, the invariant manifest, the governance closure, and the five EventBus doc citations reached through `docs/00_index.md` "Document References by Task" (EventBus rows). All are listed as rows of `Implementation Target Files`; no new decision text.

## Assumptions
- Cross-plan overlaps (judged after `tools/check_plan_target_overlaps.py`): the adrr004 Plan also targets the governance, ADR-006, index, manifest, and `eventbus_06` rows; judged **compatible** — this Plan closes `EVENTBUS-001` and rewrites the ADR-006 `:305` bullet to cover only INV-19 to INV-22, and that Plan later resolves those invariants and closes `EVENTBUS-002`; the edits touch different entries and remain mergeable in either implementation order, with a rebase between the two Plan commits. The adrr007 Plan also targets the ADR index and the invariant manifest; judged **compatible** — it adds an ADR-002 row where this Plan changes ADR-006 rows, so the two edits touch different matrix entries and the manifest regenerates identically for either merge order.
- `storage_dir` and its startup `mkdir` stay: the directory still holds other EventBus artifacts and removing the key is a config change outside this Plan.
- The repository scan test lives in `tests/tools/` (static-check style per the ADR-008 expected evidence) instead of adding a new `tools/` checker; a checker can be promoted later if governance requires one.
- Deleting the two append-failure tests is correct because the behavior they pinned no longer exists; the no-file test is their replacement.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any host outside this repository (for example an operator runbook) reads a previously written `events.jsonl` | Not visible from the repository; `deploy/` and `tools/` contain no reader (verified 2026-11-28) | The Issue's open question is closed for in-repo paths; if an operator reports an external consumer, file a new Issue before deployment | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/eventbus/publish_route.py` | Modify | Medium: publish handler included by `scripts/eventbus/app.py:47`; `tests/tools/test_generate_reference_table.py:167` pins its generated summary (docstring first line must not change) | 2 | Medium (2 authors) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_publish.py` | Modify | Low: test-only | 4 | Medium (2 authors) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_phase1.py` | Modify | Low: test-only | 0 | Medium (historical single author) | not applicable (rsynced) |
| `tests/eventbus/test_eventbus_publish_contract.py` | Modify | Low: test-only | 0 | Medium (historical single author) | not applicable (rsynced) |
| `tests/tools/test_no_eventbus_jsonl_paths.py` | Create | Low: test-only | 0 | N/A: new file | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: documentation only | 30 | Medium (2 authors) | not applicable (rsynced) |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low: documentation only | 16 | Medium (2 authors) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: documentation only | 25 | Medium (2 authors) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Modify | Low: documentation only | 2 | Medium (2 authors) | not applicable (rsynced) |
| `registry/manifests/invariant_coverage.yaml` | Modify | Medium: consumed by coverage checkers | 12 | Medium (2 authors) | rsynced via `deploy/deploy.sh:82` (registry) |
| `docs/24_eventbus/eventbus_00_document-guide.md` | Modify | Low: documentation only | 1 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_01_system-overview.md` | Modify | Low: documentation only | 3 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_03_dlq_operations.md` | Modify | Low: documentation only | 4 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md` | Modify | Low: documentation only | 7 | Medium (2 authors) | not applicable (rsynced) |
| `docs/24_eventbus/eventbus_09_publish_durability.md` | Modify | Low: documentation only | 2 | Medium (2 authors) | not applicable (rsynced) |

## Design
- Path B by scope (15 target rows spanning code, tests, and the ADR/governance evidence chain), but the code change is a pure deletion: no interface, schema, or constant used by other modules is touched. The removed Prometheus metric has no in-repo consumer (scan candidates below); its loss is an operational-surface change recorded here.
- Consumer scan (`scripts/eventbus/publish_route.py`, `eventbus_jsonl_append_failure_total`, `events.jsonl`, `_jsonl_append_failure_counter`; testmon state: used, `.testmondata` 0.2 days old; candidates only):
  - `scripts/eventbus/publish_route.py`: consumers `scripts/eventbus/app.py:47` and `tests/eventbus/test_eventbus_auth.py:134` import the router (`not affected`: router unchanged); `tests/eventbus/test_eventbus_publish.py:159,304-309,369` patches module attributes — the `:308` patch of `_jsonl_append_failure_counter` is inside a test being removed (target row 2); `tests/tools/test_generate_reference_table.py:167` pins the generated summary (`not affected`: docstring first line unchanged).
  - `eventbus_jsonl_append_failure_total` and `_jsonl_append_failure_counter`: consumers only in `tests/eventbus/test_eventbus_publish.py` (target row 2) and the governance description (`:209`, target row 6). No dashboard, alert, or deploy reference exists.
  - `events.jsonl`: consumers only the publish route (row 1) and the three test files (rows 2-4); the 25 `direct:docs` and 61 adr-citation candidates are the docs rows 6-15 plus ADR text quoting the prohibition (`not affected`: decision text).
- Predictable fallout check: no persisted schema change (not applicable); no config key change; the `eventbus_api.yaml` summary stays unchanged (verify with `generate_reference_table.py --check`); removing a test name that `tests/test_run_cited_adr_tests.py:152` only mentions in a comment is safe (the comment is not a citation); module size shrinks (well under the 24576 B gate); no skill or instruction file gains text.
- Operational dependency inspection: `/health` metrics block (`health_route.py:180`) does not read the removed counter; a monitoring consumer outside the repo is covered by UNK-01.

## Implementation steps
1. **Phase 1: Remove the append and the metric (`REQ-001`, `REQ-002`)**
   - [ ] Delete the append block, the counter, and the now-unused imports in `scripts/eventbus/publish_route.py` (`REQ-001`, `REQ-002`)
2. **Phase 2: Tests (`REQ-001`, `REQ-003`)**
   - [ ] Rewrite the publish tests: drop JSONL assertions and the two append-failure tests, add the no-`events.jsonl` test (`REQ-001`, `REQ-003`; `tests/eventbus/test_eventbus_publish.py`)
   - [ ] Replace the phase1 JSONL assertion (`REQ-003`; `tests/eventbus/test_eventbus_phase1.py`)
   - [ ] Replace the contract append-failure test (`REQ-003`; `tests/eventbus/test_eventbus_publish_contract.py`)
   - [ ] Add the repository scan test (`REQ-003`; `tests/tools/test_no_eventbus_jsonl_paths.py`)
3. **Phase 3: Evidence registration and Known Issue closure (`REQ-004`, `REQ-005`)**
   - [ ] After the phase 1-2 tests pass, close `EVENTBUS-001` with the closing evidence (`REQ-005`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
   - [ ] Update ADR-006 status, Known Issue line, and Automated Tests table (`REQ-004`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`)
   - [ ] Update the two index rows (`REQ-004`; `docs/10_adr/adr_01_index.md`)
   - [ ] Update the ADR-008 status prose (`REQ-004`; `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`)
   - [ ] Update the manifest entries (`REQ-004`; `registry/manifests/invariant_coverage.yaml`)
4. **Phase 4: EventBus doc citations, validation, and deploy hand-off (`REQ-005`)**
   - [ ] Drop the five stale `EVENTBUS-001` citations (`REQ-005`; `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_01_system-overview.md`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_09_publish_durability.md`)
   - [ ] Run the Validation plan commands; because `scripts/` changes, commit and push first, then hand off to the deploy skill (approval gate; existing `events.jsonl` files on deployed hosts become orphaned artifacts the operator may archive)

### Release units
**Unit**: jsonl-removal | **Phases**: 1, 2 | **Reason**: removing the append in Phase 1 breaks the tests that pin the JSONL behavior until the Phase 2 test rewrites land; the two phases must land in one commit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/eventbus/publish_route.py` | Integration | `uv run pytest tests/eventbus/test_eventbus_publish.py tests/eventbus/test_eventbus_publish_contract.py tests/eventbus/test_eventbus_phase1.py tests/eventbus/test_eventbus_auth.py -q` | All pass, including the new no-file test |
| `tests/tools/test_no_eventbus_jsonl_paths.py` | Static repository scan | `uv run pytest tests/tools/test_no_eventbus_jsonl_paths.py -q` | Pass; fails if a JSONL path is reintroduced |
| Audit regression | Integration | `uv run pytest tests/eventbus -q` (whole EventBus suite) | All pass; audit-log tests unchanged |
| `scripts/eventbus/publish_route.py` | Static | `uv run ruff format scripts/eventbus/publish_route.py && uv run ruff check scripts/eventbus/publish_route.py && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && uv run bandit -c pyproject.toml scripts/eventbus/publish_route.py` | Clean (unused imports removed) |
| Docs and manifest rows | Documentation checks | `uv run python tools/check_docs_quality.py`, `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_invariant_matrix.py`, `uv run python tools/generate_reference_table.py --check` | No findings |
| All target files | Gate run | `uv run python tools/run_validation_gates.py` | Pass; run `diff-cover` per `rules/toolchain.md` section 7 and meet its threshold (baseline recorded at implementation time) |

## Risks
- **Risk**: an external operator process reads `events.jsonl` written before this change → **Mitigation**: UNK-01 records the open question for out-of-repo hosts; the deploy hand-off step tells the operator to archive or delete the file; no in-repo reader exists (scan).
- **Risk**: a monitoring dashboard scrapes `eventbus_jsonl_append_failure_total` → **Mitigation**: no reference exists under `deploy/`, `tools/`, or `config/` (scan); the removal is recorded in the governance closure text.
- **Risk**: removing the append-failure tests loses coverage of "publish succeeds despite storage failure" → **Mitigation**: the behavior it tested no longer applies; commit-decides-success coverage remains in `test_publish_sqlite_write_failure_reports_failure_without_side_effects` (ADR-006 `:275`).
- **Risk**: overlapping governance/index edits with the adrr004 Plan → **Mitigation**: implement after the adrr004 Plan and rebase; the rows edit different Known Issues.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Remove the append and the metric in `scripts/eventbus/publish_route.py` | Completed | 2026-11-29 | 2026-11-29 | Lands with step 2 as one release unit |
| 2 | Rewrite and add tests in `tests/eventbus/test_eventbus_publish.py`, `tests/eventbus/test_eventbus_phase1.py`, `tests/eventbus/test_eventbus_publish_contract.py`, `tests/tools/test_no_eventbus_jsonl_paths.py` | Completed | 2026-11-29 | 2026-11-29 |  |
| 3 | Close `EVENTBUS-001` and register evidence in the ADR, index, ADR-008 prose, and manifest rows | Completed | 2026-11-29 | 2026-11-29 | Only after step 1-2 tests pass |
| 4 | Drop stale citations in the five `docs/24_eventbus/` rows, run validation, deploy hand-off | Completed | 2026-11-29 | 2026-11-29 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-132519_01_scripts_eventbus_publish_route.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261129-132519_03_tests_eventbus_test_eventbus_phase1.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261129-132519_04_tests_eventbus_test_eventbus_publish_contract.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261129-132519_05_tests_tools_test_no_eventbus_jsonl_paths.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261129-132519_06_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261129-132519_07_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261129-132519_08_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261129-132519_09_docs_10_adr_adr_02_05_008_db-six-sqlite-store-separation.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261129-132519_10_registry_manifests_invariant_coverage.yaml.md | 3 | Procedure | Pending | — | — |
| implementations/20261129-132519_11_docs_24_eventbus_eventbus_00_document-guide.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261129-132519_12_docs_24_eventbus_eventbus_01_system-overview.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261129-132519_13_docs_24_eventbus_eventbus_03_dlq_operations.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261129-132519_14_docs_24_eventbus_eventbus_06_persistence_schema_and_replay.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261129-132519_15_docs_24_eventbus_eventbus_09_publish_durability.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261125-103311_adrr005_eventbus-jsonl-removal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261128-183615
- **Evidence revision**: f1a7cb72083a0e4bedc91073cc79f3227b0660c5
- **Related target files**: `scripts/eventbus/publish_route.py`, `tests/eventbus/test_eventbus_publish.py`, `tests/eventbus/test_eventbus_phase1.py`, `tests/eventbus/test_eventbus_publish_contract.py`, `tests/tools/test_no_eventbus_jsonl_paths.py`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`, `docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `registry/manifests/invariant_coverage.yaml`, `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_01_system-overview.md`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_09_publish_durability.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (delete append and metric); `scripts/eventbus/publish_route.py:26-29,84-97` | `scripts/eventbus/publish_route.py` | Step 1 | AC-1 | No-file publish test; ruff unused-import check | Confirmed by repository evidence |
| REQ-001, REQ-003 | Issue Testing Expectations | `tests/eventbus/test_eventbus_publish.py` | Step 2 | AC-1, AC-3 | Rewritten publish tests with no-file assertion | Confirmed by repository evidence (`:70,88,173,308,324-348,458,473`) |
| REQ-003 | Issue Target Files | `tests/eventbus/test_eventbus_phase1.py` | Step 2 | AC-3 | Rewritten assertion at `:65` | Explicit in issue |
| REQ-003 | Issue Target Files | `tests/eventbus/test_eventbus_publish_contract.py` | Step 2 | AC-3 | Replaced contract test | Confirmed by repository evidence (`:265-272`) |
| REQ-003 | Issue Required Changes (repository scan test); ADR-008 expected evidence (`adr_01_index.md:222`) | `tests/tools/test_no_eventbus_jsonl_paths.py` | Step 2 | AC-3 | Scan test | Derived from confirmed evidence |
| REQ-002 | Issue Constraints (audit log unchanged) | `scripts/eventbus/publish_route.py` | Step 1 | AC-2 | Existing audit and publish regression tests | Explicit in issue |
| REQ-004 | Issue Required Changes (INV-18 evidence); ADR-006 `:305,321` | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Step 3 | AC-4 | `check_adr_structure.py`, `check_adr_invariant_matrix.py` | Confirmed by repository evidence |
| REQ-004 | Index rows `:208,222` | `docs/10_adr/adr_01_index.md` | Step 3 | AC-4 | `check_adr_invariant_matrix.py` | Confirmed by repository evidence |
| REQ-004 | ADR-008 status prose `:361` | `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Step 3 | AC-4 | `check_adr_structure.py` | Confirmed by repository evidence |
| REQ-004 | Manifest entry `:236` | `registry/manifests/invariant_coverage.yaml` | Step 3 | AC-4 | Coverage checker per `rules/tool-gates.md` | Confirmed by repository evidence |
| REQ-005 | Issue Background (Known Issue `EVENTBUS-001`, `governance_03:194-213`) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Step 3 | AC-5 | Governance structure checks | Confirmed by repository evidence |
| REQ-005 | Citations found in Step 3 verification | `docs/24_eventbus/eventbus_00_document-guide.md`, `docs/24_eventbus/eventbus_01_system-overview.md`, `docs/24_eventbus/eventbus_03_dlq_operations.md`, `docs/24_eventbus/eventbus_06_persistence_schema_and_replay.md`, `docs/24_eventbus/eventbus_09_publish_durability.md` | Step 4 | AC-5 | `check_docs_quality.py` and docs content checks | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-132519 -->