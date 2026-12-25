## Goal
- The injected memory block holds distinct entries that show the body of each stored event, not only its first line.

## Priority
Medium

## Scope
- **In-Scope**: the text the injection path takes from an event; content de-duplication before the result cap; tests; the injection description.
- **Out-of-Scope**: the number of injection slots; extraction and the stored `summary`; ranking and relevance thresholds (ltm007).
- **Dependencies**: The r2mem001 refactor named by the Issue is in HEAD. Sequencing note: ltm009 edits the same injection module and test module, and ltm002 edits the same retriever module; implement this Plan after both (compatible edits, no hard dependency).

## Background
Filed from a review at `fb87250b3`. Re-verified at HEAD and reproduced: a message that starts with the line `## Incident report` and states a failure, a cause and a fix produced four events, and the three injected entries were all `[Past observation] ## Incident report`.

## Problem
Injection prefers `summary`, which is the first line of the content. One message yields one event per matched type with the same content, so one message can fill every slot.

## Reason for Change
The memory feature spends context budget without returning cause or fix.

## Implementation Intent
Inject the event content, which is already bounded to 500 characters, and drop repeated content inside retrieval before the cap is applied.

## Requirements
- `REQ-001`: the injected text MUST come from `content`, not from `summary`, bounded by `max_snippet_length`, with the existing redaction, label and neutralization.
- `REQ-002`: `HybridRetriever.search` MUST return at most one hit per content, keeping the highest ranked one, and MUST apply this before `limit`. Content is compared after collapsing whitespace.
- `REQ-003`: the duplicate search of ingestion (`knn_search`) MUST stay unchanged.
- `REQ-004`: the documentation MUST describe the injected text and the de-duplication.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify `FtsRetriever.search` and `HybridRetriever.search`: remove repeated content from the lexical, vector and merged lists before each cap. | Events with identical content take several slots. | `REQ-002`, `REQ-003` / `AC-1`, `AC-3` | `scripts/agent/memory/retriever.py` `hits[:limit]`, `merged[:limit]` (checked in Step 2) | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify `_build_snippets_from_hits`: take `hit.event.content`. | It takes the first line. | `REQ-001` / `AC-2` | `scripts/agent/memory/injection.py` `hit.event.summary` / `content[:100]`; reproduced (checked in Step 2) | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify: add de-duplication cases for the text and hybrid paths. | The new rule needs a pin. | `REQ-002`, `REQ-003` / `AC-1`, `AC-3` | `tests/agent/memory/test_memory_retriever.py` has no identical-content case (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify: add a heading-first event case whose content differs from its summary. | No case covers the injected source field. | `REQ-001` / `AC-2` | `tests/agent/memory/test_injection.py` `_event` sets `content` equal to `summary` (checked in Step 3) | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify `TestContentTruncationImpact`: replace the inline summary-precedence cases with cases that call the snippet builder. | The cases restate the old rule without calling production code. | `REQ-001` / `AC-2` | `tests/agent/memory/test_memory_injection_security.py` `TestContentTruncationImpact` (checked in Step 3) | itself | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify the retrieval and injection notes: injected source field, bound and de-duplication. | The injection description does not state them. | `REQ-004` / `AC-4` | `docs/23_agent/agent_11_03_memory-module-reference.md` `Default InjectionPolicy` and `PII filtering` notes (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/extract.py` | `_make_summary` and one event per type; unchanged. | `REQ-001` |
| `scripts/agent/memory/snippet_filter.py` | Redaction, truncation, neutralization; unchanged. | `REQ-001` |
| `scripts/agent/context_assembly.py` | `drop_inputs` removes memory entries under budget pressure. | `REQ-001` |
| `scripts/agent/memory/ingestion.py` | Calls `knn_search`. | `REQ-003` |
| `scripts/agent/services/config_validators.py` | Bounds `memory_max_content_chars` to 500. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-002`): with several events of identical content and other events, a block holds distinct contents and fills `limit` when enough distinct events exist, in text-only and hybrid mode.
- `AC-2` (`REQ-001`): an event whose first line is a heading injects the text after the heading, redacted and cut at `max_snippet_length`.
- `AC-3` (`REQ-003`): `knn_search` returns the same ids as before.
- `AC-4` (`REQ-004`): the page describes the behaviour and the documentation gates pass.

## Tests
- `tests/agent/memory/test_memory_retriever.py` (`REQ-002`, `REQ-003`): identical content across types and across the two lists; whitespace-only difference; `knn_search` unchanged.
- `tests/agent/memory/test_injection.py` and `tests/agent/memory/test_memory_injection_security.py` (`REQ-001`): heading-first content, long content, redaction on content.

## Documentation Impact
One page under `docs/23_agent/` (`REQ-004`).

## Assumptions
- Decision D-1 (injected text): the whole stored content up to the existing configured bound (default 500). Rejected: a heading-skipping excerpt (headings often carry the subject); a new excerpt setting (the configured value already documents the injected snippet length).
- Decision D-2 (budget): the worst case rises from about 3 x 120 to 3 x 500 characters. The context reduction stage already drops memory entries first under pressure.
- Decision D-3 (identity): content equality after whitespace collapse, across event types. Near duplicates stay; their handling belongs to ltm006.
- `extract.py`, named by the Issue, needs no change: `summary` is no longer injected.
- Overlap judgments (compatible): ltm001 and ltm002 (other functions of the retriever module), ltm009 (query masking in the injection module and its tests, other notes of the module reference page), ltm005 (other notes of the module reference page).- Adversarial verification (2026-12-25): no counter-evidence.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/memory/retriever.py` | Modify | Medium: per-turn memory injection | 11 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Medium: per-turn memory injection | 9 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low: test only | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low: test only | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low: test only | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low: documentation | 10 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: six files.

- One helper keeps the first hit per collapsed content. It runs on the lexical candidates before their cap, on the vector list before the merge, and on the merged list before its cap.
- Removing duplicates before the merge also stops copies from pushing other events down the vector ranks.
- When the lexical candidates hold fewer distinct contents than `limit`, the result is shorter. That is correct.

Consumer scan: `HybridRetriever.search` is called by the injection service only; `FtsRetriever` has no other production caller; `knn_search` is untouched.

Predictable fallout: module sizes are far below the gate; no inventory or generated count changes.

## Implementation steps
1. **Phase 1: Retrieval and injection**
   - [ ] Update `scripts/agent/memory/retriever.py` (`REQ-002`, `REQ-003`) and `scripts/agent/memory/injection.py` (`REQ-001`).
2. **Phase 2: Tests**
   - [ ] Update `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_injection.py` and `tests/agent/memory/test_memory_injection_security.py`; confirm the new cases fail before Phase 1.
3. **Phase 3: Documentation**
   - [ ] Update `docs/23_agent/agent_11_03_memory-module-reference.md` (`REQ-004`).
4. **Phase 4: Verification and hand-off**
   - [ ] Run the validation plan.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/agent/memory/` | Unit and integration | `uv run pytest tests/agent/memory tests/agent/test_conversation_state_manager.py` | pass | Defect reproduced by script; 360 memory tests passed before the change |
| `scripts/agent/memory/` | Static | `uv run ruff check scripts tests && uv run mypy scripts && uv run lint-imports` | clean | Not run: no source change at plan time |
| docs | Gates | `uv run python tools/run_validation_gates.py` | pass | Not run: no doc change at plan time |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | changed lines at least 90% | No `scripts/` diff at plan time |

## Risks
- **Risk**: longer entries raise token use. → **Mitigation**: bounded by the configured length; reduction drops memory entries first.
- **Risk**: longer text widens the prompt-injection surface of stored content. → **Mitigation**: neutralization to one line, the fixed framing and redaction stay.
- **Risk**: duplicates shrink the candidate pool below `limit`. → **Mitigation**: the candidate limit is 50, far above three slots.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Retrieval and injection | In Progress | — | — |  |
| 2 | Tests | In Progress | — | — |  |
| 3 | Documentation | In Progress | — | — |  |
| 4 | Verification and hand-off | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-123420_01_scripts_agent_memory_retriever.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123420_02_scripts_agent_memory_injection.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-123420_06_docs_23_agent_agent_11_03_memory-module-reference.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211816_ltm004_memory-injection-content-quality.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-095733
- **Evidence revision**: 07bd115eaf274b9ea8d5cadd10b4c1d9a4eb333a
- **Related target files**: `scripts/agent/memory/retriever.py`, `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Step 3 consumer check | `scripts/agent/memory/retriever.py` | 1 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `scripts/agent/memory/injection.py` | 1 | AC-2 | `tests/agent/memory/test_injection.py`, `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-002 | Required Changes | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Step 3 consumer check | `tests/agent/memory/test_memory_retriever.py` | 2 | AC-1, AC-3 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-001 | Required Changes | `tests/agent/memory/test_injection.py` | 2 | AC-2 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/agent/memory/test_memory_injection_security.py` | 2 | AC-2 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_11_03_memory-module-reference.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-123420 -->
