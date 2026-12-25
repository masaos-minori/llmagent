## Goal
- Questions, proposals, negated statements and quoted tool output no longer become Episodic Memory, and a labelled Japanese and English set measures the precision.

## Priority
Medium

## Scope
- **In-Scope**: a labelled evaluation set; sentence-level rule filtering of evidence matches; removal of fenced and quoted blocks before extraction; documentation.
- **Out-of-Scope**: LLM-based extraction, new evidence keywords or event types, retrieval and ranking, and cleanup of already stored events.
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD. The secret-redaction Plan (ltm009) changes the same extractor and test package and goes first.
  - **Depends on**: plans/20261225-095020_ltm009_memory-secret-redaction.md | phase all | same functions of the extractor; this Plan builds on the filtered-content flow.

## Background
Filed from a review at `fb87250b3`; the classification code is unchanged at the current HEAD. A throwaway labelled set of 37 messages (English and Japanese) against the current extractor gave precision 0.38 (19 correct event types, 31 wrong) and recall 0.95. Negations, questions, proposals and quoted output were all stored; a negated statement became a `failure`.

## Problem
Wrong entries are recalled into later prompts as past observations, including text the assistant quoted from tool or web results.

## Reason for Change
A false memory can steer later answers and is hard to notice.

## Implementation Intent
Build the evaluation set first, then require that at least one factual sentence supports each event type.

