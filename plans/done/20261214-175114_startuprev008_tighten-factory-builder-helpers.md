## Goal
- Remove three pieces of noise from `scripts/agent/factory.py` (the unused `_logger` and its `import logging`, the single-field `HistoryManagerResult` wrapper, and the `-> object` return type of `init_tracer`) and document why the two remaining `build_llm_url(ctx.cfg.llm.llm_url)` derivations stay, because consuming `ctx.conv.llm_url` at those sites would change behavior.

## Priority
Low

## Scope
- **In-Scope**: deleting `_logger` and `import logging` in `scripts/agent/factory.py`; making `_build_history_manager` return `HistoryManager` and deleting `HistoryManagerResult`; annotating `init_tracer` with `TracerProtocol`; a comment at each of the two remaining `build_llm_url(ctx.cfg.llm.llm_url)` call sites in `scripts/agent/factory.py` and `scripts/agent/services/session_title.py` stating why it is derived locally; regenerating the generated reference.
- **Out-of-Scope**: moving the `ctx.conv.llm_url` assignment or making `scripts/agent/factory.py` or `scripts/agent/services/session_title.py` consume it (rejected by Step 2/3 evidence, see Problem); the `on_client_created` hook design; `scripts/rag` consumers of `build_llm_url`; any tracer behavior change; the llm-url reload-staleness of `ctx.conv.llm_url` and `HistoryManager` (pre-existing, filed as an Unknown).
- **Dependencies**: The config-extraction Plan (startuprev007) touches the same construction wiring (`factory.build_agent_context` caller); this Plan lands first and that Plan rebases (the Issue allows either order). No open dependency blocks this Plan.

## Background
`factory.py` builds the agent services into `ctx.services` (`build_agent_context`). `build_llm_url` is the shared helper `scripts/shared/llm_client.py:29`; the agent derives the chat URL in three places: `factory.py:151` (HistoryManager), `startup_component_init.py:66` (assigns `ctx.conv.llm_url`) and `services/session_title.py:63` (per request).

## Problem
Confirmed in Step 3: `_logger` (`factory.py:41`) has no reference and `import logging` (`:17`) serves only it; `HistoryManagerResult` (`:62`) wraps one field and is used only at `:146-148` and `:193-202`; `init_tracer` (`:164`) returns `build_tracer(...)`, which `scripts/shared/otel_tracer.py:56` types `-> TracerProtocol`. Step 2/3 corrections on the URL item, which the Issue itself flagged `Needs confirmation`: (a) ordering: `ComponentInitializer._initialize` calls `build_agent_context(...)` (`startup_component_init.py:63`) before it assigns `ctx.conv.llm_url` (`:66`), so `_build_history_manager` cannot read the canonical value; moving the assignment earlier is allowed only if proven safe and would change when `conv.llm_url` is set; (b) reload: `llm_url` is declared hot-reloadable (`services/config_field_registry.py:160-162`) and the reload writes the candidate section onto `ctx.cfg`, but `_LLM_SYNC_FIELDS` (`services/config_service_sync.py:23-32`) does not include `llm_url`, so `ctx.conv.llm_url` and the `HistoryManager` keep the startup value, while `session_title.py:63` re-derives from the live `ctx.cfg` on every request; consuming `ctx.conv.llm_url` there would change the URL after a reload, violating the Issue's own constraint (same final URL string). The Issue's fallback (keep the local derivation and record why in a comment) therefore applies to both sites, and `startup_component_init.py` stays unchanged. `HistoryManagerResult` also appears in `docs/23_agent/agent_13_reference-api-generated.md:80` (generated), absent from the Issue.

## Reason for Change
The factory is the wiring hub of the startup path; wrapper and typing noise there propagates to consumers, and the undocumented URL derivation copies invite a wrong substitution of exactly the kind Step 2 found unsafe.

