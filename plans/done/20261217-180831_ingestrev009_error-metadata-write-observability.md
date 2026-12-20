## Goal
- Make `FileRouter`'s vocabulary exact (the method that only builds the sidecar dictionary says so), make a failed `.error.json` write visible in the routing result and the journal without changing the status vocabulary or the exit code, and move `import shutil` to module level.

## Priority
Medium

## Scope
- **In-Scope** (Option A of the Issue, recommendation taken in UNK-01; the exit-code half stays an owner decision):
  - `scripts/rag/ingestion/file_routing.py`: rename `write_error_metadata` to `build_error_metadata`; extract the `.error.json` write from `route()` into a private method that returns the error text on `OSError` and `None` on success; add `sidecar_error: str | None = None` to `RoutingResult` and carry it in the `RoutingResult` of the failed-file attempt and, only when set, in the journal entry; delete the always-true `if error_metadata is not None:`; one module-level `import shutil`; correct the module, class, `route()` and builder docstrings.
  - Tests for the failing write, the rename and the journal field; documentation of the new field and the failure behavior.
- **Out-of-Scope**: a new `RoutingStatus` value and any `exit_code()` change (they need explicit approval; the failing sidecar is reported through `RoutingResult` and the journal only, UNK-01); a summary counter for sidecar failures (UNK-02); the payload parse inside the builder (ingestrev001) and its unreachable guards (ingestrev008); journal retention and the per-`route()` journal read (ingestrev010); move semantics, conflict rules and the journal's already-moved skip; directory layout; a compatibility alias for the old method name (none is kept).
- **Dependencies**: after the ingestrev001 and ingestrev008 Plans, which edit the read statements and the guards of the same builder; before the ingestrev010 Plan, which edits the same `route()` loop for journal growth.
  - **Depends on**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md | phase 2 | that phase changes the builder's read statement and the `FileRouter` constructor; the rename starts from that shape
  - **Depends on**: plans/20261217-180645_ingestrev008_unreachable-defensive-paths.md | phase 2 | that phase deletes the guards inside the builder; the rename and the extraction start from the trimmed body

## Background
`scripts/rag/ingestion/file_routing.py` routes each chunk file after the ingestion decision, appends one journal line per move attempt and returns one `RoutingResult` per file. For a failed file `route()` calls `write_error_metadata(path, reason)`, which only builds a dictionary (a generic unreadable-payload dict or a payload-derived dict), then writes `failed/{stem}.error.json` itself; an `OSError` on that write is logged as a WARNING and routing continues with the move.

Verified at the evidence revision:
- The method named `write_error_metadata` contains no write; its docstring says "Write .error.json metadata ... a sidecar is always returned". Callers: `route()` and two tests (`tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingester.py`); no other production caller.
- The module docstring ("Error metadata (.error.json) written for failed chunks"), the class docstring ("writes error metadata") and `route()`'s docstring ("a .error.json sidecar always written for each failed file") state the write as unconditional.
- After a failed sidecar write the file still moves to `failed/` and its `RoutingResult` is `MOVED` with the failure reason; nothing records the missing sidecar: `routing_failures` counts only `FAILED` and `DB_COMMITTED_ROUTING_PENDING`, the journal line carries status, source, destination and reason only, and `exit_code()` reads `routing_failures`.
- `error_metadata is not None` in `route()` is always true (the builder always returns a dict).
- `import shutil` appears twice inside `route()` (once in the successful-path move, once in the failed-path move) and not at module level; tests patch `"shutil.move"` globally (`tests/rag/ingestion/test_ingestion_summary.py`), which keeps working after the import moves because `route()` calls `shutil.move` through the module attribute.
- `RoutingResult` is constructed only inside `file_routing.py` (8 sites, positional) and consumed by `_record_routing` and `_build_summary` in `ingester.py`; a new trailing field with a default keeps every construction valid.
- The journal reader `_journal_moved_sources` reads only `status` and `source`, so an additive optional field is safe.

