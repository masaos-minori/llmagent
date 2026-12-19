## Goal

Make `scripts/rag/ingestion/pipeline_utils.py` the single owner of the temp-file suffix and the leftover-name rules: one temp suffix constant and `temp_path_for` (new), a `leftover_temp_files` (new) helper composed from the module's suffix constants, `write_pointer` using the helper, and `cleanup_other_generations(keep: str | None)` expressing retire-all explicitly (REQ-001, REQ-002, REQ-003), with every name on disk unchanged (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/pipeline_utils.py` — the temp suffix constant, `temp_path_for` (new), `leftover_temp_files` (new), the temp composition in `write_pointer` (`:496`), and the `keep` parameter of `cleanup_other_generations` (`:505-527`).
- Companion files (own procedures in this Plan): `scripts/rag/ingestion/chunk_splitter.py` (seq 02), `tests/rag/ingestion/test_generation_lifecycle.py` (seq 03).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims with current anchors: the `.tmp` literal appears at five sites in three groups — the three globs of `_clear_leftover_temp_files` (`chunk_splitter.py:346-348`), the manifest and chunk temp names in `_write_chunk_files` (`:543`, `:547`), and `write_pointer` (`pipeline_utils.py:496`); the globs restate the three suffixes already constant-ized here (`_MANIFEST_SUFFIX` at `:41`, `_POINTER_SUFFIX` at `:42`); `cleanup_other_generations`' regex requires 16 hex characters, so `keep=""` deletes every generation only by accident of the regex (`:513-519`), and the empty-rebuild branch of `_write_chunk_files` (`chunk_splitter.py:531`) is its only empty-string caller.
- The Plan's wording corrections stand as recorded (Step 2): literal count five, and leftover cleanup is only partly untested (`test_leftover_temp_removed_by_next_run` covers a chunk temp leftover; none covers a manifest or pointer temp leftover).
- `check_evidence_freshness.py` flagged `pipeline_utils.py` and `docs/21_rag/rag_02_07_ingestion_pipeline-utils.md` as changed since the evidence revision: the module grew through the 20261218 merge batch, which shifted the line numbers the Plan cites (anchors re-verified above); the docs sentence naming the generation helpers (line 71) is intact and is the seq 04 target. No Plan correction needed.
- Glob metacharacters in a stem remain a pre-existing hole the Plan leaves open (UNK-03); `leftover_temp_files` (new) inherits the same glob semantics as today (no new escaping).
- Landing order: the Plan's Scope Dependencies place this Plan after chunkrev002 (envelope literals in `_write_chunk_files`) and chunkrev008 (the skip path and the helper's neighbors); both procedures (`implementations/20261218-224659_01_...`, `implementations/20261218-230741_01_...`) are generated. `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 10. Sequencing dependency, not a conflict.

## Design decisions

- Keyword option (Plan UNK-01 recommendation): a named suffix constant plus two helpers in the module that already owns the naming builders, so `chunk_splitter.py` keeps only call sites (REQ-001, REQ-002).
- `keep: str | None` with `None` meaning retire-all replaces the accidental `keep=""` semantics with an explicit contract (REQ-003); the normal path keeps passing the active id.

## Alternatives considered

N/A: the escape-the-stem variant and leaving `keep=""` are recorded and rejected in the Plan (UNK-01, UNK-03).

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`

