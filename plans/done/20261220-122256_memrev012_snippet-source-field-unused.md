## Goal
- Make `MemorySnippet` carry only the fields the current code and documentation agree on, by removing the `source` field that no production code reads, and by replacing the `text` comment's retired-layer prefix example with the label the redaction module actually applies.

## Priority
Medium

## Scope
- **In-Scope**: the `MemorySnippet` dataclass field set, the `text` field comment, the production call site that supplies the value, the tests that read the field or assert the field set, and the memory data-model documentation paragraph.
- **Out-of-Scope**: the `RetrievalMode` vocabulary and the mode-typing choice recorded as an open item for this package; the label semantics owned by `scripts/agent/memory/snippet_filter.py`; the `__all__` re-export surface of `scripts/agent/memory/__init__.py`; memory package file merges gated by `ADR-019`'s per-candidate approval; `InjectionPolicy.format_prefix_episodic` itself.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs merge decisions for this package; this Plan requests none. Within this Plan the documentation statement lands before the field-set test is rewritten, which is the row order below. N/A: no ordering dependency on another Plan or Issue.

## Background
- `scripts/agent/memory/models.py:109-113` documents `text` as a formatted string that "includes prefix like \"[Semantic memory]\"" and `source: str = ""` as `"semantic" or "episodic"` (checked in Step 2).
- The label the injection path applies is `PAST_OBSERVATION_LABEL = "[Past observation]"` (`scripts/agent/memory/snippet_filter.py:79`, applied by `label_as_past_observation` at `:89`). No memory module produces a `[Semantic memory]` prefix (checked in Step 2).
- Production writes `source` only, with the single value `"episodic"` (`scripts/agent/memory/injection.py:169`, supplied by `on_user_prompt` at `:203-206`). No production code reads it: `rg "\.source\b" scripts/ tools/` finds no `MemorySnippet` reader (checked in Step 2).
- `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:63` describes the snippet as "the formatted text and its score": two fields, not three (checked in Step 2).
- `InjectionPolicy.format_prefix_episodic` (`scripts/agent/memory/injection.py:103`) defaults to `[Episodic memory]`, not `[Semantic memory]`, and `tests/agent/memory/test_memory_injection_security.py:502` asserts the canonical path does not compose it, so the `text` comment's example does not describe that field either (checked in Step 2).

## Problem
Three descriptions of the same dataclass disagree: the documentation names two fields, `tests/agent/memory/test_memory_docs_examples.py:129` locks three, and the docstring comment documents a value no code produces. The field has no consumer, so it is a carried-over name from the retired semantic layer rather than part of the current contract.

Correction to the Issue's Target Files list: the Issue omits `tests/agent/memory/test_injection.py`, whose `_snippet` helper (`:66-68`) constructs `MemorySnippet` with `source` and is used by 12 call sites in that file (checked in Step 3). It is a reader of the field and must change in the same commit, so it is a target row here.

## Reason for Change
The memory package is the canonical episodic layer, so the vocabulary of the removed layer has no source left to describe. `rules/coding.md` Deprecation policy removes zero-caller surface the next time a Plan touches the file, which this Plan is, and the field-set test currently makes the disagreement invisible by treating the retired field as documented.

## Implementation Intent
Record the ownership decision first, then act on the recommended branch: `source` is a leftover, so delete the field and the value comment, update the field-set test so the deletion is locked, drop the value from the production call path, and make the `text` comment name the label the redaction module owns. Do not invent a new value vocabulary.

