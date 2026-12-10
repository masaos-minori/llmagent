## Goal

Correct the retired-keys bullet of `docs/23_agent/agent_08_03_configuration-tools-memory.md` so it matches the configuration after the dependency Plans land (`REQ-002`, `REQ-005`; `AC-002`, `AC-005`).

## Scope
**Release unit**: N/A: not part of a release unit

One curated page: `docs/23_agent/agent_08_03_configuration-tools-memory.md`. Documentation-only: no code, config or ledger change. The only edit is the retired-keys bullet at line 70 and, if the re-verification shows it necessary, one adjacent sentence naming the removed key.

## Assumptions

- Verified 20261210: line 70 states that the keys of the retired dual memory model (`memory_retention_days`, `memory_max_pinned`, and the semantic injection count and minimum importance below) "remain defined until SHARED-003 is resolved". Against current code `memory_retention_days` and `memory_max_pinned` are defined nowhere, and `memory_max_inject_semantic` is defined (`scripts/agent/config_dataclasses.py` line 229, `config/agent.toml` line 134), so the sentence is wrong in both directions.
- Verified 20261210 (Plan UNK-03, resolved): `memory_min_importance` is defined at `scripts/agent/config_dataclasses.py` line 229 with default `0.3`, built at `scripts/agent/config_section_builders.py` lines 262-263, displayed at `scripts/agent/commands/cmd_config_display.py` line 150, and read by no retrieval or injection code. Recommended option adopted: the page describes it as defined and displayed with no retrieval-side consumer, not as a live retrieval setting and not as a removed key.
- 3b corrections 20261210 (execution-time re-verification): the unknown-key rejection owner is `ProductionConfigValidator` in `scripts/agent/production_config_validator.py` (unknown-key branch and the comment at line 64; asserted by `tests/agent/test_production_config_validator.py` line 214 and `tests/agent/test_removed_config_keys_rejected.py`), not `agent/services/config_validators.py` as the Procedure cites; the bullet names the correct owner. Line drifts: `memory_min_importance` is at `scripts/agent/config_dataclasses.py` line 227 (not 229), built at `scripts/agent/config_section_builders.py` lines 259-260 (not 262-263), displayed at `scripts/agent/commands/cmd_config_display.py` line 149 (not 150). The re-read of the whole `#### Embedding, Retention and Limits` subsection found no other statement that no longer matches code (`memory_embed_url`, `memory_local_only`, `memory_embed_enabled`, `memory_max_content_chars`, line 72 all match), so no blocked finding is reported.
- Execution precondition (Plan Blocker Log, Step 2): do not execute before the embedding/dedup Plan's steps 1-6 are `Completed`. After they land `memory_max_inject_semantic` is gone from `MemoryConfig`, from `config/agent.toml` and from the accepted production key set, so the correct statement is that it is no longer a valid key and is rejected as unknown, which is the behavior the dependency Plan's companion test asserts.
- Cross-plan overlap (`tools/check_plan_target_overlaps.py`): `plans/20261209-201423_test002_embedding-dimension-pins.md` targets the same page at line 72, where it makes the embedding dimension a Memory configuration key. Record: compatible, not a conflict. This document does not edit line 72 and does not restate the dimension sentence; it re-reads the whole page at execution so its wording stays correct whether or not that Plan has landed.
- The Activation Modes table (lines 58-63) is the canonical mode definition that `agent_11_01` links to and is not changed by this document.

## Design decisions

- State key status by what the code does with the key, not by a historical label: defined-and-read, defined-and-inert, or removed-and-rejected-as-unknown. That is the wording that survives a later Plan changing the key set.
- Name the production validator as the enforcement owner (`agent/services/config_validators.py`) rather than quoting its message text, keeping the page's existing style of pointing at owners instead of copying values.
- Keep the bullet's ADR-008 citation: it is the approval evidence for the retirement decision (`docs/00_governance/governance_01_documentation-policy.md`, Retain row).

## Alternatives considered

- Delete the bullet now that the dual model is retired: rejected, the bullet is the record that tells a reader an old key in a deployed `agent.toml` is not supported configuration, and `check_docs_consistency.py` treats the historical naming as documentation content, not a violation.
- Describe `memory_min_importance` as retired: rejected, it is still defined, built and displayed; the accurate description is defined-and-inert, and Plan UNK-03's recommended option records it as a candidate for a follow-up removal Issue.

## Implementation
### Target file
`docs/23_agent/agent_08_03_configuration-tools-memory.md`

