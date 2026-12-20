## Goal
- Make the code, `config/ingester.toml` and the database documentation say the same thing about the RAG capacity refusal: it is an entry-point contract that honors a supplied tracker, and the deployed ingester entry point supplies none, so the refusal is dormant; pin that state with an entry-point test.

## Priority
Medium

## Scope
- **In-Scope** (Option B of the Issue, recommendation taken in UNK-01):
  - `scripts/rag/ingestion/ingester.py`: docstring statements on `ingest_all`, `ingest_url_group` and `_capacity_refuses_write` that the deployed entry point (`main()`) supplies no tracker, that `ingest_all` therefore never refuses in a deployed run, and why `_process_url_groups` does not forward a tracker (the batch entry is the gate). No code behavior changes.
  - `config/ingester.toml`: reword the owner comment (comments only; no key, no value).
  - `docs/41_db/db_08_active_databases.md` and `docs/21_rag/rag_05_01-configuration-reference.md`: state the dormant state and its two conditions.
  - A new test, `tests/rag/ingestion/test_ingester_entry_capacity.py`, that pins the entry-point state.
- **Out-of-Scope**: wiring the guard into the deployed run (Option A needs `scripts/db/` and `scripts/shared/` changes and the unapproved numeric thresholds, so it needs explicit user approval and a separate decision, and is not done here); any threshold value or code default (SHARED-006 and NC-006 to NC-010 stay with the repository owner); `scripts/shared/capacity_metrics.py` semantics; `IngestionFailureReason` members; the refusal reporting shape; the read-side RAG health body; the crawler copy of the keys; the governance register entries (`docs/00_governance/governance_03_issue-and-uncertainty-management.md` is the owner's file, read as reference).
- **Dependencies**: none; independent of the other ingestion Plans except that ingestrev001, 003, 004 and 005 edit other parts of `ingester.py` (docstrings here, different statements there). Related precedent: the closed Issue that fixed a write-tool retry guard whose controlling value was never supplied in production.

## Background
`RagIngester` implements the REQ-005 refusal in `scripts/rag/ingestion/ingester.py`: `_capacity_refuses_write(operation, capacity)` returns `False` for a `None` tracker or a non-critical level; `ingest_all(..., capacity=None)` refuses the whole batch before opening a connection; `ingest_url_group(..., capacity=None)` refuses one group as `STORAGE_FAILED`. `config/ingester.toml` declares itself the RAG capacity owner file.

Re-verified at the evidence revision (the three conditions of the Issue):
- No tracker in `main()`: `ingester.ingest_all(args.force)` passes no `capacity`; `main()` is the only production caller of `ingest_all`.
- `_process_url_groups` calls `self.ingest_url_group(doc_mgr, db, doc_store, url, paths, force)` with no `capacity`, so the per-group guard also always sees `None`; no other production caller of `ingest_url_group` exists.
- No production measurement point: `CapacityCollector(` is instantiated only by tests (`tests/integration/test_capacity_policy_invariant.py`, `tests/db/test_db_maintenance.py`); `RevalidationTracker(` is constructed in production only by `scripts/audit_store/writer_server.py` and as `CapacityCollector`'s default in `scripts/db/maintenance.py`.
- Every capacity threshold key in `config/ingester.toml` is commented out; `scripts/rag/config_resolution.py` resolves an unsupplied capacity key to `None`, which assigns no level.

Step 2 corrections and additions to the Issue's wording:
- Line numbers in `ingester.py` drifted (the guard at `:198-217`, `ingest_all` at `:224-247`, `main()` at `:614-638` in the Issue; `main()` now ends near `:640`).
- The register entry SHARED-006 in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` already records "With no configured pair a store reports no level, so the invariant cannot fire in production". It names one dormancy condition (no thresholds). The Issue's evidence shows a second, independent one: even with approved thresholds, the ingester builds no tracker and no process records a level for `rag`, so approving the thresholds alone would not activate the refusal. The documentation written by this Plan states both conditions; this is the main finding of the verification.
- The ingester's `main()` is exercised only for its exit code: `tests/rag/ingestion/test_ingestion_summary.py` runs it through the `_main_exit_code` helper (`:67-75`, `RagIngester` replaced by a `MagicMock`, `sys.argv` patched) at `:320`, `:335`, `:353`, `:377`; no test asserts the arguments `main()` passes to `ingest_all`, so the Issue's "an assertion that does not exist in any form" (the tracker absence) is confirmed (corrected 20261218: the earlier "no test calls `main()`" claim was inaccurate).
- `tests/rag/test_config_resolution.py` parses the capacity key names from the comment block of each TOML (`_capacity_keys_of`, one comma-separated token per key); the comment rewording must not add or remove a key-name token, and must keep the `#   key, key` lines.
- `config/crawler.toml` carries a comment that its values must equal the owner file and that write admission is decided by the owner; it needs no edit.
- `docs/41_db/db_08_active_databases.md` states "critical refuses the ingestion write at the batch entry" followed by "This store has no capacity reporting path in the code today"; the first sentence reads as unconditional behavior.
- `tests/integration/test_capacity_policy_invariant.py` builds its own collector and tracker, so INV-23's green run proves the guard honors a handed level, not that the deployed run hands one.

## Problem
- The code, the owner configuration file and the DB documentation describe an operational guarantee (a write refused at critical) that no deployed run can reach: no tracker is passed, no level is recorded for `rag`, and no threshold is configured.
- The two kinds of dormancy are not separable by a reader: approving the numeric thresholds looks sufficient to activate the guard, but the deployed entry point would still pass no tracker.
- No test pins whether the deployed entry point passes a tracker; the capacity invariant suite proves only the guard's reaction to a supplied level.

## Reason for Change
- A dormant guard is invisible: a later operator or incident review can reasonably believe `rag.sqlite` writes stop at critical.
- The owner file is where an operator configures capacity; uncommenting a key there changes nothing for this process.
- `docs/41_db/db_08_active_databases.md` states the refusal as behavior of this store.

## Implementation Intent
Choose Option B and make it explicit, because Option A is outside what can be implemented without explicit user approval (it needs `scripts/db/` and `scripts/shared/` changes and values the owner has not confirmed), and the platform's recorded position (SHARED-006) is that the numeric thresholds are unconfirmed and the policy is report-only meanwhile (UNK-01, recommendation taken; the choice of Option A for later stays open and is the owner's). State in the docstrings, the owner comment and the two docs that the refusal is conditional on a tracker the deployed entry point does not pass and on thresholds that are not configured, and add one test at the entry point that fails if either `main()` starts passing a tracker without this Plan's statements being revisited. Keep the guard, its refusal shape and its tests intact so the later wiring decision costs only the wiring.