## Requirements
- `REQ-001`: the ownership decision for `source` is recorded before code changes; the recorded decision is removal, with no reserved future consumer.
- `REQ-002`: `MemorySnippet` carries `text` and `score` only; the `"semantic" or "episodic"` comment is gone.
- `REQ-003`: the `text` comment names the prefix a memory module actually produces (`PAST_OBSERVATION_LABEL`).
- `REQ-004`: the production path no longer supplies a `source` value, so `_build_snippets_from_hits` no longer takes that argument.
- `REQ-005`: the field-set test and every test that read the field assert the field set the documentation states, which locks the removal.
- `REQ-006`: the memory data-model documentation states the fields the dataclass carries after the decision, behavior-level, without duplicating the dataclass definition.
- `REQ-007`: the budget stage and the reduction ranking keep reading `text` and `score` unchanged.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-20 (fallout): added tests/agent/test_conversation_state_manager.py — Remove the source keyword from the MemorySnippet constructor call in the _memory helper, which breaks when the field is deleted.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | State the fields the dataclass carries after the decision, before the test is rewritten. | `REQ-006`, `AC-3` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:61-63` "the formatted text and its score" (checked in Step 2). | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/models.py` | Modify | Delete the `source` field and its value comment; rewrite the `text` comment to name the label the redaction module owns. | `REQ-002`, `REQ-003` | `scripts/agent/memory/models.py:112-113` comments (checked in Step 2). | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify | Remove the `source` parameter of `_build_snippets_from_hits` and the `"episodic"` argument passed by `on_user_prompt`. | `REQ-004` | `scripts/agent/memory/injection.py:149-172` builds the snippet, `:169` writes the field, `:203-206` supplies the value (checked in Step 2). | `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Assert the field set the documentation states (`{text, score}`) and drop the `source` default assertion. | `REQ-005` | `tests/agent/memory/test_memory_docs_examples.py:129` and `:135` (checked in Step 2). | itself | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify | Remove the assertion that reads the field. | `REQ-005` | `tests/agent/memory/test_memory_layer.py:127` (checked in Step 2). | itself | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Remove the assertion that reads the field. | `REQ-005` | `tests/agent/memory/test_memory_injection_security.py:493` (checked in Step 2). | itself | Verified |
| `tests/agent/memory/test_injection.py` | Modify | Remove the `source` parameter and keyword from the `_snippet` helper used by 12 call sites; its existing budget-stage tests are the `REQ-007` control. | `REQ-005`, `REQ-007` | `tests/agent/memory/test_injection.py:66-68`, found by `tools/scan_change_consumers.py --seed MemorySnippet` (checked in Step 3). | itself | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify | Remove the source keyword from the MemorySnippet constructor call in the _memory helper, which breaks when the field is deleted. | REQ-005 / AC-3 | tests/agent/test_conversation_state_manager.py:297 passes source="episodic" (found in Step 3a verification of row 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/snippet_filter.py` | Owns `PAST_OBSERVATION_LABEL`; `REQ-003` must name the label it produces, not declare a prefix. | `scripts/agent/memory/models.py`, `REQ-003` |
| `scripts/agent/memory/services.py` | Consumer candidate (`:109` returns `list[MemorySnippet]`); reads no field, so it is not affected. | `REQ-007` |
| `scripts/agent/memory/__init__.py` | Re-exports `MemorySnippet` (`:31`, `:54`); the class stays exported, so its surface is unchanged. | `REQ-002` |
| `registry/manifests/memory_api.yaml` | `:131-134` records the class name, signature, and summary; the generated block needs no refresh because no field text is copied there. | `REQ-002` |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Generated block that names `MemorySnippet` (`:66`); confirmed unchanged by `tools/generate_reference_table.py --check`. | `REQ-006` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `SHARED-003` records the retired semantic layer, the basis for `REQ-001`. | `REQ-001` |
| `skills/DESIGN.md` | Import-layer contract; the change adds no import edge. | `REQ-002` |
| `tools/check_docs_consistency.py` | Reports the memory-domain consistency result after the documentation row changes. | `REQ-006`, `AC-5` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the recorded decision is removal, with no reserved consumer, and the alternative branch is closed.
- `AC-2` (`REQ-002`): `dataclasses.fields(MemorySnippet)` is `{text, score}` and no `semantic` value vocabulary remains in `scripts/agent/memory/models.py`.
- `AC-3` (`REQ-003`, `REQ-005`, `REQ-006`): documentation, source comment, and test state the same field set, and the `text` comment names `[Past observation]`.
- `AC-4` (`REQ-004`): `rg "\.source\b|source=" scripts/agent/memory/ tests/agent/memory/` finds no `MemorySnippet` source use.
- `AC-5` (`REQ-007`): `uv run pytest tests/agent/memory/`, `uv run python tools/check_docs_consistency.py` for the memory domain, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `T-1` (`REQ-005`): `tests/agent/memory/test_memory_docs_examples.py::TestMemorySnippetSchema` asserts `{text, score}`; the assertion is the lock that prevents the field returning.
- `T-2` (`REQ-005`): `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`, and `tests/agent/memory/test_injection.py` no longer read or construct the field.
- `T-3` (`REQ-007`): existing budget-stage tests in `tests/agent/memory/test_injection.py` stay green unchanged, confirming `trim_to_budget` and the reduction ranking still read `text` and `score`.
- `T-4` (`AC-5`): memory-domain documentation consistency check.

