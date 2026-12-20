## Goal
- Make `scripts/shared/memory_defaults.py` the single definition of the summary length rule, have both the DTO enforcement and the extraction path read it, and remove the comment justification that names a module no longer carrying the rule.

## Priority
Medium

## Scope
- **In-Scope**: the summary-rule definition in `scripts/shared/memory_defaults.py`, the `SUMMARY_MAX_CHARS` binding and the comment in `scripts/agent/memory/models.py`, the `_make_summary` default in `scripts/agent/memory/extract.py`, the test that asserts the truncation length, and a new contract test tying both consumers to the single definition.
- **Out-of-Scope**: the content limit value and its configured-bound relationship; `MemorySnippet.source` and its value set, tracked by the snippet-source Plan; the package `__all__` re-export surface, tracked by the package-surface Plan; any `ADR-019` merge for this package; test files other than the two named below.
- **Dependencies**: `ADR-019` (`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`) governs merge decisions for this package; this Plan requests none. `skills/DESIGN.md`'s import-layer contract is the reason the memory package cannot import the config layer. Within this Plan the single definition lands before its readers, which is the row order below. N/A: no ordering dependency on another Plan or Issue.

## Background
- `scripts/agent/memory/models.py:15-18` justifies the length rules as restatements "because the canonical path must not import from the legacy `types.py`"; `SUMMARY_MAX_CHARS = 120` follows at `:19` and `CONTENT_MAX_CHARS = MEMORY_MAX_CONTENT_CHARS` at `:20`. Correction to the Issue's citation: the comment is at `:15-18`, not `:14-18` (`:14` is a blank line).
- `scripts/shared/memory_defaults.py:10` defines `MEMORY_MAX_CONTENT_CHARS = 500` as the single definition of the stored content limit, `:9` states the configured bound cannot exceed it, and the module docstring states that the config dataclass, the section builder, and the memory package import these values and that the module imports nothing. `models.py:11` imports it. The content rule therefore has one owner already; only the summary rule is a duplicated literal. The module is 682 B and lives in `shared/`, outside `ADR-019`'s `scripts/agent/` candidate rule (checked in Step 2).
- `scripts/agent/memory/types.py` holds `EmbeddingErrorKind` and `EmbeddingResult` only: no length constant exists there, so the comment's justification names a module that cannot be the source of the rule, and the semantic-layer wording belongs to the retired layer recorded as `SHARED-003` (checked in Step 2).
- `scripts/agent/memory/extract.py:165` defines `_make_summary(content: str, max_chars: int = 120)` and calls it at `:225` with the default, not through any constant; `:290` bounds content through `CONTENT_MAX_CHARS`. The two definitions of the summary rule agree by coincidence (checked in Step 2).
- `tests/agent/memory/test_memory_docs_examples.py:103` asserts the construction-time truncation against `SUMMARY_MAX_CHARS` (imported from `agent.memory.models` at `:17`); `tests/agent/test_config_dataclasses.py:491-501` asserts `CONTENT_MAX_CHARS == cfg.memory_max_content_chars`, so the content rule is a locked contract. No test ties the extraction default to the DTO constant (checked in Step 2).
- Graph counts from `tools/scan_import_graph.py` at HEAD `7a1e0d968`: `agent.memory.models` fan-in 12, fan-out 2 (`agent.memory.enums`, `shared.memory_defaults`); `shared.memory_defaults` fan-in 10, fan-out 0; `agent.memory.extract` fan-in 3, fan-out 4 including `shared.memory_defaults`; no cycle touches any of them. `extract.py` already imports `shared.memory_defaults` (`:28`), so reading the new entry adds no module-level import edge (checked in Step 2/3).
- Documentation states behavior, not numbers: `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` bounds summaries and content without citing the values, and `agent_08_03:72` and `agent_11_03:56` say the defaults live once in `scripts/shared/memory_defaults.py` without listing entries, so no documentation page names the summary entry (checked in Step 2).

## Problem
The summary length rule has two owners, `models.py:19` and the `extract.py:165` default, and the only recorded reason for the second one names a module that no longer contains the rule. Nothing prevents divergence: changing the extraction default does not change the DTO limit, and the DTO enforcement at `models.py:81` would silently truncate a summary produced at a different bound. The comment also mis-describes the content rule as a restatement when it is an import of the single definition.

