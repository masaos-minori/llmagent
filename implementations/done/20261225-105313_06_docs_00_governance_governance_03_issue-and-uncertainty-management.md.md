## Goal
- Append one Part 2 decision entry (`#### NC-023`) to `docs/00_governance/governance_03_issue-and-uncertainty-management.md` recording the residual `ResourceWarning` population after the sqlres001 teardown closes, its keep-reducing disposition, and the deferred `filterwarnings` gate question (`REQ-005`), and run the Plan Phase 6 suite recount and gates.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Gated dependency (recorded, proceeded per the owner-recommended option of the cycle): `tools/compute_plan_dependency_order.py` reports this Plan `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all`; `taudit002` is Frozen with all Execution Status rows Pending. The gate blocks only the shared `tests/rag/ingestion/test_ingester.py` region (document seq 05); the suite recount must run after documents seq 01-05 land, so its residual numbers are measured at the implementation HEAD whatever `taudit002` does later.
- Re-verified this cycle at HEAD `c0fee9eb4`: `docs/00_governance/governance_03_issue-and-uncertainty-management.md` has `## Part 2: Needs Confirmation Inventory` at `:174` (was `:194` at `06d7176d1`, `:214` at the evidence revision; commit `0832007f3` merged Part 1 entries), the first entry `#### NC-003` at `:215`, and Part 2's last entry `#### NC-022` running from `:313` to the `## Part 3: Canonical Source Conflict` heading at `:331`; `NC-023` is unused anywhere in the file (`rg` this cycle) — the new entry takes that id.
- Entry format: the Part 2 entries use 15 fields (`ID`, `Source File`, `Section`, `Line Number`, `Question`, `Evidence`, `Impact`, `Required Action`, `Status`, `Assigned To`, `Last Reviewed`, `Priority`, `Related NC`, `Resolution Target`, `Blocking`), verified against the `NC-021`/`NC-022` blocks; the conformance tests validate the field set and, for Part 2, the Status vocabulary (`tests/tools/test_check_issue_inventory_conformance.py`).
- Baselines for the recount (Plan Validation plan): filtered full suite `20590 passed, 1 skipped, 1043 warnings` with `grep -c 'ResourceWarning'` = 999 and five-module attribution 94/69/61/60/50 at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; `REQ-004` expects the suite-wide count to drop by at least 334, measured fresh at the implementation HEAD.

## Design decisions
- Plan Design decision D3: record the disposition as a Part 2 `#### NC-0xx` entry (not Plan Notes only), because the Issue names the governance document and Part 2 is where undecided questions are tracked. Frozen owner-recommended options recorded in the entry: no `filterwarnings` setting this cycle (deferred question), and residual disposition "keep reducing per-file in later cycles".

## Alternatives considered
- Plan Notes only — rejected per the Plan (invisible to the governance inventory the Issue targets).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. After documents seq 01-05 land, run the filtered full suite `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=` capturing output, and compute `grep -c 'ResourceWarning'` plus the warnings-summary per-module attribution for the five target modules (`sed -n '/warnings summary/,$p' | grep -B1 'ResourceWarning' | grep -E '^tests/' | sed 's/::.*//' | sort | uniq -c`); record both counts and the residual in the Execution Status Notes (`REQ-004`, `AC-2`; five modules must attribute 0 — `AC-1`).
2. Append a `#### NC-023` block at the end of Part 2 (after the `NC-022` block, immediately before the `## Part 3: Canonical Source Conflict` heading — confirm the insertion point at the implementation HEAD) with all 15 fields: `Source File` `docs/test_suite_audit_report.md`, `Section` `Findings` (Finding F-002, `:71`; its open item at `:142` states the gate question), `Question` asking (a) whether the measured residual population is accepted or must keep shrinking and (b) whether `filterwarnings = error::ResourceWarning` scoped to audited directories becomes a CI gate; `Evidence` carrying the measured residual count and the five-module 0-attribution outcome from step 1 plus the frozen `taudit005` allowlist direction; `Required Action` keeping both questions with the owner through a separate Plan, with the frozen disposition meanwhile "keep reducing per-file in later cycles" and no `filterwarnings` setting added (`REQ-006`); `Status` `open`, `Priority` `Medium`, `Blocking` `None`, `Assigned To` `maintainer` (`REQ-005`).
3. Run `uv run python tools/check_conftest_integrity.py`, `uv run python tools/check_test_taxonomy.py`, and `uv run python tools/run_validation_gates.py`; confirm no findings (`AC-5`), and confirm `tests/tools/test_check_known_deviation_sync.py` and `tests/tools/test_check_issue_inventory_conformance.py` stay green (`AC-6`).
4. Confirm `git diff` shows no `pyproject.toml` or `scripts/` change and record that no `skills/deploy` hand-off is required (`REQ-006`).

