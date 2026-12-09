## Goal

Close the remaining artifact key-set asymmetry in `scripts/rag/ingestion/pipeline_utils.py`: the chunk reader
rejects unknown keys but the crawl reader accepts any key, so give `read_crawl_json()` the same canonical
plus domain-set rule and make the key-set wording match the code (REQ-006 single canonical envelope key set,
REQ-001 stale comments and docstrings match signatures and behavior).

## Scope
**Release unit**: N/A: not part of a release unit

- `scripts/rag/ingestion/pipeline_utils.py:196-210` (`read_crawl_json`): after the missing-key check and
  before `validate_envelope(...)`, add the same unknown-key rejection the chunk reader uses:
  `extra = actual_keys - required_keys - ENVELOPE_KEYS` → `ChunkFormatError("Unknown keys in crawl payload: ...")`.
- Fix the key-set wording: the crawl reader's `# Exact key-set check` comment at `:196` is false today (only
  missing keys are checked), and the `read_crawl_json`/`read_chunk_json` docstrings state no key-set rule at
  all (`:177-180`, `:236-239`). State the canonical plus domain-set rule in both docstrings.
- Items already satisfied at HEAD `70d4833ce` and therefore verified, not re-implemented: the canonical set
  (`ENVELOPE_KEYS` at `:34-36`, four keys), the crawl reader accepting it (`validate_envelope` at `:209`), and
  the chunk reader validating canonical plus domain keys (`:271-275`).

## Assumptions
- The Plan's re-verification records that the envelope definition and both acceptance halves landed after the
  Plan's evidence revision, mainly through the ragrem007 and ragrem003 plans; the only residual drift at HEAD
  is the missing crawl-side unknown-key rejection and the key-set wording.
- No production writer emits keys outside the canonical plus crawl domain set: the only crawl writers are
  `scripts/rag/ingestion/crawl_persister.py:57-116` (`save()`) and `:129-177` (`save_http()`), which write
  exactly the eight domain keys plus the four envelope keys produced by `_crawl_envelope()` (`:29-44`).
- The only reader consumer is `scripts/rag/ingestion/chunk_splitter.py:466`
  (`read_crawl_json(src_path)`), which reads files written by those writers.
- Existing test crawl payloads use only the canonical plus domain keys
  (`tests/rag/ingestion/test_pipeline_utils_strict.py:33-45`,
  `tests/rag/ingestion/test_chunk_splitter.py:597-616` and `:1020-1034`,
  `tests/rag/ingestion/test_rag_ingestion_pipeline.py:104-113` and `:327-337`), so the new rejection must not
  break them; confirm this by running the ingestion test package before finishing.
- Frozen row 16 cites `:180` exemption, `:103-115` crawl exact set, and `:233-237` `ChunkJsonRaw`; at HEAD the
  corresponding sites are the crawl key check at `:196-209`, the chunk exemption at `:271-275`, and
  `ChunkJsonRaw` at `:311-333`. Frozen rows are not rewritten (Plan Freeze); the symbols are re-verified by
  name here.

## Design decisions
- Reuse the chunk reader's exact form of the check (`actual_keys - required_keys - ENVELOPE_KEYS`) so both
  readers express one rule with one constant: `ENVELOPE_KEYS` is the only exemption list, which is what
  REQ-006 means by a canonical key set (AC-006).
- Keep the check before `validate_envelope(...)`, matching the chunk reader's order (missing keys, then
  unknown keys, then envelope): a payload with both problems reports the key-set error first, which is the
  cheaper diagnostic for a malformed artifact.
- Wording fix instead of new constants: `required_keys` stays a local literal in each reader, because the two
  domain sets genuinely differ and hoisting them into module constants would create a second source of truth
  for `ChunkJsonRaw` (`:311-333`), which already lists the domain keys plus the envelope keys.

## Alternatives considered
- Reject unknown crawl keys after `validate_envelope(...)` — rejected: it diverges from the chunk reader's
  order for no diagnostic gain and makes the two readers harder to compare.
- Hoist the crawl and chunk key sets into module-level frozensets and derive `ChunkJsonRaw` from them —
  rejected for this Plan: it enlarges the edit and duplicates a shape `ChunkJsonRaw` already states; record
  it as a follow-up candidate, not a frozen-row change.
