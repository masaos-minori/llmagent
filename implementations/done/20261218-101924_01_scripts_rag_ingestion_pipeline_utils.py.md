## Goal

Add `ChunkReadCache` (new) to `scripts/rag/ingestion/pipeline_utils.py` as the one place a chunk-file parse is memoized (REQ-001, one `read_chunk_json` parse per file per run).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Re-verified 20261218: the cited lines are unchanged since the evidence revision `632771286` (`check_evidence_freshness.py`); current baselines are 563 tests under `tests/rag/ingestion` and 500 files under `uv run mypy scripts` (the Plan's AC-7 was corrected).
- Overlap judgment: `ingestrev008`/`009`/`010`/`012` declare `after` this Plan (sequencing dependency); `chunkrev007`/`010`/`012` edit other definitions of this module — compatible, no shared lines.
- The file identity `(st_mtime_ns, st_size)` is the Plan's chosen staleness test; `OSError` from `stat` or read propagates and is never cached (Plan Design, error-handling bullet).

## Design decisions
- Memo key is `(path, st_mtime_ns, st_size)` so an edited file is re-read; a stored `ChunkFormatError` is re-raised as the same exception object so every `except ChunkFormatError` site behaves as before.
- The cache calls `read_chunk_json` by module-global name, so a patch of `pipeline_utils.read_chunk_json` observes every parse (required by the counting test).
- One `threading.Lock` guards the memo dict; a racing miss may parse twice but never corrupts the memo (Plan Design, concurrency bullet).

## Alternatives considered
- Per-stage caches: rejected — three copies of the same memo drift against the reader contract, which is the Problem this Plan removes.
- Option A (validated documents in `group`'s return): rejected in the Plan's UNK-01; changes four signatures and 20 group-building test sites.

## Implementation
### Target file
`scripts/rag/ingestion/pipeline_utils.py`

### Procedure
- Add class `ChunkReadCache` (new) after `read_chunk_json` (`pipeline_utils.py:240`): `__call__(self, path: Path) -> ChunkDocument` and `clear(self) -> None`.
- Leave `read_chunk_json`, `validate_generation`, and every generation helper byte-identical.

### Method
- `__call__`: `stat` the path, build the key, then under the lock: return a memoized `ChunkDocument`, re-raise a memoized `ChunkFormatError`, or parse via a module-global `read_chunk_json(path)` call and store the result (or the raised `ChunkFormatError`) under the key.
- `clear()`: empty the memo dict under the lock.

### Details
- Module is 18826 B today (gate 32768 B); the class adds well under the headroom.
- Annotate the callable shape as `Callable[[Path], ChunkDocument]` (`typing` is already imported in the module or add the import when needed).
- No new import edge from or to this module (Plan Design, import-graph bullet); `lint-imports` contracts stay untouched.

## Compatibility considerations
- No existing call site changes in this document; `validate_generation`'s own `read_chunk_json` call (writer side) stays direct (REQ-001 scope).
- Constructor injection in `chunk_grouping.py`, `file_routing.py`, `embedding.py` and ownership in `ingester.py` belong to seq 02-05.

## Security considerations
N/A: no new input surface, no persistence, no secrets.

## Rollback considerations
N/A: revert the commit (the class has no dependents before seq 02-05 land).

## Validation plan
| Target File/Module | Testing Strategy | Tool / Command | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/pipeline_utils.py` | Unit tests of the cache (written in seq 06) | `uv run pytest tests/rag/ingestion/test_chunk_read_once.py tests/rag/ingestion/test_pipeline_utils_strict.py -q` | Green: memo hit, failure memo, identity change, clear |
| Module gates | Static | `uv run ruff check`; `uv run mypy scripts`; `uv run python tools/check_module_size.py` | Green; module under 32768 B |

## Completion criteria
- `ChunkReadCache` (new) parses a file at most once per cache lifetime, re-raises a remembered `ChunkFormatError`, re-reads on identity change, and `clear()` empties the memo; `test_pipeline_utils_strict.py` is unmodified and green.

## Out of Scope
- `read_chunk_json`'s strictness and the generation helpers (`validate_generation`, manifest and pointer lifecycle); the call-site rewiring (seq 02-05); the unreachable defensive branches (ingestrev008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261218-130817 | 20261218-131053 | Files: scripts/rag/ingestion/pipeline_utils.py |
| 2 | Add the cache unit tests per Validation plan (file owned by seq 06) | Completed | — | 20261218-131053 | N/A: cache unit tests are owned by the seq 06 test file |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131053 | 20261218-134631 | 3e and targeted tests pass (tests/rag/ingestion 565 green); select_cycle_tests escalates to the full suite on changed .md paths, batch mode runs it once at batch end; row 3 closes with the end-of-batch run |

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
- **Requirement ID**: `REQ-001` (add the run-scoped read cache); `REQ-006` (counting test, executed with seq 06)
- **Source issue**: issues/20261214-215045_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261217-175223_ingestrev001_duplicate-chunk-artifact-parsing.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-101924
- **Related target files**: `scripts/rag/ingestion/pipeline_utils.py`