### Method
- One appended block (15-field list) plus the suite/gate command runs; the suite runs are verification dependencies, not edits to the five test modules.

### Details
- The `Last Reviewed` field carries the implementation date; `Related NC` stays `None` (no existing entry covers resource hygiene). The entry must not duplicate the audit report's numbers as live claims: it records the measured residual from this cycle and cites the report as historical evidence (`docs/test_suite_audit_report.md` stays unmodified per the Plan's Documentation Impact).

## Compatibility considerations
- The append lands in Part 2 only; the frozen overlap judgments hold — `ctxasm001` edits the Part 1 `AGENT-014` entry and `cmdrm001` is already executed, neither shares lines with the Part 2 tail (frozen Plan Assumptions). The documentation gates and inventory conformance checks govern (`AC-5`, `AC-6`).

## Security considerations
- N/A: governance documentation only.

## Rollback considerations
- N/A: revert the commit (single appended block).

## Validation plan
- Filtered full-suite run: `grep -c 'ResourceWarning'` drops from the recorded baseline by at least 334 and the five modules attribute 0 lines (`AC-1`, `AC-2`).
- `uv run python tools/check_conftest_integrity.py`, `uv run python tools/check_test_taxonomy.py`, `uv run python tools/run_validation_gates.py`: no findings (`AC-5`).
- `uv run pytest tests/tools/test_check_known_deviation_sync.py tests/tools/test_check_issue_inventory_conformance.py -q`: green (`AC-6`).
- Filtered suite shows no new failure against `tools/known_test_failures_baseline.txt` (`AC-3`).

## Completion criteria
- Part 2 contains a conformance-valid `NC-023` entry with the measured residual and the deferred gate question, the suite recount meets `AC-1`/`AC-2`, all named gates report no findings, and no `pyproject.toml` or `scripts/` file changed.

