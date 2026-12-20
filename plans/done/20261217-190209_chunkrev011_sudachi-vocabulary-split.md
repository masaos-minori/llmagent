## Goal
- Keep the chunk-side Sudachi vocabulary in `chunk_japanese.py`: one named tokenizer factory that `ChunkSplitter.__init__` calls (so tests can replace the tokenizer without patching a third-party class), one copy of the SplitMode.C rationale, and the permitted `mode` value recorded in the `Tokenizer` Protocol, with `normalized_content` unchanged.

## Priority
Medium

## Scope
- **In-Scope** (recommendation taken in UNK-01: document the mode, do not put a Sudachi type in the Protocol): `scripts/rag/ingestion/chunk_japanese.py` (factory, Protocol docstring, single rationale comment); `scripts/rag/ingestion/chunk_splitter.py` (calls the factory; drops the Sudachi imports and the duplicate comment); `tests/rag/ingestion/test_chunk_splitter.py` (wiring tests retargeted to the factory, a factory test and an injection test); one sentence in `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`.
- **Out-of-Scope**: the split mode, the dictionary and `ja_stop_pos`; unifying with the query-side `_SudachiTokenizer` in `scripts/rag/repository.py` (owner approval, query pipeline review; reported as an incidental finding); `scripts/shared/runtime_paths.py`; lazy loading (the cost is not an argument); typing `mode` with the Sudachi enum (UNK-01).
- **Dependencies**: none on other Plans; the chunkrev013 Plan (module split) starts from this adapter ownership (its Plan depends on this one).

## Background
The Sudachi adapter is split: `chunk_japanese.py` holds the `Tokenizer` and `_Token` Protocols and `_SPLIT_MODE_C` (and imports `sudachipy.tokenizer`), while `ChunkSplitter.__init__` imports `sudachipy.dictionary` and `resolve_sudachi_dict_path` and builds `Dictionary(...).create()` inline. The mode rationale comment exists in both modules.