## Requirements
- `REQ-001`: an evaluation set MUST hold labelled Japanese and English cases including negation, question, proposal, quoted-output and positive cases, and a test MUST compute precision and recall over it.
- `REQ-002`: a keyword occurrence MUST NOT support an event when it is in a question, or is negated next to the keyword.
- `REQ-003`: a keyword in a proposal or intention sentence MUST NOT support an event, except for `review_finding`.
- `REQ-004`: fenced blocks and quoted lines MUST be removed before classification and from the stored content.
- `REQ-005`: precision on the set MUST be at least 0.80 and recall MUST NOT fall below the baseline; both values before and after are recorded in the test module.
- `REQ-006`: the documented persistence rules MUST match the implemented ones.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_extract_eval.py` | Create the labelled cases and the precision and recall test, with the baseline values in the module docstring. | No evaluation set exists, and the Issue requires it before any change to the extractor. | `REQ-001`, `REQ-005` / `AC-1`, `AC-5` | `rg -n precision tests/agent/memory` finds no evaluation (checked in Step 3) | itself | Verified |
| `scripts/agent/memory/statement_filter.py` | Create the sentence splitter, the authored-text filter and the assertion predicate. | The rules would otherwise grow the extractor module with a separate concern. | `REQ-002`, `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` | `scripts/agent/memory/extract.py` `_classify_event_type` matches the whole text (checked in Step 2) | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify `_classify_event_type` to test each sentence with the predicate, and `_try_extract_from_message` to use the authored text. | Any keyword anywhere creates an event. | `REQ-002`, `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` | `scripts/agent/memory/extract.py:151` `_classify_event_type`; `:254` `_try_extract_from_message` (checked in Step 2) | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify: add pins for each rejection rule and for the review-finding exception. | Rule branches need direct tests. | `REQ-002`, `REQ-003`, `REQ-004` / `AC-2`, `AC-3`, `AC-4` | `tests/agent/memory/test_memory_extract.py` `TestClassifyEventType` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify by regenerating the memory reference index. | A new module adds public functions under the generated domain. | `REQ-006` / `AC-6` | `tools/generate_reference_table.py:119` `agent_11_04_memory-module-reference-generated.md` (checked in Step 3) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify the Episodic Memory rules: what is not stored, and that review findings are the one proposal-shaped exception. | It says only that assistant proposals are not persisted as durable rules. | `REQ-006` / `AC-6` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md:55` `Assistant-generated proposals` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the extraction responsibilities to name the new module. | The page defines module boundaries. | `REQ-006` / `AC-6` | `docs/23_agent/agent_11_03_memory-module-reference.md:71` `### Extraction and Facade` (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/ingestion.py` | Only caller of `extract_memories`; unchanged. | `REQ-002` |
| `scripts/agent/memory/models.py` | `HistoryMessage` and event types. | `REQ-002` |
| `tools/generate_reference_table.py` | Regenerates the reference index. | `REQ-006` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the set holds cases of every listed category in both languages.
- `AC-2` (`REQ-002`): negated statements and questions of the set yield no event, apart from misses counted against the precision threshold.
- `AC-3` (`REQ-003`): proposal sentences yield no event, and a review finding phrased with `should be` still yields `review_finding`.
- `AC-4` (`REQ-004`): text inside a fenced block or a quoted line creates no event and is absent from stored content.
- `AC-5` (`REQ-005`): the test reports precision at least 0.80 and recall at least the recorded baseline.
- `AC-6` (`REQ-006`): the pages and the generated index are current and the documentation gates pass.

## Tests
- `tests/agent/memory/test_memory_extract_eval.py` (`REQ-001`, `REQ-005`): at least 37 cases; the threshold assertions fail on the current extractor. The module declares a test-taxonomy marker.
- `tests/agent/memory/test_memory_extract.py` (`REQ-002`, `REQ-003`, `REQ-004`): negation before and after the keyword, `not only`, question, request, proposal, review-finding exception, mixed message with one factual and one negated sentence, unterminated fence.

## Documentation Impact
Update the memory overview and module reference and regenerate the index (`REQ-006`).

## Assumptions
- Decision D-1 (the Issue's open question): no LLM-based extraction. Extraction runs inside the shutdown deadline and before compaction, and the rule filter adds no latency, cost or new failure path. The evaluation set is the basis for reconsidering it.
- Decision D-2: the documented proposal rule applies to Episodic events too. A review finding is kept because its content is a proposal by nature.
- Decision D-3: quoted and fenced text is removed from the stored content as well as from classification. The session messages keep the original, so nothing the user said is lost.
- Decision D-4: thresholds are precision at least 0.80 and no recall loss. A prototype reached 0.83 and 0.95 on a set written for this analysis, so the implementer adds held-out cases before judging the rules and does not tune the rules to single cases.
- Already stored events are not re-evaluated or deleted.
- Overlap judgment: the secret-redaction Plan changes the same extractor, test module and module reference. Sequencing dependency, recorded above.
- Overlap judgment: the extraction-position Plan (ltm010) also edits the memory overview page, in the `Extraction` bullet, and the cmdrm001 command-removal Plan is already in HEAD. Compatible: either order.- Adversarial verification (2026-12-25): one defect. A negator within three words before a keyword also crosses a verb (`could not fix the error` would drop a real failure). The Design now limits the words allowed between them.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_extract_eval.py` | Create | Low: test only | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/statement_filter.py` | Create | Medium: decides what is remembered | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Medium: classification | N/A | N/A | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Low: test only | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low: generated | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | N/A | N/A | not applicable (rsynced) |

## Design
Path B: a new module.

Rules, applied per sentence (`.`, `!`, `?`, their full-width forms and line breaks end a sentence):
- Question: ends with `?`, or a Japanese question ending. A request (`...ください`) is treated the same way.
- Negation: an English negator before the keyword with at most two words between them, each from a fixed list of articles, determiners and auxiliaries (`a`, `an`, `any`, `the`, `more`, `longer`, `single`, `new`, `actually`, `be`, `been`, `get`), so `could not fix the error` still supports a failure (excluding `not only` / `not ... but`); the evaluation set includes that sentence as a positive case, or a Japanese negative predicate directly after it.
- Proposal or intention: `let's`, `we could/should/might/will`, `I suggest/will/might`, `maybe`, `consider`, and the Japanese proposal and intention endings. Not applied to `review_finding`.
- Fenced blocks (including an unterminated one) and `>` lines are removed first.

An event type is emitted when any one sentence asserts it, so a mixed message is still stored.

Alternatives: whole-message filtering (drops facts next to a question); LLM classification (D-1).

Known limits seen on the prototype: a negator after an English keyword, coordinated Japanese negation, and past-tense forms the keyword list lacks (`crashed`). Keyword changes are out of scope.

Verification (prototype on a scratch copy): precision 0.38 to 0.83, recall 0.95 unchanged, existing extraction tests pass. `extract.py` stays well under the 32768 B gate.

## Implementation steps
1. **Phase 1: Evaluation set**
   - [ ] Create `tests/agent/memory/test_memory_extract_eval.py` and record the baseline against the unchanged extractor (`REQ-001`, `REQ-005`).
2. **Phase 2: Filter**
   - [ ] Create `scripts/agent/memory/statement_filter.py` (`REQ-002`, `REQ-003`, `REQ-004`).
   - [ ] Update `scripts/agent/memory/extract.py` (`REQ-002`, `REQ-003`, `REQ-004`).
3. **Phase 3: Rule tests**
   - [ ] Update `tests/agent/memory/test_memory_extract.py` (`REQ-002`, `REQ-003`, `REQ-004`).
4. **Phase 4: Documentation**
   - [ ] Run the generator for `docs/23_agent/agent_11_04_memory-module-reference-generated.md` and update `docs/23_agent/agent_11_01_memory-overview-and-modes.md` and `docs/23_agent/agent_11_03_memory-module-reference.md` (`REQ-006`).
5. **Phase 5: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision.

### Release units
**Unit**: baseline | **Phases**: 1, 2 | **Reason**: the threshold test fails until the filter exists.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/test_memory_extract_eval.py` | Unit | `uv run pytest tests/agent/memory/test_memory_extract_eval.py` | fails on the unchanged extractor, passes after | Baseline measured by script: precision 0.38, recall 0.95 |
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory` | pass | 360 passed |
| `scripts/agent/memory/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: a real fact phrased with a proposal word or a nearby negator is dropped. → **Mitigation**: the recall floor, the per-sentence rule, and the retained session messages.
- **Risk**: the rules overfit the set they were written against. → **Mitigation**: held-out cases added by the implementer (D-4).
- **Risk**: changed filtering alters which events a re-extracted old session produces. → **Mitigation**: the extraction-position Plan limits re-extraction; dedup prevents duplicates of identical content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Evaluation set | In Progress | — | — |  |
| 2 | Filter | In Progress | — | — |  |
| 3 | Rule tests | In Progress | — | — |  |
| 4 | Documentation | In Progress | — | — |  |
| 5 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123317_01_tests_agent_memory_test_memory_extract_eval.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123317_02_scripts_agent_memory_statement_filter.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123317_03_scripts_agent_memory_extract.py.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-123317_04_tests_agent_memory_test_memory_extract.py.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-123317_05_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123317_06_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 4 | Procedure | Pending | — | — |
| implementations/20261225-123317_07_docs_23_agent_agent_11_03_memory-module-reference.md.md | 4 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211817_ltm005_memory-extraction-false-positives.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-095226
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `tests/agent/memory/test_memory_extract_eval.py`, `scripts/agent/memory/statement_filter.py`, `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_extract_eval.py` | 1 | AC-1, AC-5 | `tests/agent/memory/test_memory_extract_eval.py` | Explicit in issue |
| REQ-005 | Acceptance Criteria | `tests/agent/memory/test_memory_extract_eval.py` | 1 | AC-1, AC-5 | `tests/agent/memory/test_memory_extract_eval.py` | Derived from confirmed evidence |
| REQ-002 | Summary | `scripts/agent/memory/statement_filter.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Summary | `scripts/agent/memory/statement_filter.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Problem | `scripts/agent/memory/statement_filter.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-002 | Summary | `scripts/agent/memory/extract.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Summary | `scripts/agent/memory/extract.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Problem | `scripts/agent/memory/extract.py` | 2 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract_eval.py`, `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-002 | Summary | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Summary | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-004 | Problem | `tests/agent/memory/test_memory_extract.py` | 3 | AC-2, AC-3, AC-4 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |
| REQ-006 | Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 4 | AC-6 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123317 -->