### Procedure
1. Before editing the code, land the seq 03 pinning tests (TestGenerationCleanupHelpers, with the keep-semantics and leftover parts written against today's call shape) green against the current code (Plan phase 1).
2. Define the temp suffix constant (Plan name TEMP_SUFFIX; match the private-constant style of the adjacent `_MANIFEST_SUFFIX` and `_POINTER_SUFFIX` at `:41-42`) and `temp_path_for(final: Path) -> Path` returning `final.with_name(final.name + <suffix>)` (REQ-001).
3. Use `temp_path_for` (new) in `write_pointer` (`:496`) in place of the inline `+ ".tmp"` composition (REQ-001).
4. Add `leftover_temp_files(chunk_dir: Path, stem: str) -> list[Path]` composing the chunk, manifest and pointer temp globs from this module's suffix constants (`{stem}-*.json{suffix}`, `{stem}-*{_MANIFEST_SUFFIX}{suffix}`, `{stem}{_POINTER_SUFFIX}{suffix}`), returning an empty list when `chunk_dir` does not exist (REQ-002).
5. Change `cleanup_other_generations` (`:505`) to `keep: str | None`: when `keep is None`, skip no generation (delete every matched generation file and manifest of the stem); otherwise the existing `match["gen"] == keep` exclusion (REQ-003). Keep the docstring and per-file error handling as is.

### Method

Two new helpers, one constant, one parameter type widening; composed names are byte-identical to today's literals (REQ-004).

### Details

The glob shapes must stay exactly as today's three globs (`chunk_splitter.py:346-348`) — the round-trip test in seq 03 writes a manifest temp through the writer helper and recovers it through `leftover_temp_files` (new), pinning the agreement (REQ-007). The 16-hex regex itself is unchanged; only the exclusion branch gains the `None` case.

## Compatibility considerations

Names on disk unchanged; `TestGenerationScopedLayout`, the atomic-write tests and the lifecycle tests pass unmodified, `check_contract_drift.py` clean (REQ-004). Both callers of `cleanup_other_generations` are in `chunk_splitter.py` and are updated by seq 02 in the same batch (REQ-003).

## Security considerations

N/A: file-name composition refactor; no new I/O or trust-boundary change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_generation_lifecycle.py -q` — green at each phase (Plan phases 1-2).
- Mutation check with evidence recorded and restore: changing the manifest suffix constant keeps the writer-to-recovery round trip green (both sides read the constant); removing the `None` branch fails the retire-all test (REQ-007, shared with seq 03).
- `uv run python tools/check_contract_drift.py`, `uv run python tools/check_module_size.py`, `uv run mypy scripts`, `uv run ruff check`, `uv run pytest tests/rag/ingestion -q`, `uv run python tools/run_validation_gates.py` — green (Plan phase 4).

## Completion criteria

- AC-1: `.tmp` exists as exactly one constant in `scripts/rag/ingestion/`; `write_pointer` and both `_write_chunk_files` temp sites use `temp_path_for` (new) (via seq 02).
- AC-2: `leftover_temp_files` (new) is the only place the three temp-glob shapes appear (via seq 02 deleting the literal globs).
- AC-3: `keep: str | None` with explicit retire-all; no call site passes an empty string (via seq 02).

## Out of Scope

Any name written to disk, the generation naming scheme, the publish order, envelope literals (chunkrev002), the skip path (chunkrev008), crawl-side names, and glob metacharacters in a stem (UNK-03).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-120144 | 20261219-120144 | Implemented per REQ-001 to REQ-003. _TEMP_SUFFIX constant, temp_path_for and leftover_temp_files added, write_pointer composes its temp name through the helper, cleanup_other_generations accepts None as the explicit retire-all case. Line citations shifted from the frozen evidence revision, constructs verified, treated as shift-only. |
| 2 | Add or update tests per Validation plan (seq 03 test row) | Completed | 20261219-120144 | 20261219-120144 | Phase 1 keep and retire-all tests green against unchanged code, helper-shape tests land with this edit per seq 03. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-120144 | 20261219-120144 | Mutation 1 evidence, changing the manifest suffix constant keeps the round-trip test green as claimed, both sides read the constant. Mutation 2 finding, the mutation as stated, removing the None guard, is behaviorally neutral at runtime, gen never equals None, so the target test stays green. The semantic mutation, None flipped to keep-all, fails the retire-all test, assert 0 == 6, proving the test pins the documented contract. Restored from a /tmp backup, 20 passed. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Docs page handled by seq 04 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Requirement ID**: `REQ-001` (single temp suffix and helper), `REQ-002` (leftover helper), `REQ-003` (explicit retire-all), `REQ-004` (names on disk unchanged); shared mutation evidence under `REQ-007`
- **Source issue**: issues/20261215-004510_chunkrev010_generation-vocabulary-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-190114_chunkrev010_generation-vocabulary-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-231510
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`, `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py`