## Implementation Intent
Delete `_logger`, `import logging` and `HistoryManagerResult`; return `HistoryManager` directly and use it in `build_agent_context`; annotate `init_tracer -> TracerProtocol` (imported from `shared.otel_tracer` beside `build_tracer`, which `factory.py` already imports at runtime); add a short comment at the two local `build_llm_url` derivations saying that the live value must follow `ctx.cfg` (session title) and that `ctx.conv.llm_url` is assigned only after `build_agent_context` returns (factory).

## Requirements
- `REQ-001`: `scripts/agent/factory.py` has no `_logger` and no `import logging` unless another use exists; `HistoryManagerResult` is absent from `scripts/`, `tests/`, and the regenerated reference.
- `REQ-002`: `_build_history_manager` returns `HistoryManager`; `build_agent_context` uses it directly with identical constructor arguments.
- `REQ-003`: `init_tracer` is annotated `-> TracerProtocol`; `mypy` passes on `scripts/agent/factory.py` and its consumers (`scripts/agent/startup_component_init.py:118`).
- `REQ-004`: Each remaining `build_llm_url(ctx.cfg.llm.llm_url)` call in `scripts/agent` carries a comment stating why it is derived there; the derived URL string and every request are unchanged.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-14 (fallout): added registry/manifests/agent_api.yaml — generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists both symbols

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/factory.py` | Delete `_logger`, `import logging`, `HistoryManagerResult`; return `HistoryManager`; annotate `init_tracer`; comment the factory URL derivation | `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004` | `REQ-001`..`REQ-004` / AC-1..AC-4 | `:17`, `:41`, `:62-65`, `:142-160`, `:164`, `:193-202`; `build_agent_context` runs before `conv.llm_url` is set (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/services/session_title.py` | Comment the per-request `build_llm_url(ctx.cfg.llm.llm_url)` at `:63` | `REQ-004` | `REQ-004` / AC-4 | Per-request derivation at `:63`; reload can change `ctx.cfg.llm.llm_url` while `conv.llm_url` is not re-synced (checked in Step 3) | `tests/agent/test_agent_factory.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Regenerate; drops the `HistoryManagerResult` row and updates the `init_tracer` signature | `REQ-001`, `REQ-003` | `REQ-001`, `REQ-003` / AC-1, AC-3 | Rows at `:80`, `:81` (checked in Step 3) | N/A: generated file, checked by the docs gate | Verified |
| `registry/manifests/agent_api.yaml` | Regenerate the agent API manifest (drops the HistoryManagerResult entry, updates the init_tracer signature); it is the source of the generated reference table | generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists both symbols | REQ-001 / AC-1 | registry/manifests/agent_api.yaml:381-387 lists HistoryManagerResult and init_tracer(ctx) -> object (checked in Step 3c) | N/A: generated manifest, checked by generate_reference_table.py --check | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/startup_component_init.py` | Assigns `ctx.conv.llm_url` at `:66` after `build_agent_context`; consumer of `init_tracer` at `:118`; not modified | `REQ-003`, `REQ-004` |
| `scripts/shared/otel_tracer.py` | Defines `TracerProtocol` and `build_tracer() -> TracerProtocol` | `REQ-003` |
| `scripts/agent/services/config_service_sync.py` | `_LLM_SYNC_FIELDS` omits `llm_url`; evidence for the reload staleness | `REQ-004` |
| `scripts/agent/services/config_field_registry.py` | Declares `llm_url` hot-reloadable | `REQ-004` |
| `tests/agent/test_agent_factory.py` | Covers `init_tracer` (`:320-343`) and `build_agent_context`; must pass unchanged | `REQ-002`, `REQ-003` |
| `tests/agent/test_orchestrator.py` | Patches `agent.startup_component_init.init_tracer` at `:3163`; confirms the annotation does not affect it | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `rg "_logger|HistoryManagerResult" scripts/agent/factory.py` matches nothing, `import logging` is gone, and `rg "HistoryManagerResult" scripts tests docs` matches nothing after regeneration.
- AC-2 (`REQ-002`): `HistoryManager(...)` is constructed with the same arguments and `tests/agent/test_agent_factory.py` passes.
- AC-3 (`REQ-003`): `init_tracer` is annotated `-> TracerProtocol` and `uv run mypy --no-namespace-packages` passes.
- AC-4 (`REQ-004`): `rg -c "build_llm_url(ctx.cfg.llm.llm_url)" scripts/agent` lists exactly the three existing derivations, and the two in `scripts/agent/factory.py` and `scripts/agent/services/session_title.py` each have an adjacent comment giving the reason.

