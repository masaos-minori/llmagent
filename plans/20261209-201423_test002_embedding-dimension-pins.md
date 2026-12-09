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
- `memory_embed_dim` exists in no source, config, or documentation file of the current repository. It was removed by commit `72939b553`, recorded in `plans/done/20260804-110548_plan.md:69`; `scripts/agent/memory/store.py:29` keeps only an optional `embed_dim` parameter with no consumer. The maintainer's decision of 2026-12-09 re-introduces the key with a new purpose, startup validation, and supersedes the historical record for the key name only.
- `memory_embed_dim` is not in `_REMOVED_KEY_REPLACEMENTS` in `scripts/agent/production_config_validator.py`, so no pin rejects it by name, and it is not in `tests/tools/test_removed_memory_surface_scan.py`'s retired-name list, so re-introducing it does not conflict with that scan (checked in Step 3).
- The pins read the dimension pair through the module helper: `ctx.cfg.memory.memory_embed_dim` (`tests/agent/test_startup_memory_failures.py:57`) and the value the helper supplies for the DB side (`:68-70`, `:75`). The mismatch pin asserts a raised exception plus a `FATAL` outcome for source `embedding_dimensions` (`:110-112`); the match pin asserts no exception and an `OK` outcome (`:123-125`). `StartupCheckStatus` has `OK`, `WARNING`, `FATAL`, `SKIPPED` (`scripts/agent/shared/health_models.py:77`) (Evidence: `Explicit in code`, Confidence High).
- The raised exception the mismatch pin observes comes from the existing abort-on-FATAL path, `scripts/agent/startup.py:211` (`_finish_validation_stage` raises `RuntimeError` when the pipeline has a FATAL), which is already exercised by `tests/agent/test_startup_memory_failures.py:169` (checked in Step 3).
- `check_services()` has no `embedding_dimensions` source today (`scripts/agent/startup_validation.py:214`), and `DbConfig` has no dimension field (`scripts/db/config.py:36`); the DB-side dimension is the code constant `get_embedding_dims()` (`scripts/db/store_protocols.py:24,27` = 1024), which eight modules read and which the configuration reference documents as not a config key (`docs/21_rag/rag_05_01-configuration-reference.md:55`, `docs/23_agent/agent_08_03_configuration-tools-memory.md:72`) (Evidence: `Explicit in code`, Confidence High).
- `tests/agent` is a taxonomy-classified area, and `scripts/agent/` plus `config/agent.toml` are the generated-reference domain (ADR-015 INV-01), so the generated reference document `docs/23_agent/agent_14_reference-api-subpackages-generated.md` gains the row for the new validator (Evidence: `Explicit in code`, Confidence High).
- The class docstring cites `docs/23_agent/agent_10_01_...startup-and-health.md` with an ellipsis, which does not resolve to a file (`tests/agent/test_startup_memory_failures.py:131-133`) (Evidence: `Explicit in code`, Confidence High).
- This finding is `F-002` of `docs/test_audit_report.md`, Task `T-002`.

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

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `config/agent.toml` | Modify | Add `memory_embed_dim` to the Memory section. | `REQ-001` | `config/agent.toml:128-145` (Memory section, sibling `memory_*` keys) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Add the `MemoryConfig` field and its positive-integer validation. | `REQ-001` | `scripts/agent/config_dataclasses.py:225-247` (`MemoryConfig`), `:449` (`db: DbConfig`) | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Read the key in the Memory section builder, matching the sibling `memory_embed_*` reads. | `REQ-002` | `scripts/agent/config_section_builders.py:268-274, 318-321` | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Add `validate_memory_embed_dim` with the strict-int style of `validate_memory_fts_limit`. | `REQ-002` | `scripts/agent/services/config_validators.py:286-290, 582-584` | `tests/agent/test_config_dataclasses.py` (validator boundary pins, e.g. `:671, 704`) | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the key with its validator and the not-hot-reloadable classification. | `REQ-002` | `scripts/agent/services/config_field_registry.py:298-310` (Memory entries) | `tests/agent/services/test_config_reload_classification.py` | Verified |
| `scripts/db/config.py` | Modify | Add the `DbConfig` dimension field and populate it from `get_embedding_dims()` in `build_db_config()`. | `REQ-003` | `scripts/db/config.py:36-45` (fields), `:208-238` (`build_db_config`), `scripts/db/store_protocols.py:24,27` (constant) | `tests/db/test_db_config.py` | Verified |
| `scripts/agent/startup_validation.py` | Modify | Add the dimension check in `check_services()`: `FATAL` on mismatch, `OK` on match, for source `embedding_dimensions`. | `REQ-004` | `scripts/agent/startup_validation.py:214-238` (`check_services`), `scripts/agent/shared/health_models.py:77` (`StartupCheckStatus`) | `tests/agent/test_startup_memory_failures.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | Pins for the new field's default and for the validator accepting the documented type and rejecting the wrong type. | `REQ-001`, `REQ-006` | `tests/agent/test_config_dataclasses.py:486-487, 504-515, 671, 704` | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify | Add the key to the Memory fixture and pin that the builder reads it. | `REQ-006` | `tests/agent/test_config_builders.py:234-246` (`_MEMORY_DEFAULTS`), `:304-305` (override pin style) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_startup_memory_failures.py` | Modify | Un-skip the two pins, supply the DB-side dimension through the fixture instead of patching `db.config.build_db_config`, add the pipeline pin, and fix the citation. | `REQ-005`, `REQ-008` | `tests/agent/test_startup_memory_failures.py:57, 68-70, 75, 102, 115, 131-133` | `tests/agent/test_startup_memory_failures.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Add the Memory key-table row with its reload class. | `REQ-007` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md:196-205` (Memory key table), `:55-62` (hot-reloadable list) | N/A: docs gate `tools/check_docs_consistency.py` (`configkey`), not a test module | Verified |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | Modify | Limit the "not a config key" statement to the RAG side and state the Memory key. | `REQ-007` | `docs/23_agent/agent_08_03_configuration-tools-memory.md:72` | N/A: docs gate `tools/check_docs_consistency.py` (`configkey`), not a test module | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Name `embedding_dimensions` in the runtime-stage enumeration; the existing claim at line 52 stays unchanged. | `REQ-007` | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52` (claim), `:63` (stage enumeration) | N/A: docs gate `tools/check_docs_consistency.py`, not a test module | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the row for `validate_memory_embed_dim` in the generated block. | `REQ-007` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md:123, 157` (validator rows), `registry/manifests/agent_api.yaml` | N/A: generated-block gate `tools/generate_reference_table.py --check` (ADR-015 INV-01), not a test module | Verified |
| `docs/21_rag/rag_05_01-configuration-reference.md` | Modify | Limit the statement that the dimension is not a config key to the RAG side. | `REQ-007` | `docs/21_rag/rag_05_01-configuration-reference.md:55` | N/A: docs gate `tools/check_docs_consistency.py`, not a test module | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Part 1 gains the `document-code-mismatch` entry (Area Agent) with the implementation as the Recommended Action. | `REQ-007` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 entry format (`:137-151` shape) | N/A: docs gate `tools/check_docs_structure.py`, not a test module | Verified |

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
| `scripts/agent/startup.py` | The abort-on-FATAL path that produces the exception the mismatch pin asserts (`scripts/agent/startup.py:187-190, 211`). | `REQ-004`, `REQ-005` |
| `scripts/agent/production_config_validator.py` | Confirms `memory_embed_dim` is not a rejected removed key (`_REMOVED_KEY_REPLACEMENTS`, `:32` known-keys set covers new `MemoryConfig` fields automatically). | `REQ-001` |
| `tests/agent/_config_test_defaults.py` | The shared memory fixture mirrors `config/agent.toml`; read to confirm no pin compares it key-by-key against the file, so no modification is required. | `REQ-006` |
| `registry/manifests/agent_api.yaml` | The manifest the generated row for the new validator is produced from. | `REQ-007` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | The invariant record that `check_adr_invariant_matrix.py` compares against; confirms this module's requirement is not cited there. | `REQ-007` |

