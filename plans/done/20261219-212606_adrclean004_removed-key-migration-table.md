## Goal
- Keep the removed-key replacement hints and their generated "Removed Key Migration Reference" table as supported operator guidance, document the reason once, correct the three hints that point to a file which does not hold the named fields, and correct the security document's approval dry-run row that names a rejected key as a current control. Unknown-key rejection and current-key validation are unchanged.

## Priority
Medium

## Scope
- **In-Scope**: the three replacement strings of `_REMOVED_KEY_REPLACEMENTS` in `scripts/agent/production_config_validator.py`; the validator test assertion that names the old location; regeneration of the generated table and the manifest from that source; one reason sentence outside the guarded block of the configuration-loading document; the approval dry-run row of the security architecture document
- **Out-of-Scope**: removing the mapping, the generator domain `agent_config_migration`, its private module, its manifest, or the ADR-015 domain list; `config/agent.toml` content and new keys; the capability and discovery contract; other generated reference tables; migrating, resetting, or rewriting production configuration; `/opt/llm` and any deploy
- **Dependencies**: N/A: none (no open Issue or Plan covers the removed-key table)
  - **Depends on**: N/A: none

## Background
Measured on 2026-12-19 against the checkout:
- `scripts/agent/production_config_validator.py` lines 81-86 define `_REMOVED_KEY_REPLACEMENTS` with four removed `config/agent.toml` keys; the fatal unknown-key error reads it at line 341 to name a replacement ("Unknown config keys: ... replaced by ..."). The key is still rejected; the mapping only supplies the hint. The generator `tools/generate_reference_table.py` (domain `agent_config_migration`, lines 446-532) renders it into the guarded table of `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (lines 265-276) and into `registry/manifests/agent_config_migration.yaml`; `tools/_agent_config_migration.py`, `schemas/contract_manifest.json` (an enum value and an `if` branch for the manifest), `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` (lines 131 and 171), and `tools/TOOL_DESCRIPTIONS.md` also name the domain. `config/documentation_canonical_sources.toml` has no entry for it (the Issue listed one; Step 2 found none).
- The keep-or-remove question has recorded evidence: ADR-015 line 171 records an owner-approved amendment of 2026-12-06 ("Maintainer statement, session of 2026-12-06") that added the `agent_config_migration` domain and its manifest to the generated-document lists. Removing the domain would reverse a decision approved thirteen days ago, so the recommended decision is to keep it (decision in Implementation Intent).
- Defect found in Step 2 (not in the Issue): three of the four replacement strings say the replacement field lives "in config/tool_catalog.toml" (`agent_safety_tier`, `resource_scope_keys`, `preview_capability`). `rg -n "agent_safety_tier|preview_capability|resource_scope_keys" config/tool_catalog.toml` returns nothing; the fields are declared by each tool's producer (`scripts/mcp_servers/models.py` lines 255-285; `docs/22_mcp/mcp_07_tool_schema_export_policy.md` lines 48-49; `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` line 102). An operator who follows the hint is sent to a file that does not contain the field. The wrong location is repeated in the generated table (lines 272-275 of the loading document), in `registry/manifests/agent_config_migration.yaml` (lines 3, 5, 10), and in the assertion at `tests/agent/test_production_config_validator.py` line 341.
- `docs/91_security/security_01_architecture-and-trust-boundaries.md` line 143: "Approval dry-run | Enforced per `approval_dry_run_tools`" names a key that `ProductionConfigValidator` rejects as removed (line 71 of the validator lists it). `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` line 129 already states the removed maps are rejected as unknown keys and line 98 states dry run is driven by `preview_capability="dry_run"`, so it needs no change.
- Tests: `tests/agent/test_production_config_validator.py` lines 321-364 pin that each mapped key names its replacement and that an unmapped key keeps the generic message; `tests/tools/test_generate_reference_table.py` carries a synthetic copy of the mapping (lines 247-250 and 944-953) used to test the reader, independent of the real source, so it does not change.
- Baseline (Step 5, before any change) for `scripts/agent/production_config_validator.py`: `radon cc` worst functions `ProductionConfigValidator.validate` D (21), `_check_approval_risk_floor` B (9), `_get_valid_production_keys` B (7); `vulture --min-confidence 80` and `bandit -c pyproject.toml` report nothing.

## Problem
A reader sees a migration table in current configuration documentation and cannot tell whether old keys are still handled; the table and the error hint also send operators to `config/tool_catalog.toml` for three fields that file does not hold, and the security document lists a removed key as the control for approval dry run.

## Reason for Change
The guidance is kept on recorded owner approval, so the remaining defects are the wrong location in three hints and the stale security row, which are misleading operator-facing and security-facing statements. Medium: non-critical, no runtime behavior changes.

## Implementation Intent
Decision (recommended and resolved here from ADR-015's owner-approved 2026-12-06 amendment; the owner can reverse it before implementation): keep the hints and the generated table. Correct the three strings at their single source, regenerate the guarded block and the manifest with the generator (never by hand), update the one test assertion that pins the old location, add one sentence stating the reason (operator guidance only: nothing is read, migrated, or rewritten), and correct the security row by naming the producer-declared per-tool `preview_capability` and describing the policy instead of a key list.

## Requirements
- `REQ-001`: each of the three replacement strings that name `config/tool_catalog.toml` names the producer-declared per-tool field instead (the field name unchanged, the location "declared by each tool's producer"); the `approval_risk_rules` string is unchanged; the four keys are still rejected as unknown keys with the same error prefix, and an unmapped key keeps the generic message.
- `REQ-002`: the guarded table in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` and `registry/manifests/agent_config_migration.yaml` are produced by `uv run python tools/generate_reference_table.py --manifests` from the corrected mapping, and a second run reports no further drift; neither is edited by hand.
- `REQ-003`: one sentence outside the guard comments of the loading document states why the guidance is kept (operator guidance for an older configuration; no key is read, migrated, or rewritten) and that unknown-key rejection is the contract.
- `REQ-004`: the approval dry-run row of `security_01_architecture-and-trust-boundaries.md` no longer names `approval_dry_run_tools` and states the current source (the producer-declared per-tool `preview_capability`) as a policy, not a key list.
- `REQ-005`: the validator test asserts the corrected location (and the field name) for the `tool_safety_tiers` message, every other removed-key test passes unchanged, `agent_08_04`, ADR-015, the generator domain, its module, and its tool description are unchanged, and no production configuration or `/opt/llm` file is touched.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/test_production_config_validator.py` | Modify: change the assertion that requires `config/tool_catalog.toml` in the `tool_safety_tiers` message to the corrected location, before the source change | The test pins the wrong location; the Issue requires the test first | `REQ-001`, `REQ-005`; AC-1, AC-5 | Lines 336-345 assert `"config/tool_catalog.toml" in err`; lines 321-334 compare against the mapping and need no change (checked in Step 3) | `uv run pytest tests/agent/test_production_config_validator.py` | Verified |
| `scripts/agent/production_config_validator.py` | Modify: correct the three replacement strings of `_REMOVED_KEY_REPLACEMENTS` (lines 82, 84, 85) | The strings name a file that does not hold the fields | `REQ-001`; AC-1 | Lines 81-86 hold the mapping; line 341 is the only reader; `config/tool_catalog.toml` has no `agent_safety_tier`, `resource_scope_keys`, or `preview_capability` (checked in Step 3) | `tests/agent/test_production_config_validator.py` | Verified |
| `registry/manifests/agent_config_migration.yaml` | Modify by regeneration only: `uv run python tools/generate_reference_table.py --manifests` | The manifest holds the same three strings (lines 3, 5, 10) | `REQ-002`; AC-2 | `generated_by: tools/generate_reference_table.py` in the file; the pre-commit `manifest-check` fails on a stale manifest (checked in Step 3) | `uv run python tools/check_contract_drift.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify: regenerate the guarded table (lines 272-275) and add the one reason sentence above the guard start line | The table repeats the wrong location; the Issue asks for one documented reason | `REQ-002`, `REQ-003`; AC-2, AC-3 | The `## Removed Key Migration Reference (auto-generated)` heading and guard comments at lines 265-276 (checked in Step 3) | `uv run python tools/generate_reference_table.py --manifests`, `tools/check_docs_structure.py` | Verified |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify: correct the `Approval dry-run` row (line 143) | The row names a rejected key as a current control | `REQ-004`; AC-4 | Line 143 reads "Enforced per `approval_dry_run_tools`"; the validator rejects that key (line 71) (checked in Step 3) | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/generate_reference_table.py` | Defines the `agent_config_migration` domain and the guard comments the regeneration writes between | `REQ-002` |
| `tools/_agent_config_migration.py` | Reads the mapping from the validator source; unchanged | `REQ-002` |
| `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` | Line 171 records the owner-approved amendment that is the evidence for keeping the domain; unchanged | `REQ-002`, `REQ-005` |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | States the removed maps are rejected as unknown keys and dry run by `preview_capability` (lines 98 and 129); aligned, unchanged | `REQ-004`, `REQ-005` |
| `docs/22_mcp/mcp_07_tool_schema_export_policy.md` | Confirms the per-tool policy fields are producer-declared (lines 48-49) | `REQ-001`, `REQ-004` |
| `scripts/mcp_servers/models.py` | The producer entry shape that declares the three fields | `REQ-001` |
| `config/tool_catalog.toml` | Shows the file holds none of the three fields | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`): the three corrected strings name the producer-declared field and no string in the mapping names `config/tool_catalog.toml`; each of the four keys is still rejected with the "Unknown config keys" prefix; an unmapped key keeps the generic message.
- AC-2 (`REQ-002`): `uv run python tools/generate_reference_table.py --manifests` followed by `git diff` shows only the intended change in the guarded table and the manifest, and a second run shows no further drift; `uv run python tools/check_contract_drift.py` passes.
- AC-3 (`REQ-003`): the reason sentence exists once, outside the guard comments.
- AC-4 (`REQ-004`): `security_01_architecture-and-trust-boundaries.md` no longer names `approval_dry_run_tools` as a current control.
- AC-5 (`REQ-005`, all): `uv run pytest tests/tools tests/agent/test_production_config_validator.py`, `uv run mypy`, `uv run ruff check`, and `uv run python tools/run_validation_gates.py` pass; the generator domain, its module, the ADR-015 list, and `agent_08_04` are unchanged.

