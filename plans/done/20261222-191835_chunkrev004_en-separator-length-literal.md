# Plan: Express the English sentence-path separator length as len(sep)

## Goal
- Remove the last `+ 1` separator-length literal in the English path by binding one separator value in `_split_sentences_en` and sizing from its length, completing the convention the chunkrev003 sweep established for the callback sets.

## Priority
Low

## Scope
- **In-Scope**: one local separator constant in `_split_sentences_en`, the size test expressed as `len(buf) + len(s) + len(sep)`, and the join using the same constant; confirmation that no `+ 1` size literal remains in `scripts/rag/ingestion/chunk_english.py`.
- **Out-of-Scope**: other modules (the Issue's Constraint: do not widen the change); the English sentence rule itself, which stays a deliberate second rule alongside `accumulate_items` (Issue Out-of-Scope); `chunk_overlap` behavior.
- **Dependencies**: issue and plan 20261217-185450 chunkrev003 accumulate-unused-parameters (closed, landed) — the sweep whose convention this completes. No `Depends on` bullets needed for closed plans; this Plan shares no target file with an open plan.

## Background
- `scripts/rag/ingestion/chunk_english.py` `_split_sentences_en` (`scripts/rag/ingestion/chunk_english.py:98` (`_split_sentences_en`)) tests `len(buf) + len(s) + 1 <= self._settings.max_chunk` (`scripts/rag/ingestion/chunk_english.py:112` (`len`)) and joins with a space (`scripts/rag/ingestion/chunk_english.py:113` (`buf`)). The sibling `fits` callback in the same module sizes with `len(buf) + len(item) + len(sep)` (`scripts/rag/ingestion/chunk_english.py:54` (`len`)) using the local `sep` (`scripts/rag/ingestion/chunk_english.py:51` (`sep)`)). Step 2 confirms both readings at `76e90cad56be07777dfbbeec642225cd19d9668d`.
- Step 2 grep confirms the `+ 1` literal at `scripts/rag/ingestion/chunk_english.py:112` (`len`) is the only size literal in the English path: `rg -n "\+ 1|len\(sep\)" scripts/rag/ingestion/chunk_english.py` returns the two lines only.
- The archived plan's enumeration is accurate: it records three expressions of the quantity across the callback sets (`plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` — three callback sets, one quantity), and the sentence-splitting loop is outside that enumeration because it is not an `accumulate_items` callback set. So "fourth expression" holds as a count of the quantity's sites, not as part of the enumerated set.
- Behavior is identical today because the sentence-path separator is one character (`" "`), so `+ 1` and `len(sep)` agree. `TestEnglishSentenceSplitRule` (`tests/rag/ingestion/test_chunk_splitter.py:2347` (`TestEnglishSentenceSplitRule`)) pins the rule's observable behavior (no overlap prefix, oversized sentence kept whole, min_chunk applied afterwards in `_chunk_english`); the pins depend on the join and the size boundary, so they stay green with an equal-value expression.

## Problem
- Localized duplication: a separator change in the sentence path would silently desync the size test from the join, because the size test no longer reads the separator the join uses.

## Reason for Change
- Complete the established convention at the one surviving site rather than introduce new design; the desync is invisible until someone changes the separator.

## Implementation Intent
- Bind one separator constant in `_split_sentences_en` and use its length in the size test and in the join, so the module expresses the quantity through a single value at that site. No behavior change, no change to other modules.

## Requirements
- `REQ-001`: `_split_sentences_en` defines one local separator value and uses `len(sep)` in the size test and that same value in the join.
- `REQ-002`: no `+ 1` size literal remains in `scripts/rag/ingestion/chunk_english.py`.
- Constraint: behavior-preserving; `TestEnglishSentenceSplitRule` stays green; the change does not widen to other modules.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_english.py` | Modify: one local separator constant in `_split_sentences_en`, used by its size test and join | The Issue's primary defect: the last `+ 1` size literal in the English path | REQ-001, REQ-002; AC-1, AC-2 | `scripts/rag/ingestion/chunk_english.py:112` (`len`) is the literal, `:51` (`sep)` and `:54` (`len`) are the convention it should match (checked in Step 2) | `tests/rag/ingestion/test_chunk_splitter.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/rag/ingestion/test_chunk_splitter.py` | `TestEnglishSentenceSplitRule` (`tests/rag/ingestion/test_chunk_splitter.py:2347` (`TestEnglishSentenceSplitRule`)) pins the rule's behavior and must stay green unmodified; it is not a modification target | Constraint; AC-2 |
| `plans/done/20261217-185450_chunkrev003_accumulate-unused-parameters.md` | The convention being completed and the enumeration the Issue cites | Background; REQ-001 |

## Acceptance Criteria
- AC-1 (REQ-001): the sentence path expresses the separator length through one value: the size test and the join read the same constant.
- AC-2 (REQ-002): `rg -n "\+ 1" scripts/rag/ingestion/chunk_english.py` reports no size literal; `TestEnglishSentenceSplitRule` stays green.

## Tests
- Targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` (`TestEnglishSentenceSplitRule`) per the Issue's Testing Expectations. No full-suite run; no new test (the change is behavior-preserving and the existing pins cover the rule).

## Documentation Impact
- N/A: no doc requires updating. The docs state the size rule and the English sentence-path exemption qualitatively (`docs/21_rag/rag_02_03_ingestion_pipeline-chunksplitter.md:41` (`min_chunk`)), with no arithmetic literal; the Issue expects no documentation change.