## Documentation Impact
Documentation update required. The target doc is the memory data model and search behavior page named by `docs/23_agent/agent_00_document-guide.md`'s task row (`agent_11_02`), reached from `docs/00_index.md`'s Agent memory-layer row through `23_agent/agent_11_03_memory-module-reference.md`. It must state the fields the dataclass carries after the decision (`REQ-006`), behavior-level: the snippet's content, its score, and where the score comes from. Note: `docs/00_index.md`'s Agent task row does not name `agent_11_02` directly, so the plan uses the agent document guide's own row.

## Assumptions
- `source` is a leftover rather than reserved metadata, on the repository evidence that no production reader exists and no document records a reservation. This is the judgment call that selects the removal branch; the alternative branch (add a consumer and narrow the value set) stays open as `UNK-01`.
- The field-set test is documentation-derived, so the documentation statement must land in the same change as the test.
- `MemorySnippet` is a frozen dataclass and the change does not affect its hash or equality semantics used by tests.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `source` is reserved for a future consumer, for example a display or report naming which retrieval path produced a snippet. | Nothing in the repository states a reservation; the decision is an ownership statement. | Recommended option recorded in Design and Assumptions: treat it as a leftover and remove it. Owner confirms or overrides; an override reopens the target rows. | False |
| UNK-02 | Whether the `[Semantic memory]` example was intended to describe a configurable prefix. | None. Evidence resolves it in the negative: `scripts/agent/memory/injection.py:103` names `[Episodic memory]` and `tests/agent/memory/test_memory_injection_security.py:502` shows the canonical path does not compose that field, and no memory module emits `[Semantic memory]`. | Recorded: the comment must name `PAST_OBSERVATION_LABEL`. Whether `InjectionPolicy.format_prefix_episodic` itself is legacy is a separate decision outside this Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low | — | — | not applicable (rsynced) |
| `scripts/agent/memory/models.py` | Modify | Medium | — | — | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | Medium | — | — | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | — | — | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | — | — | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | — | — | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low | — | — | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Not assessed (amendment 2026-12-20) | N/A | N/A | Not assessed (amendment 2026-12-20) |

## Design
- Path B classification: 7 target rows, and the change removes a field of a public dataclass read by tests through the package export, which is a runtime-facing contract change.
- Architecture analysis: `scripts/agent/memory/models.py` imports `agent.memory.enums` and `shared.memory_defaults` only; `uv run lint-imports` reports 10 contracts KEPT and 0 broken at HEAD `7a1e0d968`, and the change adds no import edge, so `skills/DESIGN.md`'s import-layer contract is unaffected.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.memory.models` fan-in 12, fan-out 2; `agent.memory.injection` fan-in 3, fan-out 6; `agent.memory.snippet_filter` fan-in 4, fan-out 0; no cycle touches any of them.
- Consumer scan candidates (`uv run python tools/scan_change_consumers.py --seed MemorySnippet`, testmon state 0.1 days old): target rows are `scripts/agent/memory/models.py`, `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py`, and `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`; reference rows are `scripts/agent/memory/services.py` and `scripts/agent/memory/__init__.py`; `not affected: scripts/agent/memory/enums.py`, `shared/memory_defaults`, `scripts/agent/memory/extract.py`, `ingestion.py`, `mapper.py`, `retrieval_helpers.py`, `retriever.py`, `scoring.py`, `store.py`, `write_ops.py`, `scripts/agent/session_persister.py` import the class but never read the field; `not affected: tests/db/test_session_vector_mode.py` and `tests/agent/memory/test_memory_vec_session.py`, which the ADR index cites for episodic table ownership and are not dataclass-field consumers.
- Predictable fallout check: module size — no recorded size ceiling for these modules in `tools/check_module_size_baseline.txt`, so no baseline row; skill size — no covered instruction file changes; pinned counts — `tests/agent/memory/test_memory_docs_examples.py:129` is the pinned field set and is already a target row, `:109` pins `EpisodicEvent` fields and is not affected; tool inventory — no tool added or removed; generated blocks — `uv run python tools/generate_reference_table.py --check` reports no drift, and the manifest row holds only class name, signature, and summary, so the field removal changes no generated text.
- Design decision (`REQ-001`, alternatives): removal was chosen over adding a consumer because the documented contract already names two fields, production has zero readers, and no repository record reserves the field. The alternative, narrow the value set to `"episodic"` and add a consumer, requires inventing a consumer, which the Issue prohibits (`Do not invent a new value set`), so it is not a viable default branch.

