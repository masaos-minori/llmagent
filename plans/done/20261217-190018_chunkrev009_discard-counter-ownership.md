## Goal
- Move the per-file discard accumulator to `ChunkSplitter`, the module that resets and reports it, give the mixins one host-provided recording hook instead of shared attributes, make the reset boundary explicit and tested, and document the approximation and the two measurement bases, without changing any reported number.

## Priority
Medium

## Scope
- **In-Scope** (minimal option, recommendation taken in UNK-01): `scripts/rag/ingestion/chunk_splitter.py` (counters, a recording hook and a reset method on `ChunkSplitter`; the heading and code increment sites call the hook; `_build_chunk_list` calls the reset); `scripts/rag/ingestion/chunk_english.py` (remove the counter declarations and the stale justification comment; the post-filter calls the host hook); tests; `docs/21_rag/rag_05_03-logging.md`.
- **Out-of-Scope**: the per-file value object returned by `_build_chunk_list` (cleaner, touches every site, recorded as UNK-01); what counts as a discard and making the code path's item count exact; the Japanese path's own discard vocabulary (UNK-02); the formatter limitation for `extra=` fields; module placement of the mixins (chunkrev013).
- **Dependencies**: none on other Plans; the chunkrev013 Plan (module split) starts from this ownership (its Plan depends on this one).

## Background
`_discarded_count` and `_discarded_chars` are class attributes of `ChunkEnglishMixin`, incremented by the English post-filter, the heading path and the code path, reset in `ChunkSplitter._build_chunk_list` and read in `ChunkSplitter.process_file` for the per-file discard record.