Step 2 corrections to the Issue's wording:
- Line numbers drifted (`import shutil` inside `route()` at `file_routing.py:143` and `:215`; the sidecar write at `:188-200`).
- Test call sites of the builder are two (`test_file_routing.py:56`, `test_ingester.py:1671`), matching the Issue.
- The documented key and status vocabularies are in `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (the routing-result paragraph and the journal paragraph); the journal paragraph says field names are the ones the module writes, so an additive field needs one sentence; `docs/21_rag/rag_05_04-error-handling-reference.md` describes the sidecar key set (line 90) and is the place for the write-failure case only because it becomes an observable outcome.
- `docs/21_rag/rag_05_02-execution-guide.md` needs no change: `exit_code()` is not changed.
- `uv run radon cc` reports `FileRouter.route` at C (14); extracting the sidecar write and deleting the `is not None` branch lowers it; `uv run mypy scripts` reports 503 source files; the ingestion tests collect 530 tests at HEAD `632771286`.
- Re-verification 20261218 (all thirteen recorded files unchanged since the evidence revision): recorded baselines corrected — `uv run mypy scripts` reports 500 source files and `tests/rag/ingestion` collects 563 tests. Anchors re-confirmed: function-level `import shutil` at `file_routing.py:143` and `:215`; dead branch `if error_metadata is not None:` at `:189` with the write block at `:190-199` (`error_path.write_bytes(orjson.dumps(error_metadata))` at `:192`, the WARNING at `:195-199`); `RoutingStatus` (four values) at `:47-53`; frozen `RoutingResult` at `:56-63` (trailing default `failure_reason` at `:63`); 8 positional constructions at `:132`, `:138`, `:167`, `:178`, `:185`, `:208`, `:229`, `:235`, all in this file; `_journal_entry` at `:74-83` (six keys); `_journal_moved_sources` at `:245-258` (reads `status` and `source` only); `route()` docstring "always written" at `:115`; class docstring "writes error metadata" at `:104`; builder at `:268` with docstring at `:269`; test calls at `test_file_routing.py:56` and `test_ingester.py:1671`; `exit_code()` at `ingester.py:145-151` and the `routing_failures` sum at `:574-578` count only `FAILED` and `DB_COMMITTED_ROUTING_PENDING`. The dependent ingestrev008 plan is archived with its procedure batch `20261218-120233` (its seq 02 edits the same builder's guards before this rename).

## Problem
- The name promises a write the method does not perform, and the docstring mixes what is returned (a dict) with what exists on disk (a file).
- The only write site is silent on failure: an operator cannot tell "no sidecar because the payload was unreadable" (the generic dict is still written) from "no sidecar because the write failed", and the run reports success for that file.
- `route()` has a dead `is not None` branch and carries the write inline, which keeps its complexity at C (14).
- Two function-level `import shutil` statements re-enter the import machinery per attempt and contradict the module's import style.

## Reason for Change
- The module owns the operator-visible artifacts; its vocabulary should be exact.
- A silent artifact failure contradicts the pipeline's failure model in which every attempt has a recorded outcome.
- Settling build versus write is a precondition for feeding validated documents into the metadata path.

## Implementation Intent
Do the import move first (one commit-sized step, suite green), then the vocabulary and the observability. Keep the builder pure and keep the write in `FileRouter`, but in a private method with a single job and a return value, so `route()` maps its outcome into the `RoutingResult` it already appends (UNK-03: the builder stays public under its honest name because tests call it and the ingestrev001 Plan feeds it). Report the failure through two additive channels that touch no published vocabulary: `RoutingResult.sidecar_error` and an optional `sidecar_error` journal key. The WARNING stays. Whether a missing sidecar should change `exit_code()` is the owner's decision (UNK-01) and is not made here: the Plan chooses the observable-but-non-fatal option, which preserves the documented continue-on-error behavior and needs no approval.

## Requirements
- `REQ-001`: `scripts/rag/ingestion/file_routing.py` has one module-level `import shutil`; both function-level statements are deleted.
- `REQ-002`: Rename `FileRouter.write_error_metadata` to `build_error_metadata` and fix its docstring (it returns the sidecar dictionary and performs no write; the unreadable-payload dictionary and the payload-derived dictionary keep their keys, values and rules exactly); update `route()` and the two test call sites in the same change; no alias is kept.
- `REQ-003`: Extract the `.error.json` write from `route()` into a private method (`_write_error_sidecar`) that returns `None` on success and `str(error)` on `OSError` after logging the existing WARNING; delete the always-true `if error_metadata is not None:`.
- `REQ-004`: Add `sidecar_error: str | None = None` to `RoutingResult`; the failed-file attempt's result (`MOVED`, `SKIPPED_CONFLICT` or `FAILED`) carries the sidecar error text when the write failed; `_journal_entry` adds a `sidecar_error` key only when it is set; `RoutingStatus` values, `routing_failures` and `exit_code()` are unchanged; a failing sidecar write never raises and never stops routing, and the move still happens.
- `REQ-005`: Correct the module docstring (`.error.json` is written for failed chunks when the destination is writable; a write failure is reported through `RoutingResult.sidecar_error` and the journal), the class docstring (no longer "writes error metadata") and `route()`'s docstring (no unconditional "always written").
- `REQ-006`: Tests: a patched sidecar write raising `OSError` still moves the file to `failed/`, returns a `RoutingResult` with `sidecar_error` set and status `MOVED`, appends one journal line carrying `sidecar_error`, and does not raise; the same run without failure has `sidecar_error is None` and a journal line without the key; the existing sidecar content, `chunk_index` type, empty-`source_file` omission and unreadable-payload tests pass with the renamed call; `shutil.move` patches in `test_ingestion_summary.py` keep working.
- `REQ-007`: Mutation check recorded as evidence: removing the `except OSError` in the sidecar write must fail the failing-write test.
- `REQ-008`: Docs: `rag_02_04` states who writes the sidecar, what a write failure means (reported, non-fatal, exit code unchanged) and the optional journal field; `rag_05_04` adds the sidecar-write failure to the ingestion failure table as an observable outcome.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Modify | Module-level `shutil`; honest builder name; private sidecar write; `sidecar_error` on the result and journal; docstrings | REQ-001 to REQ-005; AC-1 to AC-5 | Verified: function-level imports at `file_routing.py:143` and `:215`; builder at `:268` with no write; write inline at `:188-200`; `RoutingResult` built at 8 sites, all inside this file; file is 11584 B; `route` is C (14) by `radon` (checked in Step 3) | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Verified |
| `tests/rag/ingestion/test_file_routing.py` | Modify | Rename the call; add the failing-write and no-failure tests | REQ-002, REQ-006, REQ-007; AC-3, AC-4 | Verified: the builder is called at `test_file_routing.py:56`; sidecar content assertions exist (checked in Step 3) | itself | Verified |
| `tests/rag/ingestion/test_ingester.py` | Modify | Rename the builder call | REQ-002; AC-2 | Verified: `ingester._file_router.write_error_metadata(path, "parse_failed")` at `test_ingester.py:1671` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Who writes the sidecar, what a write failure means, the optional journal field | REQ-008; AC-6 | Verified: the routing-result and journal paragraphs describe statuses and field names without a sidecar-failure case (checked in Step 3) | N/A (doc confirmation) | Verified |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Add the sidecar-write failure outcome | REQ-008; AC-6 | Verified: line 90 describes the sidecar key set only (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/ingester.py` | `_record_routing`, `_build_summary` and `exit_code()` consume `RoutingResult`; confirmed to need no change because the status vocabulary and the counters are unchanged | REQ-004 |
| `tests/rag/ingestion/test_ingestion_summary.py` | Journal and routing-status tests (`_journal_lines`); patches `shutil.move` globally; must stay unmodified | REQ-001, REQ-004 |
| `docs/21_rag/rag_05_02-execution-guide.md` | Exit-status description; no change because `exit_code()` is unchanged | REQ-004 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "import shutil" scripts/rag/ingestion/file_routing.py` shows exactly one module-level statement.
- `AC-2` (REQ-002): `rg -n "write_error_metadata" scripts tests docs/21_rag` reports nothing; the builder docstring says it performs no write.
- `AC-3` (REQ-003, REQ-004, REQ-006): with the sidecar write patched to raise `OSError`, the file is in `failed/`, the `RoutingResult` has `sidecar_error` set and status `MOVED`, one journal line carries `sidecar_error`, and `route()` does not raise; without failure the field is `None` and the journal line has no such key.
- `AC-4` (REQ-007): removing the `except OSError` fails the failing-write test, recorded.
- `AC-5` (REQ-004, REQ-005): `RoutingStatus` has the same four values; `routing_failures` and `exit_code()` are unchanged (their tests pass unmodified); the three docstrings no longer claim an unconditional write.
- `AC-6` (REQ-008): the two docs read back intent-level; `uv run python tools/run_validation_gates.py` passes.
- `AC-7` (all): `uv run pytest tests/rag/ingestion -q` green; `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` reports `route` no higher than before; `diff-cover --fail-under=90`.

## Tests
- `REQ-006`: in `tests/rag/ingestion/test_file_routing.py`: `test_sidecar_write_failure_is_reported_and_file_still_moves` (patch `pathlib.Path.write_bytes` for the `.error.json` path to raise `OSError`; assert `failed/` holds the chunk, `sidecar_error` is set, the journal line has the key, no exception); `test_sidecar_success_leaves_error_field_unset` (result field `None`, journal line without the key); the existing builder tests call `build_error_metadata`.
- `REQ-002`: `tests/rag/ingestion/test_ingester.py` calls `build_error_metadata`.
- Kept unmodified: `test_ingestion_summary.py` journal, conflict and retry-idempotency tests; the `exit_code()` tests.
- Mutation checks recorded as evidence: remove the `except OSError` in `_write_error_sidecar` — the failing-write test fails; drop the conditional journal key — the journal assertion fails.
- Coverage: `file_routing.py` is measured by `diff-cover`.

## Documentation Impact
- `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` (REQ-008): the sidecar is written by the router for a failed file; when the write fails the file still moves, the failure is reported through the routing result and an optional journal field, the exit status is unchanged; the journal paragraph names the optional field.
- `docs/21_rag/rag_05_04-error-handling-reference.md`: add the sidecar-write failure to the ingestion failure table as a reported, non-fatal outcome.
- `docs/21_rag/rag_05_02-execution-guide.md`: no change.
- Intent-level wording; no line numbers.

## Assumptions
- A missing sidecar is an operationally tolerable state as long as it is visible; promoting it to a failed routing outcome (new status or exit code) is the owner's decision and is left open (UNK-01, recommendation taken: visible and non-fatal).
- The journal reader tolerates an additive key (it reads `status` and `source` only).
- The builder stays public: only tests and the ingestrev001 wiring call it from outside the class (UNK-03).
- `shutil` stays patchable as `shutil.move` after the import moves.
- Step 8b overlap judgments: ingestrev001 and ingestrev008 Plans edit the builder's read statement and guards (sequenced by the structured dependencies); ingestrev010 edits the `route()` journal reads (sequenced after this Plan); the ingestrev001 Plan's documentation row for `rag_02_04` and this Plan's edit different paragraphs; `tests/rag/ingestion/test_file_routing.py` is edited only by this Plan among the ingestion Plans, and `test_ingester.py` by several Plans at different tests: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Is a missing `.error.json` an accepted operational state, or a reported routing failure that changes the exit code? | No document decides | Recommendation recorded and taken: accepted but visible; report through `RoutingResult.sidecar_error` and the journal; no new status and no exit-code change (both need explicit approval and would also change the published status list). Owner may later promote it | False |
| UNK-02 | Should the run summary carry a sidecar-failure counter? | The summary and `exit_code()` are a published shape | Recommendation recorded and taken: not now; it would extend `IngestionRunSummary` and invite an exit-code decision; the result field and journal suffice for an audit | False |
| UNK-03 | Should `build_error_metadata` remain on `FileRouter`'s public surface? | Only tests call it from outside the class | Recommendation recorded and taken: keep it public under the honest name; it is the seam the ingestrev001 Plan and the tests use, and a private name would force the tests to reach into the class | False |
| UNK-04 | Is the function-level `import shutil` deliberate? | No comment states a reason | Resolved by search: no packaging or import-cost constraint is documented, `shutil` is standard library and `tests` patch `shutil.move` globally; recommendation taken: module level | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Modify | Medium: public method rename and result dataclass field | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_file_routing.py` | Modify | Low: new tests and one rename | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_ingester.py` | Modify | Low: one rename | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | Modify | Low: prose | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_04-error-handling-reference.md` | Modify | Low: one row | 9 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B: five target rows across one source module, two test modules and two docs, with a changed public method name and a changed frozen dataclass; the four Path B analyses ran per `skills/issue-to-plan/workflow-path-b.md`.
- Import graph: `import shutil` is added at module level (standard library); no first-party edge changes.
- Consumer scan: `RoutingResult` is built in `file_routing.py` only and read by `ingester.py` (`_record_routing`, `_build_summary`) and tests; the builder by `route()` and two tests; the journal by `_journal_moved_sources` (status and source only) and `test_ingestion_summary.py`.
- Data ownership: `FileRouter` owns the sidecar and the journal; the result carries the sidecar outcome; the ingester owns counters and exit code (unchanged).
- Error handling: `OSError` on the sidecar write is caught in the private method and returned as text; a journal write failure keeps its existing handling; `route()` still never raises for these failures.
- Predictable fallout checks: `radon` — `route` drops the `is not None` branch and the inline `try` and must not rise above C (14); `vulture` — no unused name; module size 11584 B plus a small method, far under the gate; no pinned count asserted by tests; no covered instruction file gains text.
- Release units: none; each phase leaves the suite green.

