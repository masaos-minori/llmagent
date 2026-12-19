## Goal
- Record the chunk allocation's module consolidation decision (no merge, no split) with re-measured sizes and the module size gate result, change no file under `scripts/rag/ingestion/`, and leave the optional configuration seam as an owner decision with its own future Issue.

## Priority
Low

## Scope
- **In-Scope**: re-measuring the chunk-side module sizes; running the module size gate and the ingestion tests; recording the decision and the measurements in this Plan's Evidence; no file is created, modified or deleted in the repository by the implementation of this Plan.
- **Out-of-Scope**: any merge or split (recommendation taken in UNK-01: the Issue's conclusion stands); the configuration validation seam (UNK-02, a separate Issue if the owner chooses it); `chunk_preparation.py` and `chunk_grouping.py` (the ingester review batch); `content_extractor.py` and `language_resolver.py` (crawler batch); `pipeline_utils.py` as a whole.
- **Dependencies**: none. The Issue asks that the conclusion be recorded before the other chunk Plans are implemented, so no Plan is a prerequisite.

## Background
The Issue concludes that no chunk-side module is under 2 KB and that `chunk_splitter.py` should not be split on size grounds.

Re-measured at the evidence revision (HEAD `eefad5978`) with `wc -c`:
- `chunk_english.py` 4995 B, `chunk_utils.py` 5866 B, `chunk_japanese.py` 8881 B, `pipeline_utils.py` 18826 B, `chunk_splitter.py` 29708 B, `__init__.py` 90 B (a package marker, excluded).
- The two neighbouring modules owned by the ingester batch measure `chunk_preparation.py` 3615 B and `chunk_grouping.py` 4338 B (the Issue recorded 3620 B and 4317 B, a drift from other work; not an allocation concern).
- `uv run python tools/check_module_size.py` reports "ALL OK" and `tools/check_module_size_baseline.txt` has no chunk module entry. The headroom of `chunk_splitter.py` is 3060 B (the Issue's 3064 B drifted with the same edit).
- The Plans of this batch change `chunk_splitter.py` by small amounts in both directions (comments and docstrings of chunkrev001, 004, 014 grow it; the deleted guards of chunkrev006 and the moved Sudachi imports and construction of chunkrev011 shrink it); no Plan creates a module.

Step 2 corrections to the Issue's wording: the sizes above (a few bytes drift); and the Issue's Dependencies state that this conclusion is recorded first, which this Plan keeps as no prerequisite. No claim in the Issue was found false.

Post-implementation measurement (20261219, executed last in the batch per the procedure, after the code procedures of chunkrev009 to chunkrev014 landed), `wc -c`:
- `chunk_splitter.py` 31248 B (1520 B headroom, down from 3060 B), `chunk_english.py` 5112 B, `chunk_utils.py` 5853 B, `chunk_japanese.py` 9380 B, `pipeline_utils.py` 21335 B.
- `uv run python tools/check_module_size.py`: "ALL OK - every scripts/ module is at most 32768 B." No violation and no stale baseline entry for the chunk-side modules; `tools/check_module_size_baseline.txt` still has no chunk module entry.
- `ls scripts/rag/ingestion/` shows the same module set as before the batch: no chunk module was created or merged (REQ-001, REQ-004).
- `uv run pytest tests/rag/ingestion -q`: 627 passed (REQ-003).
- Batch-close full gate run (20261219, after all code procedures landed): all gates green except the first pytest hook, which exited 1. The failure detail was cut by the gate runner's tail, so the hook was re-run directly and was fully green (20169 passed, 1 skipped, 407 s), and the second hook was green on its own (13 passed). Recorded as flaky, consistent with the known flaky list in `rules/toolchain.md`; no failure attributable to this batch. `diff-cover coverage.xml --compare-branch master --fail-under 90` green, lint-imports, ast-grep, bandit, reference-drift, cited-adr-tests, pre-commit and the docs checkers green. One failure was found and fixed before commit, mypy `no-any-return` at the chunkrev011 construction seam, resolved with `cast(Tokenizer, ...)` per `rules/coding.md`.
- Decision recorded (REQ-004): no merge of `chunk_english.py` into `chunk_utils.py` or `chunk_grouping.py`, no new module, no split of `chunk_splitter.py`; the configuration validation seam stays an owner decision for a separate Issue (UNK-02). The shrinking headroom is recorded as a watch item, not as a reason to change the threshold (UNK-03), and no module was resized here.

## Problem
- The batch's consolidation requirement has no recorded decision a later reviewer can find, so the next pass would re-measure the same files.
- The only follow-up with a plausible split seam (configuration validation) is not decided.

## Reason for Change
- A negative review result must be written down where the next reviewer looks; recording the rejected merges also keeps this batch from colliding with the two live merge candidates owned by other batches.

## Implementation Intent
Re-run the measurements and the gates, record their output in the Plan's Evidence section when the work is done, and stop. No repository file changes.

## Requirements
- `REQ-001`: No file under `scripts/rag/ingestion/` is created, deleted or modified by this Plan, and no merge or split is performed.
- `REQ-002`: `uv run python tools/check_module_size.py` reports no violation and no stale baseline entry for the chunk-side modules; the output is recorded as evidence.
- `REQ-003`: `uv run pytest tests/rag/ingestion -q` passes unchanged; the result is recorded as evidence.
- `REQ-004`: The decision is recorded: no merge of `chunk_english.py` into `chunk_utils.py` or `chunk_grouping.py`; no new module to reduce a line count; the configuration seam stays an owner decision for a separate Issue.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | No change (measurement subject) | Structure and size review only | REQ-001, REQ-002; AC-1, AC-2 | Verified: 29708 B, 3060 B under the gate, no baseline entry (checked in Step 3) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |
| `tools/check_module_size.py` | No change (gate to run) | The size gate is the verification | REQ-002; AC-2 | Verified: reports ALL OK for every scripts module (checked in Step 3) | N/A (gate run) | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_module_size_baseline.txt` | Confirms no chunk module is grandfathered | REQ-002 |
| `scripts/rag/ingestion/chunk_english.py` | Size and caller relationship for the no-merge record | REQ-004 |
| `scripts/rag/ingestion/chunk_utils.py` | Shared loop called by both language mixins | REQ-004 |
| `pyproject.toml` | Coverage `omit` list | Validation plan |

## Acceptance Criteria
- `AC-1` (REQ-001): `git status` shows no change under `scripts/rag/ingestion/` caused by this Plan.
- `AC-2` (REQ-002): the module size gate output is recorded as evidence and reports no chunk-module violation.
- `AC-3` (REQ-003): the ingestion test result is recorded as evidence.
- `AC-4` (REQ-004): the decision statement exists in this Plan's Background and Unknowns and is not contradicted by another Plan of the batch.

## Tests
- No new tests: nothing executable changes.
- Evidence to record: `uv run python tools/check_module_size.py` and `uv run pytest tests/rag/ingestion -q` output.
- Coverage: not applicable.

## Documentation Impact
- None. No module is added or removed, so `docs/21_rag/rag_02_08_ingestion_pipeline-shared.md` stays unchanged.

## Assumptions
- "Merge files under 2 KB" is read as a threshold rule; under the concern reading the only candidate pair (`chunk_english.py` and `chunk_utils.py`) is a caller and callee pair and is rejected in UNK-01.
- Step 8b overlap judgments: every other chunk Plan lists `chunk_splitter.py`; this Plan only reads it (no edit), so no conflict; the sequencing remark that the conclusion is recorded first needs no structured dependency.
- No deploy step: nothing under `scripts/` changes.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Threshold rule or concern rule for merging small modules? | No rule recorded in `rules/` | Recommendation recorded and taken: the Issue's conclusion (no merge, no split) stands | False |
| UNK-02 | Does the owner want the configuration validation seam (`_require_int` and the settings construction) extracted? | Owner decision | Left open; a separate Issue is filed only if the owner selects it | False |
| UNK-03 | Is a hard internal size target below 32768 B wanted for new modules? | None recorded | Left open; no new module in this batch | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_splitter.py` | Modify | Low: read only, no edit | 8 | High (94% single author) | not applicable (rsynced) |
| `tools/check_module_size.py` | Modify | Low: gate run only, no edit | 3 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B only by the template count rules; no design change: no new boundary, no data, no operation. Release units: none.

## Implementation steps
1. **Phase 1: Measure and record**
   - [ ] Run `wc -c` on the chunk-side modules, starting with `scripts/rag/ingestion/chunk_splitter.py`, and `uv run python tools/check_module_size.py`; run `uv run pytest tests/rag/ingestion -q`; record the three outputs in this Plan's Evidence section (REQ-002, REQ-003, REQ-004).
2. **Phase 2: Confirm no repository change**
   - [ ] Run `git status --short scripts/rag/ingestion` and confirm this Plan changed nothing (REQ-001).

Note (20261218, procedure-generation correction): Phase 1 now cites the two `Implementation Target Files` rows (`scripts/rag/ingestion/chunk_splitter.py` and `tools/check_module_size.py`) as backticked paths; before this correction the phase named only the gate command, so the target rows had no phase citation and `tools/append_plan_work_items.py` reported "no phase cites this row". No scope, requirement or measurement changed.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Chunk-side modules | Gate run | `uv run python tools/check_module_size.py` | ALL OK |
| Ingestion behavior | Regression | `uv run pytest tests/rag/ingestion -q` | Green, unchanged |

## Risks
- **Risk**: the record goes stale as the other chunk Plans land → **Mitigation**: the gate is cheap to re-run; the decision, not the byte counts, is the durable part.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Measure and record | Completed | 20261219-120155 | 20261219-120155 | Re-measured last in the batch, headroom 1520 B, no module created or merged. |
| 2 | Confirm no repository change | Completed | 20261219-120155 | 20261219-120155 | Gate green, recorded in the Plan. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-232837_01_scripts_rag_ingestion_chunk_splitter.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261218-232837_02_tools_check_module_size.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261215-004513_chunkrev013_chunk-strategy-module-split.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261217-190355
- **Evidence revision**: eefad59789fd7d3da1750dfa1b5fd6f2cd12e1c5
- **Related target files**: `scripts/rag/ingestion/chunk_splitter.py`, `tools/check_module_size.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Acceptance Criteria (no file created or deleted); AI Implementation Instruction | `scripts/rag/ingestion/chunk_splitter.py` | — | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (check_module_size reports no violation) | `scripts/rag/ingestion/chunk_splitter.py` | — | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Explicit in issue |
| REQ-002 | Acceptance Criteria (check_module_size reports no violation) | `tools/check_module_size.py` | — | AC-2 | N/A | Explicit in issue |
| REQ-003 | Testing Expectations (pytest unchanged) | N/A: verification only, no file row | — | AC-3 |  | Explicit in issue |
| REQ-004 | Implementation Intent (two non-actions and one conditional action) | N/A: verification only, no file row | 1 | AC-4 | recorded decision in Background and Unknowns | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-232837 -->
