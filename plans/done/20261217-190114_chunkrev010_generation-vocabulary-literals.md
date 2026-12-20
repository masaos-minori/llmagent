## Goal
- Make `pipeline_utils.py` the single owner of the temp-file suffix and the leftover-name rules, remove every generation-name literal from `chunk_splitter.py`, and express retire-all explicitly instead of through `keep=""`, with identical names on disk.

## Priority
Medium

## Scope
- **In-Scope** (keyword option, recommendation taken in UNK-01): `scripts/rag/ingestion/pipeline_utils.py` (a named temp suffix and a temp-path helper; a leftover-temp-file helper; `write_pointer` uses the helper; `cleanup_other_generations(keep: str | None)` where `None` retires every generation); `scripts/rag/ingestion/chunk_splitter.py` (the three call sites of the literals and the retire call); tests in `tests/rag/ingestion/test_generation_lifecycle.py`; one sentence in `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`.
- **Out-of-Scope**: any name written to disk; the generation naming scheme; the publish order; envelope literals (chunkrev002); the skip path (chunkrev008); crawl-side names; glob metacharacters in a stem (UNK-03).
- **Dependencies**: after the chunkrev002 and chunkrev008 Plans, which edit `_write_chunk_files` and its neighbours.
  - **Depends on**: plans/20261217-185402_chunkrev002_chunk-envelope-literals.md | phase 2 | that phase edits the payload builder and import block of the same module
  - **Depends on**: plans/20261217-185925_chunkrev008_skip-path-reparse.md | phase 2 | that phase edits the active-generation helper and the condition inside `_write_chunk_files` next to the retire call this Plan changes

## Background
`pipeline_utils.py` owns the generation naming builders (`chunk_file_name`, `manifest_path`, `pointer_path`, the manifest and pointer suffixes). `chunk_splitter.py` composes temp names and the leftover-cleanup globs with literals, `write_pointer` has its own `.tmp` literal, and the retire-all case passes `keep=""` to `cleanup_other_generations`.

Verified at the evidence revision (HEAD `eefad5978`):
- `.tmp` appears as a literal in five places: three globs in `_clear_leftover_temp_files` (`{stem}-*.json.tmp`, `{stem}-*.manifest.tmp`, `{stem}.active.tmp`), the manifest temp and chunk temp names in `_write_chunk_files`, and `write_pointer`; the Issue counts six because it separates the glob lines.
- The globs hard-code the three suffixes a second time; the pointer temp is composed from `pointer_path(...).name + ".tmp"` in one module and as `{stem}.active.tmp` in the other.
- `cleanup_other_generations` excludes `match["gen"] == keep` and its regex requires 16 hex characters, so `keep=""` deletes every generation by accident of the regex; the empty-rebuild branch of `_write_chunk_files` relies on it.
- No test calls `cleanup_other_generations` directly. The Issue says the leftover cleanup is untested; that is only partly true: `test_leftover_temp_removed_by_next_run` covers a `.json.tmp` leftover, and none covers a manifest or pointer temp leftover.
- `TestGenerationScopedLayout`, the atomic-write tests and `test_generation_lifecycle.py` pin the on-disk names and publish order.
- The leftover globs use the stem unescaped; a stem containing glob metacharacters would not match its own leftovers (pre-existing; not changed here, UNK-03).

Step 2 corrections to the Issue's wording: the literal count (five sites in three groups), and the existing partial test coverage of leftover cleanup. The retire-all call site is also the only caller that passes an empty string (the other passes a real id).

## Problem
- Name construction exists in two modules; the splitter's recovery path must keep agreeing with the writer but is not tied to it, and a suffix rename would turn the cleanup into a silent no-op.
- `keep=""` reads as "keep the empty generation"; its meaning depends on a regex in another function.
- Retire-all and the manifest and pointer leftover cases are not pinned at the function boundary.

## Reason for Change
- The splitter's crash-recovery code is exactly the code that must agree with the writer.
- The empty-rebuild rule is documented behavior; the code should state it.

## Implementation Intent
Tests first (direct tests of the cleanup helpers, written against the current functions), then add `TEMP_SUFFIX`, `temp_path_for` and `leftover_temp_files` to `pipeline_utils.py`, make `cleanup_other_generations` take `keep: str | None` (required, no default, `None` meaning every generation), switch the splitter and `write_pointer` to them. Names on disk stay byte-identical.

