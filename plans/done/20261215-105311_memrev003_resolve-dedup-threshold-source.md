## Goal
- Make the configured `DedupPolicy.threshold` (shipped value 0.3) the only source of the near-duplicate threshold, delete the unreachable `DEDUP_THRESHOLDS` table and the unread `DedupAction`/`DedupPolicy.action`, document the sign convention, and record the calibration as a condition for production enablement.

## Priority
High

## Scope
- **In-Scope**: make `_canonical_dedup_threshold` read the policy only; delete `DEDUP_THRESHOLDS`, `DedupAction`, and `DedupPolicy.action`; update the `__init__` export, the characterization test, the config comment, and the five documents that describe the threshold; regenerate the manifest and reference table.
- **Out-of-Scope**: plumbing `MemoryConfig.memory_dedup_threshold` into a `DedupPolicy` at a construction site (the config-plumbing and wiring work), the other inert keys, `SourceType`, `ExtractionDecision`, `RetrievalMode`, exact-hash dedup scope, retention behavior of `DUPLICATE_OF` relations, and the embedding model or normalization.
- **Dependencies**: Sequencing-only: per the owner decision of 2026-12-15 the threshold is decided before the wired construction site ships; the config-plumbing Issue (`memrev002`) reads this decision first and must not edit `enums.py` in the same commit. The vocabulary Plan (`memrev010`) and the module-merge Issue (`memrev009`) also touch `enums.py` and the manifest, so use separate commits and regenerate once per commit. No blocking dependency; the calibration is a precondition of production enablement, not of this code change.

## Background
Three sources of one number exist: `memory_dedup_threshold = 0.3` (`config/agent.toml:140`, `config_dataclasses.py:239`, builder `config_section_builders.py:267,318`), `DedupPolicy.threshold = 0.3` (`scripts/agent/memory/enums.py:67`), and `DEDUP_THRESHOLDS` (`enums.py:70-76`). The canonical path applies `DEDUP_THRESHOLDS.get("CONVERSATION", policy.threshold)` (`ingestion.py:173-178`), so the table key 0.85 always wins and the policy fallback is unreachable. Owner decision recorded in the Issue on 2026-12-15: configuration-driven, shipped value 0.3, calibrated on real data before production enablement; per-type thresholds are not adopted.

## Problem
A shipped configuration key has no effect and the applied value is 2.8x the documented one. Verification against the tree confirmed the Issue and found more: (1) `DedupAction` and `DedupPolicy.action` have no reader, and this Issue's own acceptance criterion forbids a public name that no code reads, while the vocabulary Issue explicitly leaves `DedupAction` to this one, so this Plan deletes them; (2) the existing characterization test `test_canonical_threshold_reads_the_conversation_key` (`tests/agent/memory/test_memory_layer.py:622-639`) links a neighbor at distance 0.1 under policy 0.05 only because the table's 0.85 applies, so it flips and must be rewritten; (3) `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:203` names `_canonical_dedup_threshold()` and carries an `unverified` note that this change resolves; (4) `config/agent.toml:140` has no comment about the unit; (5) the calibration cannot run on this host (no reach to the embedding server), so it stays an operational precondition.

## Reason for Change
A data-quality and capacity control must have one auditable source, and with a looser value linked events become non-deletable by retention (`scripts/db/episodic_retention.py:31-35`), so the value matters once the layer is wired.

## Implementation Intent
Option A as decided: `_canonical_dedup_threshold` returns `self._dedup_policy.threshold`, with the distance sign convention stated at the comparison site (`-hit.score < threshold`, since vec0 scores are negative distances). `DedupPolicy` keeps only `threshold`. The config-to-policy plumbing remains the construction-site work; tests prove the policy value wins.