## Requirements
- `REQ-001`: The `ingest_all`, `ingest_url_group` and `_capacity_refuses_write` docstrings in `scripts/rag/ingestion/ingester.py` state that the deployed entry point `main()` supplies no tracker, so the refusal does not fire in a deployed run, and that `_process_url_groups` forwards no tracker because the batch entry in `ingest_all` is the gate; no executable statement changes.
- `REQ-002`: The owner comment of `config/ingester.toml` states that the refusal is conditional: it needs a revalidation tracker that the deployed ingester does not construct and capacity thresholds that are not configured; the `#   key, key` listing lines and every key and value stay as they are (the config-resolution test reads those tokens).
- `REQ-003`: `docs/41_db/db_08_active_databases.md` describes the `rag` capacity behavior as conditional on both a tracker and configured thresholds, and says the deployed ingester supplies no tracker today; `docs/21_rag/rag_05_01-configuration-reference.md` states that the ingester's capacity keys are read by no code path of the ingester process until the wiring decision is made. The existing statements of the policy owner and of the copies stay.
- `REQ-004`: `tests/rag/ingestion/test_ingester_entry_capacity.py` pins the entry-point state: with `RagIngester` replaced by a spy and `argv` patched, `main()` calls `ingest_all` once with no `capacity` argument (neither positional nor keyword) and returns the summary's exit code; a second test asserts that `RagIngester._process_url_groups` calls `ingest_url_group` without a `capacity` argument for a one-group run.
- `REQ-005`: Behavior and reporting are unchanged: the refusal tests in `tests/rag/ingestion/test_rag_ingester.py` and `tests/rag/ingestion/test_ingestion_summary.py` and the invariant case in `tests/integration/test_capacity_policy_invariant.py` pass unmodified; `IngestionFailureReason` has no new member.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | Docstring statements only: the deployed entry point supplies no tracker; the batch entry is the gate | REQ-001, REQ-005; AC-1, AC-4 | Verified: `ingest_all(args.force)` in `main()` passes no `capacity`; `_process_url_groups` calls `ingest_url_group` without it; the guard returns `False` for `None`; file is 26691 B (the docstring additions are short; headroom 6077 B) (checked in Step 3) | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/integration/test_capacity_policy_invariant.py` | Verified |
| `config/ingester.toml` | Modify | Owner comment wording only | REQ-002; AC-2 | Verified: lines 8-9 carry the owner sentence; every key is commented out; `tests/rag/test_config_resolution.py` `_capacity_keys_of` reads comma-separated key tokens from comment lines (checked in Step 3) | `tests/rag/test_config_resolution.py` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify | `rag` capacity behavior stated as conditional; two dormancy conditions | REQ-003; AC-3 | Verified: the capacity behavior bullet states the refusal and, in a following sentence, that no reporting path exists (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | State that the ingester capacity keys have no reader in the ingester process | REQ-003; AC-3 | Verified: the configuration reference lists the ingester keys and the copies and does not state who reads the capacity keys (checked in Step 3) | N/A (doc confirmation) | Verified |
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | New | Entry-point tests: `main()` passes no tracker; `_process_url_groups` forwards none | REQ-004; AC-5 | Verified 20261218: `test_ingestion_summary.py` exercises `main()` for exit codes only via `_main_exit_code` (`:67-75`); no test asserts the `capacity` argument of the `ingest_all` call; the directory is a unit-test area | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/integration/test_capacity_policy_invariant.py` | INV-23 proof shape; builds its own collector and tracker; must stay green and must not be weakened | REQ-005 |
| `scripts/db/maintenance.py` | `CapacityCollector` (instantiated only by tests); Option A territory, not edited | REQ-001 |
| `scripts/db/config.py` | `build_capacity_thresholds`; Option A territory, not edited | REQ-001 |
| `scripts/rag/config_resolution.py` | An unsupplied capacity key resolves to `None` (no level) | REQ-002 |
| `scripts/shared/capacity_metrics.py` | `RevalidationTracker.level` returns a level only after `record`; semantics must not change | REQ-001 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | SHARED-006 records the unconfirmed thresholds; the owner's file, not edited | REQ-003 |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | ADR-008 INV-23 and DD-26 define the policy this Plan describes | REQ-003 |
| `config/crawler.toml` | Carries the copy and the statement that write admission is decided by the owner; needs no edit | REQ-002 |
| `tests/rag/ingestion/test_rag_ingester.py` | Refusal assertions that must stay intact | REQ-005 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): the three docstrings state the deployed entry point supplies no tracker; `rg -n "capacity=" scripts/rag` shows no production call site that passes a tracker and the docstrings that say so.
- `AC-2` (REQ-002): the owner comment states both conditions; `uv run pytest tests/rag/test_config_resolution.py -q` passes (the declared capacity key set of `config/ingester.toml` is unchanged).
- `AC-3` (REQ-003): the two docs read back as conditional and intent-level; `uv run python tools/run_validation_gates.py` passes.
- `AC-4` (REQ-005): no executable line of `ingester.py` changes (`git diff` shows docstring lines only); the existing refusal and invariant tests pass unmodified.
- `AC-5` (REQ-004): the new tests pass; deleting the `capacity is None` short-circuit in `_capacity_refuses_write` fails at least one existing test that calls `ingest_all()` with no tracker (recorded; the entry-point test itself would not detect it because it spies on the ingester); making `main()` pass a tracker fails the new entry-point test.
- `AC-6` (all): `uv run pytest tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` green; `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `diff-cover --fail-under=90`.

## Tests
- `REQ-004`: `test_main_passes_no_capacity_tracker_to_ingest_all` — patch `sys.argv`, replace `rag.ingestion.ingester.RagIngester` with a spy whose `ingest_all` returns a summary double with `exit_code()` of 0; assert `ingest_all` was called once, `capacity` is absent from the call arguments, `close()` was called, and `main()` returns 0. `test_process_url_groups_forwards_no_capacity` — run `_process_url_groups` over one group with `ingest_url_group` spied and assert the call carries no `capacity` argument.
- `REQ-005`: the existing refusal assertions (`test_rag_ingester.py`, `test_ingestion_summary.py`) and INV-23 stay green and unmodified.
- Mutation checks recorded as evidence: (1) make `main()` pass a tracker object to `ingest_all` — the entry-point test must fail (the assertion is `kwargs.get("capacity") is None` and `len(args) == 1`, so passing `capacity=None` explicitly is accepted as the same state); (2) delete the `capacity is None` short-circuit in `_capacity_refuses_write` — existing tests that call `ingest_all()` with no tracker must fail.
- Coverage: the new test module is measured with the ingester; `diff-cover` applies to the Python change (docstrings only).

## Documentation Impact
- `docs/41_db/db_08_active_databases.md` (REQ-003): the `rag` capacity behavior states the refusal is conditional on a tracker and configured thresholds, and that the deployed ingester supplies no tracker today.
- `docs/21_rag/rag_05_01-configuration-reference.md` (REQ-003): the ingester's capacity keys have no reader in the ingester process until the wiring decision is made; the code defaults are unchanged.
- `docs/21_rag/rag_05_02-execution-guide.md`: no change (`main()` gains no capacity step).
- No governance register edit: SHARED-006 already carries the threshold half; the second condition (no tracker) is recorded in these two docs and reported to the owner for the register.
- Intent-level wording; no line numbers; no new files.

## Assumptions
- Option B is correct for now because the numeric thresholds are unconfirmed by the owner (SHARED-006); the platform position is report-only until they are approved. Option A is the owner's decision; the Plan leaves the guard intact so the wiring costs only the wiring.
- Only `config/ingester.toml` comments change; no key, no value, and no key token (the config-resolution test reads key tokens from comments).
- A `config/` file changes, so the deployment hand-off applies; the comment-only change has no runtime effect and the hand-off is recorded in the steps.
- Step 8b overlap judgments: ingestrev001, 003, 004 and 005 Plans also edit `scripts/rag/ingestion/ingester.py`; this Plan changes only docstrings of three methods those Plans do not touch (`ingest_all` is touched by ingestrev001 for the cache lifetime: compatible, the docstring sentences are independent of the cache statements and the second implementer merges the docstring text); `docs/21_rag/rag_05_01-configuration-reference.md` is also a target of ingestrev005 (a different sentence): compatible.
- `scripts/`, `tests/`, `docs/` and `config/` are rsynced by `deploy/deploy.sh`; the deployed ingester reads `config/ingester.toml` at start, comments change nothing.
- Re-verification 20261218: `check_evidence_freshness.py` reports 17 unchanged / 8 changed; the 8 changed files are crawler test modules (`test_crawl_persister_lang.py` through `test_robots.py`, drift from the crawler review batch) and are reference-only — every target file is unchanged. Anchors re-checked live: `_capacity_refuses_write` `:199-217` (guard call in `ingest_all` at `:248`), `ingest_all` `:224`, `ingest_url_group` `:297` (guard `:320`), `_process_url_groups` `:588` (the capacity-free `ingest_url_group` call at `:604`), `main()` `:615-640` (the `ingest_all(args.force)` call at `:635`, `close()` in `finally`); the TOML owner sentence sits at `config/ingester.toml:9-10` (recorded as `:8-9` at the evidence revision); `tests/rag/test_config_resolution.py` `_capacity_keys_of` at `:523` scans every comment line, so a reworded comment may name capacity keys freely but must keep the `#   key, key` declaration lines (the declared set must stay equal to `CAPACITY_FIELDS`); `docs/21_rag/rag_05_01-configuration-reference.md` states no capacity-key fact at all in the `config/ingester.toml` section (the row's "lists the ingester keys and the copies" is corrected: it lists the operational keys at `:55` and names no copies — the new sentence adds the capacity-key fact, it does not amend an existing one); `docs/41_db/db_08_active_databases.md:47` carries the refusal bullet verified in the Issue.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is the RAG capacity policy intended to gate the deployed ingestion run now, or intentionally dormant until the thresholds are approved? | Not answerable from the source or the DB docs, which state both the refusal rule and the absence of a reporting path | Recommendation recorded and taken: dormant (Option B). It stays inside `scripts/rag/` and docs, needs no approval for `scripts/db/` or `scripts/shared/`, and matches SHARED-006's recorded state; Option A is left as the owner's decision with its approval requirement | False |
| UNK-02 | Which process is meant to measure `rag.sqlite`: the ingester itself, `db.maintenance` as a scheduled job, or the read-side server? | `CapacityCollector` has no production instantiation | Not decided here; recorded in the docs as open together with the threshold decision. Owner decision, needed only for Option A | False |
| UNK-03 | Is `ingest_url_group`'s `capacity` parameter meant for an external caller or redundant once `ingest_all` gates the batch? | The only production caller (`_process_url_groups`) passes none; tests pass a tracker | Recommendation recorded and taken: keep it as part of the documented REQ-005 entry contract (deleting it is a behavior change outside this Plan) and state in its docstring that `ingest_all` is the batch gate | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/ingester.py` | Modify | Low: docstrings only | 4 | High (98% single author) | not applicable (rsynced) |
| `config/ingester.toml` | Modify | Low: comments only | 1 | High (100% single author) | existing cp line at deploy/deploy.sh:175; no change needed |
| `docs/41_db/db_08_active_databases.md` | Modify | Low: prose | 19 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low: prose | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | Create | Low: new test file | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
- Path B: five target rows across a source docstring set, a config comment, two docs and a new test; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: unchanged (no import added); the new test imports `rag.ingestion.ingester` only.
- Consumer scan: `ingest_all` has one production caller (`main()`); `ingest_url_group` one (`_process_url_groups`); `_capacity_refuses_write` is private to the class; the capacity keys of `ingester.toml` are read by `tests/rag/test_config_resolution.py` and the config validator for equality of copies, not by the ingester process.
- Data ownership: the tracker's owner would be the process that wires it (Option A); until then no production code owns a `rag` level.
- Operational dependency inspection: `config/ingester.toml` is read by the ingester at start and by validators; a comment edit changes neither.
- Predictable fallout checks: `ingester.py` stays far under the size gate with three docstring additions; no executable change so `radon`/`vulture` baselines are unchanged; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none.