## Reason for Change
The project keeps one definition per memory default in `scripts/shared/memory_defaults.py`, and the import-layer contract in `skills/DESIGN.md` is why the memory package cannot import the config layer. A duplicated numeric literal whose justification names a module that cannot hold the rule is the kind of surface that survives after the thing it protected is gone, and it leaves the ownership of the summary rule ambiguous.

## Implementation Intent
Record the ownership decision, then act on the recommended branch: the summary rule is a memory default, so it moves to `scripts/shared/memory_defaults.py` next to the content limit as `MEMORY_MAX_SUMMARY_CHARS`. `models.py` binds `SUMMARY_MAX_CHARS` to it, `extract.py` uses it as the `_make_summary` default, and the comment states only the current rule. The test that asserts truncation asserts against the single definition, and a new contract test ties both consumers to it so the coincidence cannot become a divergence.

## Requirements
- `REQ-001`: the ownership decision is recorded before code changes; the recorded decision is `scripts/shared/memory_defaults.py`, the recommended branch, matching the existing single-definition pattern for memory defaults.
- `REQ-002`: one definition of the summary length rule exists in `scripts/`: `MEMORY_MAX_SUMMARY_CHARS = 120` in `scripts/shared/memory_defaults.py`, read by the DTO enforcement through the `SUMMARY_MAX_CHARS` binding in `scripts/agent/memory/models.py` and by the `_make_summary` default in `scripts/agent/memory/extract.py`; the `120` literal is gone.
- `REQ-003`: the `models.py` comment names no module that does not carry the rule; it states only the current rule, the content limit as the schema bound and the summary limit as the shared default, and the new entry carries the single-definition statement.
- `REQ-004`: `tests/agent/memory/test_memory_docs_examples.py:100-105` asserts against the single definition rather than a restated literal, and a new contract test asserts that the extraction default and the DTO enforcement resolve to the same value.
- `REQ-005`: truncation behavior on construction (`models.py:80-81`) does not change: the same lengths are enforced for the same fields, and the content limit and its test stay untouched.
- `REQ-006`: `scripts/shared/memory_defaults.py` keeps importing nothing, and `uv run lint-imports` stays at 10 kept contracts, 0 broken.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Modify | Add `MEMORY_MAX_SUMMARY_CHARS = 120` as the single definition, with a comment stating it, next to the content limit. | `REQ-002`, `REQ-003` | `scripts/shared/memory_defaults.py:10` the existing single-definition pattern, `:1-6` the imports-nothing docstring (checked in Step 2). | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/models.py` | Modify | Bind `SUMMARY_MAX_CHARS` to the shared definition instead of restating `120`; rewrite the `:15-18` comment to state only the current rule. | `REQ-002`, `REQ-003`, `REQ-005` | `scripts/agent/memory/models.py:15-18` stale justification, `:19` duplicated literal, `:80-81` enforcement (checked in Step 2). | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify | Use the shared definition as the `_make_summary` default instead of the literal `120`. | `REQ-002` | `scripts/agent/memory/extract.py:165` literal default, `:225` call using the default, `:28` existing `shared.memory_defaults` import (checked in Step 2). | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Assert the truncation against the single definition; add the contract test tying the extraction default and the DTO enforcement to the same value. | `REQ-004` | `tests/agent/memory/test_memory_docs_examples.py:17` import, `:103` assertion, no existing tie between the two consumers (checked in Step 2). | itself | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/agent/test_config_dataclasses.py` | `:491-501` locks the content rule through `agent.memory.models.CONTENT_MAX_CHARS`; stays green unchanged, which is why the content binding must not change (`REQ-005`). | `REQ-005` |
| `scripts/agent/memory/types.py` | The module the stale comment names; holds no length constant, read only. | `REQ-003` |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | States the bounding behavior without numbers; unchanged. | `REQ-003` |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | `:72` states the defaults live once in `scripts/shared/memory_defaults.py` without listing entries; unchanged. | `REQ-002` |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | `:56` states the same single-definition rule without entries; unchanged. | `REQ-002` |
| `skills/DESIGN.md` | Import-layer contract; the change adds no cross-layer edge. | `REQ-006` |
| `tools/check_docs_consistency.py` | Reports the memory-domain consistency result; no numeric claim exists to update. | `AC-5` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the recorded decision names `scripts/shared/memory_defaults.py` as the owner, and the extraction-rule branch is closed unless the owner overrides.
- `AC-2` (`REQ-002`): `rg "120" scripts/agent/memory/models.py scripts/agent/memory/extract.py` finds no summary rule, and both consumers read `MEMORY_MAX_SUMMARY_CHARS`.
- `AC-3` (`REQ-003`): no comment in `scripts/` names a module that does not carry the rule.
- `AC-4` (`REQ-004`): the updated test asserts against the single definition, and the new contract test asserts the extraction default and the DTO enforcement resolve to the same value, and passes.
- `AC-5` (`REQ-005`, `REQ-006`): `uv run pytest tests/agent/memory/ tests/agent/test_config_dataclasses.py`, `uv run lint-imports`, the memory-domain documentation consistency check, and `uv run python tools/run_validation_gates.py` pass; the construction-time truncation lengths are unchanged.