## Implementation steps
1. **Phase 1: Module-level import**
   - [ ] Move `import shutil` to the top of `scripts/rag/ingestion/file_routing.py` and delete both function-level statements; run `uv run pytest tests/rag/ingestion -q` (REQ-001).
2. **Phase 2: Failing-write tests first**
   - [ ] Add the failing-write and no-failure tests to `tests/rag/ingestion/test_file_routing.py`; record that the failing-write test fails against the current code (REQ-006).
3. **Phase 3: Honest names and the reported write failure**
   - [ ] In `scripts/rag/ingestion/file_routing.py` rename the builder, extract `_write_error_sidecar`, add `RoutingResult.sidecar_error` and the optional journal key, delete the dead branch, correct the three docstrings; update the call in `tests/rag/ingestion/test_file_routing.py` and `tests/rag/ingestion/test_ingester.py`; run the ingestion tests and both mutation checks (REQ-002, REQ-003, REQ-004, REQ-005, REQ-007).
4. **Phase 4: Documentation**
   - [ ] Update `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` and `docs/21_rag/rag_05_04-error-handling-reference.md`; run the docs gates (REQ-008).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the impact set plus `uv run pytest tests/rag -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C`, and the coverage run with `uv run diff-cover --fail-under=90` (`rules/toolchain.md` section 7) (AC-7).
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate); `deploy.sh` rsyncs `scripts/` and `docs/` whole (REQ-004).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/file_routing.py` | Unit with temporary directories and a patched write | `uv run pytest tests/rag/ingestion/test_file_routing.py -q` | Green; failing-write test passes |
| Routing, journal and exit code | Existing summary tests | `uv run pytest tests/rag/ingestion/test_ingestion_summary.py tests/rag/ingestion/test_ingester.py -q` | Green, unmodified in assertions |
| Readback | Import and rename | `rg -n "import shutil" scripts/rag/ingestion/file_routing.py`; `rg -n "write_error_metadata" scripts tests docs/21_rag` | One module-level import; no old name |
| Complexity | `radon` | `uv run radon cc scripts/rag/ingestion/file_routing.py -s -n C` | `route` not above C (14) |
| Whole change | Type, lint, size, coverage | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run pytest tests/rag -q --cov` then `uv run diff-cover --fail-under=90` | Green |
| Docs | Docs gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: the new `RoutingResult` field breaks a positional construction → **Mitigation**: the field is last with a default; all 8 constructions are in the module and the suite runs in Phase 3.
- **Risk**: the optional journal key surprises a journal consumer → **Mitigation**: additive and only present on a failure; the in-repo reader reads two keys; documented.
- **Risk**: promoting the failure to a status later needs the status list and exit-code decision → **Mitigation**: recorded in UNK-01 and UNK-02 as the owner's decision; this Plan leaves the vocabulary untouched.
- **Risk**: the rename collides with other Plans' text (ingestrev001, 008) → **Mitigation**: structured dependencies make this Plan start from their final shape.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Module-level import | Completed | — | 20261218-201840 |  |
| 2 | Failing-write tests first | Completed | — | 20261218-201840 |  |
| 3 | Honest names and the reported write failure | Completed | — | 20261218-201840 |  |
| 4 | Documentation | Completed | — | 20261218-201840 |  |
| 5 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-121230_01_scripts_rag_ingestion_file_routing.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261218-121230_02_tests_rag_ingestion_test_file_routing.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261218-121230_03_tests_rag_ingestion_test_ingester.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261218-121230_04_docs_21_rag_rag_02_04_ingestion_pipeline-ingester.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-121230_05_docs_21_rag_rag_05_04-error-handling-reference.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-215053_ingestrev009_error-metadata-write-observability.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-180831
- **Evidence revision**: 6327712866db1bcc96324e36068b12f334607a5d
- **Related target files**: `scripts/rag/ingestion/file_routing.py`, `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingester.py`, `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md`, `docs/21_rag/rag_05_04-error-handling-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (module-level import shutil); confirmed: two function-level imports | `scripts/rag/ingestion/file_routing.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (no method name claims an effect it does not perform); confirmed: builder has no write | `scripts/rag/ingestion/file_routing.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-003 | Implementation Intent Option A (keep the write in route); extraction and dead-branch removal are derived | `scripts/rag/ingestion/file_routing.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Derived from confirmed evidence |
| REQ-004 | Required Changes (failed write observable); channel chosen without a status or exit-code change | `scripts/rag/ingestion/file_routing.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Derived from confirmed evidence |
| REQ-005 | Required Changes (correct three docstrings); confirmed at the module, class and route docstrings | `scripts/rag/ingestion/file_routing.py` | 1, 3 | AC-1, AC-2, AC-3, AC-4, AC-5 | `tests/rag/ingestion/test_file_routing.py`, `tests/rag/ingestion/test_ingestion_summary.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (no method name claims an effect it does not perform); confirmed: builder has no write | `tests/rag/ingestion/test_file_routing.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py` | Confirmed by repository evidence |
| REQ-006 | Testing Expectations (failing write test; keep sidecar assertions) | `tests/rag/ingestion/test_file_routing.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-007 | Testing Expectations (mutation check) | `tests/rag/ingestion/test_file_routing.py` | 2, 3 | AC-3, AC-4 | `tests/rag/ingestion/test_file_routing.py` | Explicit in issue |
| REQ-002 | Required Changes (no method name claims an effect it does not perform); confirmed: builder has no write | `tests/rag/ingestion/test_ingester.py` | 3 | AC-2 | `tests/rag/ingestion/test_ingester.py` | Confirmed by repository evidence |
| REQ-008 | Documentation Impact | `docs/21_rag/rag_02_04_ingestion_pipeline-ingester.md` | 4 | AC-6 | N/A | Explicit in issue |
| REQ-008 | Documentation Impact | `docs/21_rag/rag_05_04-error-handling-reference.md` | 4 | AC-6 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-121230 -->
