## Goal
- Make the chunk writer build its envelope values from the constants the chunk reader validates against (`ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE`), keep the written bytes identical, and pin the equality with a test.

## Priority
Medium

## Scope
- **In-Scope**: `scripts/rag/ingestion/chunk_splitter.py` (import block and the three literals in `_build_chunk_payload`); one test in `tests/rag/ingestion/test_chunk_splitter.py` asserting the envelope values and key order of a written payload.
- **Out-of-Scope**: any envelope value, the reader `validate_envelope`, the manifest builder; the file-routing sidecar's `created_by` value (it is a different artifact written by the ingester and is not validated by the chunk reader, UNK-02); `ChunkJsonRaw` and `is_already_processed` (chunkrev012); temp-suffix and `keep=""` literals (chunkrev010); the metadata key duplication (chunkrev007); the crawl writer.
- **Dependencies**: none; the Plans for chunkrev007 and chunkrev010 edit the same payload builder and write path and start from this one (their Plans depend on it).

## Background
`pipeline_utils.py` owns the envelope vocabulary and `validate_envelope` enforces it when a chunk is read; `ChunkSplitter._write_chunk_files` calls `validate_generation` inside the write path, so a mismatch between the writer's literals and the constants would make the splitter delete its own output.

Verified at the evidence revision (HEAD `eefad5978`):
- `_build_chunk_payload` in `scripts/rag/ingestion/chunk_splitter.py` writes `"1"`, `"chunk"` and `"chunk_splitter"` as literals; the module imports eleven other `pipeline_utils` names and none of the envelope constants. The constants are `ENVELOPE_SCHEMA_VERSION = "1"`, `ARTIFACT_TYPE_CHUNK = "chunk"` and `CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CHUNK] = "chunk_splitter"`; the values agree today.
- `crawl_persister.py` builds its envelope from the constants (imported in its module-level `pipeline_utils` import block at lines 18-23; corrected 20261218 in Step 3a - the import is no longer function-local); `pipeline_utils.py` builds the manifest with `ENVELOPE_SCHEMA_VERSION`.
- `uv run python tools/check_contract_drift.py` reports "No drift found" and compares key sets only, so a value drift is invisible to it.
- The existing contract test `TestChunkPayloadKeyContract` asserts the key set and `read_chunk_json` acceptance, not the envelope values or order.

Step 2 corrections to the Issue's wording: `file_routing.py` uses `ENVELOPE_SCHEMA_VERSION` and `ARTIFACT_TYPE_CHUNK` but spells `created_by` as the literal `"rag_ingester"` (a creator that is not in `CREATED_BY_BY_TYPE`), so the Issue's statement that the sidecar writer "does the same" holds only for two of three values; that is out of scope here (UNK-02). `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` states the reader's validation rule (`schema_version` `"1"`, `created_by` `chunk_splitter`); that is a description of enforced behavior and is left unchanged (UNK-03). `chunk_splitter.py` is 29708 B (headroom 3060 B); the import adds about 80 B.

## Problem
- Three envelope values are duplicated between writer and reader with nothing enforcing equality; bumping a constant makes the splitter remove its own output for every source.
- The writer is the only chunk-side writer in the package that spells the values out, which misleads readers.

## Reason for Change
- The constants exist to make an envelope change a one-line edit in one module.
- The chunk batch is about to touch payload vocabulary (chunkrev007), when a value drift is easy to introduce.

## Implementation Intent
Pin the current bytes first (a test of the envelope values and key order), then import three constants and replace three literals, changing nothing else in `_build_chunk_payload`; key order and values stay identical so no manifest hash or generation id changes.