- Leave the crawl reader permissive and only fix the comment — rejected: the asymmetry is the finding
  (Plan Background), and a comment that matches a permissive reader still leaves two readers with different
  contracts.

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`
### Procedure
- In `read_crawl_json()`, after `missing = required_keys - actual_keys` and its raise (`:205-208`), insert the
  `extra = actual_keys - required_keys - ENVELOPE_KEYS` check and its `ChunkFormatError` raise, using the
  message text `Unknown keys in crawl payload: {sorted(extra)}`.
- Update the crawl reader's `# Exact key-set check` comment so it describes the two checks, and mirror the
  chunk reader's comment at `:247`.
- Extend both reader docstrings with one sentence each: the accepted key set is the domain keys plus
  `ENVELOPE_KEYS`, and any other key raises `ChunkFormatError`.
### Method
One guard block plus comment and docstring text; envelope validation and per-field validation are untouched.
### Details
- `sorted(extra)` keeps the message deterministic, matching the chunk reader (`:274`) and the missing-key
  message at `:208`.
- `ENVELOPE_KEYS` is already in scope in this module and used by the chunk reader, so no import changes.
- `CrawlDocument` construction (`:222-232`) does not read unknown keys, so the change is purely a rejection.

## Compatibility considerations
- Behavior flip for malformed input only: a crawl payload carrying an extra key now raises instead of being
  silently accepted. No production writer does this (Assumptions), and the reader already rejects a missing
  domain key, so a writer that adds a key must also add it to the domain set and `ChunkJsonRaw`.
- Persisted crawl artifacts written before this change are unaffected as long as they carry no extra key,
  which the writer scan confirms.
- `docs/21_rag/rag_05_04-error-handling-reference.md` states the exemption rule as chunk-only and
  three-key-exempt; row 31 updates it in the same Plan.

## Security considerations
N/A for new attack surface: the change tightens input acceptance. No path, credential, or network handling is
touched, and no value from an unknown key is ever read.

## Rollback considerations
N/A: revert the commit together with row 19's pins, so the reader and its pins always move together.

## Validation plan
| Check | Command | Expected outcome |
|---|---|---|
| Crawl rejection | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py -k extra` | the new crawl pin and the existing chunk pin both pass (row 19) |
| Envelope pins | `uv run pytest tests/rag/ingestion/test_pipeline_utils_strict.py -k envelope` | unchanged, green |
| Writer-to-reader flow | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py tests/rag/ingestion/test_rag_ingestion_pipeline.py tests/rag/ingestion/test_crawl_persister_lang.py` | no new failure: real writer output still reads |
| Ingestion suite | `uv run pytest tests/rag/ingestion/` | unchanged except the new pins |
| Lint/type | `uv run ruff check scripts/rag/ingestion/pipeline_utils.py`; `uv run mypy scripts/rag/ingestion/pipeline_utils.py` | clean |

## Completion criteria
- `read_crawl_json()` raises `ChunkFormatError` naming `Unknown keys` for a payload with an extra key, and the
  message is sorted and deterministic (AC-006).
- Both readers' accepted key sets are expressed as domain keys plus `ENVELOPE_KEYS`, and both docstrings say
  so (AC-001, AC-006).
- No existing crawl or chunk fixture starts failing.

## Out of Scope
- `tests/rag/ingestion/test_pipeline_utils_strict.py` (row 19).
- `scripts/rag/ingestion/crawl_persister.py` (row 17) and `scripts/rag/ingestion/chunk_splitter.py` —
  read-only references for the writer side.
- `scripts/rag/ingestion/file_routing.py` sidecar keys (row 18).
- Hoisting the domain key sets into module constants (follow-up candidate).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the crawl-side unknown-key rejection | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 2 | Fix the key-set comment and both reader docstrings | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 3 | Confirm the row 19 pins and the writer-to-reader runs pass | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |
| 4 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-012600 | 20261210-012600 | Closed 2026-12-10 in memo3 batch: Phase 3 landed; crawl reader gained unknown-key rejection, sidecar gained artifact_type from canonical constants; row 17 verified with no edit; 1046 tests/rag passed; ruff/mypy(51 src) clean |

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
- **Requirement ID**: REQ-001 (stale comments and docstrings match signatures and behavior), REQ-006 (one
  canonical envelope key set across writers and readers)
- **Source issue**: `issues/20261125-093155_ragrem010_rag-contract-drift-ci.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-085855_ragrem010_rag-contract-drift-ci.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-220912
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`