## Tests
- `T-1` (`REQ-004`): `tests/agent/memory/test_memory_docs_examples.py` asserts the construction-time truncation against `MEMORY_MAX_SUMMARY_CHARS` through the import, not a literal.
- `T-2` (`REQ-004`): new contract test in the same file: `inspect.signature` default of `scripts/agent/memory/extract.py::_make_summary` equals `MEMORY_MAX_SUMMARY_CHARS`, and `SUMMARY_MAX_CHARS` in `scripts/agent/memory/models.py` equals the same value, so neither side can revert to an independent literal.
- `T-3` (`REQ-005`): `tests/agent/test_config_dataclasses.py:491-501` stays green unchanged; the content rule is the control.
- `T-4` (`AC-5`): memory suite, config dataclass test, `uv run lint-imports`, documentation consistency, validation gates.

## Documentation Impact
No `docs/*.md` content change: no documentation page cites the summary length number, and the single-definition statement (`agent_08_03:72`, `agent_11_03:56`) is already satisfied by behavior-level wording. The single-definition statement for the new entry lives as a comment on the entry in `scripts/shared/memory_defaults.py`, which is source documentation and a target row. If the owner overrides to the extraction-rule branch, the extraction module's responsibility line in `agent_11_03` would name the rule and the documentation rows reopen.

