## Goal
- Make every RAG consistency probe return a typed success, mismatch, or unverified result, check all stored vector rows for the dimension rule, add an overall verification state to the report, and keep the startup severity decision as one explicitly named policy point that applies the approved ADR-004 behavior.

## Priority
High

## Scope
- **In-Scope**: typed probe results in `scripts/db/rag_consistency_queries.py`; all-row embedding-length check with mismatch count plus bounded `chunk_id` sample; structured schema-drift finding distinguishing `schema_mismatch` from `schema_unverified`; overall verification state (`verified`, `inconsistent`, `unavailable`, `timed_out`) in the report; `is_consistent()` false when any required probe is unverified; single named startup severity policy point preserving the approved warning behavior, failure category, safe diagnostic text, and the cancellation stop event; per-outcome and startup-state tests; documentation updates.
- **Out-of-Scope**: embedding value validation; changing ADR-004 text or writing an approval record; changing which confirmed findings are fatal.
- **Dependencies**: depends on the runtime configuration DTO plan; related to the governance items `AAL-019` (resolved by the 2026-12-04/2026-12-06 ADR-004 approvals) and `MCP-003` (still open; no behavior depends on it).
  - **Depends on**: plans/20261206-193117_ragrem001_rag-runtime-tool-contracts.md | phase all | the consistency probes read the same runtime configuration values (expected embedding dimension path) that plan establishes as a single immutable configuration object; this plan waits for that plan.

## Background
Startup treats a consistency timeout or exception as a warning and continues (`scripts/agent/startup_validation.py:277-297`, verified at the evidence revision). The source note read this as reversing the safety policy, but ADR-004 Decision Group 2 item 7 approves exactly this behavior: `AAL-019` was approved on 2026-12-04 (`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` Approval Record, "Was AAL-019") and reclassified on 2026-12-06 as warnings that continue startup with no function disabled. The issue's premise that `AAL-019` is still pending is stale at the current head.

Probe errors currently disappear into empty results: `_safe_url_count_query` returns `{}` on any exception, and `_check_embedding_dimension` reads only one row. Structured unverified findings exist for three probes (`fk_unverified`, `embedding_unverified`, `schema_unverified`, `DEGRADED` severity) but not for the URL-count probes or the overall report state.

## Problem
A failed chunk, vector, or FTS URL-count probe can produce an empty result that reads as "no mismatch", and a single-row dimension check cannot prove that all stored vectors share one dimension. Schema fingerprint drift raises `RuntimeError` from `shared.schema_fingerprint.assert_matches`, which the probe guard (`except sqlite3.Error`) does not catch, so no structured report exists at all (verified this cycle). The overall verification state has no distinct "unavailable" or "timed out" value for consumers other than startup.

## Reason for Change
Probe errors that disappear into empty results hide corruption; the structured report is also what post-ingestion checks, health, and recovery read (`scripts/db/recovery_drill.py`, `scripts/db/recovery_verification.py`, `scripts/agent/services/rag_maintenance_service.py`).

## Implementation Intent
Introduce typed probe results and an overall state inside the report, check all vector rows with one SQL statement, and make `is_consistent()` false when any required probe is unverified. Keep the startup severity mapping as a single, explicitly named policy point so the ADR decision can be applied by changing one place. Implement structured results first; do not make unverified results fatal and do not edit ADR-004.

## Requirements
- `REQ-001`: Replace the `{}` fallback in `_safe_url_count_query` with a typed result; record each chunk, vector, and FTS URL-count probe as success, mismatch, or unverified.
- `REQ-002`: Convert schema-fingerprint drift into a structured finding; distinguish `schema_mismatch` (deviation detected) from `schema_unverified` (probe could not run).
- `REQ-003`: Check embedding length for all stored rows with one SQL statement and report the mismatch count plus a bounded sample of `chunk_id` values.
- `REQ-004`: Add an overall verification state (`verified`, `inconsistent`, `unavailable`, `timed_out`) to the report and make `is_consistent()` false when any required probe is unverified.
- `REQ-005`: Keep the failure category and safe diagnostic text in startup output, keep the cancellation stop event, and let the startup path report "unverified" distinctly from "consistent".
- `REQ-006`: Isolate the startup severity decision for unverified results into one explicitly named policy point that applies the approved ADR-004 Group 2 item 7 behavior (warning, startup continues, no function disabled); do not edit ADR text or write an approval.
- `REQ-007`: Do not change which confirmed findings are fatal.
- `REQ-008`: Update the RAG consistency and startup validation documents for the typed results, and register the RAG consistency task mapping in the docs index.