## Implementation steps
1. **Phase 1: Record the decision and the documentation statement**
   - [ ] Record the ownership decision from `REQ-001` in the Plan and update the memory data-model paragraph to the field set after removal (`REQ-006`; `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`).
2. **Phase 2: Field removal**
   - [ ] Delete the `source` field and its value comment, and rewrite the `text` comment to name `PAST_OBSERVATION_LABEL` (`REQ-002`, `REQ-003`; `scripts/agent/memory/models.py`).
   - [ ] Remove the `source` parameter from `_build_snippets_from_hits` and the value passed by `on_user_prompt` (`REQ-004`; `scripts/agent/memory/injection.py`).
3. **Phase 3: Test alignment**
   - [ ] Update the field-set test to `{text, score}` and remove the `source` default assertion (`REQ-005`; `tests/agent/memory/test_memory_docs_examples.py`).
   - [ ] Remove the field readers (`REQ-005`; `tests/agent/memory/test_memory_layer.py`).
   - [ ] Remove the field reader (`REQ-005`; `tests/agent/memory/test_memory_injection_security.py`).
   - [ ] Remove the `source` parameter and keyword from the `_snippet` helper (`REQ-005`; `tests/agent/memory/test_injection.py`).
   - [ ] Modify (REQ-005; `tests/agent/test_conversation_state_manager.py`) — amendment 2026-12-20
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/memory/`, `uv run python tools/check_docs_consistency.py` for the memory domain, and `uv run python tools/run_validation_gates.py`; the unchanged `tests/agent/memory/test_injection.py` budget-stage tests confirm `REQ-007` (`AC-5`; `scripts/agent/memory/models.py`, `scripts/agent/memory/injection.py`, the four test rows).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/agent/memory/` changes; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-5`; `scripts/agent/memory/models.py`).

### Release units
**Unit**: field removal and its test alignment | **Phases**: 2, 3 | **Reason**: the field-set test and the four test readers fail as soon as the field is deleted, so Phase 2 cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/models.py` | Unit, dataclass field set | `uv run pytest tests/agent/memory/test_memory_docs_examples.py` | Field set is `{text, score}`; the `text` comment names `[Past observation]`. |
| `scripts/agent/memory/injection.py` | Unit, injected-snippet path | `uv run pytest tests/agent/memory/test_memory_layer.py tests/agent/memory/test_memory_injection_security.py` | No `source` assertion remains; label and score behavior unchanged. |
| `tests/agent/memory/test_injection.py` | Unit, helper construction and budget stage | `uv run pytest tests/agent/memory/test_injection.py` | Green with the helper without `source`. |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Documentation consistency | `uv run python tools/check_docs_consistency.py` | Memory-domain claim matches the dataclass field set. |
| `scripts/agent/memory/` | Static checks | `uv run ruff check scripts/agent/memory/`, `uv run mypy --no-namespace-packages scripts/` | No new findings. |
| `scripts/agent/memory/` | Diff-scoped coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Implementation diff reaches the 90% threshold; no changed lines are measurable at HEAD. |