## Acceptance Criteria
- AC-001 (REQ-001): `config/agent.toml` and `MemoryConfig` both carry the key, the field validates as a positive integer, and `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py -q` passes.
- AC-002 (REQ-002): the builder reads the key, the registry entry exists with its validator and the not-hot-reloadable classification, and the classification pins pass.
- AC-003 (REQ-003): `build_db_config()` returns a `DbConfig` whose dimension equals `get_embedding_dims()`, and `uv run pytest tests/db/test_db_config.py -q` passes.
- AC-004 (REQ-004): the dimension check records `FATAL` for a mismatched pair and `OK` for a matched pair under source `embedding_dimensions`, with the severity unchanged.
- AC-005 (REQ-005): `uv run pytest tests/agent/test_startup_memory_failures.py -q` reports no skipped pin, the two pins pass, the pipeline pin passes, and the rest of the module passes unchanged.
- AC-006 (REQ-006): the new configuration pins pass in `tests/agent/test_config_dataclasses.py` and `tests/agent/test_config_builders.py`.
- AC-007 (REQ-007): the governance entry exists with the decision recorded, the four documentation records agree, and `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py`, and `uv run python tools/check_docs_structure.py` report nothing; `uv run python tools/check_config_comment_length.py` passes for `config/agent.toml`.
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
- `check_services()` does not raise on its own; the exception the mismatch pin asserts comes from the existing abort-on-FATAL path in `scripts/agent/startup.py:211`, which is already exercised by a passing pin in the same module.
- The check reads only `cfg.memory.memory_embed_dim` and the typed `DbConfig` dimension, so no pin depends on a mocked attribute's truthiness and no pin reads the real `config/agent.toml`.
- The new key is not hot-reloadable: a dimension change requires re-indexing existing vectors, and the check runs at startup.
- The DB-side dimension stays the code constant; the configuration key documents the Memory side's expected dimension, and the two records must not be read as one source.
- `tests/agent/_config_test_defaults.py` needs no row: no pin compares its memory mirror key-by-key against `config/agent.toml` (checked in Step 3).
- Module size: `scripts/agent/services/config_validators.py` is 27011 B against the 32768 B gate, and no target file is in `tools/check_module_size_baseline.txt`, so the added code must stay under the gate (checked at execution).
- Overlap judgment: `tests/agent/test_startup_memory_failures.py` is not targeted by any open Plan or Issue; the procedures that referenced it are archived under `implementations/done/`.
- Path B classification: 16 target rows, a runtime-facing startup behavior and a configuration contract change, so Path A's three-file bound does not apply.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False) |
|---|---|---|---|---|
| UNK-01 | Whether the two pins were written as skipped coverage on purpose, as the reason string suggests, or as pins expected to run once the feature landed. | No recorded decision in `rules/`, `docs/`, or a Plan; the reason string is the only record. | Historical intent only; the implementation decision makes the pins run either way, so the work is unaffected. | False |
| UNK-02 | Whether the documented stage rule in `agent_10_01` ("A check that reads only configuration belongs to the config-only stage") needs an exception clause, because the dimension check reads configuration but must run in the runtime stage, where the pins call it. | No recorded decision; the pins call `startup._check_services()`, so placement there is forced by the existing pins. | The maintainer confirms the wording when the stage enumeration is written; the implementation shape does not change either way. | False |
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

