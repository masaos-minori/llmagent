## Goal
- Make the documented embedding-dimension startup failure real: the Memory section gains its dimension key, `check_services()` produces the documented `FATAL` outcome for source `embedding_dimensions`, and the two permanently skipped pins in `tests/agent/test_startup_memory_failures.py` become executable verification of that guard.

## Priority
Medium

## Scope
- **In-Scope**: the `memory_embed_dim` key in the Memory section of `config/agent.toml`, its `MemoryConfig` field and validation, the section-builder read, the field-registry entry and validator, the `DbConfig` dimension field populated from `get_embedding_dims()`, the dimension check in `check_services()` (record `FATAL` for a mismatch, `OK` for a match), the un-skipped pins plus a pin that the check runs in the startup pipeline, the configuration-key pins for the new key, the documentation records that must agree, and the class-docstring citation fix.
- **Out-of-Scope**: the rule that reports permanently skipped pins outside the invariant matrix; `tests/agent/test_context.py`'s permanently-true `skipif`; the shared test-stub fixture and the conftest manifest coverage; any other startup service check or any change to the severity mapping; changing the RAG-side dimension source, which stays the `get_embedding_dims()` constant; the `MemoryStore(embed_dim=...)` parameter, which has no consumer.
- **Dependencies**: N/A: none. The skip-marker rule issue covers the same pins as a case, and the un-skip and that rule can land in either order, so no ordering is required.
  - **Depends on**: issues/20261209-180645_test003_skip-marker-rule-scope.md | all | ordering only, either order works; once that rule exists these pins stop being invisible