### Procedure
- Rewrite the retired-keys bullet at line 70 after the dependency Plan lands: `memory_retention_days` and `memory_max_pinned` are not defined anywhere in the current configuration and are historical record under SHARED-003; `memory_max_inject_semantic` was removed from `MemoryConfig` and from `config/agent.toml`, so a deployed file still carrying it is rejected as an unknown key by the production validator; `memory_min_importance` is still defined and displayed but has no retrieval-side consumer and is not supported configuration. Keep the ADR-008 reference and the SHARED-003 reference.
- Do not add a new key-table row for `memory_min_importance` and do not change the "Injection counts, FTS candidate limit, RRF constant, recency window and the deduplication threshold are plain parameters defined by `MemoryConfig`" sentence unless the re-verification shows the injection-count list is now wrong after the semantic count is removed; if it is wrong, correct only the list.
- Leave line 72 (the embedding-dimension statement) untouched in this document; the overlap Plan owns it.

### Method
- One bullet rewrite plus at most one adjacent list correction; no heading changes, no table changes, no changes to the Activation Modes section.
- Re-read the whole `#### Embedding, Retention and Limits` subsection at execution and report any statement that no longer matches code as a blocked finding rather than editing outside the row's stated responsibility.

### Details
- The dependency Plan's companion test for the removed key asserts the generic unknown-key rejection, which is the behavior this bullet must describe; the page must not promise a special migration message, because the validator produces the generic one.
- `memory_max_inject_episodic` remains defined and is part of the injection-count list; verify it before touching that sentence.

## Compatibility considerations

- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` carries the key table and is edited by the dependency Plan, not here; if the key table there changes, this page's bullet must stay consistent with it, which is why the bullet names owners rather than enumerating keys.
- `agent_11_01` and `agent_11_03` link to this page for the mode table and the importance-threshold wording; the rewrites in Plan rows 1 and 3 use the same defined-and-inert phrasing so the family stays consistent.

## Security considerations

- N/A: documentation-only edit. The `memory_local_only` startup-rejection statement (line 68) and the `memory_embed_url` ownership statement stay unchanged.

## Rollback considerations

- Revert this file alone (`git checkout -- docs/23_agent/agent_08_03_configuration-tools-memory.md`); no generated artifact depends on it.

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain agent` exits 0; its `configkey` check is the gate that catches a page naming a key the code no longer defines.
- `uv run python tools/run_validation_gates.py` exits 0.
- `rg -n "memory_max_inject_semantic" docs/23_agent/agent_08_03_configuration-tools-memory.md` reports only the historical-removal statement, never a live-setting statement.
- `git diff --stat` shows only the five curated pages changed across the Plan.
- Manual read for terminology, typos and fence integrity (`REQ-006`).

## Completion criteria

- No statement on the page says a retired dual-model key remains defined in the current configuration.
- `memory_min_importance` is described as defined and displayed with no retrieval-side consumer, and `memory_max_inject_semantic` is described as removed and rejected as an unknown key.
- Line 72 is unchanged by this document, and both validation commands exit 0 with commands and exit codes recorded.

## Out of Scope

- Line 72 and any embedding-dimension wording (owned by `plans/20261209-201423_test002_embedding-dimension-pins.md`).
- The key table in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (owned by the dependency Plan).
- `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/commands/cmd_config_display.py` and `config/agent.toml`: read-only references, never targets of this Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-verify the key statements at lines 66-75 against current code (precondition: dependency Plan steps 1-6 `Completed`) | Completed | — | 20261210-112633 | re-verify: Pass; memory_retention_days/memory_max_pinned/memory_max_inject_semantic absent from scripts/config/registry (tests assert rejection); memory_min_importance defined+displayed, no retrieval-side consumer; memory_max_inject_episodic/memory_max_content_chars/memory_local_only/memory_embed_enabled defined; ProductionConfigValidator is the unknown-key owner; 3b corrections recorded |
| 2 | Apply the Procedure edits to the page | Completed | 20261210-112633 | 20261210-112758 | edits: Files: docs/23_agent/agent_08_03_configuration-tools-memory.md; retired-keys bullet rewrite only |
| 3 | Run the documentation checks and record commands and exit codes | Completed | — | 20261210-112758 | checks: check_docs_consistency.py --domain agent Pass exit 0; run_validation_gates.py Pass exit 0; rg memory_max_inject_semantic on page: only the historical-removal statement (line 70) |
| 4 | Read the per-file diff and report it | Completed | — | 20261210-112758 | diff: 1 file, +1/-1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | Dependency Plan memc002 procedures are not executed yet; the removed-key statement is only true after they land | Yes | 20261210-112135 (memc002 steps 1-6 Completed, commit cacd6aa6f) |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002`, `REQ-005`
- **Source issue**: issues/20261207-160243_memc005_memory-design-reconcile.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-110410_memc005_memory-design-reconcile.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-082637
- **Related target files**: `docs/23_agent/agent_08_03_configuration-tools-memory.md`