Verified at the evidence revision (HEAD `eefad5978`):
- `chunk_splitter.py` is the only chunk-side module with the dictionary construction; `chunk_japanese.py` is the only consumer of `_tokenizer` and `_SPLIT_MODE_C`; `repository.py` has an independent lazy Sudachi wrapper (query layer, out of scope).
- `Tokenizer.tokenize(self, text, mode: object)`; the docstring does not say which mode is permitted.
- `TestSudachiResolverWiring` monkeypatches `rag.ingestion.chunk_splitter.resolve_sudachi_dict_path` and `sudachipy.dictionary.Dictionary` globally; moving the construction means the first patch target must be retargeted to `rag.ingestion.chunk_japanese` (the call looks the name up at call time, so the `Dictionary` patch keeps working).
- Dictionary failure currently fails at `ChunkSplitter` construction; the factory is called from `__init__`, so the failure timing is unchanged.
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` describes the module as using Sudachi SplitMode.C; it does not name a construction seam.

Step 2 corrections to the Issue's wording: the Issue lists `chunk_splitter.py:28-29, 37` as the Sudachi imports; at HEAD they are the `resolve_sudachi_dict_path` and `sudachipy.dictionary` imports at lines 28-29 (the `Tokenizer` annotation import stays). The Issue's measurements (0.063 s, 69.8 MB) were not re-run and are not needed. The mode is a re-ingest-sensitive value: the Plan changes no value.

## Problem
- Ownership is split one field wide; the construction is hard-coded in the host and only replaceable by patching a third-party class.
- The rationale comment is duplicated and can drift.
- The Protocol's `mode: object` does not say what is permitted.

## Reason for Change
- The Protocols were introduced to make the tokenization boundary explicit; construction and the mode value belong on the same side of it.
- The rationale is the only record of why SplitMode.C was chosen; one copy is safer.

## Implementation Intent
Pin first (a factory test and an injection test cannot exist before the factory, so Phase 1 pins the current wiring and the existing consumer behavior), then add `build_sudachi_tokenizer()` to `chunk_japanese.py`, call it from `__init__`, delete the duplicated comment and the Sudachi imports of `chunk_splitter.py`, retarget the two wiring tests, add the injection and factory tests. The mode stays `object` with its only permitted value recorded in the Protocol docstring.

## Requirements
- `REQ-001`: `chunk_japanese.py` defines `build_sudachi_tokenizer() -> Tokenizer`, which resolves the dictionary with `resolve_sudachi_dict_path()` and returns `Dictionary(dict=...).create()`; `ChunkSplitter.__init__` calls it once and stores the result as `self._tokenizer`; the dictionary resolution and failure timing (at construction) are unchanged.
- `REQ-002`: Sudachi (`sudachipy`) and `resolve_sudachi_dict_path` are imported by exactly one chunk-side module (`chunk_japanese.py`); `chunk_splitter.py` imports neither (it keeps importing `Tokenizer`).
- `REQ-003`: The SplitMode.C rationale appears once in `scripts/rag/ingestion/` (next to `_SPLIT_MODE_C`); the `Tokenizer` Protocol docstring states that the only permitted `mode` is `_SPLIT_MODE_C`.
- `REQ-004`: `normalized_content` and chunk output are unchanged: `TestJapaneseChunkOverlap`, the Japanese Markdown and merge tests and the `TokenizationError` propagation tests pass unmodified.
- `REQ-005`: Tests: the two `TestSudachiResolverWiring` tests assert the resolver value is forwarded verbatim to `Dictionary(dict=...)` through the factory (patch target retargeted); an injection test builds a `ChunkSplitter` with the factory replaced by a stub and no patch of `sudachipy`; a factory test shows the returned object tokenizes a Japanese sentence with `part_of_speech()` and `normalized_form()` available.
- `REQ-006`: `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` names the factory as the construction seam in the module overview sentence, without internals.
- `REQ-007`: Mutation check recorded as evidence: forwarding a different dictionary argument in the factory fails the wiring test; calling the factory twice fails an injection test that counts calls.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Factory; Protocol docstring; single rationale; Sudachi imports | REQ-001, REQ-002, REQ-003, REQ-004; AC-1, AC-2, AC-3 | Verified: Protocols and `_SPLIT_MODE_C` here; `mode: object`; rationale comment present; sole consumer of `_tokenizer` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Call the factory; remove the Sudachi imports and the duplicate comment | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | Verified: imports `resolve_sudachi_dict_path` and `sudachipy.dictionary`; builds the tokenizer inline; duplicate comment (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Retarget wiring tests; add factory and injection tests | REQ-005, REQ-007; AC-4 | Verified: `TestSudachiResolverWiring` patches `cs_mod.resolve_sudachi_dict_path` and `sudachipy.dictionary.Dictionary` (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Modify | Name the factory in the module overview | REQ-006; AC-5 | Verified: section 8.1 describes SplitMode.C use without a seam (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/runtime_paths.py` | `resolve_sudachi_dict_path` precedence is the shared contract; read-only | REQ-001 |
| `scripts/rag/repository.py` | Independent query-side Sudachi wrapper; read-only, out of scope | REQ-002 |
| `.importlinter` | Package-level contracts; no edit | REQ-002 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001, REQ-002): `rg -n "sudachipy|resolve_sudachi_dict_path" scripts/rag/ingestion` hits only `chunk_japanese.py` (and comments); `ChunkSplitter.__init__` has one factory call.
- `AC-2` (REQ-003): `rg -n "longest compound unit" scripts/rag/ingestion` shows one rationale; the Protocol docstring names the permitted mode.
- `AC-3` (REQ-004): overlap, Japanese Markdown, merge and `TokenizationError` tests pass unmodified.
- `AC-4` (REQ-005, REQ-007): the wiring, injection and factory tests pass; the mutations fail them.
- `AC-5` (REQ-006): the docs sentence reads back at intent level.
- `AC-6` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-005`, `REQ-007`: in `tests/rag/ingestion/test_chunk_splitter.py`: `TestSudachiResolverWiring` retargeted to `rag.ingestion.chunk_japanese.resolve_sudachi_dict_path`; `TestSudachiTokenizerSeam` (factory yields a working tokenizer; injection by replacing `build_sudachi_tokenizer` in the splitter module, one call per construction).
- Kept unmodified: `TestJapaneseChunkOverlap`, `TestJapaneseMarkdownChunking`, `TestJapaneseMergeRegression`, the tokenization-error tests.
- Phase 1 pin: the current wiring tests run green before the move.
- Mutation checks recorded as evidence: wrong dictionary argument in the factory; a double factory call.
- Coverage: the factory is covered by the wiring and seam tests.

## Documentation Impact
- `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`: section 8.1 names `build_sudachi_tokenizer()` as the construction seam of the tokenizer used by the mixin. The dictionary precedence rule stays documented where it lives (`scripts/shared/runtime_paths.py`).

## Assumptions
- Keeping `mode: object` and recording the permitted value matches the ragcrv006 intent of keeping third-party types out of annotations (UNK-01).
- The factory runs at the same moment as the inline construction, so `TokenizationError` and dictionary failures keep their timing.
- Step 8b overlap judgments: the chunkrev003 Plan edits `chunk_japanese.py` call sites of `accumulate_items` and `_split_overlong` (other statements); the chunkrev009 Plan edits `chunk_english.py` and the counters in `chunk_splitter.py`; the chunkrev001, 002, 005, 006, 007, 008 and 010 Plans edit other functions of `chunk_splitter.py` (this Plan edits the import block and `__init__`); `test_chunk_splitter.py` gets new classes and retargeted patches: compatible; the chunkrev013 Plan starts after this Plan.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | May a Sudachi type appear in the `Tokenizer` Protocol signature to type `mode` strictly? | Owner decision | Recommendation recorded and taken: no; document the only permitted value | False |
| UNK-02 | Should the query-side `_SudachiTokenizer` share the chunk-side factory? | Would add a `rag.repository` to `rag.ingestion` edge the contracts do not describe; query batch | Left open; reported as an incidental finding | False |
| UNK-03 | Does production run a compiled build (which dictionary does `resolve_sudachi_dict_path` return)? | Deployment runs `uv run`, which resolves `core`; not recorded as intent | Left open; the factory forwards the resolver's value unchanged | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Modify | Medium: tokenizer factory | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: import block and __init__ | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: retargeted patches and new tests | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | Modify | Low: one sentence | 0 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran: imports move from `chunk_splitter.py` to `chunk_japanese.py` (no new package edge); the factory's consumer is `ChunkSplitter.__init__` only; the tokenizer is built once per splitter as before; no operational change.
- Predictable fallout checks: `chunk_splitter.py` shrinks (headroom 3060 B grows); `lint-imports` unchanged; `vulture` none.
- Release units: none.

## Implementation steps
1. **Phase 1: Pin**
   - [ ] Run `TestSudachiResolverWiring`, `TestJapaneseChunkOverlap` and the Japanese chunk tests green (REQ-004).
2. **Phase 2: Factory**
   - [ ] Add `build_sudachi_tokenizer` and the Protocol docstring to `scripts/rag/ingestion/chunk_japanese.py`; edit `scripts/rag/ingestion/chunk_splitter.py`; retarget and extend the tests in `tests/rag/ingestion/test_chunk_splitter.py`; run the mutations (REQ-001, REQ-002, REQ-003, REQ-005, REQ-007).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`; run the docs gates (REQ-006).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Tokenizer seam | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green; mutations fail |