## Tests
- `tests/agent/test_production_config_validator.py` (`REQ-001`, `REQ-005`): the `tool_safety_tiers` message names the corrected location; every mapped key names its replacement; an unmapped key keeps the generic message; each removed key is still rejected (existing tests unchanged).
- `uv run pytest tests/tools tests/agent/test_production_config_validator.py` (AC-5): the generator tests use a synthetic mapping and pass unchanged.
- Reference-generation drift: `uv run python tools/generate_reference_table.py --manifests`, then `git diff` (AC-2), and `uv run python tools/check_contract_drift.py`.

## Documentation Impact
Yes. The loading document keeps its generated table (regenerated) and gains one reason sentence (`REQ-002`, `REQ-003`); the security architecture row is corrected (`REQ-004`). `agent_08_04` and ADR-015 are aligned as they are. State the current-schema policy and failure behavior, not a key list.

## Assumptions
- Plan Step 8b overlap judgment: no other Frozen Plan targets these files.
- The keep decision is the recommended default for the Issue's owner question, grounded in the owner-approved ADR-015 amendment; the Issue's second question (another consumer of the manifest or mapping) is answered by the Step 2 search: `tools/_agent_config_migration.py`, `tools/generate_reference_table.py`, `schemas/contract_manifest.json`, the loading document, the manifest, ADR-015, `tools/TOOL_DESCRIPTIONS.md`, and the two test modules; no deploy script reads either.
- The corrected wording keeps the field names and says "declared by each tool's producer"; it adds no code location.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner would rather remove the hints and the generated table | An owner statement newer than the 2026-12-06 amendment | Recorded as the recommended default (keep); a reversal is a Plan amendment before implementation, and removal would start from `tools/generate_reference_table.py`, its module, the manifest, `schemas/contract_manifest.json`, ADR-015, and `tools/TOOL_DESCRIPTIONS.md` | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/test_production_config_validator.py` | Modify | Low: one assertion | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Medium: the config validator reads the mapping; only the hint text changes | 10 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/agent_config_migration.yaml` | Modify | Low: regenerated manifest | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low: regenerated table and one sentence | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/91_security/security_01_architecture-and-trust-boundaries.md` | Modify | Low: one table row | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Single source first: the three strings change in `_REMOVED_KEY_REPLACEMENTS`; the table and the manifest are regenerated, never edited, so the guard comments stay intact (`tools/generate_reference_table.py --manifests` rewrites every manifest; only the migration manifest and the guarded block are expected to differ).
- New wording: `the per-tool agent_safety_tier field declared by each tool's producer`, likewise for `resource_scope_keys` and `preview_capability`; `approval_risk_rules` keeps its text.
- Reason sentence (above the guard start, in the loading document): the four former keys carry a replacement hint so an operator with an older configuration is pointed to the current source; the hint is guidance only, and a removed key is rejected as an unknown key.
- Security row: `Approval dry-run | Enforced per the producer-declared per-tool preview_capability`.
- Architecture analysis: `scripts/agent/production_config_validator.py` is read by `tools/_agent_config_migration.py` (source-text reader) and by the Agent at config load; no import changes. Dependency graphing: test, then source, then regeneration, then the two documents. Historical analysis: churn is in the `Affected areas` table. Operational dependency inspection: Agent configuration load only; the error text is the only runtime-visible change. Consumer scan (checked in Step 3): the mapping values are read by the validator error, the generator, and the two test modules; the synthetic copy in `tests/tools/test_generate_reference_table.py` is independent. Predictable fallout (checked in Step 3): module size, the validator gains no lines; skill size and tool inventory `not affected`; pinned counts, none; generated blocks, one guarded block and one manifest, both regenerated.