## Assumptions
- The summary rule is a memory default, not an extraction module-local rule; the Issue records the current documentation calling it both. The recommended branch follows the existing single-definition pattern and the task instruction to proceed with the recommended option; `UNK-01` carries the owner confirmation.
- `models.py` keeps the `SUMMARY_MAX_CHARS` and `CONTENT_MAX_CHARS` bindings so the existing test imports (`tests/agent/memory/test_memory_docs_examples.py:17`, `tests/agent/test_config_dataclasses.py`) stay valid; a binding to the shared definition is a read, not a restatement.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the summary length is a memory default (shared) or an extraction rule (module-local); documentation calls it both. | No repository record decides ownership; it is an owner statement. | Recommended option recorded in Design: shared defaults owns it, matching the single-definition pattern; the extraction branch closes only by owner override, which would reopen the target rows. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/models.py` | Modify | Medium | 5 | High (90% single author) | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | Low | 4 | High (90% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B classification: 4 target rows, the change moves the ownership of a cross-module constant read through the import graph, and adds a contract test; the decision on ownership is the classification trigger.
- Architecture analysis: `scripts/shared/memory_defaults.py` imports nothing and must keep importing nothing (`REQ-006`); `agent.memory.models` and `agent.memory.extract` already import `shared.memory_defaults`, so no new module-level edge is added, `uv run lint-imports` reports 10 contracts KEPT and 0 broken at HEAD `7a1e0d968`, and reading a new name inside the existing edge cannot break a contract.
- Dependency graphing (`tools/scan_import_graph.py` at HEAD `7a1e0d968`): `agent.memory.models` fan-in 12, fan-out 2; `shared.memory_defaults` fan-in 10, fan-out 0; `agent.memory.extract` fan-in 3, fan-out 4; no cycle touches any of them. The change adds no edge, so no module's candidate status changes, and `models.py` stays outside `ADR-019`'s 2 KB rule at 3978 B.
- Consumer scan (`uv run python tools/scan_change_consumers.py --seed SUMMARY_MAX_CHARS --seed scripts/shared/memory_defaults.py`, testmon state 0.1 days old): target rows are the four above; `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/retrieval_helpers.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/services/config_validators.py` import other entries of the module and are `not affected: they read no summary-rule name`; `docs/23_agent/agent_08_03_configuration-tools-memory.md` and `docs/23_agent/agent_11_03_memory-module-reference.md` are documentation hits stating the single-definition rule without entries, `not affected: no entry list to update`; the ADR index citations are test-ownership records for episodic table ownership, `not affected: they do not read the constant`.
- Predictable fallout check: module size — no recorded size baseline row for these modules, and `shared/memory_defaults.py` (682 B) is outside the `scripts/agent/` candidate rule; skill size — no covered instruction file changes; pinned counts — no test pins the summary number as a literal; the pin at `tests/agent/memory/test_memory_docs_examples.py:103` is already a target row, and `tests/agent/test_config_dataclasses.py:491-501` pins the content rule and stays unchanged as the control; tool inventory — no tool added or removed; generated blocks — `uv run python tools/generate_reference_table.py --check` reports no drift at HEAD.
- Generated reference control: the generated reference names `validate_memory_max_content_chars` at `docs/23_agent/agent_14_reference-api-subpackages-generated.md:117`, defined at `scripts/agent/services/config_validators.py:326`, a content-limit validator untouched here.
- Design decision (`REQ-001`, alternatives): shared-defaults ownership was chosen over an extraction-module-local rule because the module already exists with the single-definition pattern, the memory package can read it without touching the config layer, and an extraction-local rule would keep the DTO enforcement reading across the package boundary or restate the value. The extraction branch remains the alternative if the owner overrides.
- Naming: `MEMORY_MAX_SUMMARY_CHARS` follows the existing `MEMORY_MAX_CONTENT_CHARS` form, keeping the `MEMORY_MAX_*` entry vocabulary.

## Implementation steps
1. **Phase 1: Record the decision and land the single definition**
   - [ ] Record the ownership decision from `REQ-001` in the Plan and add `MEMORY_MAX_SUMMARY_CHARS = 120` to `scripts/shared/memory_defaults.py` with the single-definition comment (`REQ-002`, `REQ-003`; `scripts/shared/memory_defaults.py`).
2. **Phase 2: Reader alignment**
   - [ ] Bind `SUMMARY_MAX_CHARS` to the shared definition and rewrite the `:15-18` comment to state only the current rule (`REQ-002`, `REQ-003`; `scripts/agent/memory/models.py`).
   - [ ] Change the `_make_summary` default from the literal `120` to the shared definition (`REQ-002`; `scripts/agent/memory/extract.py`).
3. **Phase 3: Test alignment**
   - [ ] Update `tests/agent/memory/test_memory_docs_examples.py:100-105` to assert against the single definition and add the contract test (`REQ-004`; `tests/agent/memory/test_memory_docs_examples.py`).
4. **Phase 4: Validation & Deployment**
   - [ ] Run `uv run pytest tests/agent/memory/ tests/agent/test_config_dataclasses.py`, `uv run lint-imports`, `uv run python tools/check_docs_consistency.py` for the memory domain, `uv run ruff check scripts/`, and `uv run python tools/run_validation_gates.py` (`REQ-005`, `REQ-006`, `AC-5`; the three source rows and the test row).
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/shared/memory_defaults.py`, `scripts/agent/memory/models.py`, and `scripts/agent/memory/extract.py` changes; prerequisite: the change is committed and pushed first, and deploying is the user's decision (approval gate) (`AC-5`; `scripts/shared/memory_defaults.py`).

### Release units
**Unit**: single definition, readers, and tests | **Phases**: 1, 2, 3 | **Reason**: the contract test fails until the shared entry exists and both readers read it, so no phase can be validated alone; the three source rows and the test row land in one commit.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/shared/memory_defaults.py` | Unit, single definition | `uv run pytest tests/agent/memory/test_memory_docs_examples.py` | Truncation asserted against `MEMORY_MAX_SUMMARY_CHARS`. |
| `scripts/agent/memory/extract.py` | Contract test | same test file | `_make_summary` default equals `MEMORY_MAX_SUMMARY_CHARS`; `SUMMARY_MAX_CHARS` equals the same value. |
| `scripts/agent/memory/models.py` | Regression, construction-time truncation | `uv run pytest tests/agent/memory/` | Same lengths for the same fields (`REQ-005`). |
| `tests/agent/test_config_dataclasses.py` | Control, content-rule pin | `uv run pytest tests/agent/test_config_dataclasses.py` | Green unchanged. |
| `scripts/` | Architecture contract | `uv run lint-imports` | 10 kept, 0 broken; `shared` imports nothing. |
| `scripts/` | Static checks | `uv run ruff check scripts/` | No new findings. |
| memory domain | Documentation consistency | `uv run python tools/check_docs_consistency.py` | No numeric claim to update; passes. |
| `scripts/` | Diff-scoped coverage | `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Changed lines covered by `T-1`, `T-2`; reaches 90%. |