## Tests
- T-001 (`REQ-001`, `REQ-002`, `REQ-003`): `tests/agent/test_agent_factory.py` and `tests/agent/test_startup_component_init.py` pass unchanged.
- T-002 (`REQ-004`): the session-title tests under `tests/agent/` pass unchanged (the URL string is untouched); the AC-4 scan is the structural check.
- T-003 (`REQ-003`): `uv run mypy --no-namespace-packages`, `uv run ruff check`, `uv run bandit -r scripts/agent/factory.py -c pyproject.toml`.

## Documentation Impact
`docs/23_agent/agent_13_reference-api-generated.md` must be regenerated (REQ-001, REQ-003) through the docs gate (`tools/run_validation_gates.py`); `docs/23_agent/agent_02_runtime-architecture.md` describes the factory only at stage level (no `HistoryManagerResult` quote found in Step 3), so no hand edit.

## Assumptions
- Further overlap judgment (Step 8b): compatible overlap on `docs/23_agent/agent_13_reference-api-generated.md` with the startuprev007 and startuprev009 Plans (generated; regenerated at each implementation).
- The Issue's fallback rule governs the URL item: where the canonical value is not guaranteed at the call site, keep the local derivation and record the reason in a comment; the evidence of Step 2/3 shows it for both sites.
- `from shared.otel_tracer import TracerProtocol` next to the existing `build_tracer` import adds no new import edge (`factory.py:27` already imports the module at runtime).
- Overlap judgment (Step 8b): compatible overlap with the startuprev007 Plan on `scripts/agent/factory.py` (it edits the context construction path, this Plan edits builder helpers); no contradiction, order declared in Scope.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether a reload that changes `llm.llm_url` leaves `ctx.conv.llm_url` and the `HistoryManager` on the startup value (a pre-existing inconsistency) | The commit step that writes the section onto `ctx.cfg` was read but not executed | Not needed for this Plan (local derivations are kept); file it as a separate Issue if the owner wants reload to re-sync the URL | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/factory.py` | Modify | Medium: wiring hub of the startup path; local helper and annotation edits | 9 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/session_title.py` | Modify | Low: comment only | 1 | High (95% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Low | 30 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_api.yaml` | Modify | Low: generated manifest | N/A | N/A | not applicable (not rsynced) |

## Design
**Dependency graph** (Step 3): consumers of `init_tracer` are `scripts/agent/startup_component_init.py:118` and tests; `HistoryManagerResult` is local to `factory.py`; `build_llm_url` has three agent call sites. **Alternatives for the URL item**: (a) consume `ctx.conv.llm_url` in both sites (rejected: factory runs before the assignment; session title would stop following a reload); (b) move the assignment into `build_agent_context` (rejected: changes when `conv.llm_url` is set and does not fix the reload staleness); (c) a derived property on `AgentContext` (rejected: new public surface for a Low-priority cleanup). Chosen: keep the derivations and document them, per the Issue's fallback. **Fallout**: `scripts/agent/factory.py` is 8,848 B and shrinks; the generated reference changes; no pinned count, tool inventory or skill text is touched.

## Implementation steps
1. **Phase 1: Clean the factory helpers**
   - [ ] Delete `_logger`, `import logging`, `HistoryManagerResult`; return `HistoryManager`; annotate `init_tracer`; add the URL comment (`REQ-001`..`REQ-004`; `scripts/agent/factory.py`)
2. **Phase 2: Document the session-title derivation**
   - [ ] Add the reason comment at the per-request derivation (`REQ-004`; `scripts/agent/services/session_title.py`)
3. **Phase 3: Regenerate and validate**
   - [ ] Regenerate the reference table (`REQ-001`, `REQ-003`; `docs/23_agent/agent_13_reference-api-generated.md`)
   - [ ] Run the validation commands; commit and push; deploying `scripts/` is a hand-off to `skills/deploy/SKILL.md` and the user's decision (`REQ-001`..`REQ-004`)
   - [ ] Regenerate the agent API manifest (drops the HistoryManagerResult entry, updates the init_tracer signature); it is the source of the generated reference table (REQ-001; `registry/manifests/agent_api.yaml`) — amendment 2026-12-14

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/factory.py`, `scripts/agent/services/session_title.py` | Static | `uv run ruff check scripts/agent && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/factory.py scripts/agent/services/session_title.py -c pyproject.toml` | No findings |
| Factory and startup tests | Unit | `uv run pytest tests/agent/test_agent_factory.py tests/agent/test_startup_component_init.py tests/agent/test_orchestrator.py` | All pass |
| Docs gate | Static | `uv run python tools/run_validation_gates.py` | Reference regenerated; gates pass |
| URL derivation scan | Static | `rg -n "build_llm_url\(ctx.cfg.llm.llm_url\)" scripts/agent` | Three call sites, two with reason comments |

## Risks
- **Risk**: A later change follows the Issue's original wording and substitutes `ctx.conv.llm_url`, changing the session-title URL after a reload → **Mitigation**: The Plan records the evidence and adds the reason comments at both sites
- **Risk**: Annotating `init_tracer` as `TracerProtocol` surfaces a mypy error in `startup_component_init.py` → **Mitigation**: A real mismatch would be a typing defect to report; `uv run mypy` runs in the validation plan
- **Risk**: The generated reference is not regenerated → **Mitigation**: It is a target row and the docs gate fails without it

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Clean helpers and annotate `init_tracer` in `scripts/agent/factory.py` | Completed | 20261215-093828 | 20261215-093828 | REQ-001..004 the generated reference row and manifest entry that procedures 03 and 04 own were produced in this cycle by the generator run the reference gate requires, so docs/23_agent/agent_13_reference-api-generated.md and registry/manifests/agent_api.yaml are committed with the factory change; procedures 02, 03 and 04 remain open and step 3 stays pending |
| 2 | Comment the session-title derivation | Completed | — | 20261215-095545 | REQ-004 |
| 3 | Regenerate the reference, validate, hand off deploy | Completed | — | — | REQ-001..004; deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261214-191227_01_scripts_agent_factory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261214-191227_02_scripts_agent_services_session_title.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261214-191227_03_docs_23_agent_agent_13_reference-api-generated.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261214-191227_04_registry_manifests_agent_api.yaml.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261214-175114
- **Evidence revision**: b36d524a6d3a25928db8fa73336405767b7546ef
- **Related target files**: `scripts/agent/factory.py`, `scripts/agent/services/session_title.py`, `docs/23_agent/agent_13_reference-api-generated.md`, `registry/manifests/agent_api.yaml`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` rows 1-2 | `scripts/agent/factory.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-004 | Issue `Required Changes` row 4 fallback clause and `Constraints` rows 1-2; Step 2/3 ordering and reload evidence | `scripts/agent/factory.py` | 1 | AC-1, AC-2, AC-3, AC-4 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` row 4 fallback clause and `Constraints` rows 1-2; Step 2/3 ordering and reload evidence | `scripts/agent/services/session_title.py` | 2 | AC-4 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-001 | Issue `Required Changes` rows 1-2, `Acceptance Criteria` rows 1-2 | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-1, AC-3 | N/A | Confirmed by repository evidence |
| REQ-003 | Issue `Required Changes` row 3, `Acceptance Criteria` row 3 | `docs/23_agent/agent_13_reference-api-generated.md` | 3 | AC-1, AC-3 | N/A | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-14: generate_reference_table.py --manifests writes this manifest and then renders agent_13 from it; Step 3c found it lists both symbols | registry/manifests/agent_api.yaml | Phase 3 | AC-1 | N/A: generated manifest, checked by generate_reference_table.py --check | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261214-191227 -->