## Background
- The two pins are `tests/agent/test_startup_memory_failures.py:102` and `:115`, each an unconditional `skip` with the reason string `Feature not implemented: memory_embed_dim validation` (Evidence: `Explicit in code`, Confidence High).
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52` states that embedding dimension mismatches are treated as startup failures to prevent vector search data corruption (Evidence: `Documentation only`, Confidence High).
- `memory_embed_dim` exists in no source, config, or documentation file of the current repository. It was removed by commit `72939b553`, recorded in `plans/done/20260802-102150_plan.md:39, 72-76`; `scripts/agent/memory/store.py:29-32` keeps only an optional `embed_dim` parameter, which no caller supplies, so its accessor (`:45-47`) reads `None` at `scripts/agent/memory/ingestion.py:145`. The maintainer's decision of 2026-12-09 re-introduces the key with a new purpose, startup validation, and supersedes the historical record for the key name only.
- `memory_embed_dim` is not in `_REMOVED_KEY_REPLACEMENTS` in `scripts/agent/production_config_validator.py`, so no pin rejects it by name, and it is not in `tests/tools/test_removed_memory_surface_scan.py`'s retired-name list, so re-introducing it does not conflict with that scan (checked in Step 3).
- The pins read the dimension pair through the module helper: `ctx.cfg.memory.memory_embed_dim` (`tests/agent/test_startup_memory_failures.py:57`) and the value the helper supplies for the DB side, which today comes from `patch("db.config.build_db_config", return_value=MagicMock(embedding_dims=...))` (`:83-88`, with the fixture default at `:55-58`). The mismatch pin asserts a raised exception plus a `FATAL` outcome for source `embedding_dimensions` (`:110-112`); the match pin asserts no exception and an `OK` outcome (`:123-125`). `StartupCheckStatus` has `OK`, `WARNING`, `FATAL`, `SKIPPED` (`scripts/agent/shared/health_models.py:77`) (Evidence: `Explicit in code`, Confidence High).
- The raised exception the mismatch pin observes comes from the existing abort-on-FATAL path, `scripts/agent/startup.py:192-213` (`_finish_validation_stage` raises `RuntimeError` when the pipeline has a FATAL), which is already exercised by `tests/agent/test_startup_memory_failures.py:169` (checked in Step 3).
- `check_services()` has no `embedding_dimensions` source today (`scripts/agent/startup_validation.py:214`), and `DbConfig` has no dimension field (`scripts/db/config.py:36`); the DB-side dimension is the code constant `get_embedding_dims()` (`scripts/db/store_protocols.py:24,27` = 1024), which eight modules read and which the configuration reference documents as not a config key (`docs/21_rag/rag_05_01-configuration-reference.md:55`, `docs/23_agent/agent_08_03_configuration-tools-memory.md:72`) (Evidence: `Explicit in code`, Confidence High).
- `tests/agent` is a taxonomy-classified area, and `scripts/agent/` plus `config/agent.toml` are the generated-reference domain (ADR-015 INV-01), so the generated reference document `docs/23_agent/agent_14_reference-api-subpackages-generated.md` gains the row for the new validator (Evidence: `Explicit in code`, Confidence High).
- The class docstring cites `docs/23_agent/agent_10_01_...startup-and-health.md` with an ellipsis, which does not resolve to a file (`tests/agent/test_startup_memory_failures.py:97-99`, the ellipsis is at `:98`) (Evidence: `Explicit in code`, Confidence High).
- This finding is `F-002` of `docs/test_audit_report.md`, Task `T-002`.
- Re-verified at `20261210-145148` (`plan-to-implementation-procedure` Step 2): the two skips, the helper's patch shape, the abort-on-FATAL path, the absence of `memory_embed_dim` and of the `embedding_dimensions` source, the 1024 constant, the removal commit, and the `lint-imports` `db` edge all hold. `check_docs_structure.py` still reports only the pre-existing `adr_02_05_008` size finding, and `check_config_comment_length.py` reports zero errors. The `pinned counts` claim below was falsified by a reverted probe, and the generated-manifest scope was widened; both are recorded in `Design` and the seven added target rows.

## Problem
A documented protection against vector-search data corruption has no implementation and no live verification. The pins record the expectation permanently as skipped, so a reader of the test suite sees coverage that never executes, and a reader of the documentation sees behavior the system does not perform.

## Reason for Change
The mismatch is already in the repository and no automated check reports it: `tools/check_adr_invariant_matrix.py` reports a skip-family marker only for a test node cited by an invariant-matrix row, and neither this module nor its requirement is cited there. Timing matters because the decision turns permanently dead pins into live verification of a data-corruption guard, and once the check exists the pins stop being a documentation-only claim.

## Implementation Intent
- Keep ownership as it is: `MemoryConfig` owns the key, the configuration field registry owns its validation entry, `check_services()` owns the startup check, `DbConfig` owns the DB-side dimension, the test module owns its pins, and the governance inventory owns the record of the decision.
- Read the DB-side dimension from the typed `DbConfig` the process already built, populated from `get_embedding_dims()`, as the maintainer decided on 2026-12-09. The pins keep asserting what they assert today; only the helper's mechanism for supplying the DB-side value changes from patching `db.config.build_db_config` to setting the fixture's `DbConfig` dimension, so no pin becomes dependent on reading the real `config/agent.toml`.
- Record `FATAL` and return from the check; the exception the mismatch pin observes is the existing abort-on-FATAL path, not a new raise inside the check.
- Fix the unresolvable citation.

## Requirements
- `REQ-001`: `config/agent.toml`'s Memory section carries `memory_embed_dim`, and `MemoryConfig` has the matching field with the same validation style as its sibling `memory_*` numeric fields (positive integer).
- `REQ-002`: the Memory section builder reads the key, the field registry has an entry for it with its validator, and the entry is classified not hot-reloadable because a dimension change requires re-indexing existing vectors and the check runs at startup.
- `REQ-003`: `DbConfig` has a dimension field, and `build_db_config()` populates it from `get_embedding_dims()`; the RAG-side constant stays the source and is not read from configuration.
- `REQ-004`: `check_services()` records a `FATAL` outcome for source `embedding_dimensions` when `cfg.memory.memory_embed_dim` differs from the typed `DbConfig` dimension, and an `OK` outcome when they match; the documented severity is not redefined.
- `REQ-005`: the two skipped pins execute and pass with their assertions unchanged, the helper supplies the DB-side dimension through its fixture, and a pin asserts the check runs inside the startup pipeline.
- `REQ-006`: configuration pins for the new key exist — the validator accepts the documented type and rejects the wrong type, and the section builder reads the key — following the existing `memory_*` pin style.
- `REQ-007`: the documentation records agree: `agent_10_01` names `embedding_dimensions` in the runtime-stage enumeration, `agent_08_03` and `rag_05_01` state that the dimension is a Memory config key while the RAG side keeps the code constant, `agent_08_01` gains the Memory key-table row with its reload class, `agent_14` gains the generated row for the new validator, and `governance_03` Part 1 records the decision as a `document-code-mismatch` entry with the implementation as the Recommended Action.
- `REQ-008`: the class-docstring citation resolves to an existing document.

## Implementation Target Files
**Freeze status**: Frozen (set to `Frozen` only once `issue-to-plan` Step 8's
Implementation Target Files Validation passes — see `rules/workflow-lifecycle.md`
Implementation Target Files Validation (Plan Freeze)).
Amended 2026-12-10 (fallout): added tests/agent/test_config_effective_snapshot.py — Record the new registry entry in the differing-field and absent-field sets so the registry-versus-agent.toml comparison stays exact
Amended 2026-12-10 (fallout): added tests/agent/services/test_config_reload.py — Add the key to the Memory classification set and to the startup-only applied-ignored pair, because the field-registry enumeration pins fail once the entry exists
Amended 2026-12-10 (fallout): added tests/agent/services/test_config_reload_parity.py — Add the key to the startup-only row group so the registry-coverage pin stays satisfied
Amended 2026-12-10 (scope): added tests/db/test_db_config.py — Add the pin that build_db_config() populates the new dimension field from get_embedding_dims()
Amended 2026-12-10 (scope): added tests/agent/services/test_config_reload_classification.py — Add the pin that the new registry entry carries a validator and is classified startup-only
Amended 2026-12-10 (fallout): added registry/manifests/config_ownership.yaml — Regenerate the configuration-ownership manifest: its source is the field-registry module the new entry joins
Amended 2026-12-10 (fallout): added registry/manifests/agent_api.yaml — Regenerate the manifest the generated API row is produced from; the new public validator symbol appears in it
Amended 2026-12-10 (fallout): added tests/agent/shared/test_startup_validation_pipeline.py — Empirical probe: with the startup-stage dimension check in place, this module's two production-scenario pins raise because their ctx MagicMocks leave cfg.memory.memory_embed_dim and cfg.db.embedding_dims as unconfigured MagicMock attributes, so the comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run: 4 pins failed in this module, among them TestFaltyOwnConfigFileScenario::test_truthy_own_config_file_does_not_produce_fatal and TestUnknownTopLevelKeyScenario::test_unknown_top_level_key_produces_error_in_production; the same shape is carried by the mock_ctx and mock_ctx_production fixtures and the _instance() helper).
Amended 2026-12-10 (fallout): added tests/agent/test_startup.py — Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today.
Amended 2026-12-10 (fallout): added tests/agent/test_startup_severity_classification.py — Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today.
Amended 2026-12-10 (fallout): added tests/agent/test_startup_validation.py — Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today.
Amended 2026-12-10 (scope): added scripts/agent/production_config_validator.py — Exclude the new DbConfig field from the derived production key set, because the derivation would otherwise accept a `config/agent.toml` key that no builder reads

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `config/agent.toml` | Modify | Add `memory_embed_dim` to the Memory section. | `REQ-001` | `config/agent.toml:129-148` (Memory block and its `memory_*` keys; the file is flat, it has no `[memory]` table) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Add the `MemoryConfig` field and its positive-integer validation. | `REQ-001` | `scripts/agent/config_dataclasses.py:222-247` (`MemoryConfig`), `:444` (`db: DbConfig`) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Read the key in the Memory section builder, matching the sibling `memory_embed_*` reads. | `REQ-002` | `scripts/agent/config_section_builders.py:266-278, 315-322` | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Add `validate_memory_embed_dim` with the strict-int style of `validate_memory_fts_limit`. | `REQ-002` | `scripts/agent/services/config_validators.py:286-293, 316-322` | `tests/agent/test_config_dataclasses.py` (`memory_* must be >= 1` boundary pins at `:499-505`) | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the key with its validator and the not-hot-reloadable classification. | `REQ-002` | `scripts/agent/services/config_field_registry.py:298-310` (Memory entries) | `tests/agent/services/test_config_reload_classification.py` | Verified |
| `scripts/db/config.py` | Modify | Add the `DbConfig` dimension field and populate it from `get_embedding_dims()` in `build_db_config()`. | `REQ-003` | `scripts/db/config.py:36-48` (fields), `:208-238` (`build_db_config`), `scripts/db/store_protocols.py:24,27` (constant) | `tests/db/test_db_config.py`, `tests/agent/test_production_config_validator.py` | Verified |
| `scripts/agent/startup_validation.py` | Modify | Add the dimension check in `check_services()`: `FATAL` on mismatch, `OK` on match, for source `embedding_dimensions`. | `REQ-004` | `scripts/agent/startup_validation.py:214-238` (`check_services`), `scripts/agent/shared/health_models.py:77` (`StartupCheckStatus`) | `tests/agent/test_startup_memory_failures.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | Pins for the new field's default and for the validator accepting the documented type and rejecting the wrong type. | `REQ-001`, `REQ-006` | `tests/agent/test_config_dataclasses.py:485-488, 499-515` | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify | Add the key to the Memory fixture and pin that the builder reads it. | `REQ-006` | `tests/agent/test_config_builders.py:234-246` (`_MEMORY_DEFAULTS`), `:300-301` (override pin style) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_startup_memory_failures.py` | Modify | Un-skip the two pins, supply the DB-side dimension through the fixture instead of patching `db.config.build_db_config`, add the pipeline pin, and fix the citation. | `REQ-005`, `REQ-008` | `tests/agent/test_startup_memory_failures.py:57, 55-58, 83-88, 97-99, 102, 115` | `tests/agent/test_startup_memory_failures.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Add the Memory key-table row with its reload class. | `REQ-007` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:196-213` (Memory key table), `:50-63` (hot-reloadable list, Memory group at `:60-63`) | N/A: docs gate `tools/check_docs_consistency.py` (`configkey`), not a test module | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Limit the "not a config key" statement to the RAG side and state the Memory key. | `REQ-007` | `docs/23_agent/agent_08_03_configuration-tools-memory.md:72` | N/A: docs gate `tools/check_docs_consistency.py` (`configkey`), not a test module | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Name `embedding_dimensions` in the runtime-stage enumeration; the existing claim at line 52 stays unchanged. | `REQ-007` | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52` (claim), `:60` (stage enumeration) | N/A: docs gate `tools/check_docs_consistency.py`, not a test module | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the row for `validate_memory_embed_dim` in the generated block. | `REQ-007` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:123, 157` (validator rows), `registry/manifests/agent_api.yaml` | N/A: generated-block gate `tools/generate_reference_table.py --check` (ADR-015 INV-01), not a test module | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Limit the statement that the dimension is not a config key to the RAG side. | `REQ-007` | `docs/21_rag/rag_05_01-configuration-reference.md:55` | N/A: docs gate `tools/check_docs_consistency.py`, not a test module | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Part 1 gains the `document-code-mismatch` entry (Area Agent) with the implementation as the Recommended Action. | `REQ-007` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 entry format (`:137-151` shape) | N/A: docs gate `tools/check_docs_structure.py`, not a test module | Verified |
| `tests/agent/test_config_effective_snapshot.py` | Modify | Record the new registry entry in the differing-field and absent-field sets so the registry-versus-agent.toml comparison stays exact | REQ-002 / AC-002 | tests/agent/test_config_effective_snapshot.py:60-84 (recorded sets), :129-158 (count and set pins) | `tests/agent/test_config_effective_snapshot.py` | Verified |
| `tests/agent/services/test_config_reload.py` | Modify | Add the key to the Memory classification set and to the startup-only applied-ignored pair, because the field-registry enumeration pins fail once the entry exists | REQ-002 / AC-002 | tests/agent/services/test_config_reload.py:1088-1104 (Memory set pin), :1005-1012 (startup-only pair pin style) | `tests/agent/services/test_config_reload.py` | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Add the key to the startup-only row group so the registry-coverage pin stays satisfied | REQ-002 / AC-002 | tests/agent/services/test_config_reload_parity.py:556-571 (coverage pin), :410-412 (table build) | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `tests/db/test_db_config.py` | Modify | Add the pin that build_db_config() populates the new dimension field from get_embedding_dims() | REQ-003 / AC-003 | tests/db/test_db_config.py:51-56 (build_db_config pin style), :74-93 (supplied-mapping pins) | `tests/db/test_db_config.py` | Verified |
| `tests/agent/services/test_config_reload_classification.py` | Modify | Add the pin that the new registry entry carries a validator and is classified startup-only | REQ-002 / AC-002 | tests/agent/services/test_config_reload_classification.py:44-72 (entry-shape pin style) | `tests/agent/services/test_config_reload_classification.py` | Verified |
| `registry/manifests/config_ownership.yaml` | Modify | Regenerate the configuration-ownership manifest: its source is the field-registry module the new entry joins | REQ-007 / AC-007 | tools/generate_reference_table.py:525 (_MANIFEST_SOURCES source is scripts/agent/services/config_field_registry.py), :804-812 (_config_ownership_entries) | N/A: generated by tools/generate_reference_table.py --manifests | Verified |
| `registry/manifests/agent_api.yaml` | Modify | Regenerate the manifest the generated API row is produced from; the new public validator symbol appears in it | REQ-007 / AC-007 | tools/generate_reference_table.py:529 (_MANIFEST_SOURCES agent_api), :1250-1276 (--manifests writes registry/manifests/*.yaml) | N/A: generated by tools/generate_reference_table.py --manifests | Verified |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Configure the Memory and DB dimensions on the ctx MagicMocks so the pipeline-driven pins stay clean under the new check. Empirical probe: with the startup-stage dimension check in place, this module's two production-scenario pins raise because their ctx MagicMocks leave cfg.memory.memory_embed_dim and cfg.db.embedding_dims as unconfigured MagicMock attributes, so the comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run: 4 pins failed in this module, among them TestFaltyOwnConfigFileScenario::test_truthy_own_config_file_does_not_produce_fatal and TestUnknownTopLevelKeyScenario::test_unknown_top_level_key_produces_error_in_production; the same shape is carried by the mock_ctx and mock_ctx_production fixtures and the _instance() helper). | REQ-004 / AC-004 | tests/agent/shared/test_startup_validation_pipeline.py:68-70 (mock_ctx), :181-191 (_instance), :360-363 (mock_ctx_production), :410-441 and :449-479 (the two pins that failed under the probe) | scripts/agent/startup_validation.py | Verified |
| `tests/agent/test_startup.py` | Modify | Empirical probe: this module drives `check_services()` through `_make_startup_ctx()`, which returns a bare `MagicMock` whose `ctx.cfg.memory.memory_embed_dim` and `ctx.cfg.db.embedding_dims` are both unconfigured MagicMock attributes, so the new comparison never matches and records a spurious FATAL that aborts startup at `scripts/agent/startup.py:213` (probe run with the configuration layer and the check applied: 15 pins failed in this module). Required change: set the two dimensions to the same integer in the factory so the new check records OK and the existing severity pins assert what they assert today. | REQ-004 / AC-004 | `tests/agent/test_startup.py:89-91` (`_make_startup_ctx`), `:94-164` (`_run_check_services`), `:181-556` (the `check_services()` severity pin classes) | `scripts/agent/startup_validation.py` | Verified |
| `tests/agent/test_startup_severity_classification.py` | Modify | Empirical probe: this module drives check_services() through `_make_startup_ctx()`, whose `ctx.cfg.db.embedding_dims` is an unconfigured MagicMock attribute, so the new comparison matches a MagicMock against an int and records a spurious FATAL that aborts startup at `scripts/agent/startup.py:213` (probe run with the configuration layer and the check applied: 13 pins failed in this module). Required change: set `ctx.cfg.db.embedding_dims` in the factory to the same value the factory gives `memory_embed_dim`, so the new check records OK and the existing severity pins assert what they assert today. | REQ-004 / AC-004 | `tests/agent/test_startup_severity_classification.py:27-34` (`_make_startup_ctx`), `:37-102` (`_run_check_services`, `build_db_config` patch at `:101-102`) | `scripts/agent/startup_validation.py` | Verified |
| `tests/agent/test_startup_validation.py` | Modify | Empirical probe: this module drives check_services() through `_make_ctx()`, whose `ctx.cfg.db.embedding_dims` is an unconfigured MagicMock attribute, so the new comparison matches a MagicMock against an int and records a spurious FATAL that aborts startup at `scripts/agent/startup.py:213` (probe run with the configuration layer and the check applied: 17 pins failed in this module). Required change: set `ctx.cfg.db.embedding_dims` in the factory to the same value the factory gives `memory_embed_dim`, so the new check records OK and the existing severity and stage-order pins assert what they assert today. | REQ-004 / AC-004 | `tests/agent/test_startup_validation.py:47-50` (`_make_ctx`), `:53-88` (`_run_check_services`, `build_db_config` patch at `:87-88`), `:372-373` (second `build_db_config` patch) | `scripts/agent/startup_validation.py` | Verified |
| `scripts/agent/production_config_validator.py` | Modify | The accepted production-key set is derived from `dataclass_fields(DbConfig)` (`:206-207`), so the new `DbConfig` field would silently widen the keys `config/agent.toml` may name even though `build_db_config()` never reads that key from any mapping. Required change: exclude the derived `DbConfig` dimension name from the accepted set, with a comment stating that the field is populated in code. | `REQ-003` / AC-003 | `scripts/agent/production_config_validator.py:191-213` (the derivation block and `_VALID_PRODUCTION_KEYS`) | `tests/agent/test_production_config_validator.py`, `tests/db/test_db_config.py` | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/store_protocols.py` | The DB-side dimension constant the new `DbConfig` field is populated from; it stays the RAG-side source (`scripts/db/store_protocols.py:24,27`). | `REQ-003` |
| `scripts/agent/startup.py` | The abort-on-FATAL path that produces the exception the mismatch pin asserts (`scripts/agent/startup.py:187-190` call site, `:200-213` abort). | `REQ-004`, `REQ-005` |
| `tests/agent/_config_test_defaults.py` | The shared memory fixture mirrors `config/agent.toml`; read to confirm no pin compares it key-by-key against the file, so no modification is required. | `REQ-006` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | The invariant record that `check_adr_invariant_matrix.py` compares against; confirms this module's requirement is not cited there. | `REQ-007` |

## Acceptance Criteria
- AC-001 (REQ-001): `config/agent.toml` and `MemoryConfig` both carry the key, the field validates as a positive integer, and `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py -q` passes.
- AC-002 (REQ-002): the builder reads the key, the registry entry exists with its validator and the not-hot-reloadable classification, and the classification pins pass.
- AC-003 (REQ-003): `build_db_config()` returns a `DbConfig` whose dimension equals `get_embedding_dims()`, and `uv run pytest tests/db/test_db_config.py -q` passes, and the production validator rejects an `embedding_dims` key in `config/agent.toml` because no builder reads it
- AC-004 (REQ-004): the dimension check records `FATAL` for a mismatched pair and `OK` for a matched pair under source `embedding_dimensions`, with the severity unchanged.
- AC-005 (REQ-005): `uv run pytest tests/agent/test_startup_memory_failures.py -q` reports no skipped pin, the two pins pass, the pipeline pin passes, and the rest of the module passes unchanged.
- AC-006 (REQ-006): the new configuration pins pass in `tests/agent/test_config_dataclasses.py` and `tests/agent/test_config_builders.py`.
- AC-007 (REQ-007): the governance entry exists with the decision recorded, the four documentation records agree, and `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py --domain <domain>` for each domain a changed row belongs to (`agent`, `rag`, `deployment`, `overview`; the tool requires `--domain`), and `uv run python tools/check_docs_structure.py` report nothing; `uv run python tools/check_config_comment_length.py` passes for `config/agent.toml`.
- AC-008 (REQ-008): the class-docstring citation resolves and `uv run python tools/detect_stale_references.py` reports nothing for the module.

## Tests
- `REQ-004`, `REQ-005`: the two existing pins (mismatch `FATAL`, match `OK`) run unskipped with unchanged assertions, plus a pin that the dimension check runs inside the startup pipeline, and a pin that the exception observed by the mismatch pin comes from the abort-on-FATAL path (`tests/agent/test_startup_memory_failures.py`).
- `REQ-001`, `REQ-006`: field default pin and validator type-boundary pins in `tests/agent/test_config_dataclasses.py`; builder-read pin in `tests/agent/test_config_builders.py`.
- `REQ-003`: pin that `build_db_config()` populates the dimension from the constant, in `tests/db/test_db_config.py`.
- `REQ-002`: classification pin for the new registry entry in `tests/agent/services/test_config_reload_classification.py`.
- `REQ-007`, `REQ-008`: documentation gates listed in the Validation plan, and the module run plus the full suite per `rules/toolchain.md`.

## Documentation Impact
Documentation must change for the decision and for the new key, driven by `REQ-007`: the
governance inventory entry, the Agent startup stage enumeration, the memory configuration
document, the configuration reference, and the generated reference row for the new validator.
No file list, symbol table, or implementation-location mapping is added, per
`skills/DESIGN.md` Docs content policy. The citation fix (`REQ-008`) is a resolvable reference,
not new content.

## Assumptions
- `check_services()` does not raise on its own; the exception the mismatch pin asserts comes from the existing abort-on-FATAL path in `scripts/agent/startup.py:213`, which is already exercised by a passing pin in the same module.
- The check reads only `cfg.memory.memory_embed_dim` and the typed `DbConfig` dimension, so no pin depends on a mocked attribute's truthiness and no pin reads the real `config/agent.toml`.
- The new key is not hot-reloadable: a dimension change requires re-indexing existing vectors, and the check runs at startup.
- The DB-side dimension stays the code constant; the configuration key documents the Memory side's expected dimension, and the two records must not be read as one source.
- `tests/agent/_config_test_defaults.py` needs no row: no pin compares its memory mirror key-by-key against `config/agent.toml` (checked in Step 3).
- Module size: `scripts/agent/services/config_validators.py` is 26714 B against the 32768 B gate, and no target file is in `tools/check_module_size_baseline.txt`, so the added code must stay under the gate (checked at execution).
- Overlap judgment: `tests/agent/test_startup_memory_failures.py` is not targeted by any open Plan or Issue; the procedures that referenced it are archived under `implementations/done/`.
- Path B classification: 28 target rows after the `2026-12-10` amendments (16 at generation, 12 amendments), a runtime-facing startup behavior and a configuration contract change, so Path A's three-file bound does not apply.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the two pins were written as skipped coverage on purpose, as the reason string suggests, or as pins expected to run once the feature landed. | No recorded decision in `rules/`, `docs/`, or a Plan; the reason string is the only record. | Historical intent only; the implementation decision makes the pins run either way, so the work is unaffected. | False |
| UNK-02 | Whether the documented stage rule in `agent_10_01` ("A check that reads only configuration belongs to the config-only stage") needs an exception clause, because the dimension check reads configuration but must run in the runtime stage, where the pins call it. | No recorded decision; the pins call `startup._check_services()`, so placement there is forced by the existing pins. | Recommended option adopted at `plan-to-implementation-procedure` Step 2 (`20261210-145148`): keep the check in the runtime stage, which the existing pins force, and add an exception clause to the stage rule at `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:60` naming `embedding_dimensions` as a configuration-reading check that runs in the runtime stage because it compares a configured value against a code constant. The implementation shape does not change. | False |
| UNK-03 | Whether the coverage gate owns the 100% figures for this Plan: CI has only `diff-cover --fail-under=90`, and `scripts/agent/startup_validation.py` is not in the coverage `omit` list. | No recorded repository rule that the whole-file figure is a requirement. | `rules/toolchain.md` section 7 is the applied rule; the whole-file figure is reported, not enforced. | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify | High — the startup validation path is the runtime stage gate; a new FATAL source can abort startup | 15 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/config.py` | Modify | Medium — `DbConfig` is read by every process that opens a database | 8 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/config_dataclasses.py` | Modify | Medium — the shared runtime configuration contract | 20 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium — the Memory section builder and the reload candidate path | 14 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium — the registry is the reload-classification source | 15 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium — validator module shared by the startup and reload paths | 12 | High (96% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium — shipped configuration read by the agent process | 26 | High (98% single author) | existing cp line at deploy/deploy.sh:155; no change needed |
| `tests/agent/test_startup_memory_failures.py` | Modify | Low — pins of one module | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 19 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low — documentation row checked by the docs gate | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Low — generated block, rewritten by the generator | 23 | High (100% single author) | not applicable (rsynced) |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low — governance inventory | 63 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_effective_snapshot.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/services/test_config_reload.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/db/test_db_config.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/services/test_config_reload_classification.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `registry/manifests/config_ownership.yaml` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `registry/manifests/agent_api.yaml` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/test_startup.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/test_startup_severity_classification.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |
| `tests/agent/test_startup_validation.py` | Modify | Not assessed (amendment 2026-12-10) | N/A | N/A | Not assessed (amendment 2026-12-10) |

## Design
- Path B: 28 target rows after the `2026-12-10` amendments (16 at generation, 12 amendments), a runtime-facing startup check, and a configuration contract change.
- Architecture (Step 3): `lint-imports` reports 10 contracts kept at `20261209-201423`. Adding
  `scripts/db/config.py` → `scripts/db/store_protocols.py` is a same-layer edge inside `db`
  (`store_protocols.py` imports `db.models` and `shared.vector_validation`; `db.models` imports
  nothing internal), so no cycle and no contract change. `scripts/agent/startup_validation.py`
  already imports `db.models`; reading `ctx.cfg.db` needs no new import, which is why the
  decision to read the typed `DbConfig` keeps the module's stated boundary that it validates no
  configuration of another module.
- Module-docstring consequence: `scripts/db/config.py:10` states that embedding ownership is not
  `db.config`'s concern. The added field is a dimension count that `build_db_config()` reads from the
  code constant, not an embedding endpoint, and `REQ-003` places it on `DbConfig`; the procedure for
  that row rewords the sentence so the docstring matches the dataclass fields, and the Plan adds no
  new row for it.
- Production key-set consequence: `scripts/agent/production_config_validator.py:206-207` derives the accepted production keys from `dataclass_fields(DbConfig)`, so adding the field would let `config/agent.toml` name `embedding_dims` although `build_db_config()` reads no such key from its mapping. The procedure for that row excludes the derived name from the accepted set and records the reason, so the configuration surface gains only the key that is actually read.
- Dependency graphing (Step 3): `get_embedding_dims()` has eight readers (`scripts/rag/llm_client.py`,
  `scripts/rag/ingestion/embedding.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`,
  `scripts/db/create_schema.py`, `scripts/db/rag_consistency.py`, `scripts/db/rag_consistency_queries.py`,
  `scripts/db/store_impl.py`, `scripts/db/session_consistency.py`); none is modified, because the RAG side keeps
  the constant. `MemoryConfig` gains no caller, but two consumers do enumerate it:
  `scripts/agent/production_config_validator.py:183` derives the accepted production-key set from
  `dataclass_fields`, and the field-registry entries the new key joins are enumerated by
  `tests/agent/services/test_config_reload.py:1088-1104`, `tests/agent/services/test_config_reload_parity.py:556-571`
  and `tests/agent/test_config_effective_snapshot.py:129-158`. The files that require changes are the
  `Implementation Target Files` rows.
- Historical analysis (Step 3): the key was removed by commit `72939b553`, recorded in
  `plans/done/20260802-102150_plan.md:39, 72-76`; the re-introduction is a deliberate reversal of that
  removal for a new purpose, and the historical record stays valid for the RAG side. `Churn (30d)`
  and `Bus Factor` are filled by `tools/fill_affected_areas.py`.
- Operational dependency inspection: no DDL, schema version, or migration is touched, so
  `rules/persisted-schema-change.md` does not apply; no dependency upgrade is planned, so
  `pip-audit` is not run. The check reads no database file and opens no socket.
- Placement: the check runs inside `check_services()` because the pins call `startup._check_services()`;
  the alternative (moving it to `check_config()`) would change the pins' call shape, which the Issue
  forbids. `check_services()` is already complexity C (17) at `20261209-201423`, so the dimension
  comparison is written as a separate helper function called from `check_services()` to keep the
  method's grade from growing.
- Test shape: the helper stops patching `db.config.build_db_config` and sets the fixture's
  `DbConfig` dimension instead. Assertions stay as they are. This removes the pins' dependence on
  the real `config/agent.toml` and on `ConfigLoader` state, which the alternative shape would have
  introduced.
- Predictable fallout check (re-checked in Step 2 at `20261210-145148`): tool inventory — no tool added
  or removed, so `tools/TOOL_DESCRIPTIONS.md` needs no row; generated blocks —
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md` gains the validator row via
  `tools/generate_reference_table.py`, and `--manifests` also rewrites `registry/manifests/agent_api.yaml`
  (the new validator symbol) and `registry/manifests/config_ownership.yaml` (its source is
  `scripts/agent/services/config_field_registry.py`), which the `--check` run reported as stale after the
  probe, so both are target rows; the generated block in `agent_08_01` (removed-key migration) is
  unaffected because `memory_embed_dim` is not in `_REMOVED_KEY_REPLACEMENTS`; pinned counts — the
  original claim was false: applying rows 1-5 alone in a reverted probe at `20261210-144500` failed three
  pins — `tests/agent/services/test_config_reload.py:1104` (`assert set(memory_fields) == expected`, extra
  `'memory_embed_dim'`), `tests/agent/services/test_config_reload_parity.py:571`
  (`test_every_registry_entry_is_covered_by_the_table`, same extra item), and
  `tests/agent/test_config_effective_snapshot.py:155` (`assert len(equal) == RECORDED_EQUAL_COUNT`: 28
  against the recorded 27) — so those three files are now target rows. The test modules the table already
  listed, plus `tests/agent/test_production_config_validator.py` and `tests/shared/test_config_loader.py`,
  passed unchanged under the same probe (357 passed); retired-name scan —
  `tests/tools/test_removed_memory_surface_scan.py` does not list `memory_embed_dim`; module size —
  all target files are under the 32768 B gate.
- Predictable fallout check, second probe (`20261210-151000`): applying rows 1-7 (the configuration
  layer plus the startup check) and running the six modules that drive `check_services()` failed 53
  pins — `tests/agent/test_startup_validation.py` 17, `tests/agent/test_startup_severity_classification.py`
  13, `tests/agent/test_startup.py` 15, `tests/agent/shared/test_startup_validation_pipeline.py` 4, and
  `tests/agent/test_startup_memory_failures.py` 4 (row 10 already covers those) — because the ctx
  factories leave `ctx.cfg.db.embedding_dims` as an unconfigured MagicMock attribute and the comparison
  then records a spurious FATAL. A third probe that set `ctx.cfg.db.embedding_dims` in those factories
  left only the two `tests/agent/shared/test_startup_validation_pipeline.py` production-scenario pins
  failing, and the full suite with both probes applied reported 9 failures: 4 in rows 17-19
  (`tests/agent/services/test_config_reload.py` 2 — `TestRegistryFieldClassification::test_memory_section_fields_are_classified_correctly` and `TestConfigFieldRegistrySectionCategorization::test_the_startup_only_set_is_the_named_fields` — `tests/agent/services/test_config_reload_parity.py` 1, `tests/agent/test_config_effective_snapshot.py` 1), 2 in rows 22-23
  (`tools/generate_reference_table.py` drift gates), 2 in row 24, and 1 from the unfilled
  procedure documents in `implementations/`; `tests/agent/test_startup_rollback.py` passes unchanged,
  so it is not a row. The four modules are now target rows 24-27.
- Overlap judgment (Step 8b, `review` at `20261209-201423`): 10 cross-plan findings, all judged
  compatible. `plans/20261208-105902_memc002_memory-contract-embedding-dedup.md` removes the
  `memory_max_inject_semantic` key, field, validator, builder read, key-table row, and its pins;
  this Plan adds a different key, field, validator, builder read, row, and pins in the same files
  (`config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`,
  `scripts/agent/services/config_validators.py`, `tests/agent/test_config_builders.py`,
  `tests/agent/test_config_dataclasses.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`). Removal and addition do not
  contradict each other, and `agent_14` is regenerated by the same generator in both.
  `plans/20261208-110410_memc005_memory-design-reconcile.md` rewrites the retired-keys bullet
  (`docs/23_agent/agent_08_03_configuration-tools-memory.md:70`); this Plan changes the dimension
  statement at `:72`, a different line, and memc005 states its wording is written after the
  dependency Plans land, so it sees this key. One condition is recorded here: when memc005 rewrites
  that page it must not re-state the dimension as a non-config key, which this Plan makes false.
  `plans/20261207-023442_ragrem008_rag-crawler-security-policy.md` adds crawler keys to the key list at
  `docs/21_rag/rag_05_01-configuration-reference.md:33-35`; this Plan changes the dimension statement at
  `:55` of the same page, a different section. No ordering dependency is required; no overlap is a conflict.
- Validation quality baseline (measured at `20261209-201423`): `radon cc` on the Python targets —
  `check_services` C (17), every other function A; `vulture` on `scripts/agent/startup_validation.py`,
  `scripts/db/config.py`, `scripts/agent/config_dataclasses.py` — no findings; `bandit` on
  `scripts/agent/startup_validation.py` and `scripts/db/config.py` — no findings. diff-cover baseline:
  100% over the current diff (108 lines) with the `rules/toolchain.md` section 7 sequence run without
  `--fail-under`; the Plan must raise it to the section 7 threshold of 90%, and the new check,
  builder, validator, and `build_db_config` lines are exercised by the pins listed in Tests.

## Implementation steps

1. **Phase 1: Configuration layer**
   - [ ] Add `memory_embed_dim` to the Memory section of `config/agent.toml` (`REQ-001`; `config/agent.toml`).
   - [ ] Add the `MemoryConfig` field and its positive-integer validation (`REQ-001`; `scripts/agent/config_dataclasses.py`).
   - [ ] Read the key in the Memory section builder (`REQ-002`; `scripts/agent/config_section_builders.py`).
   - [ ] Add `validate_memory_embed_dim` (`REQ-002`; `scripts/agent/services/config_validators.py`).
   - [ ] Register the key with its validator and the not-hot-reloadable classification (`REQ-002`; `scripts/agent/services/config_field_registry.py`).
   - [ ] Add the `DbConfig` dimension field and populate it from `get_embedding_dims()` (`REQ-003`; `scripts/db/config.py`).
   - [ ] Exclude the derived `DbConfig` dimension name from the accepted production key set (`REQ-003`; `scripts/agent/production_config_validator.py`).
2. **Phase 2: Startup dimension check**
   - [ ] Add the comparison helper and call it from `check_services()`, recording `FATAL` on mismatch and `OK` on match under source `embedding_dimensions` (`REQ-004`; `scripts/agent/startup_validation.py`).
3. **Phase 3: Pins**
   - [ ] Field default and validator boundary pins (`REQ-001`, `REQ-006`; `tests/agent/test_config_dataclasses.py`).
   - [ ] Builder read pin (`REQ-006`; `tests/agent/test_config_builders.py`).
   - [ ] Un-skip the two pins, supply the DB-side dimension through the fixture, add the pipeline pin, and fix the citation (`REQ-005`, `REQ-008`; `tests/agent/test_startup_memory_failures.py`).
   - [ ] Modify (REQ-002; `tests/agent/test_config_effective_snapshot.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-002; `tests/agent/services/test_config_reload.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-002; `tests/agent/services/test_config_reload_parity.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-003; `tests/db/test_db_config.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-002; `tests/agent/services/test_config_reload_classification.py`) — amendment 2026-12-10
   - [ ] Configure the Memory and DB dimensions on the ctx MagicMocks so the pipeline-driven pins stay clean (`REQ-004`; `tests/agent/shared/test_startup_validation_pipeline.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-004; `tests/agent/test_startup.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-004; `tests/agent/test_startup_severity_classification.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-004; `tests/agent/test_startup_validation.py`) — amendment 2026-12-10
   - [ ] Modify (REQ-003; `scripts/agent/production_config_validator.py`) — amendment 2026-12-10
4. **Phase 4: Documentation and verification**
   - [ ] Memory key-table row and reload class (`REQ-007`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Limit the "not a config key" statement to the RAG side and state the Memory key (`REQ-007`; `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
   - [ ] Name `embedding_dimensions` in the runtime-stage enumeration (`REQ-007`; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`).
   - [ ] Regenerate the generated block for the new validator row (`REQ-007`; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
   - [ ] Limit the configuration-reference statement to the RAG side (`REQ-007`; `docs/21_rag/rag_05_01-configuration-reference.md`).
   - [ ] Add the governance entry with the decision (`REQ-007`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Run the module, the docs gates, and `uv run python tools/run_validation_gates.py` after `git add -N` for any new file; deploy step: `config/agent.toml` and `scripts/` are rsynced, so the deployed copy is refreshed from the repository (`REQ-007`; `config/agent.toml`).
   - [ ] Modify (REQ-007; `registry/manifests/config_ownership.yaml`) — amendment 2026-12-10
   - [ ] Modify (REQ-007; `registry/manifests/agent_api.yaml`) — amendment 2026-12-10

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `config/agent.toml` | Gate | `uv run python tools/check_config_comment_length.py` | Pass |
| `scripts/agent/config_dataclasses.py` | Unit + gates | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -c pyproject.toml` | Pass, no findings |
| `scripts/agent/config_section_builders.py` | Unit + gates | same sequence, then `uv run pytest tests/agent/test_config_builders.py -q` | Pass |
| `scripts/agent/services/config_validators.py` | Unit + gates | same sequence, then `uv run pytest tests/agent/test_config_dataclasses.py -q` | Pass, no findings |
| `scripts/agent/services/config_field_registry.py` | Unit + gates | same sequence, then `uv run pytest tests/agent/services/test_config_reload_classification.py -q` | Pass |
| `scripts/db/config.py` | Unit + gates | same sequence, then `uv run pytest tests/db/test_db_config.py -q` | Pass |
| `scripts/agent/startup_validation.py` | Unit + gates | same sequence, then `uv run pytest tests/agent/test_startup_memory_failures.py -q` | Pass; no skipped pin |
| `scripts/agent/production_config_validator.py` | Unit + gates | same sequence, then `uv run pytest tests/agent/test_production_config_validator.py -q` | Pass; the dimension key is rejected |
| `tests/agent/test_startup_memory_failures.py` | Unit | `uv run pytest tests/agent/test_startup_memory_failures.py -q` | All pins pass, including the new pipeline pin |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Unit | `uv run pytest tests/agent/shared/test_startup_validation_pipeline.py -q` | Pass, no pin raises for the dimension check |
| `tests/agent/test_startup.py` | Unit | `uv run pytest tests/agent/test_startup.py -q` | Pass |
| `tests/agent/test_startup_severity_classification.py` | Unit | `uv run pytest tests/agent/test_startup_severity_classification.py -q` | Pass |
| `tests/agent/test_startup_validation.py` | Unit | `uv run pytest tests/agent/test_startup_validation.py -q` | Pass |
| Documentation rows | Documentation gates | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py --domain agent` (and `--domain rag` for the configuration-reference row), `uv run python tools/check_docs_structure.py`, `uv run python tools/detect_stale_references.py` | Pass, no findings |
| Changed files | Gates | `git add -N` for new files, then `uv run python tools/run_validation_gates.py`; `uv run lint-imports` | Pass, contracts kept |
| Whole suite | Regression | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" -q`, then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Pass; diff coverage at or above 90%

## Risks
- **Risk**: changing the pins' patch mechanism changes the test shape, so a reader could mistake it for a change in what the pins assert → **Mitigation**: the assertions are untouched; the plan records the maintainer's decision in the Issue, and the pins' docstrings keep the same contract wording.
- **Risk**: the new FATAL source can abort startup for a deployment whose Memory key does not match the constant → **Mitigation**: the code default equals `get_embedding_dims()` and `config/agent.toml` carries the same value, so the shipped configuration passes; the acceptance criterion is the match pin.
- **Risk**: the check runs in the runtime stage although it reads only configuration, which the documented stage rule states belongs to the config-only stage → **Mitigation**: the pins force the placement, and the plan records the wording question as `UNK-02`; the enumeration is updated in the same step so the document and the code agree at the point of the change.
- **Risk**: the pins read `ctx.cfg.memory.memory_embed_dim` through a `MagicMock` fixture, so a check that consulted another config attribute would depend on mock truthiness → **Mitigation**: the plan states that the check reads only the two named values.
- **Risk**: `check_services()` is already complexity C (17) and the new branch can push it past the repository's grade expectation → **Mitigation**: the comparison lives in its own helper function; the baseline measurement is recorded in Design.
- **Risk**: the pre-existing bandit finding at `scripts/db/episodic_retention.py:207` (B608) makes the bandit and pre-commit gates fail for any diff run, and `check_docs_structure.py` reports a pre-existing size-limit finding on `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` → **Mitigation**: both are outside this Plan's diff scope; they are reported, not fixed.
- **Risk**: the full-suite baseline showed one clock-sensitive failure, `tests/audit_store/test_retention.py::TestHoldWrite::test_the_default_stamp_is_the_shared_iso_format`, which passes when run alone → **Mitigation**: unrelated to this change and out of scope; the plan's validation runs the module under change.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Configuration layer (`config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/db/config.py`, `scripts/agent/production_config_validator.py`) | In Progress | — | — | procedures generated at 20261210-145958; implementation not executed |
| 2 | Startup dimension check (`scripts/agent/startup_validation.py`) | In Progress | — | — | procedures generated at 20261210-145958; implementation not executed |
| 3 | Pins (rows 8-10, 17-21, 24-27, and the `scripts/agent/production_config_validator.py` contract checks) | In Progress | — | — | procedures generated at 20261210-145958; implementation not executed |
| 4 | Documentation and verification (rows 11-16, 22-23) | In Progress | — | — | procedures generated at 20261210-145958; implementation not executed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-145958_01_config_agent.toml.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261210-145958_02_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-145958_03_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-145958_04_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-145958_05_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-145958_06_scripts_db_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-145958_07_scripts_agent_startup_validation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-145958_08_tests_agent_test_config_dataclasses.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_09_tests_agent_test_config_builders.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_10_tests_agent_test_startup_memory_failures.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_11_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_12_docs_23_agent_agent_08_03_configuration-tools-memory.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_13_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_14_docs_23_agent_agent_14_reference-api-subpackages-generated.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_15_docs_21_rag_rag_05_01-configuration-reference.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_16_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_17_tests_agent_test_config_effective_snapshot.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_18_tests_agent_services_test_config_reload.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_19_tests_agent_services_test_config_reload_parity.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_20_tests_db_test_db_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_21_tests_agent_services_test_config_reload_classification.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_22_registry_manifests_config_ownership.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_23_registry_manifests_agent_api.yaml.md | 4 | Procedure | Completed | — | — |
| implementations/20261210-145958_24_tests_agent_shared_test_startup_validation_pipeline.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_25_tests_agent_test_startup.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_26_tests_agent_test_startup_severity_classification.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_27_tests_agent_test_startup_validation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261210-145958_28_scripts_agent_production_config_validator.py.md | 1,3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-201423
- **Evidence revision**: `f331a5731d950bf2eec8c2b54c6488ba1a9397f2`
- **Evidence revision note**: originally `7b09b5caf838ea6662fb4d5c819b449eead34f7b` (HEAD at generation; `tools/check_evidence_freshness.py record` was refused then because the source Issue was uncommitted). Re-verified in full at this HEAD during `plan-to-implementation-procedure` Step 2 at `20261210-145148`; the corrected citations are the `plans/done/20260802-102150_plan.md` removal record, the `scripts/agent/memory/store.py` accessor, the `tests/agent/test_startup_memory_failures.py` helper and docstring lines, `config/agent.toml`'s Memory block, `scripts/agent/config_dataclasses.py:444`, `docs/23_agent/agent_10_01_...:60`, `docs/23_agent/agent_08_01_...:196-213`, and `scripts/agent/services/config_validators.py`'s size. Re-verified again at `f331a5731d950bf2eec8c2b54c6488ba1a9397f2` after `git rebase` onto `origin/master`: an upstream row (`scan_reexport_usage.py` at `tools/TOOL_DESCRIPTIONS.md:163`) shifted that file's later rows by one line. This Plan cites the file without a line number, so only the `agent_14` procedure document's `:179` citation changed; no other citation moved.
- **Related target files**: `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_validators.py`, `scripts/db/config.py`, `scripts/agent/startup_validation.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_startup_memory_failures.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `tests/agent/test_config_effective_snapshot.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/db/test_db_config.py`, `tests/agent/services/test_config_reload_classification.py`, `registry/manifests/config_ownership.yaml`, `registry/manifests/agent_api.yaml`, `tests/agent/shared/test_startup_validation_pipeline.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_startup_validation.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Background (`config/agent.toml:129-148` Memory section) | `config/agent.toml` | 1, 4 | AC-001 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes and Background (`scripts/agent/config_dataclasses.py:222-247` `MemoryConfig`) | `scripts/agent/config_dataclasses.py` | 1 | AC-001 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Background (`scripts/agent/config_section_builders.py:266-278, 315-322`) | `scripts/agent/config_section_builders.py` | 1 | AC-002 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Background (`scripts/agent/services/config_validators.py:286-293, 316-322`) | `scripts/agent/services/config_validators.py` | 1 | AC-002 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Acceptance Criteria (registry entry, reload class) | `scripts/agent/services/config_field_registry.py` | 1 | AC-002 | `tests/agent/services/test_config_reload_classification.py` | Explicit in issue |
| REQ-003 | Unresolved Questions (maintainer decision 2026-12-09) and Background (`scripts/db/config.py:36-48, 208-238`) | `scripts/db/config.py` | 1 | AC-003 | `tests/db/test_db_config.py` | Explicit in issue |
| REQ-004 | Required Changes and Background (`scripts/agent/startup_validation.py:214`) | `scripts/agent/startup_validation.py` | 2 | AC-004 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-001 | Testing Expectations and Background (`tests/agent/test_config_dataclasses.py:485-488, 499-515`) | `tests/agent/test_config_dataclasses.py` | 3 | AC-001 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-006 | Testing Expectations | `tests/agent/test_config_dataclasses.py` | 3 | AC-006 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-006 | Testing Expectations and Background (`tests/agent/test_config_builders.py:234-246, 300-301`) | `tests/agent/test_config_builders.py` | 3 | AC-006 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-005 | Required Changes, Testing Expectations, and Background (`tests/agent/test_startup_memory_failures.py:57, 55-58, 83-88, 102, 115`) | `tests/agent/test_startup_memory_failures.py` | 3 | AC-005 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-008 | Required Changes and Background (`tests/agent/test_startup_memory_failures.py:97-99`) | `tests/agent/test_startup_memory_failures.py` | 3 | AC-008 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:196-213, 50-63`) | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_08_03_configuration-tools-memory.md:72`) | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52, 60`) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (ADR-015 INV-01 generated row, `docs/23_agent/agent_14_reference-api-subpackages-generated.md:123, 157`) | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-007 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-007 | Documentation Impact and Background (`docs/21_rag/rag_05_01-configuration-reference.md:55`) | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Unresolved Questions (decision record) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4 | AC-007 | `tools/check_docs_structure.py` | Explicit in issue |
| REQ-002 | Amendment 2026-12-10: Record the new registry entry in the differing-field and absent-field sets so the registry-versus-agent.toml comparison stays exact | tests/agent/test_config_effective_snapshot.py | Phase 3 | AC-002 | tests/agent/test_config_effective_snapshot.py | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-10: Add the key to the Memory classification set and to the startup-only applied-ignored pair, because the field-registry enumeration pins fail once the entry exists | tests/agent/services/test_config_reload.py | Phase 3 | AC-002 | tests/agent/services/test_config_reload.py | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-10: Add the key to the startup-only row group so the registry-coverage pin stays satisfied | tests/agent/services/test_config_reload_parity.py | Phase 3 | AC-002 | tests/agent/services/test_config_reload_parity.py | Confirmed by repository evidence |
| REQ-003 | Amendment 2026-12-10: Add the pin that build_db_config() populates the new dimension field from get_embedding_dims() | tests/db/test_db_config.py | Phase 3 | AC-003 | tests/db/test_db_config.py | Confirmed by repository evidence |
| REQ-002 | Amendment 2026-12-10: Add the pin that the new registry entry carries a validator and is classified startup-only | tests/agent/services/test_config_reload_classification.py | Phase 3 | AC-002 | tests/agent/services/test_config_reload_classification.py | Confirmed by repository evidence |
| REQ-007 | Amendment 2026-12-10: Regenerate the configuration-ownership manifest: its source is the field-registry module the new entry joins | registry/manifests/config_ownership.yaml | Phase 4 | AC-007 | N/A: generated by tools/generate_reference_table.py --manifests | Confirmed by repository evidence |
| REQ-007 | Amendment 2026-12-10: Regenerate the manifest the generated API row is produced from; the new public validator symbol appears in it | registry/manifests/agent_api.yaml | Phase 4 | AC-007 | N/A: generated by tools/generate_reference_table.py --manifests | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-10: Empirical probe: with the startup-stage dimension check in place, this module's two production-scenario pins raise because their ctx MagicMocks leave cfg.memory.memory_embed_dim and cfg.db.embedding_dims as unconfigured MagicMock attributes, so the comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run: 4 pins failed in this module, among them TestFaltyOwnConfigFileScenario::test_truthy_own_config_file_does_not_produce_fatal and TestUnknownTopLevelKeyScenario::test_unknown_top_level_key_produces_error_in_production; the same shape is carried by the mock_ctx and mock_ctx_production fixtures and the _instance() helper). | tests/agent/shared/test_startup_validation_pipeline.py | Phase 3 | AC-004 | scripts/agent/startup_validation.py | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-10: Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today. | tests/agent/test_startup.py | Phase 3 | AC-004 | scripts/agent/startup_validation.py | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-10: Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today. | tests/agent/test_startup_severity_classification.py | Phase 3 | AC-004 | scripts/agent/startup_validation.py | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-10: Empirical probe: this module drives check_services() with a ctx MagicMock whose cfg.memory.memory_embed_dim and cfg.db.embedding_dims are unconfigured MagicMock attributes, so the new dimension comparison records a spurious FATAL and startup aborts at scripts/agent/startup.py:213 (probe run with the configuration layer and the check applied: 4 pins failed in this module; 13 in tests/agent/test_startup_severity_classification.py; 17 in tests/agent/test_startup_validation.py). Required change: configure the two dimensions to equal values in the module's ctx factory so the new check records OK and the existing severity pins keep asserting what they assert today. | tests/agent/test_startup_validation.py | Phase 3 | AC-004 | scripts/agent/startup_validation.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-145958 -->