## Risks
- **Risk**: the owner decides the summary rule is extraction-local, which moves the definition back and reopens the rows → **Mitigation**: `UNK-01` records the open decision with the recommended branch; the contract test locks whichever owner decision is recorded.
- **Risk**: the truncation ellipsis difference between `extract.py` (`+1` with the ellipsis character) and `models.py` `._truncate` could be mistaken for a behavior change → **Mitigation**: `REQ-005` locks construction-time behavior only; `T-1` keeps the existing `+1` assertion shape, and `T-3` keeps the content-rule tests as the control.
- **Risk**: a future consumer imports `SUMMARY_MAX_CHARS` as if it were the definition → **Mitigation**: the binding is documented in the rewritten comment as a read of the single definition, and `T-2` asserts it stays equal to the shared entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the decision and add the shared definition (`REQ-001`, `REQ-002`, `REQ-003`) | Completed | — | 20261220-181749 | `scripts/shared/memory_defaults.py` |
| 2 | Align the two readers and the comment (`REQ-002`, `REQ-003`) | Completed | — | 20261220-181749 | `scripts/agent/memory/models.py`, `scripts/agent/memory/extract.py` |
| 3 | Update the test and add the contract test (`REQ-004`) | Completed | — | 20261220-181749 | `tests/agent/memory/test_memory_docs_examples.py` |
| 4 | Run tests, contract checks, gates, and deploy hand-off (`REQ-005`, `REQ-006`, `AC-5`) | Pending | — | — | `scripts/agent/memory/models.py` |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261220-165520_01_scripts_shared_memory_defaults.py.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261220-165520_02_scripts_agent_memory_models.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-165520_03_scripts_agent_memory_extract.py.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261220-165520_04_tests_agent_memory_test_memory_docs_examples.py.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261220-114223_memrev015_models-duplicate-length-constants.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261220-124453
- **Evidence revision**: 7a1e0d9688cb945091149e5622fd3478c5b80657
- **Related target files**: `scripts/shared/memory_defaults.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_docs_examples.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Unresolved Questions; documentation calls the rule both a shared default and an extraction rule (checked in Step 2) | `scripts/shared/memory_defaults.py` | Phase 1 | AC-1 | T-4 | Needs confirmation |
| REQ-002 | Required Changes; `scripts/agent/memory/models.py:19`, `scripts/agent/memory/extract.py:165`, `scripts/shared/memory_defaults.py:10` (checked in Step 2) | `scripts/shared/memory_defaults.py` | Phase 1 | AC-2 | T-1, T-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes; consumers read the single definition (checked in Step 2) | `scripts/agent/memory/models.py` | Phase 2 | AC-2 | T-2 | Confirmed by repository evidence |
| REQ-002 | Required Changes; consumers read the single definition (checked in Step 2) | `scripts/agent/memory/extract.py` | Phase 2 | AC-2 | T-2 | Confirmed by repository evidence |
| REQ-003 | Required Changes; `scripts/agent/memory/models.py:15-18` stale justification, `scripts/agent/memory/types.py` holds no length constant (checked in Step 2) | `scripts/agent/memory/models.py` | Phase 2 | AC-3 | — | Confirmed by repository evidence |
| REQ-003 | Required Changes; single-definition statement on the new entry (checked in Step 2) | `scripts/shared/memory_defaults.py` | Phase 1 | AC-3 | — | Confirmed by repository evidence |
| REQ-004 | Testing Expectations; `tests/agent/memory/test_memory_docs_examples.py:17`, `:103` (checked in Step 2) | `tests/agent/memory/test_memory_docs_examples.py` | Phase 3 | AC-4 | T-1, T-2 | Confirmed by repository evidence |
| REQ-005 | Constraints; `scripts/agent/memory/models.py:80-81`, `tests/agent/test_config_dataclasses.py:491-501` (checked in Step 2) | `scripts/agent/memory/models.py` | Phase 4 | AC-5 | T-3 | Confirmed by repository evidence |
| REQ-006 | Constraints; `scripts/shared/memory_defaults.py` imports nothing, `uv run lint-imports` 10 kept at HEAD `7a1e0d968` (checked in Step 2) | `scripts/shared/memory_defaults.py` | Phase 4 | AC-5 | T-4 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261220-165520 -->