## Implementation steps
1. **Phase 1: Pin the entry-point state**
   - [ ] Add `tests/rag/ingestion/test_ingester_entry_capacity.py` with the two tests and run them green against the current code; run mutation (1) and record that it fails (REQ-004).
2. **Phase 2: State the dormant contract in code and configuration**
   - [ ] Add the docstring statements in `scripts/rag/ingestion/ingester.py` and reword the owner comment in `config/ingester.toml`; confirm `git diff` shows no executable line changed and run `uv run pytest tests/rag/test_config_resolution.py tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` (REQ-001, REQ-002, REQ-005).
3. **Phase 3: Documentation**
   - [ ] Update `docs/41_db/db_08_active_databases.md` and `docs/21_rag/rag_05_01-configuration-reference.md`; run the docs gates (REQ-003).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run the impact set, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, mutation check (2) and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-6).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/`, `config/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); the config change is comment-only, so no service restart is needed for correctness (REQ-002).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/rag/ingestion/test_ingester_entry_capacity.py` | Unit with spies | `uv run pytest tests/rag/ingestion/test_ingester_entry_capacity.py -q` | Green; fails when `main()` passes a tracker |
| `config/ingester.toml` | Config-resolution tests | `uv run pytest tests/rag/test_config_resolution.py -q` | Green; capacity key set unchanged |
| Refusal behavior | Existing guard and invariant tests | `uv run pytest tests/rag/ingestion tests/integration/test_capacity_policy_invariant.py -q` | Green, unmodified |
| Executable-line check | Diff readback | `git diff -U0 scripts/rag/ingestion/ingester.py` | Docstring lines only |
| Whole change | Type, lint, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the documentation now says the guard is dormant, which an operator might read as a defect → **Mitigation**: the wording states it is deliberate until the owner confirms thresholds and chooses the wiring, and points to the register entry.
- **Risk**: the comment edit breaks the config-resolution key-token parser → **Mitigation**: no key-token line is touched; the test runs in Phase 2.
- **Risk**: the entry-point test is coupled to `main()`'s call shape → **Mitigation**: it asserts the absence of a tracker value, not the exact call syntax, and is the intended tripwire for the future wiring decision.
- **Risk**: ingestrev001 edits `ingest_all` concurrently → **Mitigation**: docstring-only edit; recorded as compatible.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin the entry-point state | Completed | — | 20261218-182923 |  |
| 2 | State the dormant contract in code and configuration | Completed | — | 20261218-182923 |  |
| 3 | Documentation | Completed | — | 20261218-182923 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-113112_01_scripts_rag_ingestion_ingester.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-113112_02_config_ingester.toml.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-113112_03_docs_41_db_db_08_active_databases.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-113112_04_docs_21_rag_rag_05_01-configuration-reference.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-113112_05_tests_rag_ingestion_test_ingester_entry_capacity.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215050_ingestrev006_capacity-guard-inactive-production.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-180311
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/ingester.py`, `config/ingester.toml`, `docs/41_db/db_08_active_databases.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `tests/rag/ingestion/test_ingester_entry_capacity.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (docstrings state reachability); confirmed: main() passes no capacity | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-4 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/integration/test_capacity_policy_invariant.py` | Confirmed by repository evidence |
| REQ-005 | Constraints (refusal shape and INV-23 unchanged) | `scripts/rag/ingestion/ingester.py` | 2 | AC-1, AC-4 | `tests/rag/ingestion/test_rag_ingester.py`, `tests/rag/ingestion/test_ingestion_summary.py`, `tests/integration/test_capacity_policy_invariant.py` | Explicit in issue |
| REQ-002 | Required Changes Option B (reword the owner comment); confirmed at config/ingester.toml | `config/ingester.toml` | 2 | AC-2 | `tests/rag/test_config_resolution.py` | Confirmed by repository evidence |
| REQ-003 | Documentation Impact; second dormancy condition (no tracker) is a verification finding | `docs/41_db/db_08_active_databases.md` | 3 | AC-3 | N/A | Derived from confirmed evidence |
| REQ-003 | Documentation Impact; second dormancy condition (no tracker) is a verification finding | `docs/21_rag/rag_05_01-configuration-reference.md` | 3 | AC-3 | N/A | Derived from confirmed evidence |
| REQ-004 | Required Changes (one test that pins the chosen state); confirmed: no main() test exists | `tests/rag/ingestion/test_ingester_entry_capacity.py` | 1 | AC-5 | `tests/rag/ingestion/test_ingester_entry_capacity.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-113112 -->
