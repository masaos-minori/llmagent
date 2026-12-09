## Goal

Add the crawl-side pins that the chunk reader already has, so the canonical key-set rule row 16 adds to
`read_crawl_json()` is regression-locked and the two readers stay symmetric (REQ-006 single canonical
envelope key set).

## Scope
**Release unit**: N/A: not part of a release unit

- `tests/rag/ingestion/test_pipeline_utils_strict.py`: add `test_crawl_extra_key_raises` (new) to
  `TestReadCrawlJson` (mirrors the chunk pin `test_extra_key_raises` at `:190-194`).
- Add crawl-side mirrors of the three chunk-only envelope pins in `TestEnvelopeValidation`: wrong-type
  envelope value (`:267-272`), malformed `generation_id` (`:300-305`), and a pre-envelope payload
  (`:313-317`).
- No pin is flipped: the existing crawl pins already use a canonical payload.

## Assumptions
- Row 16 (`scripts/rag/ingestion/pipeline_utils.py`) lands first; the crawl extra-key pin is written against
  the rejecting reader.
- Re-verification at HEAD `70d4833ce` refutes the frozen row's premise that a "crawl-reader strict-rejection
  pin" must be flipped to canonical acceptance: `CRAWL_PAYLOAD` (`:32-45`) already carries all four envelope
  keys, `TestReadCrawlJson.test_success_case` (`:71-81`) reads it, and no pin asserts that crawl accepts
  unknown keys. The chunk exact-set pins (`:190-194`) already exist too. The Plan records this in REQ-006 and
  its Blocker Log (owner-approved residual-pin scoping).
- Frozen row 19 cites `test_pipeline_utils_strict.py:59-90`; at HEAD the crawl class is `:70-144`. Frozen rows
  are not rewritten (Plan Freeze); the symbols are re-verified by name here.
- `tests/rag/ingestion/` is not a test-taxonomy classified area (`tools/check_test_taxonomy.py:66-70` lists
  only `tests/agent`, `tests/shared`, `tests/mcp_servers/mdq`), so no marker is required in this file.

## Design decisions
- Reuse the chunk pin's exact shape (`data["unknown_field"] = "bad"` plus `match="Unknown keys"`): symmetry
  between the two readers is the point of AC-006, and identical fixture keys make a future divergence obvious.
- Mirror the chunk-only envelope pins rather than restating them for both readers in one parametrized test:
  `test_missing_envelope_key_raises_for_both_readers` (`:256-265`) already covers the both-reader case for
  missing keys, and the remaining three are value-shape checks whose payload differs per reader.
- Keep `_ENVELOPE_KEYS` (`:251`) as the payload-comprehension source for the new pre-envelope pin instead of
  importing `ENVELOPE_KEYS` from the module under test: the local list is already the pinned copy of the
  constant, and importing the constant would let a wrong constant satisfy its own pin.

## Alternatives considered
- Flip `test_extra_key_raises` into a both-reader parametrized test — rejected: it would rewrite an existing
  green pin whose id other tooling (the test-taxonomy report grouping) already reports, for no added coverage.
- Add a pin asserting the crawl reader accepts unknown keys — rejected: that pins the behavior row 16 removes.
- Parametrize `_ENVELOPE_KEYS` from `pipeline_utils.ENVELOPE_KEYS` — rejected (see Design decisions).

## Implementation
### Target file
`tests/rag/ingestion/test_pipeline_utils_strict.py`
### Procedure
- In `TestReadCrawlJson`, add `test_crawl_extra_key_raises` (new) that copies `CRAWL_PAYLOAD`, sets
  `data["unknown_field"] = "bad"`, and asserts `pytest.raises(ChunkFormatError, match="Unknown keys")` from
  `read_crawl_json(_make_tmp_file(tmp_path, data))`.
- In `TestEnvelopeValidation`, add `test_wrong_type_envelope_value_raises_for_crawl` (new)
  (`@pytest.mark.parametrize("key", _ENVELOPE_KEYS)`, `data[key] = 1`, `match="envelope"`),
  `test_malformed_generation_id_is_rejected_for_crawl` (new) (reuse the `["XYZ", "0123456789ABCDEF", "short",
  "0" * 17]` value list, `match="generation_id"`), and
  `test_pre_envelope_crawl_payload_is_rejected` (new) (drop every `_ENVELOPE_KEYS` entry, `match="envelope"`).
- Do not modify any existing pin.
### Method
Four new test functions; existing fixtures (`_make_tmp_file`, `CRAWL_PAYLOAD`, `_ENVELOPE_KEYS`) are reused.
### Details
- The new crawl pre-envelope pin must drop the envelope keys before the missing-domain-key check can fire:
  `CRAWL_PAYLOAD` keeps every domain key, so the raise comes from `validate_envelope`, which is the message
  being pinned.
- The extra-key pin must keep every domain key present, otherwise the missing-key branch reports first.

## Compatibility considerations
- Test-only file; it only tightens coverage. The extra-key pin is the counterpart of row 16's behavior flip,
  so the two commits must land together.
- Existing crawl fixtures carry no extra key (row 16's Assumptions), so no other ingestion test needs editing.

## Security considerations
N/A: test-only change. The new pins assert that unexpected keys in an ingestion artifact are rejected rather
than silently accepted.

## Rollback considerations
N/A: revert the commit together with row 16's reader change.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| New pins | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py -k "extra or crawl"` | the crawl extra-key pin and the three crawl mirrors pass |
| Existing pins | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py` | unchanged, green |
| Mutation check | remove the `extra = actual_keys - ...` block from `read_crawl_json` locally, run the extra-key pin, then revert | the pin fails (AC-006) |
| Lint | `uv run ruff check tests/rag/ingestion/test_pipeline_utils_strict.py` | clean |

## Completion criteria
- Both readers reject an unknown key with a message naming `Unknown keys` (AC-006).
- Both readers reject a wrong-type envelope value, a malformed `generation_id`, and a payload missing the
  envelope (AC-006).
- No pre-existing pin in this module is modified.

## Out of Scope
- `scripts/rag/ingestion/pipeline_utils.py` (row 16).
- `tests/rag/ingestion/test_crawl_persister_lang.py` (row 20) and
  `tests/rag/ingestion/test_file_routing.py` (row 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the crawl unknown-key pin | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Add the three crawl-side envelope mirrors | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 3 | Run the mutation check and the validation sequence (`rules/toolchain.md`) | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |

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
- **Requirement ID**: REQ-006 (one canonical envelope key set, pinned symmetrically on both readers)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `tests/rag/ingestion/test_pipeline_utils_strict.py`