| Imports | Static | `PYTHONPATH=scripts uv run lint-imports`; `rg -n "sudachipy" scripts/rag/ingestion` | Clean; one module |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a retargeted patch silently stops intercepting → **Mitigation**: the wiring assertions use `assert_called_once_with` and would fail on a missed patch.
- **Risk**: the factory changes failure timing → **Mitigation**: called from `__init__` exactly where the inline construction was; the error-propagation tests stay unmodified.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin | Completed | 20261219-120155 | 20261219-120155 | Factory seam added in chunk_japanese; splitter keeps only the factory call. |
| 2 | Factory | Completed | 20261219-120155 | 20261219-120155 | Docs edited per procedure row 4. |
| 3 | Documentation | Completed | 20261219-120155 | 20261219-120155 |  |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-231948_01_scripts_rag_ingestion_chunk_japanese.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231948_02_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231948_03_tests_rag_ingestion_test_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231948_04_docs_21_rag_rag_02_08_ingestion_pipeline-shared.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004511_chunkrev011_sudachi-vocabulary-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190209
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_japanese.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (one named tokenizer factory called from __init__) | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (Sudachi imported by exactly one chunk-side module) | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (one copy of the rationale; record the permitted mode) | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-004 | Constraints (normalized_content must not change) | `scripts/rag/ingestion/chunk_japanese.py` | 2 | AC-1, AC-2, AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-001 | Required Changes (one named tokenizer factory called from __init__) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (Sudachi imported by exactly one chunk-side module) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (one copy of the rationale; record the permitted mode) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-005 | Testing Expectations (wiring through the factory; factory satisfies the Protocol) | `tests/rag/ingestion/test_chunk_splitter.py` | 2 | AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-007 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 2 | AC-4 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` | 3 | AC-5 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-231948 -->