## Assumptions
- Step 8b overlap judgment: no overlap with another Frozen Plan (no shared target file). The batch's other plans touch `scripts/rag/ingestion/chunk_splitter.py`, `chunk_utils.py`, `chunk_japanese.py`, the test file, and the docs page; none of them targets `scripts/rag/ingestion/chunk_english.py`.
- The sentence-path separator stays a space; the Issue's Required Changes only removes the literal, so the join is switched to the same constant rather than changing the separator value.
- Step 2 reading of the Issue's "fourth expression": the archived plan enumerated three callback-set sites; the sentence loop is a fourth site of the same quantity outside that enumeration. Recorded as the plan's interpretation, not a contradiction of the Issue.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the join should use the new constant or keep the literal space | Owner intent: the Issue's Required Changes names only the size literal | Owner confirmation; the recommended option (single constant used by both test and join, per the Issue's Acceptance Criteria "one separator value") proceeds meanwhile | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/rag/ingestion/chunk_english.py` | Modify | Low (one function's local constant and two expressions; consumers are the module plus tests, checked in Step 3) | 2 | High (92% single author) | not applicable (rsynced) |

## Design
- Path classification (Step 3): Path A — one target file, no interface, schema, or module change. The issue's own constraint keeps the change inside the module.
- Consumer scan (Path A, trigger: none of the Step 3 triggers except the predictable fallout check): `_split_sentences_en` callers are `_chunk_english` in the same module and the tests; no cross-module consumer, no `tools/`, `db/`, or `mcp_servers/` consumer. No consumer change required.
- Predictable fallout check: `scripts/rag/ingestion/chunk_english.py` is 5,112 B against the 32,768 B size gate (headroom 27,656 B); adding one constant line stays far below the gate — confirm at the gate run. No `inspect.getsource` pins on this module (Step 2 grep found getsource pins only in `tests/rag/test_rag_stages.py`, `tests/eventbus/`, `tests/integration/`, `tests/agent/`). No pinned counts or tool inventory are affected. The docs quality gate is not applicable (no docs change).
- Validation quality baseline (Step 5): batch baseline recorded 2026-12-22 at `76e90cad56be07777dfbbeec642225cd19d9668d` (one run for the batch, idempotent-command rule): filtered suite 0 failed, 20326 passed, 1 skipped; overall `scripts/` coverage 97%. The 90% diff-coverage threshold applies to this Plan's changed `scripts/` lines; both changed lines are executed by `TestEnglishSentenceSplitRule` and the existing English-path tests.

## Implementation steps
1. **Phase 1: Separator constant**
   - [ ] Bind the local separator value in `_split_sentences_en` and use `len(sep)` in the size test and the same value in the join (REQ-001, REQ-002; AC-1, AC-2) (`scripts/rag/ingestion/chunk_english.py`, row 1).
2. **Phase 2: Verification**
   - [ ] Run targeted pytest on `tests/rag/ingestion/test_chunk_splitter.py` (`TestEnglishSentenceSplitRule`), `uv run python tools/run_validation_gates.py`, and the `rules/toolchain.md` section 7 diff-cover sequence with `--fail-under=90` on changed `scripts/` lines; confirm AC-2 by the grep check.
   - [ ] Hand off to `skills/deploy/SKILL.md`: the change is committed and pushed first, and deploying is the user's decision (approval gate); required because `scripts/` files change.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/rag/ingestion/chunk_english.py` | Unit | `uv run pytest tests/rag/ingestion/test_chunk_splitter.py` | AC-1, AC-2 |
| `scripts/` diff coverage | Coverage on changed lines | `uv run python tools/run_validation_gates.py`; diff-cover `--fail-under=90` | changed lines covered |
| `scripts/rag/ingestion/chunk_english.py` | Static check (no `+ 1` size literal) | `rg -n "\+ 1" scripts/rag/ingestion/chunk_english.py` | AC-2: no match |

## Risks
- **Risk**: the join currently uses a literal space, so switching it to the constant changes nothing today but could change behavior if the constant were set to a different value → **Mitigation**: the constant is the same space; behavior-preserving by construction, and `TestEnglishSentenceSplitRule` confirms the boundary behavior.
- **Risk**: the size test and the join can still diverge if a future edit re-introduces a literal → **Mitigation**: AC-2's grep check is part of the validation plan, so the gate reports the regression.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Separator constant (`scripts/rag/ingestion/chunk_english.py`) | Completed | — | 20261222-211549 |  |
| 2 | Phase 2: Verification | Completed | — | — | verification step completed via procedure 20261222-200351_01 execution; batch close could not map this row to a target path |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-200351_01_scripts_rag_ingestion_chunk_english.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261221-052003_chunkrev004_en-separator-length-literal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261222-191835
- **Evidence revision**: 76e90cad56be07777dfbbeec642225cd19d9668d
- **Related target files**: `scripts/rag/ingestion/chunk_english.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Implementation Intent; the `+ 1` site and the `len(sep)` convention confirmed in Step 2 (`scripts/rag/ingestion/chunk_english.py:112` (`len`), `:54` (`len`)) | `scripts/rag/ingestion/chunk_english.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes; Step 2 grep confirms `scripts/rag/ingestion/chunk_english.py:112` (`len`) is the only `+ 1` size literal in the English path | `scripts/rag/ingestion/chunk_english.py` | 1 | AC-1, AC-2 | `tests/rag/ingestion/test_chunk_splitter.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-200351 -->