## Design
- Path B: 16 target rows, a runtime-facing startup check, and a configuration contract change.
- Architecture (Step 3): `lint-imports` reports 10 contracts kept at `20261209-201423`. Adding
  `scripts/db/config.py` → `scripts/db/store_protocols.py` is a same-layer edge inside `db`
  (`store_protocols.py` imports `db.models` and `shared.vector_validation`; `db.models` imports
  nothing internal), so no cycle and no contract change. `scripts/agent/startup_validation.py`
  already imports `db.models`; reading `ctx.cfg.db` needs no new import, which is why the
  decision to read the typed `DbConfig` keeps the module's stated boundary that it validates no
  configuration of another module.
- Dependency graphing (Step 3): `get_embedding_dims()` has eight readers (`scripts/rag/llm_client.py`,
  `scripts/rag/ingestion/embedding.py`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_health_probe.py`,
  `scripts/db/create_schema.py`, `scripts/db/rag_consistency.py`, `scripts/db/rag_consistency_queries.py`,
  `scripts/db/store_impl.py`, `scripts/db/session_consistency.py`); none is modified, because the RAG side keeps
  the constant. `MemoryConfig` has no consumer that enumerates its fields, so a new field with a
  positive-integer default adds no caller. The files that require changes are the 16 rows above.
- Historical analysis (Step 3): the key was removed by commit `72939b553`, recorded in
  `plans/done/20260804-110548_plan.md:69`; the re-introduction is a deliberate reversal of that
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
- Predictable fallout check (checked in Step 3): tool inventory — no tool added or removed, so
  `tools/TOOL_DESCRIPTIONS.md` needs no row; generated blocks — `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
  gains the validator row via `tools/generate_reference_table.py`, and the generated block in
  `agent_08_01` (removed-key migration) is unaffected because `memory_embed_dim` is not in
  `_REMOVED_KEY_REPLACEMENTS`; pinned counts — no pin asserts the number of Memory fields or the
  length of the fixture dicts, so adding the key breaks nothing; retired-name scan —
  `tests/tools/test_removed_memory_surface_scan.py` does not list `memory_embed_dim`; module size —
  all target files are under the 32768 B gate.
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
2. **Phase 2: Startup dimension check**
   - [ ] Add the comparison helper and call it from `check_services()`, recording `FATAL` on mismatch and `OK` on match under source `embedding_dimensions` (`REQ-004`; `scripts/agent/startup_validation.py`).
3. **Phase 3: Pins**
   - [ ] Field default and validator boundary pins (`REQ-001`, `REQ-006`; `tests/agent/test_config_dataclasses.py`).
   - [ ] Builder read pin (`REQ-006`; `tests/agent/test_config_builders.py`).
   - [ ] Un-skip the two pins, supply the DB-side dimension through the fixture, add the pipeline pin, and fix the citation (`REQ-005`, `REQ-008`; `tests/agent/test_startup_memory_failures.py`).
4. **Phase 4: Documentation and verification**
   - [ ] Memory key-table row and reload class (`REQ-007`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Limit the "not a config key" statement to the RAG side and state the Memory key (`REQ-007`; `docs/23_agent/agent_08_03_configuration-tools-memory.md`).
   - [ ] Name `embedding_dimensions` in the runtime-stage enumeration (`REQ-007`; `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`).
   - [ ] Regenerate the generated block for the new validator row (`REQ-007`; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
   - [ ] Limit the configuration-reference statement to the RAG side (`REQ-007`; `docs/21_rag/rag_05_01-configuration-reference.md`).
   - [ ] Add the governance entry with the decision (`REQ-007`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Run the module, the docs gates, and `uv run python tools/run_validation_gates.py` after `git add -N` for any new file; deploy step: `config/agent.toml` and `scripts/` are rsynced, so the deployed copy is refreshed from the repository (`REQ-007`; `config/agent.toml`).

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
| `tests/agent/test_startup_memory_failures.py` | Unit | `uv run pytest tests/agent/test_startup_memory_failures.py -q` | All pins pass, including the new pipeline pin |
| Documentation rows | Documentation gates | `uv run python tools/generate_reference_table.py --check`, `uv run python tools/check_docs_consistency.py`, `uv run python tools/check_docs_structure.py`, `uv run python tools/detect_stale_references.py` | Pass, no findings |
| Changed files | Gates | `git add -N` for new files, then `uv run python tools/run_validation_gates.py`; `uv run lint-imports` | Pass, contracts kept |
| Whole suite | Regression | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan" -q`, then `uv run coverage xml` and `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Pass; diff coverage at or above 90% |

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
| 1 | Configuration layer (`config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/db/config.py`) | Pending | — | — | |
| 2 | Startup dimension check (`scripts/agent/startup_validation.py`) | Pending | — | — | |
| 3 | Pins (`tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_startup_memory_failures.py`) | Pending | — | — | |
| 4 | Documentation and verification (rows 11-16) | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261209-201423
- **Evidence revision**: `7b09b5caf838ea6662fb4d5c819b449eead34f7b` — HEAD at which the evidence was
  verified. `tools/check_evidence_freshness.py record` refused because the source Issue is uncommitted,
  so the value is HEAD recorded directly (fallback per `rules/ai-execution.md` Repository Tool Usage
  item 9).
- **Related target files**: `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/services/config_validators.py`, `scripts/db/config.py`, `scripts/agent/startup_validation.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_startup_memory_failures.py`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/21_rag/rag_05_01-configuration-reference.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes and Background (`config/agent.toml:128-145` Memory section) | `config/agent.toml` | 1, 4 | AC-001 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes and Background (`scripts/agent/config_dataclasses.py:225-247` `MemoryConfig`) | `scripts/agent/config_dataclasses.py` | 1 | AC-001 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Background (`scripts/agent/config_section_builders.py:268-274, 318-321`) | `scripts/agent/config_section_builders.py` | 1 | AC-002 | `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Background (`scripts/agent/services/config_validators.py:286-290, 582-584`) | `scripts/agent/services/config_validators.py` | 1 | AC-002 | `tests/agent/test_config_dataclasses.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes and Acceptance Criteria (registry entry, reload class) | `scripts/agent/services/config_field_registry.py` | 1 | AC-002 | `tests/agent/services/test_config_reload_classification.py` | Explicit in issue |
| REQ-003 | Unresolved Questions (maintainer decision 2026-12-09) and Background (`scripts/db/config.py:36-45, 208-238`) | `scripts/db/config.py` | 1 | AC-003 | `tests/db/test_db_config.py` | Explicit in issue |
| REQ-004 | Required Changes and Background (`scripts/agent/startup_validation.py:214`) | `scripts/agent/startup_validation.py` | 2 | AC-004 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-001 | Testing Expectations and Background (`tests/agent/test_config_dataclasses.py:486-487, 504-515, 671, 704`) | `tests/agent/test_config_dataclasses.py` | 3 | AC-001 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-006 | Testing Expectations | `tests/agent/test_config_dataclasses.py` | 3 | AC-006 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-006 | Testing Expectations and Background (`tests/agent/test_config_builders.py:234-246, 304-305`) | `tests/agent/test_config_builders.py` | 3 | AC-006 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-005 | Required Changes, Testing Expectations, and Background (`tests/agent/test_startup_memory_failures.py:57, 68-70, 75, 102, 115`) | `tests/agent/test_startup_memory_failures.py` | 3 | AC-005 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-008 | Required Changes and Background (`tests/agent/test_startup_memory_failures.py:131-133`) | `tests/agent/test_startup_memory_failures.py` | 3 | AC-008 | `tests/agent/test_startup_memory_failures.py` | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md:196-205, 55-62`) | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_08_03_configuration-tools-memory.md:72`) | `docs/23_agent/agent_08_03_configuration-tools-memory.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52, 63`) | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Background (ADR-015 INV-01 generated row, `docs/23_agent/agent_14_reference-api-subpackages-generated.md:123, 157`) | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 4 | AC-007 | `uv run python tools/generate_reference_table.py --check` | Derived from confirmed evidence |
| REQ-007 | Documentation Impact and Background (`docs/21_rag/rag_05_01-configuration-reference.md:55`) | `docs/21_rag/rag_05_01-configuration-reference.md` | 4 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Documentation Impact and Unresolved Questions (decision record) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 4 | AC-007 | `tools/check_docs_structure.py` | Explicit in issue |