## Implementation Target Files
**Freeze status**: Frozen (Step 8 Implementation Target Files Validation passed at 20261206; all rows `Verified`; overlap check with other Frozen Plans: no shared target row — the only tool finding (`docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, auditsql004 × ragrem001) does not involve this Plan).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/models.py` | Add the overall verification-state field and the all-row dimension mismatch count plus bounded sample fields to `RagConsistencyReport` | No overall state field exists today; the dimension field is a single-row boolean (`dimension_mismatch`) | REQ-003, REQ-004, AC-3 | `scripts/db/models.py:101-140` dataclass read in full this cycle | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/rag_consistency_queries.py` | Typed probe results replacing the `{}` fallback; all-row embedding-length check; schema-drift outcome separated from probe-failure outcome | `_safe_url_count_query` returns `{}` on any exception (`:53-59`); `_check_embedding_dimension` reads `LIMIT 1` (`:242-253`); `assert_matches` raises `RuntimeError` on drift (`:274`) | REQ-001, REQ-002, REQ-003, AC-1, AC-2 | `scripts/db/rag_consistency_queries.py` sections read this cycle; `scripts/shared/schema_fingerprint.py:388-399` `assert_matches` | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/db/rag_consistency.py` | Record each probe outcome (success/mismatch/unverified), derive the overall state, keep `is_consistent()` false on any unverified required probe, add structured findings for drift and untyped-probe failures | The three `*_unverified` builders exist but URL-count probes have no outcome; the guard `except sqlite3.Error` cannot catch the drift `RuntimeError`, so no report is produced | REQ-001, REQ-002, REQ-004, AC-1, AC-2, AC-3 | `scripts/db/rag_consistency.py:23-140` and `_CHECKS` entries at `:484-491` read this cycle | `tests/db/test_rag_consistency.py` | Verified |
| `scripts/agent/startup_validation.py` | One explicitly named policy point for the unverified-report severity decision (warning, continue, per approved ADR-004 item 7); startup output distinguishes unverified from consistent; keep category, safe diagnostic text, and stop event | Current `TimeoutError`/`Exception` handlers at `:277-297` add warnings; the decision is embedded in handler code rather than one named point | REQ-005, REQ-006, REQ-007, AC-4, AC-5 | `scripts/agent/startup_validation.py:69-89` severity routing and `:270-297` handlers read this cycle | `tests/agent/test_startup_validation.py` | Verified |
| `tests/db/test_rag_consistency.py` | Per-probe-outcome tests, malformed-vector-after-valid-first-row test, schema-drift test, overall-state tests; update the pinned `{}`-fallback tests | `test_missing_documents_table_returns_empty_mismatches` (`:148`) pins the empty-result-as-clean behavior that REQ-001 replaces | REQ-001, REQ-002, REQ-003, REQ-004, AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` defs at `:134`, `:148`, `:179`, `:1052`, `:1090` read this cycle | N/A: documentation or test row | Verified |
| `tests/agent/test_startup_validation.py` | Startup tests for each report state under the approved policy (timeout, probe failure, unverified → warning and continue; confirmed fatal findings remain fatal) | No test asserts the unverified-versus-consistent startup distinction as a policy-point behavior today | REQ-005, REQ-006, REQ-007, AC-4, AC-5 | `tests/agent/test_startup_validation.py` exists; `tests/agent/test_startup_severity_classification.py` pins the current classification and must stay green | N/A: documentation or test row | Verified |
| `tests/db/test_recovery_drill.py` | Update the pinned verification-block assertions and add the overall-state behavior for the recovery artifact | Line 474 pins `fk_unverified=True` behavior of the verification block that reads the report | REQ-004, REQ-008, AC-3 | `tests/db/test_recovery_drill.py:474`; `scripts/db/recovery_drill.py:116-121` verification block | N/A: documentation or test row | Verified |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Document the typed probe outcomes, the all-row dimension check, and the overall state | Documentation Impact from the issue; the doc currently describes probe failure as diagnostics | REQ-008, AC-6 | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` contains the consistency descriptions (grep this cycle) | N/A: documentation row | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Document the startup unverified-versus-consistent distinction and the named policy point | Documentation Impact from the issue; the doc currently describes the timeout/failure warning path | REQ-005, REQ-006, REQ-008, AC-6 | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` named via `docs/00_index.md` task row "Agent startup / verification / troubleshooting" (`:148`) | N/A: documentation row | Verified |
| `docs/00_index.md` | Add a "Document References by Task" row for the RAG consistency-check task scope | `grep -i consistency docs/00_index.md` returned zero matches while `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` exists | REQ-008, AC-6 | `docs/00_index.md` grep this cycle | N/A: documentation row | Verified |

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
  position, so the rows of the `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `assert_matches` semantics (`RuntimeError` on any deviation, names the first differing object); structured detection is added at the probe layer, not inside the shared checker | REQ-002 |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Approved Decision Group 2 item 7 and the 2026-12-04/2026-12-06 Approval Records that the named policy point must apply; MUST NOT be edited (issue Constraint) | REQ-006, AC-4 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `MCP-003` open item read together with `AAL-019` (resolved); no value changes here | REQ-006, UNK-01 |
| `scripts/db/recovery_drill.py` | Reads `check_rag_consistency` plus the three unverified flags plus `is_consistent`; additive fields keep it compatible | REQ-004, consumer scan |
| `scripts/db/recovery_verification.py` | `_rag_inconsistency_detail` lists entries in the order `check_rag_consistency` computes them; read to confirm the new outcome names do not break the pinned summary order | REQ-004, REQ-008 |
| `scripts/agent/services/rag_maintenance_service.py` | Post-ingestion consumer of `is_consistent` and `summarize_issues`; behavior follows the report without file change | REQ-004, consumer scan |
| `scripts/agent/startup_reporter.py` | Counts `rag_consistency` statuses from the pipeline; the warning/fatal status vocabulary is unchanged | REQ-005, consumer scan |
| `tests/agent/test_startup_severity_classification.py` | Pins the current severity classification cited by the ADR; must stay green | REQ-006, REQ-007 |

## Acceptance Criteria
- AC-1: A failed URL-count probe cannot produce a clean report, and a malformed vector after a valid first row is detected (REQ-001, REQ-003).
- AC-2: Schema drift yields a report with a structured finding, and `schema_mismatch` is distinguishable from `schema_unverified` (REQ-002).
- AC-3: The report distinguishes `verified`, `inconsistent`, `unavailable`, and `timed_out`, and `is_consistent()` is false whenever a required probe is unverified (REQ-004).
- AC-4: Startup behavior for a timeout or probe failure matches the approved ADR-004 decision (warning, startup continues, no function disabled) and the severity decision lives in one named policy point (REQ-005, REQ-006).
- AC-5: Confirmed fatal findings remain fatal; no confirmed severity classification changes (REQ-007).
- AC-6: The RAG consistency and startup validation documents describe the typed results, and `docs/00_index.md` carries the RAG consistency task mapping row (REQ-008).

## Tests
- Unit tests per probe outcome (success, mismatch, unverified) for the chunk, vector, and FTS URL-count probes (REQ-001, AC-1) in `tests/db/test_rag_consistency.py`.
- A malformed-vector-after-valid-first-row test proving the all-row dimension check reports a mismatch count and a bounded `chunk_id` sample (REQ-003, AC-1) in `tests/db/test_rag_consistency.py`.
- A schema-drift test producing the structured finding and distinguishing `schema_mismatch` from `schema_unverified` (REQ-002, AC-2) in `tests/db/test_rag_consistency.py`.
- Startup tests for each overall state under the approved policy: timeout → warning and continue, probe failure → warning and continue, verified → ok, inconsistent-with-fatal-finding → fatal (REQ-004, REQ-005, REQ-006, AC-3, AC-4, AC-5) in `tests/agent/test_startup_validation.py`.
- Recovery-drill verification-block test updated for the overall state (REQ-004, AC-3) in `tests/db/test_recovery_drill.py`.
- Changed-path gates and full-suite run per `rules/toolchain.md`; ADR checkers run only if ADR files are touched, which this Plan does not.

## Documentation Impact
Per `docs/00_index.md` "Document References by Task": the task "Agent startup / verification / troubleshooting" maps to `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (`:148`), which must document the startup unverified-versus-consistent distinction and the named policy point (REQ-005, REQ-006). The RAG consistency-check task has no task row yet, so the Plan adds one pointing at `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` (REQ-008, AC-6).

## Assumptions
- The issue's Background claim that `AAL-019` is still pending is stale at the evidence revision: the ADR Approval Record entries of 2026-12-04 and 2026-12-06 record the maintainer decision, so the approved behavior (warning, continue) is applied directly and no approval text is written by the implementer.
- The structured schema-drift detection is implemented at the probe layer (catching the `RuntimeError` that `assert_matches` raises), not by changing `scripts/shared/schema_fingerprint.py`.
- The overall-state field is additive with a default, so recovery and maintenance consumers that read the report stay source-compatible.
- `tests/db/test_rag_consistency.py:148`'s pin on the empty-mismatch fallback is a characterization of behavior REQ-001 replaces, so it is updated rather than preserved.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether a consistency timeout, probe failure, or unverified report must abort startup (the issue left it to the maintainer) | None remaining: the ADR-004 Approval Records of 2026-12-04 ("Was AAL-019") and 2026-12-06 record the decision — warnings, startup continues, no function disabled | Resolved by the Approval Record at the evidence revision; the named policy point implements that decision and MUST NOT be overridden | False |
| UNK-02 | Whether schema-fingerprint drift currently raises before a report is built (issue left it unreproduced) | None remaining: `assert_matches` raises `RuntimeError` (`scripts/shared/schema_fingerprint.py:388-399`), the probe guard catches only `sqlite3.Error` (`scripts/db/rag_consistency.py:105-108`), so no report exists on drift | Resolved by source reading this cycle; REQ-002 closes the gap by producing a structured finding instead | False |
| UNK-03 | `MCP-003` remains open (`failure_category` wording); no startup behavior depends on it | Maintainer statement on whether the registry field follows ADR-004 item 7 | Maintainer decision recorded in the registry; out of this Plan's scope, recorded here per the issue's Dependency | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/models.py` | Modify | Dataclass read by recovery, maintenance, and startup consumers; additive with defaults | 3 | High (95% single author) | not applicable (rsynced) |
| `scripts/db/rag_consistency_queries.py` | Modify | Single consumer (`scripts/db/rag_consistency.py`) | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/rag_consistency.py` | Modify | Consumers: `scripts/db/recovery_drill.py`, `scripts/db/recovery_verification.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/agent/startup_validation.py`, `scripts/agent/commands/cmd_session.py` | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_validation.py` | Modify | Startup path and the ADR-cited severity-classification tests | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_rag_consistency.py` | Modify | Test-only | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_validation.py` | Modify | Test-only | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Test-only | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | Modify | Docs consistency gates | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Docs consistency gates | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Docs index consistency checks | 3 | High (100% single author) | not applicable (rsynced) |

## Design
Path B classification: the report is a shared data shape consumed by recovery, health, maintenance, command, and startup paths, and the change touches the ADR-governed severity classification, so full inspection was performed.

Design decisions (Path B, `skills/python-design/SKILL.md` narrow application):
- **D1 — Typed probe outcome**: probes return a closed outcome set (success/mismatch/unverified) instead of empty results; the `{}` fallback is replaced by an unverified outcome recorded per probe. Alternative considered: keep `{}` and add a separate error list (rejected — an empty result still reads as clean in `is_consistent()`).
- **D2 — Overall state**: an `overall_state` field with the closed vocabulary `verified` / `inconsistent` / `unavailable` / `timed_out`, derived from probe outcomes; `is_consistent()` keeps its single-source rule (`_CHECKS`) and treats unverified as unclean (already true for the three existing probes; extended to the URL-count probes). Field is additive with a default so recovery and maintenance consumers stay compatible.
- **D3 — Policy point**: one named constant or function in `scripts/agent/startup_validation.py` decides the unverified-report startup severity (warning, continue, per the approved ADR-004 item 7 as amended); the handlers call it. Changing the ADR decision later touches exactly one place. The severity of confirmed findings is unchanged (REQ-007).
- **D4 — Drift handling**: the schema probe catches the `RuntimeError` raised by `shared.schema_fingerprint.assert_matches` and records `schema_mismatch` as a structured finding; probe-level inability to run stays `schema_unverified`. `scripts/shared/schema_fingerprint.py` is not modified (shared-is-leaf contract; no consumer of it changes).
- **D5 — All-row dimension check**: one SQL statement counts mismatching rows and samples bounded `chunk_id` values, matching the existing bounded-sample pattern (`affected_chunk_ids`, up to 10 each).

Consumer scan results (`tools/scan_change_consumers.py`):
- `RagConsistencyReport`: candidates in `scripts/db/recovery_drill.py`, `scripts/db/recovery_verification.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/agent/commands/cmd_session.py` (reference rows, additive-field compatible), `scripts/db/__init__.py` re-export (`not affected: no re-export change`), plus ADR-cited tests (`tests/agent/test_startup_validation.py`, `tests/agent/services/test_rag_index_integrity.py`, `tests/db/test_db_recovery.py`, `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`) — `not affected: behavior preserved for clean reports`; the pinned-fallback tests in `tests/db/test_rag_consistency.py` are target rows.
- `is_consistent`: candidates as above plus `tests/agent/commands/test_agent_cmd_session.py` — `not affected: clean-report behavior unchanged`; unverified-unclean is the requirement, covered by test target rows.

Predictable fallout check:
- Module size: all Python targets are far below the 32768 B gate (`scripts/db/models.py` 7268 B, `scripts/db/rag_consistency_queries.py` 10754 B, `scripts/db/rag_consistency.py` 19567 B, `scripts/agent/startup_validation.py` 12736 B) — `not affected: no split row`.
- Skill size: no covered instruction file gains text — `not affected`.
- Pinned counts: `tests/db/test_rag_consistency.py:148` (empty-mappings pin) and `tests/db/test_recovery_drill.py:474` (unverified-flag pin) are target rows; ADR-cited severity-classification tests must stay green (reference row).
- Tool inventory / generated blocks: `not affected`.

## Implementation steps
1. **Phase 1: Report data model**
   - [ ] Add the overall verification-state field and the all-row dimension mismatch count plus bounded sample fields (REQ-003, REQ-004; `scripts/db/models.py`)
2. **Phase 2: Typed probe results**
   - [ ] Replace the `{}` fallback with typed outcomes; all-row embedding-length check; structured drift outcome separating `schema_mismatch` from `schema_unverified` (REQ-001, REQ-002, REQ-003; `scripts/db/rag_consistency_queries.py`)
3. **Phase 3: Outcome recording, overall state, and the startup policy point**
   - [ ] Record probe outcomes and derive the overall state; keep `is_consistent()` false on any unverified required probe (REQ-001, REQ-004; `scripts/db/rag_consistency.py`)
   - [ ] Isolate the unverified-report severity decision into one named policy point applying the approved warning behavior; keep category, safe diagnostic text, and stop event (REQ-005, REQ-006, REQ-007; `scripts/agent/startup_validation.py`)
4. **Phase 4: Tests**
   - [ ] Per-outcome tests, malformed-vector-after-first-row test, schema-drift test, overall-state tests; update the pinned fallback tests (REQ-001, REQ-002, REQ-003, REQ-004; `tests/db/test_rag_consistency.py`)
   - [ ] Startup tests for each state under the approved policy (REQ-005, REQ-006; `tests/agent/test_startup_validation.py`)
   - [ ] Update the pinned verification-block assertions for the overall state (REQ-004; `tests/db/test_recovery_drill.py`)
5. **Phase 5: Documentation, deployment verification, and gates**
   - [ ] Update the RAG consistency document for the typed results (REQ-008; `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`)
   - [ ] Update the startup and health document for the unverified-versus-consistent distinction and the policy point (REQ-005, REQ-008; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`)
   - [ ] Add the RAG consistency task mapping row (REQ-008; `docs/00_index.md`)
   - [ ] Run the full validation sequence per `rules/toolchain.md` for every changed path; deployment check: `deploy.sh` copies scripts to `/opt/llm/scripts/` with no entry or service change, and ADR checkers run only if ADR files are touched, which they are not (REQ-006)

### Release units
**Unit**: typed probe results with their characterization tests | **Phases**: 2, 3, 4 | **Reason**: replacing the `{}` fallback and extending `is_consistent()` breaks the tests that pin the empty-result-as-clean behavior (`tests/db/test_rag_consistency.py:148`) and the verification-block pin (`tests/db/test_recovery_drill.py:474`) until the Phase 4 updates land.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py` | Unit, per probe outcome and drift case | `uv run pytest tests/db/test_rag_consistency.py` | Pass |
| `scripts/agent/startup_validation.py` | Unit, startup tests per state | `uv run pytest tests/agent/test_startup_validation.py tests/agent/test_startup_severity_classification.py` | Pass; severity classification tests stay green |
| `scripts/db/models.py` | Unit via report tests | `uv run pytest tests/db/test_rag_consistency.py tests/db/test_recovery_drill.py` | Pass |
| ADR files | Not touched; checkers run only on touch | `uv run python tools/check_needs_confirmation_inventory.py` and the ADR gates in the full sequence | Pass |
| `docs/*.md` rows | Docs consistency gates | `uv run python tools/run_validation_gates.py` (docs checkers) | Pass |
| Whole suite + gates | Full sequence | `uv run python tools/run_validation_gates.py` (full mode) | Pass; diff-cover ≥ 90% on changed lines |

Coverage baseline (single full-suite run recorded once for this batch, per `rules/ai-execution.md` Tool Usage idempotency): whole `scripts/` total 96%; this cycle's Python targets — `scripts/db/models.py` 100%, `scripts/db/rag_consistency.py` 100%, `scripts/db/rag_consistency_queries.py` 97% (miss lines 118, 273), `scripts/agent/startup_validation.py` 97% (miss lines 64-65, 209). The run reported 17651 passed, 4 skipped, 1 failed; the failure (`tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry`, `/memory` not registered) is pre-existing and unrelated to this Plan's scope. The Plan MUST raise coverage of changed lines to the `rules/toolchain.md` section 7 threshold of 90%.

## Risks
- **Risk**: The issue's premise that `AAL-019` is pending approval is stale; implementing its preferred "abort startup" reading would contradict the approved ADR-004 decision → **Mitigation**: implement the recorded decision (warning, continue) through the named policy point; an implementer MUST NOT write an approval; if the maintainer changes the decision, the policy point is the single place to change.
- **Risk**: The all-row dimension check adds one full-table scan per consistency run; consistency runs are already read-only and timeout-bounded → **Mitigation**: single SQL statement with bounded sample rows, following the existing probe pattern; the startup timeout path is preserved as a policy point input.
- **Risk**: Additive dataclass fields may change the recovery artifact summary order that `scripts/db/recovery_verification.py` pins in tests → **Mitigation**: the entry order is preserved by appending new names after the existing probe-class entries; the pinned test row is a target row.
- **Risk**: `MCP-003` wording could later contradict the policy point's classification vocabulary → **Mitigation**: the policy point names only behavior (warning/continue), not `failure_category`; the open item is tracked in Unknowns.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Report data model | Completed | — | 20261208-232818 | `scripts/db/models.py` |
| 2 | Phase 2: Typed probe results | Completed | — | 20261208-232818 | `scripts/db/rag_consistency_queries.py` |
| 3 | Phase 3: Outcome recording, overall state, and the startup policy point | Completed | — | 20261208-232818 | rows 3-4 |
| 4 | Phase 4: Tests | Completed | — | 20261208-232818 | rows 5-7 |
| 5 | Phase 5: Documentation, deployment verification, and gates | Completed | — | 20261208-232818 | rows 8-10 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-152819_01_scripts_db_models.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-152819_02_scripts_db_rag_consistency_queries.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-152819_03_scripts_db_rag_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-152819_04_scripts_agent_startup_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-152819_05_tests_db_test_rag_consistency.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-152819_07_tests_db_test_recovery_drill.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261208-152819_08_docs_21_rag_rag_05_07-rag-index-consistency-checks.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-152819_09_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-152819_10_docs_00_index.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261125-093148_ragrem003_rag-consistency-structured-probes.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261206-200022
- **Evidence revision**: 1ed1c4723595dd556f60a995be265aceac17f3b9
- **Related target files**: `scripts/db/models.py`, `scripts/db/rag_consistency_queries.py`, `scripts/db/rag_consistency.py`, `scripts/agent/startup_validation.py`, `tests/db/test_rag_consistency.py`, `tests/agent/test_startup_validation.py`, `tests/db/test_recovery_drill.py`, `docs/21_rag/rag_05_07-rag-index-consistency-checks.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/00_index.md` — the full list of `File Path` values from `Implementation Target Files` above, once `Frozen`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Requirements (all stored rows); repository evidence: `_check_embedding_dimension` reads `LIMIT 1` (`scripts/db/rag_consistency_queries.py:242-253`) | `scripts/db/models.py` | 1 | AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-004 | Requirements (overall verification state); repository evidence: the report has no overall-state field (`scripts/db/models.py:101-140`) | `scripts/db/models.py` | 1 | AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-001 | Requirements (typed probe results); repository evidence: `_safe_url_count_query` returns `{}` on any exception (`scripts/db/rag_consistency_queries.py:53-59`) | `scripts/db/rag_consistency_queries.py` | 2 | AC-1, AC-2 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-002 | Requirements (structured schema-drift finding); repository evidence: `assert_matches` raises `RuntimeError` (`scripts/shared/schema_fingerprint.py:388-399`), the probe guard catches only `sqlite3.Error` (`scripts/db/rag_consistency.py:105-108`) | `scripts/db/rag_consistency_queries.py` | 2 | AC-1, AC-2 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-003 | Requirements (all-row check with bounded sample) | `scripts/db/rag_consistency_queries.py` | 2 | AC-1, AC-2 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-001 | Requirements (outcome recording per probe) | `scripts/db/rag_consistency.py` | 3 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-002 | Requirements (drift outcome separated from probe-failure outcome); existing `schema_unverified` finding builder | `scripts/db/rag_consistency.py` | 3 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-004 | Requirements (overall state derived from probe outcomes; `is_consistent()` false on unverified) | `scripts/db/rag_consistency.py` | 3 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-005 | Constraints (category, safe diagnostic text, stop event) + startup output distinguishes unverified from consistent | `scripts/agent/startup_validation.py` | 3 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-006 | Implementation Intent + Background; the decision is embedded in the `TimeoutError`/`Exception` handlers at `scripts/agent/startup_validation.py:277-297` rather than one named point | `scripts/agent/startup_validation.py` | 3 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-007 | Constraints (do not change which confirmed findings are fatal); pinned by `tests/agent/test_startup_severity_classification.py` | `scripts/agent/startup_validation.py` | 3 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-001 | Testing Expectations (per probe outcome); `tests/db/test_rag_consistency.py:148` pins the `{}` fallback the requirement replaces | `tests/db/test_rag_consistency.py` | 4 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-002 | Testing Expectations (schema-drift test) | `tests/db/test_rag_consistency.py` | 4 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-003 | Testing Expectations (malformed-vector-after-valid-first-row test) | `tests/db/test_rag_consistency.py` | 4 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-004 | Testing Expectations (overall-state tests) | `tests/db/test_rag_consistency.py` | 4 | AC-1, AC-2, AC-3 | `tests/db/test_rag_consistency.py` | Explicit in issue |
| REQ-005 | Testing Expectations (startup tests per state) | `tests/agent/test_startup_validation.py` | 4 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-006 | Testing Expectations (startup tests under the approved policy) | `tests/agent/test_startup_validation.py` | 4 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-007 | Testing Expectations (fatal findings remain fatal) | `tests/agent/test_startup_validation.py` | 4 | AC-4, AC-5 | `tests/agent/test_startup_validation.py` | Explicit in issue |
| REQ-004 | Testing Expectations; `tests/db/test_recovery_drill.py:474` pins the verification-block behavior | `tests/db/test_recovery_drill.py` | 4 | AC-3 | `tests/db/test_recovery_drill.py` | Explicit in issue |
| REQ-008 | Documentation Impact (recovery artifact reads the overall state) | `tests/db/test_recovery_drill.py` | 4 | AC-3 | `tests/db/test_recovery_drill.py` | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` | 5 | AC-6 | N/A: documentation row | Explicit in issue |
| REQ-005 | Documentation Impact (startup unverified-versus-consistent distinction) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 5 | AC-6 | N/A: documentation row | Explicit in issue |
| REQ-006 | Documentation Impact (named policy point) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 5 | AC-6 | N/A: documentation row | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 5 | AC-6 | N/A: documentation row | Explicit in issue |
| REQ-008 | Repository evidence: `grep -i consistency docs/00_index.md` returned zero matches while `docs/21_rag/rag_05_07-rag-index-consistency-checks.md` exists; mapping row added | `docs/00_index.md` | 5 | AC-6 | N/A: documentation row | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-152819 -->