## Implementation steps
1. **Phase 1: Test first**
   - [ ] Change the `tool_safety_tiers` message assertion to the corrected location and run it to see it fail (`REQ-001`, `REQ-005`; `tests/agent/test_production_config_validator.py`)
2. **Phase 2: Source and generated artifacts**
   - [ ] Correct the three replacement strings (`REQ-001`; `scripts/agent/production_config_validator.py`)
   - [ ] Run `uv run python tools/generate_reference_table.py --manifests` and confirm that only the migration manifest changes (`REQ-002`; `registry/manifests/agent_config_migration.yaml`)
3. **Phase 3: Documentation**
   - [ ] Confirm the regenerated table in the loading document and add the reason sentence above the guard start (`REQ-002`, `REQ-003`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`)
   - [ ] Correct the approval dry-run row (`REQ-004`; `docs/91_security/security_01_architecture-and-trust-boundaries.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run `pytest tests/tools tests/agent/test_production_config_validator.py`, a second generator run with `git diff`, `check_contract_drift.py`, `mypy`, `ruff check`, and `tools/run_validation_gates.py`. Deployment: the validator reaches `/opt/llm` only through the `deploy` skill, a separate explicit request not run here (`REQ-001` to `REQ-005`; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/agent/test_production_config_validator.py` | Unit | `uv run pytest tests/agent/test_production_config_validator.py` | the changed assertion fails before the source change, all pass after (AC-1, AC-5) |
| `tests/tools` | Unit | `uv run pytest tests/tools` | passes unchanged (AC-5) |
| manifest and guarded block | Generation drift | `uv run python tools/generate_reference_table.py --manifests` then `git diff` | only the intended lines differ; a second run adds none (AC-2) |
| manifest | Contract drift | `uv run python tools/check_contract_drift.py` | passes (AC-2) |
| `scripts/agent/production_config_validator.py` | Type and lint | `uv run mypy`, `uv run ruff check` | no new finding (AC-5) |
| all rows | Whole-diff gate | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-5) |

- Validation baseline (checked in Step 5): `radon cc` `ProductionConfigValidator.validate` D (21), `_check_approval_risk_floor` B (9), `_get_valid_production_keys` B (7); `vulture --min-confidence 80` and `bandit -c pyproject.toml` report nothing for the validator. The change edits string values only, so complexity must not rise; diff-cover covers the three changed lines.

## Risks
- **Risk**: hand-editing the guarded block or the manifest drifts from the generator (likelihood: low) → **Mitigation**: both are regenerated only, and AC-2 runs the generator twice and `check_contract_drift.py`.
- **Risk**: `tools/generate_reference_table.py --manifests` rewrites an unrelated manifest (likelihood: low; the earlier run changed only one file) → **Mitigation**: Phase 2 checks `git diff --name-only` and stops if another manifest differs.
- **Risk**: the corrected text breaks a test that matches the old string (likelihood: low) → **Mitigation**: the only assertion on the location is the one updated in Phase 1; the other tests compare against the mapping itself.
- **Risk**: keeping the hints leaves the owner question open (likelihood: medium) → **Mitigation**: `UNK-01` records the recommended default and the removal starting points.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the validator test assertion to the corrected location | Completed | — | 20261219-220012 |  |
| 2 | Correct the three replacement strings and regenerate the manifest | Completed | — | 20261219-220012 |  |
| 3 | Regenerate the guarded table, add the reason sentence, and correct the security row | Completed | — | 20261219-220012 |  |
| 4 | Run the tests, the generator twice, the contract drift check, mypy, ruff, and the validation gates | Completed | — | — | full suite 20181 passed, mypy, ruff, check_contract_drift.py, run_validation_gates.py Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-214118_2_scripts_agent_production_config_validator.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-214118_3_registry_manifests_agent_config_migration.yaml.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-214118_4_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-214118_5_docs_91_security_security_01_architecture-and-trust-boundaries.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-092850_adrclean004_removed-key-migration-table.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-212606
- **Evidence revision**: fbfe9d17d91cd4fa490e4795c15a313d7ba23aaa
- **Related target files**: `tests/agent/test_production_config_validator.py`, `scripts/agent/production_config_validator.py`, `registry/manifests/agent_config_migration.yaml`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/91_security/security_01_architecture-and-trust-boundaries.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `tests/agent/test_production_config_validator.py` | 1 | AC-1, AC-5 | `tests/agent/test_production_config_validator.py` |  |
| REQ-005 |  | `tests/agent/test_production_config_validator.py` | 1 | AC-1, AC-5 | `tests/agent/test_production_config_validator.py` |  |
| REQ-001 |  | `scripts/agent/production_config_validator.py` | 2 | AC-1 | `tests/agent/test_production_config_validator.py` |  |
| REQ-002 |  | `registry/manifests/agent_config_migration.yaml` | 2 | AC-2 | N/A |  |
| REQ-002 |  | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 3 | AC-2, AC-3 | N/A |  |
| REQ-003 |  | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 3 | AC-2, AC-3 | N/A |  |
| REQ-004 |  | `docs/91_security/security_01_architecture-and-trust-boundaries.md` | 3 | AC-4 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-214118 -->