## Requirements
- `REQ-001`: `pipeline_utils.py` defines the temp suffix once (`TEMP_SUFFIX`) and `temp_path_for(final)`; `write_pointer` and the two temp-name sites of `_write_chunk_files` use it; `.tmp` appears in exactly one constant in `scripts/rag/ingestion/`.
- `REQ-002`: `leftover_temp_files(chunk_dir, stem)` in `pipeline_utils.py` returns the chunk, manifest and pointer temp files of the stem, composed from the module's suffix constants; `_clear_leftover_temp_files` deletes what it returns and holds no file-name literal; its error handling (log and continue) is unchanged.
- `REQ-003`: `cleanup_other_generations(chunk_dir, stem, keep)` takes `keep: str | None`; `None` removes every generation file and manifest of the stem (and only those); the empty-rebuild branch passes `None`; the other caller passes the active id; no behavior changes.
- `REQ-004`: Names on disk are unchanged: `TestGenerationScopedLayout`, the atomic-write tests and `test_generation_lifecycle.py` pass unmodified; `uv run python tools/check_contract_drift.py` is clean.
- `REQ-005`: Tests (direct, in `test_generation_lifecycle.py`): `leftover_temp_files` finds a chunk, a manifest and a pointer temp of the stem and nothing of another stem; `cleanup_other_generations` keeps the named generation and unrelated files; with `None` it removes every generation of the stem and leaves unrelated files and other stems.
- `REQ-006`: `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` names the new helpers in the existing generation-helper sentence and the retire-all meaning; no implementation description.
- `REQ-007`: Mutation check recorded as evidence: changing the manifest suffix constant leaves the leftover helper and writer in agreement (a test writes and recovers a manifest temp); removing the `None` branch fails the retire-all test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Temp suffix, temp-path and leftover helpers; explicit retire-all | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3 | Verified: `write_pointer` composes `.tmp`; `cleanup_other_generations` excludes `keep` by regex equality; module owns the naming builders; 18826 B (checked in Step 3) | `tests/rag/ingestion/test_generation_lifecycle.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Use the helpers; remove the literals; retire-all call | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3 | Verified: three globs, two temp names and `keep=""` as literals (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Modify | Direct tests of the helpers | REQ-005, REQ-007; AC-4 | Verified: no direct test of `cleanup_other_generations`; leftover cleanup is covered for `.json.tmp` only in `test_chunk_splitter.py` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Name the helpers in the generation-helper sentence | REQ-006; AC-5 | Verified: the sentence lists the generation helpers including `cleanup_other_generations()` (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | `TestGenerationScopedLayout` and the leftover and atomic-write tests are the on-disk-name regression net | REQ-004 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | States the retire rule; read back, no edit | REQ-003 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "\.tmp" scripts/rag/ingestion` finds the one constant (and comments); no literal in `chunk_splitter.py` or `write_pointer`.
- `AC-2` (REQ-002): `chunk_splitter.py` composes no chunk, manifest or pointer file-name shape outside the imported helpers and builders.
- `AC-3` (REQ-003): `rg -n 'cleanup_other_generations' scripts` shows `None` for the retire-all call and the active id for the other; no empty-string argument.
- `AC-4` (REQ-004, REQ-005, REQ-007): the layout and lifecycle tests pass unmodified; the new direct tests pass; the mutations fail as stated.
- `AC-5` (REQ-006): the docs sentence reads back at intent level.
- `AC-6` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run python tools/check_contract_drift.py`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-005`, `REQ-007`: `TestGenerationCleanupHelpers` in `tests/rag/ingestion/test_generation_lifecycle.py`: leftover helper (three temp kinds, other stem untouched), keep semantics, retire-all semantics, and a writer-to-recovery round trip for a manifest temp.
- Kept unmodified: `TestGenerationScopedLayout`, `test_leftover_temp_removed_by_next_run`, the atomic-write tests, the lifecycle tests.
- Mutation checks recorded as evidence: change the manifest suffix constant (round trip still passes); remove the `None` branch (retire-all fails).
- Coverage: the changed lines are covered.

## Documentation Impact
- `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`: the generation-helper sentence names the leftover-temp helper and says `cleanup_other_generations()` retires every generation when told to keep none. `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` already states the retire rule and is unchanged.