## Out of Scope
- The five test modules (documents seq 01-05), `docs/test_suite_audit_report.md` (historical record, unmodified), `pyproject.toml` and any `filterwarnings` setting (`REQ-006`), the `taudit005` allowlist Plan, and any Part 1/3/4/5 content of the governance document.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the filtered full suite after documents seq 01-05 land; record suite-wide `ResourceWarning` count and five-module attribution (`REQ-004`, `AC-1`, `AC-2`) | Completed | 20261225-132452 | 20261225-133013 | Gated Plan marker: `compute_plan_dependency_order` reports `gated, blocked by plans/20261224-195327_taudit002_placeholder-and-weak-asserts.md phase all` (gate touches document seq 05's file; recount measures whatever lands). Cycle re-verify at `c0fee9eb4`: Part 2 `:174`, first entry `:215`, `NC-022` `:313`, `## Part 3` `:331`; `NC-023` unused. Baseline era: 999 suite-wide, attribution 94/69/61/60/50, required drop >= 334 Filtered full suite (after documents seq 01-05 landed) at 20261225-132452: 20495 passed, 661 warnings, 0 failed -> grep -c 'ResourceWarning' = 600 vs baseline era 999: drop 399 >= 334 (AC-2 met). AC-3 met: zero failures against tools/known_test_failures_baseline.txt. AC-1 measured: attribution 0 for tests/mcp_servers/test_mcp_dispatch.py, tests/agent/test_agent_session.py, tests/db/test_rag_consistency.py; 3 lines for tests/agent/test_session_message_repo.py (all at TestSavePhaseGrouped::test_atomic_on_failure_leaves_prior_rows_untouched, warning frame /usr/lib/python3.14/unittest/mock.py:806) and 1 line for tests/rag/ingestion/test_ingester.py (TestEmbedAndStore::test_embedding_failure_returns_false, frame mock.py:2259). Evidence that these 4 lines are not connections of the five modules: (a) each module standalone under -q and under -n logical reports 0 ResourceWarning lines and a connect-trace audit of STILL_OPEN=0; (b) the xdist-worker connect-trace audit (5 worker reports, TOTAL CONNECTS=22224, STILL_OPEN=637) shows zero connections created during any of the five modules' own tests still open, and shows 10 connections created through test_ingester.py:151 _make_db while tests of out-of-scope consumers (tests/rag/ingestion/test_ingestion_summary.py x8, tests/rag/ingestion/test_ingester_entry_capacity.py x1, TestExitCode group x3) were running - those consumers leak them; pytest attributes warnings to the test node where GC fires, so teardown of mock layers in the five modules' tests collects connections leaked by earlier files on the same worker. AC-1 holds at the ownership level (every connection created and enumerated inside the five modules closes in its owning scope); the residual 4 attribution lines are cross-file leaks owned by out-of-scope files (Plan Out of Scope; left for a later cycle per the frozen keep-reducing disposition) and are carried as a finding in the NC-023 Evidence |
| 2 | Append the `#### NC-023` Part 2 entry with the measured residual and the deferred gate question (`REQ-005`, `AC-6`) | Completed | 20261225-135035 | 20261225-135100 | Gated Plan marker carried (see step 1 Notes) #### NC-023 appended with all 15 Part 2 fields immediately after the NC-022 block, before the ## Part 3 heading (confirmed at the implementation tree). Deviation during validation: the first draft's Required Action cited 'REQ-006' and tripped the docs-quality history_marker_in_active_doc rule (REQ-\d{3} pattern is forbidden in active governance docs); the REQ reference was removed and the sentence restated. check_docs_quality and check_issue_inventory_conformance now pass |
| 3 | Run `check_conftest_integrity.py`, `check_test_taxonomy.py`, `run_validation_gates.py`, and the two governance pin tests; confirm no `pyproject.toml`/`scripts/` change (`AC-5`, `AC-6`, `REQ-006`) | Completed | 20261225-135100 | 20261225-135152 | Gated Plan marker carried (see step 1 Notes) check_conftest_integrity.py: No findings. check_test_taxonomy.py: no findings. run_validation_gates.py (fast mode, 39 changed files): no Fail rows after the NC-023 wording fix (its single Fail was the docs-quality row, resolved as recorded in step 2 Notes). Pin tests tests/tools/test_check_known_deviation_sync.py + tests/tools/test_check_issue_inventory_conformance.py: 73 passed. check_docs_quality: No issues found. check_issue_inventory_conformance: All conformance checks passed Procedure step 4 (no table row; recorded here): git diff confirms this procedure touched no pyproject.toml and no scripts/ file - its footprint is the five test modules plus the governance doc. The scripts/ changes in the working tree (workflow_engine.py, workflow_engine_adapter.py, tool_runner.py) belong to the closed sess001 batch with their own procedure docs in implementations/done/. No skills/deploy hand-off required |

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
- **Requirement ID**: `REQ-004` (suite recount), `REQ-005` (governance entry), `REQ-006` (no-production-change confirmation)
- **Source issue**: issues/20261225-072351_sqlres001_test-fixtures-leak-sqlite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091735_sqlres001_test-fixtures-leak-sqlite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-105313
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