## Requirements
- `REQ-001`: `_canonical_dedup_threshold` returns `self._dedup_policy.threshold` with no table lookup, and a comment at the comparison site states the sign convention.
- `REQ-002`: Delete `DEDUP_THRESHOLDS`, `DedupAction`, and `DedupPolicy.action` from `enums.py`, the `DedupAction` re-export and docstring mention from `memory/__init__.py`, and the import in `ingestion.py`.
- `REQ-003`: Rewrite `test_canonical_threshold_reads_the_conversation_key` to prove the policy value governs (policy value and the old 0.85 disagree both ways) and keep the other ingestion tests passing.
- `REQ-004`: State the L2 meaning and the provisional 0.3 value at `config_dataclasses.py:238` and `config/agent.toml:140`, without changing the shipped value.
- `REQ-005`: Update the five documents that describe the threshold (`agent_08_01:203`, `agent_08_03:75`, `agent_11_01:113`, `agent_11_02:57`, `agent_11_03:62`) to name the governing value and its home, and regenerate the manifest and reference table.
- `REQ-006`: The calibration on real event pairs is recorded as a condition of production enablement in the procedure and the docs; the shipped value changes only with a new owner decision.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_layer.py` | Modify | Rewrite the threshold characterization test and add a policy-versus-0.85 disagreement case | REQ-003; AC-2 | `tests/agent/memory/test_memory_layer.py:93-102,622-639,659,666` (checked in Step 2) | itself | Verified |
| `scripts/agent/memory/enums.py` | Modify | Delete `DEDUP_THRESHOLDS`, `DedupAction`, and the `action` field | REQ-002; AC-1 | `scripts/agent/memory/enums.py:56-76`; `rg` shows `action` and `DedupAction` have no reader (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify | Read the policy threshold only, drop the table import, state the sign convention | REQ-001, REQ-002; AC-1, AC-2 | `scripts/agent/memory/ingestion.py:23-24,173-199` (checked in Step 3) | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/__init__.py` | Modify | Remove the `DedupAction` re-export, `__all__` entry, and docstring mention | REQ-002; AC-1 | `scripts/agent/memory/__init__.py:5,19,47` (checked in Step 3) | N/A: package surface covered by the memory suite | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Reword the comment at `:238` to state the L2 distance meaning and provisional status | REQ-004; AC-4 | `scripts/agent/config_dataclasses.py:238-239` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `config/agent.toml` | Modify | Add a comment above `memory_dedup_threshold` naming the unit and the calibration condition; keep the value `0.3` | REQ-004, REQ-006; AC-4 | `config/agent.toml:140` carries the value with no comment (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Regenerate with the manifest generator | REQ-005; AC-5 | `registry/manifests/memory_api.yaml:44-50` lists `DedupAction` (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded block | REQ-005; AC-5 | `docs/23_agent/agent_11_04_memory-module-reference-generated.md:49-50` (checked in Step 3) | N/A: generated file | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Update the `memory_dedup_threshold` row and its `unverified` note | REQ-005, REQ-006; AC-3 | `agent_08_01_configuration-loading-agent-config.md:203` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | State the L2 distance meaning and the 0.3 value at the threshold sentence | REQ-005; AC-3 | `agent_08_03_configuration-tools-memory.md:75` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Name the governing threshold where the `duplicate_of` link is described | REQ-005; AC-3 | `agent_11_01_memory-overview-and-modes.md:113` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Name the governing threshold in the dedup sentence | REQ-005; AC-3 | `agent_11_02_memory-gate-data-model-search.md:57` (checked in Step 2) | N/A: documentation | Verified |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Name the governing threshold in the extraction bullet | REQ-005; AC-3 | `agent_11_03_memory-module-reference.md:62` (checked in Step 2) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/memory/retriever.py` | `knn_search` returns negative-distance scores; its bound must not change | REQ-001 |
| `scripts/db/episodic_retention.py` | The retention protection clause that makes a loose threshold costly (`:31-35`) | REQ-006 |
| `scripts/agent/config_section_builders.py` | Parses `memory_dedup_threshold` (`:267-268,318`); unchanged here | REQ-004 |
| `tests/agent/test_config_builders.py` | Pins the parsed config value (`:239,309`) | REQ-004 |

## Acceptance Criteria
- AC-1: `rg -n "DEDUP_THRESHOLDS|DedupAction|DedupPolicy\(.*action" scripts tests docs registry` returns no match, and exactly one expression (`self._dedup_policy.threshold`) determines the near-duplicate threshold (REQ-001, REQ-002).
- AC-2: the rewritten test shows a policy value below the neighbor distance blocks the link while the old 0.85 would have linked, and a policy value above it links; `uv run pytest tests/agent/memory -q` passes (REQ-003).
- AC-3: the five documents state that the configured value (default 0.3, an L2 distance) governs the link-only path and the doc gates pass (REQ-005, REQ-006).
- AC-4: `config/agent.toml` still has `memory_dedup_threshold = 0.3`, the dataclass comment states the unit, and `uv run pytest tests/agent/test_config_builders.py` passes (REQ-004).
- AC-5: after `uv run python tools/generate_reference_table.py --manifests --type memory`, only the `DedupAction` rows disappear and `--check` reports no drift; `uv run ruff check scripts tests`, `uv run mypy scripts`, `PYTHONPATH=scripts uv run lint-imports` pass (REQ-005).

## Tests
- Mutation check: perturb the policy threshold in a scratch run and confirm a test fails (REQ-003).
- Add a case where the policy value and the old table value disagree in both directions (REQ-003).
- Calibration (not run in this cycle, host cannot reach the embedding server): on a host that does, compute the L2 distance distribution of known near-duplicate and distinct event pairs, confirm 0.3 separates them, and record the result in the implementation procedure before enabling the wired layer in production (REQ-006).

## Documentation Impact
Required (REQ-005, REQ-006): `agent_08_01`, `agent_08_03`, `agent_11_01`, `agent_11_02`, `agent_11_03`, plus the regenerated `agent_11_04`, located through `docs/00_index.md` task-scope mapping. Edits follow `skills/python-documentation/SKILL.md` and the doc gates of `rules/tool-gates.md`; docs stay in English.

## Assumptions
- Owner decision of 2026-12-15 as recorded in the Issue: configuration-driven, 0.3, per-type thresholds not adopted, calibration before production enablement.
- Deleting `DedupAction` and `DedupPolicy.action` resolves the cross-Issue contradiction in favor of the acceptance criterion that no published name may refer to an unread value; it is reversible and no reader exists.
- The effective value moving from 0.85 to 0.3 affects no stored production data because production does not run this path yet; the Issue records the owner's approval.
- Overlap with the vocabulary and module-merge Issues on `enums.py` and the manifest is sequencing only; separate commits.
- Overlap with the unused-vocabulary Plan on `scripts/agent/memory/enums.py`, `scripts/agent/memory/__init__.py`, and the manifest, and with the project-parameter Plan on `scripts/agent/memory/ingestion.py` and the manifest, was judged compatible in Step 8b: different classes and exports (`DedupAction`, `DEDUP_THRESHOLDS` here; `SourceType`, `ExtractionDecision` there), different functions in `ingestion.py` (the threshold method and imports here; the constructor and the `extract_memories` call there); land one at a time, separate commits, regenerate once per commit.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Embedding model and whether the server L2-normalizes vectors | Not recorded in the repository; `docs/90_deployment/deployment_01_deployment.md:73` leaves the model to the operator | Calibration on a host that reaches the embedding server before production enablement | False |
| UNK-02 | Whether `DUPLICATE_OF` relations should block retention deletion | Only the retention protection clause reads them; the Issue marks it out of scope | Propose a separate Issue; not changed here | False |
| UNK-03 | Whether `DedupAction.SKIP_NEW` was reserved for a future replace-older policy | No document records the intent | Plan deletes it; reintroduce with a reader if needed | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/enums.py` | Modify | Medium | 2 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | Medium | 5 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Medium | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Low | 19 | High (94% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium | 23 | High (98% single author) | existing cp line at deploy/deploy.sh:155; no change needed |
| `registry/manifests/memory_api.yaml` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_03_memory-module-reference.md` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: thirteen modification targets across code, config, tests, generated files, and documents.

Architecture: no import-layer change; `PYTHONPATH=scripts uv run lint-imports` stays at 10 kept, 0 broken. Dependency graph: `rg -n "DEDUP_THRESHOLDS|memory_dedup_threshold|DedupPolicy|DedupAction" scripts config tests docs registry tools` lists the table's single lookup (`ingestion.py:178`), `DedupPolicy` construction in tests and the ingestion constructor, the config key's declaration, builder, and TOML line, and the docs rows. Consumer scan (removal of public names, config key unchanged): all candidates are rows or reference rows.

Predictable fallout check: generated blocks - only the `DedupAction` rows disappear; pinned counts - none found; module size - all files small; skill size and tool inventory: not affected. Deploy: `config/agent.toml` changes (comment only), so the deploy hand-off applies.

Historical analysis (`fill_affected_areas.py`) supplies churn and bus factor; operational dependency inspection: no port, database, lock, or dependency change, so `ss` and `pip-audit` do not apply; the calibration needs the embedding server, noted above. Persisted schema check: no DDL change.

Validation quality baseline (HEAD `24eb0ee2f`, 2026-12-15): `radon cc -s` `_canonical_neighbor_ids` A (4), `_canonical_dedup_threshold` A (1); `vulture --min-confidence 80` over `scripts/agent/memory` exit 0. diff-cover: changed lines are one return expression and deletions, covered by the rewritten test; the 90% threshold of `rules/toolchain.md` section 7 stays.

## Implementation steps
1. **Phase 1: Pin the governing source**
   - [ ] Rewrite the characterization test and add the disagreement case; confirm they fail on current code where they must (REQ-003; `tests/agent/memory/test_memory_layer.py`)
2. **Phase 2: Single source in code**
   - [ ] Delete the table, the unread enum and field, and the `DedupAction` export; read the policy threshold only and state the sign convention (REQ-001, REQ-002; `scripts/agent/memory/enums.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/__init__.py`)
3. **Phase 3: State the unit in configuration**
   - [ ] Reword the dataclass comment and add the TOML comment, keeping `0.3` (REQ-004, REQ-006; `scripts/agent/config_dataclasses.py`, `config/agent.toml`)
4. **Phase 4: Regenerate the manifest and reference table**
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests --type memory` and confirm only `DedupAction` rows disappear (REQ-005; `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`)
5. **Phase 5: Update the documents**
   - [ ] State the governing value, its unit, and the calibration condition in the five chapters and run the doc gates (REQ-005, REQ-006; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`)
6. **Phase 6: Verification and deployment hand-off**
   - [ ] Run the validation plan; `config/agent.toml` is deployed, so deploying is the user's decision and requires this change committed and pushed first (`skills/deploy/SKILL.md`); record the calibration result before production enablement (REQ-006; all target rows)

### Release units
**Unit**: single threshold source | **Phases**: 1, 2 | **Reason**: the rewritten test asserts the policy value governs, which fails until the table lookup is removed in phase 2, and removing the lookup flips the old characterization test, so the two phases validate only together.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/memory/` | Unit | `uv run pytest tests/agent/memory -q` | Pass after phase 2 |
| `scripts/agent/`, config | Config | `uv run pytest tests/agent/test_config_builders.py tests/agent/test_agent_factory.py` | Pass; value stays 0.3 |
| `scripts/` | Static and contract | `uv run ruff check scripts tests`; `uv run mypy scripts`; `PYTHONPATH=scripts uv run lint-imports`; `uv run python tools/check_docstrings.py` | Clean; 10 kept, 0 broken |
| manifest and reference | Generator | `uv run python tools/generate_reference_table.py --manifests --type memory`; `uv run python tools/generate_reference_table.py --check` | Only `DedupAction` rows disappear; no drift |
| `docs/23_agent/` | Doc gates | `uv run python tools/run_validation_gates.py` | All applicable doc checkers pass |
| production enablement | Calibration (operational) | Distance distribution of known near-duplicate and distinct pairs on a host that reaches the embedding server | 0.3 separates them; result recorded before enablement |

## Risks
- **Risk**: the 0.85 to 0.3 move changes which neighbors link → **Mitigation**: owner approval recorded in the Issue; no production data is affected because the path is not run in production yet; the calibration gates enablement.
- **Risk**: the characterization test and the source change are applied out of order and the suite is red between them → **Mitigation**: phases 1 and 2 are a declared release unit.
- **Risk**: another Plan edits `enums.py` and the manifest concurrently → **Mitigation**: separate commits, regenerate once per commit.
- **Risk**: operators read 0.3 as a validated value → **Mitigation**: the TOML and dataclass comments say it is provisional until calibrated.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|---|---|---|---|---|---|
| 1 | Phase 1: rewrite the threshold test (row 1) | Completed | — | 20261215-134017 | release unit with phase 2 |
| 2 | Phase 2: single source in code (rows 2-4) | Completed | — | 20261215-134017 | release unit with phase 1 |
| 3 | Phase 3: state the unit in configuration (rows 5-6) | Completed | — | 20261215-134017 | config is deployed |
| 4 | Phase 4: regenerate manifest and reference (rows 7-8) | Completed | — | 20261215-134017 |  |
| 5 | Phase 5: update the five documents (rows 9-13) | Completed | — | 20261215-134017 |  |
| 6 | Phase 6: verification and deployment hand-off (no target row) | Completed | — | — | deploy is the user's decision; calibration before enablement; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded in this cycle | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261215-112227_01_tests_agent_memory_test_memory_layer.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261215-112227_02_scripts_agent_memory_enums.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112227_03_scripts_agent_memory_ingestion.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112227_04_scripts_agent_memory___init__.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261215-112227_05_scripts_agent_config_dataclasses.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261215-112227_06_config_agent.toml.md | 3,6 | Procedure | Completed | — | — |
| implementations/20261215-112227_07_registry_manifests_memory_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-112227_08_docs_23_agent_agent_11_04_memory-module-reference-generated.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261215-112227_09_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261215-112227_10_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261215-112227_11_docs_23_agent_agent_11_01_memory-overview-and-modes.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261215-112227_12_docs_23_agent_agent_11_02_memory-gate-data-model-search.md.md | 5 | Procedure | Completed | — | — |
| implementations/20261215-112227_13_docs_23_agent_agent_11_03_memory-module-reference.md.md | 5 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-192203_memrev003_resolve-dedup-threshold-source.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261215-105311
- **Evidence revision**: 24eb0ee2fb90f9d7fd0da9dc815989fc9815bf6c
- **Related target files**: `tests/agent/memory/test_memory_layer.py`, `scripts/agent/memory/enums.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/__init__.py`, `scripts/agent/config_dataclasses.py`, `config/agent.toml`, `registry/manifests/memory_api.yaml`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Testing Expectations; `test_memory_layer.py:622-639` | `tests/agent/memory/test_memory_layer.py` | 1 | AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria; Step 2 found `DedupAction` and `action` unread | `scripts/agent/memory/enums.py` | 2 | AC-1 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes; `ingestion.py:173-199` | `scripts/agent/memory/ingestion.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria; Step 2 found `DedupAction` and `action` unread | `scripts/agent/memory/ingestion.py` | 2 | AC-1, AC-2 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes and Acceptance Criteria; Step 2 found `DedupAction` and `action` unread | `scripts/agent/memory/__init__.py` | 2 | AC-1 | N/A | Derived from confirmed evidence |
| REQ-004 | Issue Implementation Intent | `scripts/agent/config_dataclasses.py` | 3 | AC-4 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Issue Implementation Intent | `config/agent.toml` | 3, 6 | AC-4 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-006 | Issue Decision and Constraints | `config/agent.toml` | 3, 6 | AC-4 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `registry/manifests/memory_api.yaml` | 4 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 4 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 5 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Decision and Constraints | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 5 | AC-3 | N/A | Explicit in issue |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 5 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 5 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | 5 | AC-3 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Documentation Impact; manifest `:42-50` | `docs/23_agent/agent_11_03_memory-module-reference.md` | 5 | AC-3 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261215-112227 -->