## Requirements
- `REQ-001`: `chunk_splitter.py` imports `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE` and `ENVELOPE_SCHEMA_VERSION` from `rag.ingestion.pipeline_utils` in its existing import block, and `_build_chunk_payload` uses them for `schema_version`, `artifact_type` and `created_by`.
- `REQ-002`: The payload key order and every value stay identical (`schema_version`, `artifact_type`, `created_by`, `generation_id`, then the metadata and chunk fields as today).
- `REQ-003`: A test asserts that a payload written by the real writer has envelope values equal to the three constants and the first four keys in the stated order.
- `REQ-004`: The reader, the manifest builder and `check_contract_drift.py` are unchanged and stay green; no `.importlinter` change.
- `REQ-005`: Mutation check recorded as evidence: restoring one literal with a different value fails the new test.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Import the three constants and use them in `_build_chunk_payload` | REQ-001, REQ-002, REQ-004; AC-1, AC-2 | Verified: literals `"1"`, `"chunk"`, `"chunk_splitter"` in the payload builder; the import block lists eleven `pipeline_utils` names without the envelope constants; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Add the envelope value and order assertion | REQ-003, REQ-005; AC-3 | Verified: `TestChunkPayloadKeyContract` asserts the key set and read acceptance only (checked in Step 3) | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Owner of the envelope constants and `validate_envelope`; read-only | REQ-001, REQ-004 |
| `scripts/rag/ingestion/crawl_persister.py` | Shows the intended pattern | REQ-001 |
| `tools/check_contract_drift.py` | Key-set drift check; must stay green | REQ-004 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | States the reader's validation rule; read back, no edit | REQ-004 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "ENVELOPE_SCHEMA_VERSION|ARTIFACT_TYPE_CHUNK|CREATED_BY_BY_TYPE" scripts/rag/ingestion/chunk_splitter.py` shows the import and the uses; no payload literal for the three keys remains in the module.
- `AC-2` (REQ-002, REQ-004): `TestChunkPayloadKeyContract`, `test_generation_lifecycle.py` and the Markdown snapshot tests pass unmodified; `uv run python tools/check_contract_drift.py` and `PYTHONPATH=scripts uv run lint-imports` clean.
- `AC-3` (REQ-003, REQ-005): the new assertion passes; the mutation fails it.
- `AC-4` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-003`: in `tests/rag/ingestion/test_chunk_splitter.py`, `TestChunkPayloadKeyContract.test_written_chunk_envelope_matches_shared_constants` (written payload: first four keys in order; `schema_version`, `artifact_type`, `created_by` equal `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CHUNK]`). Written first and green against the current code (Phase 1), which doubles as the byte-pin.
- Kept unmodified: the payload key contract test, `test_generation_lifecycle.py`, the snapshot tests.
- Mutation check recorded as evidence: change one literal after the edit; the new test fails.
- Coverage: the changed lines are covered by the existing write-path tests.

## Documentation Impact
- No documentation change. `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` describes the reader's validation (a behavior, not the writer's source literals) and stays as is.

## Assumptions
- The writer keeps no explicit literal for readability (UNK-01); the constants carry the value.
- Step 8b overlap judgments: the chunkrev007 and chunkrev010 Plans edit `_build_chunk_payload`'s other lines and the write path's file names; their Plans start from this one (structured dependencies in those Plans); the chunkrev001 Plan edits comments and docstrings elsewhere in the file: compatible.
- `scripts/` and `tests/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Do maintainers want an explicit `created_by` string kept for on-disk readability? | Value identical either way | Recommendation recorded and taken: use the constant; bytes are identical | False |
| UNK-02 | Should the sidecar's `created_by` literal `rag_ingester` move into `CREATED_BY_BY_TYPE`? | The sidecar is not read by the chunk reader; the creator is not a chunk creator | Left unchanged and reported as an incidental finding (separate issue candidate) | False |
| UNK-03 | Should the doc line that names the validated values point at the constants instead? | It describes enforced behavior | Recommendation recorded and taken: leave it | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: three literals replaced by constants | 8 | High (94% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: one test | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A scale in effect (two files); no new import edge beyond three names from a module the file already imports; no consumer change; no data change (bytes identical); no operational dependency.
- Predictable fallout checks: size +80 B; `vulture` none; no pinned count.
- Release units: none.

## Implementation steps
1. **Phase 1: Pin the envelope**
   - [ ] Add the envelope value and order test to `tests/rag/ingestion/test_chunk_splitter.py`; run it green against the current code (REQ-003).
2. **Phase 2: Use the constants**
   - [ ] Import the three constants in `scripts/rag/ingestion/chunk_splitter.py` and replace the three literals in `_build_chunk_payload`; run `uv run pytest tests/rag/ingestion -q`, `uv run python tools/check_contract_drift.py`, `PYTHONPATH=scripts uv run lint-imports`; run the mutation check (REQ-001, REQ-002, REQ-004, REQ-005).
3. **Phase 3: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` change: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Chunk writer | Unit and file-based | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py -q` | Green, unmodified assertions |
| Contracts | Static | `uv run python tools/check_contract_drift.py`; `PYTHONPATH=scripts uv run lint-imports` | Clean |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: an accidental change of key order alters manifest hashes and forces a generation swap → **Mitigation**: the Phase 1 test pins order and values before the edit.
- **Risk**: a later constant bump breaks tests that hardcode `"1"` → **Mitigation**: out of scope; they test the reader against fixed fixtures by design.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pin the envelope | Completed | 20261219-084959 | 20261219-084959 | Envelope value assertion green against the current code before the edit; mutation recorded. |
| 2 | Use the constants | Completed | 20261219-084959 | 20261219-084959 | Constants imported and used; bytes identical, key order preserved. |
| 3 | Verification and deployment hand-off | Completed | 20261219-084959 | 20261219-102905 | Verification gates green (batch run); Deployment hand-off executed 2026-12-19 at revision 7997039ca: deploy.sh sync, binaries rebuilt, eventbus restarted after canonical schema re-creation. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-224659_01_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004502_chunkrev002_chunk-envelope-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-185402
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (add three constants to the import block; replace the literals) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-002 | Constraints (byte-for-byte output equality) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-004 | Constraints (reader unweakened; import direction valid) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py`, `tests/rag/ingestion/test_generation_lifecycle.py` | Explicit in issue |
| REQ-003 | Testing Expectations (assert the envelope values equal the constants) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-005 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-224659 -->