Verified at the evidence revision (HEAD `eefad5978`):
- Declaration and ownership disagree as the Issue states: the mixin declares the counters and writes one of the four increment sites; the splitter resets, reads and writes the other sites; `ChunkJapaneseMixin` does not touch them.
- The class-level default is justified by a comment about `object.__new__` splitters; `rg` finds `object.__new__` only in two test docstrings saying the opposite, and no test builds `ChunkEnglishMixin` bare, so the justification is stale (`ChunkEnglishMixin` appears only as `ChunkSplitter`'s base).
- A direct call of `_chunk_code` accumulates across calls (it does not reset), and `TestCodeChunkSizeBound` calls it directly; nothing marks the counters as valid only between `_build_chunk_list` and `process_file`.
- The code path adds `_approx_discarded_block_count`, documented in code as best effort (the character total is exact, the item count is approximate); `docs/21_rag/rag_05_03-logging.md` documents `discarded_count` without that caveat. The English path measures the stopword-stripped length, the heading path the raw section length.
- An instance counter cannot make a directly called chunker independent of earlier calls unless the call resets, and a reset inside nested chunker calls would erase the parent's totals; only a value object or a per-call return value gives that guarantee. The Issue's acceptance wording ("a chunker called directly cannot report another call's totals") is therefore met here at the documented boundary (`_build_chunk_list` resets), not per chunker method.

Step 2 corrections to the Issue's wording: the Issue's note that the English sentence path never participates in discard counting is wrong (the post-filter in `_chunk_english` counts every merged chunk, sentence-derived ones included; see the chunkrev004 Plan). The mixin still needs a way to record a discard, so it gets a host-provided hook (like its existing `_settings` contract) rather than a declaration of the counters; mypy requires the declaration of whatever the mixin calls.

## Problem
- State reset and reported by one module is declared in a sibling mixin; the mixin's stated reason for it is stale.
- The lifetime of the counters is implicit; a direct chunker call inherits earlier totals.
- The operator-facing page omits that the code path's item count is an estimate and that the two paths measure different bases.

## Reason for Change
- The data model of `ChunkSplitter` should not be spread across two mixin modules.
- A hidden reset contract is a test-correctness hazard for future direct-call tests.
- The approximation is documented in code but not where operators read.

## Implementation Intent
Keep every number identical. Add `_record_discard(count, chars)` and `_reset_discard_counters()` to `ChunkSplitter`, declare the counters there, route the three writer sites through the hook, make `_build_chunk_list` the one documented reset boundary, and declare the hook signature in the mixin as host-provided. Pin the boundary and the numbers with tests before the move. The value object stays a later step (UNK-01).

## Requirements
- `REQ-001`: `ChunkSplitter` declares `_discarded_count` and `_discarded_chars` and owns `_record_discard(count, chars)` and `_reset_discard_counters()`; `chunk_english.py` declares no counter attribute and its stale `object.__new__` comment is removed; the English post-filter, the heading path and the code path record through `_record_discard`; the mixin declares the hook as provided by the host.
- `REQ-002`: Reported numbers, levels and the discard rules are unchanged: `TestDiscardLogging` and the English, heading and code discard tests pass unmodified.
- `REQ-003`: The reset boundary is explicit: `_build_chunk_list` is the only caller of `_reset_discard_counters`, documented in the counters' comment and the method docstrings (totals are valid between `_build_chunk_list` and the `process_file` report; a chunker called directly accumulates).
- `REQ-004`: Tests: a second `_build_chunk_list` call reports only its own discard totals; a direct `_chunk_code` pair accumulates (the documented contract); `ChunkEnglishMixin` carries no counter attributes while `ChunkSplitter` declares both; the existing `TestCodeChunkSizeBound` passes unmodified.
- `REQ-005`: `docs/21_rag/rag_05_03-logging.md` states that `discarded_count` is approximate for the code path and `discarded_chars` exact, and that the size-rule basis is the stopword-stripped length for English text and the raw section length for the heading path; field semantics only, no code walkthrough.
- `REQ-006`: Mutation check recorded as evidence: removing the reset from `_build_chunk_list` fails the boundary test; routing the heading path to a no-op hook fails `TestDiscardLogging`.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Counters, hook, reset method; writer sites; docstrings | REQ-001, REQ-002, REQ-003; AC-1, AC-2 | Verified: reset in `_build_chunk_list`, reads in `process_file`, writers in the heading and code paths; 29708 B (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `scripts/rag/ingestion/chunk_english.py` | Modify | Remove the counter declarations and comment; call the hook; declare the hook | REQ-001; AC-1 | Verified: declarations and the stale comment at the class head; one writer site in `_chunk_english` (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Boundary, accumulation and ownership tests | REQ-004, REQ-006; AC-3 | Verified: `TestDiscardLogging` asserts numbers; nothing tests the reset boundary or a direct `_chunk_code` pair (checked in Step 3) | itself | Verified |
| `docs/21_rag/rag_05_03-logging.md` | Modify | Approximation and measurement bases in the discard summary | REQ-005; AC-4 | Verified: documents `discarded_count` and `discarded_chars` without the caveats (checked in Step 3) | N/A (doc confirmation) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/rag/ingestion/chunk_japanese.py` | Does not touch the counters; unchanged | REQ-001 |
| `docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md` | States the post-filter basis once; read back | REQ-005 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `rg -n "_discarded_count|_discarded_chars" scripts/rag/ingestion/chunk_english.py` returns nothing; the declarations exist in `chunk_splitter.py`.
- `AC-2` (REQ-002, REQ-003): `TestDiscardLogging` and `TestCodeChunkSizeBound` pass unmodified; `_reset_discard_counters` has the single caller.
- `AC-3` (REQ-004, REQ-006): the new tests pass; the two mutations fail.
- `AC-4` (REQ-005): the logging page states the approximation and the two bases; gates pass.
- `AC-5` (all): `uv run pytest tests/rag/ingestion -q`, `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py` clean.

## Tests
- `REQ-004`: `TestDiscardOwnership` in `tests/rag/ingestion/test_chunk_splitter.py`: boundary (two `_build_chunk_list` calls; the second reports only its own discards), direct accumulation (`_chunk_code` twice), ownership (`ChunkEnglishMixin` has no counter attributes; `ChunkSplitter` declares both).
- Kept unmodified: `TestDiscardLogging`, `TestCodeChunkSizeBound`, the English and heading discard tests.
- Mutation checks recorded as evidence: drop the reset; neutralize the hook for the heading path.
- Coverage: the changed lines are covered.

## Documentation Impact
- `docs/21_rag/rag_05_03-logging.md`: discard summary fields: `discarded_count` is approximate for source files with code blocks and exact otherwise, `discarded_chars` is exact; the measurement basis of the size rule differs between English text (stopword-stripped length) and heading sections (raw length). No claim that extra fields reach the JSON line.

## Assumptions
- The hook-based move keeps all reported numbers identical because the increment amounts are unchanged.
- Step 8b overlap judgments: the chunkrev003 Plan edits `chunk_english.py` call sites and separator constants, the chunkrev004 Plan its docstring: different statements from the class head and `_chunk_english` this Plan edits; the chunkrev001 to 008 Plans edit other functions of `chunk_splitter.py`; `test_chunk_splitter.py` gets a new class only; the logging page is not edited by other chunk Plans: compatible.
- `scripts/`, `tests/` and `docs/` are rsynced whole by `deploy/deploy.sh`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Per-file value object (no cross-method mutable state) or instance state with an explicit reset? | Owner preference; the value object touches every site | Recommendation recorded and taken: instance state with a hook and a single reset boundary; the value object is a later step | False |
| UNK-02 | Should the Japanese path get its own discard vocabulary? | The docs describe its retention as a deliberate difference | Left unchanged; owner question | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Medium: counters, hook and reset | 8 | High (94% single author) | not applicable (rsynced) |
| `scripts/rag/ingestion/chunk_english.py` | Modify | Low: declarations removed | 4 | High (90% single author) | not applicable (rsynced) |
| `tests/rag/ingestion/test_chunk_splitter.py` | Modify | Low: new test class | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_03-logging.md` | Modify | Low: prose | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B only by file count (four rows); the four analyses ran: no new import edge; the hook is an instance method used by the mixin through the host contract (like `_settings`); the counters are read only by `process_file`; no operational change.
- Predictable fallout checks: mypy checks the hook declaration; `vulture` none; `chunk_splitter.py` grows by about 400 B (headroom 3060 B), so this Plan is size-sensitive and the module-split Plan follows.
- Release units: none.

## Implementation steps
1. **Phase 1: Pinning tests**
   - [ ] Add `TestDiscardOwnership` (boundary and accumulation parts) to `tests/rag/ingestion/test_chunk_splitter.py`; run green against the current code (REQ-004).
2. **Phase 2: Ownership move**
   - [ ] Edit `scripts/rag/ingestion/chunk_splitter.py` and `scripts/rag/ingestion/chunk_english.py`; add the ownership test; run `uv run pytest tests/rag/ingestion -q` and the two mutations (REQ-001, REQ-002, REQ-003, REQ-006).
3. **Phase 3: Documentation**
   - [ ] Edit `docs/21_rag/rag_05_03-logging.md`; run the docs gates (REQ-005).
4. **Phase 4: Verification and deployment hand-off**
   - [ ] Run `uv run mypy scripts`, `uv run ruff check`, `uv run python tools/check_module_size.py`, `uv run python tools/run_validation_gates.py`.
   - [ ] Hand-off to `skills/deploy/SKILL.md` for the `scripts/` and `docs/` changes: commit and push first, deploying is the user's decision (approval gate) (REQ-001).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Discard accounting | Unit and file-based | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py -q` | Green; numbers unchanged |
| Whole change | Type, lint, size, gates | `uv run mypy scripts`; `uv run ruff check`; `uv run python tools/check_module_size.py`; `uv run python tools/run_validation_gates.py` | Green |

## Risks
- **Risk**: a reported number changes → **Mitigation**: `TestDiscardLogging` unmodified plus the Phase 1 pins.
- **Risk**: the mixin's hook stub shadows the host method → **Mitigation**: the host class precedes its bases in the method resolution order; the ownership test and mypy check it.
- **Risk**: size gate pressure on `chunk_splitter.py` → **Mitigation**: about 400 B added; `check_module_size.py` in Phase 4; the module-split Plan follows.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pinning tests | Completed | 20261219-120152 | 20261219-120152 | Phase 1 pins green against unchanged code; mutation recorded. |
| 2 | Ownership move | Completed | 20261219-120152 | 20261219-120152 | Counters moved to instance state with the single reset boundary; boundary test fails when the reset is removed. |
| 3 | Documentation | Completed | 20261219-120153 | 20261219-120153 | Docs edited per procedure row 4. |
| 4 | Verification and deployment hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-231027_01_scripts_rag_ingestion_chunk_splitter.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231027_02_scripts_rag_ingestion_chunk_english.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-231027_03_tests_rag_ingestion_test_chunk_splitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-231027_04_docs_21_rag_rag_05_03-logging.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004509_chunkrev009_discard-counter-ownership.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190018
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `scripts/rag/ingestion/chunk_english.py`, `tests/rag/ingestion/test_chunk_splitter.py`, `docs/21_rag/rag_05_03-logging.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (declare the counters on ChunkSplitter; remove from the mixin); the hook is derived because the mixin must still record | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-002 | Constraints (reported numbers must not change) | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-003 | Required Changes (reset independent of the entry point); met at the documented boundary | `scripts/rag/ingestion/chunk_splitter.py` | 2 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes (declare the counters on ChunkSplitter; remove from the mixin); the hook is derived because the mixin must still record | `scripts/rag/ingestion/chunk_english.py` | 2 | AC-1 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-004 | Testing Expectations (independence test) | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-006 | Mutation evidence follows the batch convention | `tests/rag/ingestion/test_chunk_splitter.py` | 1 | AC-3 | `tests/rag/ingestion/test_chunk_splitter.py` | Derived from confirmed evidence |
| REQ-005 | Documentation Impact | `docs/21_rag/rag_05_03-logging.md` | 3 | AC-4 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-231027 -->