## Assumptions
- The keyword option (one public function, `None` meaning retire-all) is preferred (UNK-01); `keep` has no default so retire-all can never be triggered by omission.
- Step 8b overlap judgments: the chunkrev002 and chunkrev008 Plans are sequenced by structured dependencies; the chunkrev007 Plan (sequenced before through chunkrev008) edits other definitions of `pipeline_utils.py`; the chunkrev012 Plan edits `ChunkJsonRaw` and `is_already_processed` there and starts after this Plan; `rag_02_07` and `test_generation_lifecycle.py` are edited by other chunk Plans at other places: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | `keep: str | None` on the existing function or a separate retire helper? | Owner preference | Recommendation recorded and taken: the keyword on the existing function (one public name) | False |
| UNK-02 | Is the leftover-cleanup contract a public guarantee or best effort? | Not documented | Left open; the tests added here live in the lifecycle module | False |
| UNK-03 | Should the leftover globs escape glob metacharacters in a stem? | Stems come from crawler file names; no case found | Left unchanged (behavior change); recorded | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Modify | Medium: new helpers and a changed cleanup signature | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Medium: write and recovery path | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_generation_lifecycle.py` | Modify | Low: new test class | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | Modify | Low: one sentence | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran: new public names in `pipeline_utils.py` (`TEMP_SUFFIX`, `temp_path_for`, `leftover_temp_files`) consumed by the splitter only; no new import edge; on-disk names unchanged; no operational change.
- Predictable fallout checks: `check_module_size` (`pipeline_utils.py` grows by about 800 B, far under the gate); `vulture` none (all helpers used); the docs sentence for gates.
- Release units: none.

## Implementation steps
1. **Phase 1: Direct tests**
   - [ ] Add `TestGenerationCleanupHelpers` to `tests/rag/ingestion/test_generation_lifecycle.py` for the parts that exist today (keep semantics and the empty-string retire behavior through the current signature); run green (REQ-005).
2. **Phase 2: Helpers and call sites**
   - [ ] Edit `scripts/rag/ingestion/pipeline_utils.py` and `scripts/rag/ingestion/chunk_splitter.py`; adapt the tests to the new signature and add the leftover helper and round-trip tests; run `uv run pytest tests/rag/ingestion -q`, `uv run python tools/check_contract_drift.py` and the mutations (REQ-001, REQ-002, REQ-003, REQ-004, REQ-007).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`; run the docs gates (REQ-006).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Generation helpers | Unit with temporary directories | `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py -q` | Green |
| On-disk names | Regression | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green, unmodified |
| Contracts | Static | `uv run python tools/check_contract_drift.py` | No drift |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a changed name on disk replaces active generations → **Mitigation**: constants keep the values; the layout tests pin the names.
- **Risk**: `keep=None` retires everything by mistake → **Mitigation**: `keep` has no default; only the empty-rebuild branch passes `None`; tests pin it.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Direct tests | Completed | 20261219-120153 | 20261219-120153 | Helpers added and call sites converted; no .tmp literal remains in scripts/rag/ingestion/. |
| 2 | Helpers and call sites | Completed | 20261219-120153 | 20261219-120153 | Docs edited per procedure row 4. |
| 3 | Documentation | Completed | 20261219-120154 | 20261219-120154 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-231510_01_scripts_rag_ingestion_pipeline_utils.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231510_02_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231510_03_tests_rag_ingestion_test_generation_lifecycle.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-231510_04_docs_21_rag_rag_02_07_ingestion_pipeline-utils.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190114
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py`, `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (remove the .tmp literals; one named suffix) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-002 | Required Changes (helper that derives the leftover names) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-003 | Required Changes (explicit retire-all instead of keep empty string) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-004 | Constraints (names on disk must not change) | `scripts/rag/ingestion/pipeline_utils.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-001 | Required Changes (remove the .tmp literals; one named suffix) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Required Changes (helper that derives the leftover names) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (explicit retire-all instead of keep empty string) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-004 | Constraints (names on disk must not change) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-005 | Testing Expectations (leftover and retire-all tests); existing partial coverage found in verification | `tests/rag/ingestion/test_generation_lifecycle.py` | 1 | AC-4 | `tests/rag/ingestion/test_generation_lifecycle.py` | Confirmed by repository evidence |
| REQ-007 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_generation_lifecycle.py` | 1 | AC-4 | `tests/rag/ingestion/test_generation_lifecycle.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-231510 -->
