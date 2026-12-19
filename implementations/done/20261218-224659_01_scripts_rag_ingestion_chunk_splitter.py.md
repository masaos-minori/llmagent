## Goal

Make `scripts/rag/ingestion/chunk_splitter.py` build its chunk envelope from the shared constants the chunk reader validates against (REQ-001: import and use the three constants), keeping the written bytes identical (REQ-002), and pin the equality with the companion test (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit

- Modify: `scripts/rag/ingestion/chunk_splitter.py` — import block plus the three envelope literals in `_build_chunk_payload`.
- Companion test file: `tests/rag/ingestion/test_chunk_splitter.py` — the new envelope assertion (Plan row 2, covered here per the companion rule).

## Assumptions

- Adversarial verification (20261218) against HEAD `09c92f60d` confirmed the Plan claims: the literals `"1"`, `"chunk"`, `"chunk_splitter"` at `chunk_splitter.py:628-630`; the eleven-name `pipeline_utils` import block at `:36-48` with none of the envelope constants; `ENVELOPE_SCHEMA_VERSION = "1"` (pipeline_utils.py:28), `ARTIFACT_TYPE_CHUNK = "chunk"` (`:30`) and `CREATED_BY_BY_TYPE` mapping the chunk type to `"chunk_splitter"` (`:31-33`); `TestChunkPayloadKeyContract` at `test_chunk_splitter.py:972` asserts key sets and read acceptance only.
- `check_evidence_freshness.py` flagged `crawl_persister.py` and `pipeline_utils.py` as changed since the evidence revision; re-verified and the Plan Background was corrected in Step 3a: `crawl_persister.py` now imports the envelope constants in its module-level block (lines 18-23), not function-locally. The intended-pattern claim still holds.
- Cross-plan overlap: `chunk_splitter.py` (11 Frozen Plans) and `test_chunk_splitter.py` (8) — sequencing dependencies: the chunkrev007 and chunkrev010 Scope Dependencies state they "edit the same payload builder and write path and start from this one"; `tools/compute_plan_dependency_order.py` reports this Plan `Ready` at position 2 after the already-completed chunkrev001 procedures. No conflict.
- `file_routing.py` writes `created_by` as the literal `"rag_ingester"` (lines 354, 363) — confirmed out of scope per the Plan (UNK-02 sidecar finding, separate issue candidate).

## Design decisions

- Replace values with the constants the reader enforces, so a future constant change propagates to the writer instead of making the splitter delete its own output (Plan Background: `_write_chunk_files` validates through `validate_generation`).
- Bytes-identical requirement: the new companion assertion is written first and must pass against the current code, doubling as the byte-pin (REQ-003, Plan Tests).

## Alternatives considered

N/A: the Plan fixed the constant import (UNK-01 recommendation); keeping a spelled-out `created_by` string was the rejected alternative (values identical either way).

## Implementation
### Target file
`scripts/rag/ingestion/chunk_splitter.py`

### Procedure
1. Add `ARTIFACT_TYPE_CHUNK`, `CREATED_BY_BY_TYPE` and `ENVELOPE_SCHEMA_VERSION` to the existing `from rag.ingestion.pipeline_utils import (...)` block at `:36-48` (alphabetical position per ruff isort rules).
2. In `_build_chunk_payload` (`:617`), replace the literal values at `:628-630`: `schema_version` gets `ENVELOPE_SCHEMA_VERSION`, `artifact_type` gets `ARTIFACT_TYPE_CHUNK`, `created_by` gets `CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CHUNK]`. Key order and all other values stay identical (REQ-002).

### Method
Three-name import addition plus three value substitutions; no signature, contract, or `.importlinter` change (REQ-004). Size impact about +80 B against the 3060 B headroom (Plan Design).

### Details
The constants already equal the current literals in `pipeline_utils.py:28-33`, so the written bytes do not change; `check_contract_drift.py` compares key sets only and cannot see a value drift (Plan Background), which is why the companion value assertion is the safeguard.

### Companion test files
- `tests/rag/ingestion/test_chunk_splitter.py`
  - Procedure: In `TestChunkPayloadKeyContract`, add `test_written_chunk_envelope_matches_shared_constants` (new): a payload written by the real writer has its first four keys in the order `schema_version`, `artifact_type`, `created_by`, `generation_id`, and the first three values equal `ENVELOPE_SCHEMA_VERSION`, `ARTIFACT_TYPE_CHUNK` and `CREATED_BY_BY_TYPE[ARTIFACT_TYPE_CHUNK]` (REQ-003). Write it first and run it green against the current code (Plan phase 1), then make the code change.
  - Validation: `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py -q` green; mutation check with evidence recorded and restore: replace one constant use with a different literal value — the new test fails (REQ-005, AC-3). `test_generation_lifecycle.py` and the Markdown snapshot tests pass unmodified (AC-2).

## Compatibility considerations

Written bytes identical, so no generation retirement (REQ-002); the reader, manifest builder and `check_contract_drift.py` stay unchanged (REQ-004); no docs change in this Plan (UNK-03: the rag_02_03 reader-rule sentence stays).

## Security considerations

N/A: no trust-boundary change; the values themselves are unchanged.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_generation_lifecycle.py -q` — green, unmodified assertions (Plan Validation plan).
- `uv run python tools/check_contract_drift.py` and `PYTHONPATH=scripts uv run lint-imports` — clean (AC-2).
- `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` — green (AC-4).

## Completion criteria

- AC-1: the rg for the three constant names in `chunk_splitter.py` shows the import and the uses, with no payload literal for those keys left.
- AC-2/AC-3: contract, lifecycle and snapshot tests green unmodified; the new envelope assertion green; the mutation result recorded.

## Out of Scope

`validate_envelope`, the manifest builder, the `file_routing.py` sidecar `created_by` literal (UNK-02), `ChunkJsonRaw` and temp-suffix literals (chunkrev010 / chunkrev012 rows), and the crawl writer.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261219-084959 | 20261219-084959 | Three constants added to the pipeline_utils import block (isort order); _build_chunk_payload uses the constants; key order and all other values unchanged. |
| 2 | Add or update tests per Validation plan (companion `tests/rag/ingestion/test_chunk_splitter.py`) | Completed | 20261219-084959 | 20261219-084959 | test_written_chunk_envelope_matches_shared_constants written first and green against the current code; mutation recorded: replacing ENVELOPE_SCHEMA_VERSION with '2' failed both envelope tests; restored. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261219-084959 | 20261219-084959 | check_contract_drift clean, lint-imports 10 kept, mypy clean; full batch gates green. Mutation result recorded in step 2. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A per plan UNK-03: no docs change in this plan. |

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
- **Requirement ID**: `REQ-001` (import and use the constants), `REQ-002` (bytes identical), `REQ-004` (reader and checkers unchanged); via the companion row also `REQ-003` (envelope value test), `REQ-005` (mutation evidence)
- **Source issue**: issues/20261215-004502_chunkrev002_chunk-envelope-literals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-185402_chunkrev002_chunk-envelope-literals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-224659
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tests/rag/ingestion/test_chunk_splitter.py`