## Risks
- **Risk**: a future report or display feature that names the retrieval path needs the field and the removal forces it back → **Mitigation**: `UNK-01` records the open ownership decision with the recommended branch; the field-set test locks whatever is decided.
- **Risk**: the field-set test is treated as the documentation contract, so changing the test before the documentation reopens the disagreement → **Mitigation**: row order puts the documentation statement first and both land in the same change.
- **Risk**: five test files change in one commit, so a regression in one reader could be mistaken for the removal itself → **Mitigation**: `T-3` keeps the budget-stage tests unchanged as the control, and each test row is validated by its own targeted run.
- **Risk**: rewriting the `text` comment could be read as introducing a new prefix rule → **Mitigation**: the comment names the constant owned by `scripts/agent/memory/snippet_filter.py` instead of a new literal.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the ownership decision and update the documentation paragraph (`REQ-001`, `REQ-006`) | Completed | — | 20261220-173312 | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` |
| 2 | Remove the field and the value comment, rewrite the `text` comment, drop the call-site argument (`REQ-002`, `REQ-003`, `REQ-004`) | Completed | — | 20261220-174701 | `scripts/agent/memory/models.py`, `scripts/agent/memory/injection.py` |
| 3 | Align the field-set test and the four test readers (`REQ-005`) | Completed | — | 20261220-174717 | `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py` |
| 4 | Run targeted tests, documentation consistency, gates, and deploy hand-off (`AC-5`) | Pending | — | — | `scripts/agent/memory/models.py` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-163556_01_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261220-163556_02_scripts_agent_memory_models.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-163556_03_scripts_agent_memory_injection.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-163556_04_tests_agent_memory_test_memory_docs_examples.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261220-163556_07_tests_agent_memory_test_injection.py.md | 3,4 | Procedure | Completed | — | — |
| implementations/20261220-163556_08_tests_agent_test_conversation_state_manager.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114220_memrev012_snippet-source-field-unused.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-122256
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `scripts/agent/memory/models.py`, `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_injection.py`, `tests/agent/test_conversation_state_manager.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions; no reservation recorded in the repository (checked in Step 2) | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Phase 1 | AC-1 | T-4 | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/memory/models.py:112-113` (checked in Step 2) | `scripts/agent/memory/models.py` | Phase 2 | AC-2 | T-1 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/memory/snippet_filter.py:79`, `:89` (checked in Step 2) | `scripts/agent/memory/models.py` | Phase 2 | AC-3 | T-1 | Confirmed by repository evidence |
| REQ-004 | Required Changes; `scripts/agent/memory/injection.py:169`, `:203-206` (checked in Step 2) | `scripts/agent/memory/injection.py` | Phase 2 | AC-4 | T-2 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; `tests/agent/memory/test_memory_docs_examples.py:129`, `:135`, `tests/agent/memory/test_memory_layer.py:127`, `tests/agent/memory/test_memory_injection_security.py:493` (checked in Step 2) | `tests/agent/memory/test_memory_docs_examples.py` | Phase 3 | AC-3, AC-5 | T-1 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; `tests/agent/memory/test_memory_layer.py:127` (checked in Step 2) | `tests/agent/memory/test_memory_layer.py` | Phase 3 | AC-3, AC-5 | T-2 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations; `tests/agent/memory/test_memory_injection_security.py:493` (checked in Step 2) | `tests/agent/memory/test_memory_injection_security.py` | Phase 3 | AC-3, AC-5 | T-2 | Confirmed by repository evidence |
| REQ-005 | Consumer scan candidate `tests/agent/memory/test_injection.py:66-68` (checked in Step 3); the Issue's Target Files list omits this file | `tests/agent/memory/test_injection.py` | Phase 3 | AC-3, AC-5 | T-2, T-3 | Confirmed by repository evidence |
| REQ-006 | Documentation Impact; `docs/23_agent/agent_11_02_memory-gate-data-model-search.md:61-63` (checked in Step 2) | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Phase 1 | AC-3 | T-4 | Confirmed by repository evidence |
| REQ-007 | Constraints; `scripts/agent/memory/injection.py:43` `TrimResult` and `:51-60` `trim_to_budget` read `text` and `score` only (checked in Step 2); `tests/agent/memory/test_injection.py` budget-stage tests are the control | `tests/agent/memory/test_injection.py` | Phase 4 | AC-5 | T-3 | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-20: Remove the source keyword from the MemorySnippet constructor call in the _memory helper, which breaks when the field is deleted. | tests/agent/test_conversation_state_manager.py | Phase 3 | AC-3 | itself | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-163556 -->
