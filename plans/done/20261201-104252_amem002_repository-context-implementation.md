# Plan: Implement Repository Context end to end

## Goal
- Implement the non-persistent Repository Context path — typed configuration, path- and content-
  validated loading, in-memory section selection, isolated prompt framing, `/reload` integration, and
  aggregate diagnostics — so that repository-backed knowledge has a safe replacement for the legacy
  Memory path that amem008 removes.

## Priority
High

## Scope
- **In-Scope**:
  - Immutable configuration models for the Repository Context section and its source list, with
    limit validation performed before any file is read.
  - A loader package under `scripts/agent/repository_context/`: path confinement, file-type and
    encoding checks, secret rejection, per-file and aggregate limits, candidate-snapshot validation,
    and atomic swap.
  - In-memory section selection and prompt framing: heading/paragraph splitting, BM25 ranking,
    authority preference, budget limiting, fixed reference boundaries, escaping.
  - `/reload` integration for the section, and aggregate-state reporting through `/stats`,
    `/context`, and `/debug verbose`.
- **Out-of-Scope**:
  - Episodic Memory.
  - Final-payload budgeting.
  - Removal of legacy Memory code, keys, routes, tests, or documents.
  - Any `docs/*.md` change (owned by the docs-manifests-sync issue, amem009).
  - Persistence: no SQLite, JSONL, FTS, or vector index for Repository Context.
- **Dependencies**: N/A: no ordering dependency for this Plan. The amem001 Plan is closed, so its CLI and
  diagnostics inventory is reference evidence only and no execution row of it is pending; this Plan blocks
  the amem007 and amem008 issues, and amem009 is a downstream consumer of its documentation output, not a
  prerequisite.

## Background
Source: bundle item H-02. Re-verified against HEAD `4ad0f45` at the evidence revision recorded in
Traceability (Steps 2 and 3):

- `Explicit in code`: no Repository Context code exists. `RepositoryContextConfig` has exactly one
  match in the repository, the issue file itself; `scripts/agent/repository_context/` does not exist.
- `Explicit in code`: every integration point the issue names exists: `scripts/agent/config_dataclasses.py`,
  `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_reload.py`,
  `scripts/agent/scripts/agent/context.py` (see the corrected path `scripts/agent/context.py`),
  `scripts/agent/commands/cmd_context.py`, `scripts/agent/commands/cmd_debug.py`,
  `scripts/agent/commands/cmd_config_stats.py`, `config/agent.toml`.
- Correction (Step 2): `tests/agent/config/` does not exist; the configuration tests live at
  `tests/agent/test_config_dataclasses.py` and `tests/agent/services/`. The Plan names those paths.
- Correction (Step 2): `scripts/agent/services/config_field_registry.py` is a modification target the
  issue does not name. The typed-config convention requires a registry entry for every new key
  (`scripts/agent/services/config_outcome_classification.py` reads `CONFIG_FIELD_REGISTRY`, and
  `tests/agent/services/test_config_reload.py` asserts classification through it), so a new
  `repository_context` section cannot be reload-classified without registry rows.
- Correction (Step 3): the typed-config convention reads each section through a builder in
  `scripts/agent/config_section_builders.py` (`_build_memory_config` at `scripts/agent/config_section_builders.py:191`)
  and assembles it in `scripts/agent/config_builders.py` (`_assemble_agent_config` at `:158`,
  `_PAYLOAD_SECTIONS` at `:61`, `agent_config_payload` at `:238`), which the issue does not name. Without a
  builder and a payload entry the section cannot reach `AgentConfig` or the reload candidate, so both files
  are target rows and `tests/agent/test_config_builders.py` is their test row.
- Correction (Step 2): `scripts/agent/services/context_view.py` is a modification target. `/context`
  builds its state through `collect_context_state` (`scripts/agent/services/context_view.py:155`) and
  prints `_format_memory_status` (`scripts/agent/services/context_view.py:130`); the Repository Context
  state line for `/context` belongs to that file, not to `cmd_context.py` alone.
- `Confirmed by repository evidence`: the approved architecture is ADR-008 Decision Detail 24 —
  Repository Context is read-only context from explicitly configured repository files, is never
  persisted, and is isolated reference data that is never executable instructions; a snapshot containing
  secret material is rejected fail-closed.
- `Confirmed by repository evidence`: the approved selection approach is in-memory BM25
  (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422`), and the atomic candidate-snapshot
  reload behavior, including the Repository Context reload step, is stated in
  `docs/23_agent/agent_11_01_memory-overview-and-modes.md:45` and
  `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:60-70`.
- Resolved by owner decision on 2026-12-01 (see Unknowns `UNK-01` `UNK-02` `UNK-03`): the approved
  authority value set, the approved BM25 parameters, and the section-merge rule were undefined in the
  repository at plan time and were answered by adopting the proposed resolutions.
- Resolved during Step 2/3: the approved secret-pattern set is the existing `SECRET_PATTERNS` in
  `scripts/agent/secrets_masker.py` (`:17-47`), whose categories cover the issue's list — private keys,
  known credential formats, authorization headers, password or token assignments. The loader detects
  through `detects_secrets()` rather than a new pattern set.

- Corrections (Step 3a adversarial verification, 2026-12-01, no `docs/` or `scripts/` change):
  - `Freeze status` read "all 22 rows" while the table and Traceability list 25 frozen rows, 27 with the
    amendment rows.
  - `SECRET_PATTERNS` is `scripts/agent/secrets_masker.py:17-47`, not `:17-48` (the list closes at line 47).
  - `scripts/agent/services/context_view.py`: `_format_memory_status` is at `:130`, `collect_context_state`
    is at `:155`; the earlier citation gave both as `:130`.
  - Rows 7 and 8 named `tests/agent/repository_context/test_models.py`, which is neither a target row nor a
    file in the Tests section; corrected to `tests/agent/repository_context/test_loader.py`, the row that
    asserts the dataclass immutability and authority constraints through the loader path.
  - UNK-01 named `scripts/agent/constants.py` as the place the authority set is defined, but that file is a
    leaf module holding only the default tables and is not a target row; the set is defined once in row 2,
    the validator that enforces it.
  - Rows 26 and 27 were added by the 2026-12-01 amendment (`tools/amend_plan.py`, class scope and fallout)
    because REQ-003 turn injection has no caller in the current source; `handle_memory_injection` at
    `scripts/agent/conversation_state_manager.py:133` is the only turn-injection path.
  - Rows 28 and 29 were added by the 2026-12-01 amendment (class scope). Row 2 previously credited
    unknown-key rejection to `scripts/agent/services/config_validators.py`; the accepted-key set is derived
    from an explicit sub-config class list in `scripts/agent/production_config_validator.py`
    (`_get_valid_production_keys` at `:146`, the class list at `:170-179`), which the Plan had no row for,
    so the new section's keys would be rejected as unknown keys by `build_agent_config()`
    (`scripts/agent/config_builders.py:146`); row 2's reason now names only the rules it owns.
  - Rows 30 and 31 were added by the 2026-12-01 amendment (class scope, owner decision). Row 14 builds the
    aggregate string but `/context` prints only `ContextStateView` fields, and neither
    `scripts/agent/services/models.py` (`ContextStateView` at `:180`) nor
    `scripts/agent/commands/cmd_context.py` (`:93`) was a target row, so the line had no carrier and no
    printer.

## Problem
Without Repository Context the repository-backed knowledge has no replacement for legacy Memory. A
partial implementation is unsafe: configuration without path security allows repository escape, loading
without atomic replacement mixes snapshots, selection without framing elevates repository text into
instructions, and reload without diagnostics hides the active state. These properties are
interdependent, so they are one unit.

## Reason for Change
The legacy Memory removal (the amem008 issue) is gated on this replacement. The security properties —
path confinement, secret rejection, atomic snapshot, instruction isolation — cannot be delivered
safely in separate issues because each depends on the others being present in the same snapshot model.

## Implementation Intent
Load only explicitly configured UTF-8 `.md` and `.txt` files inside the repository root, validate the
whole source set as a unit, reject an unsafe candidate snapshot as a unit, keep the previous snapshot on
failure, and inject only relevant sections as isolated reference data for the current turn. Nothing is
persisted. Design decisions for the new package boundary, the snapshot contract, the selection contract,
and the framing contract are recorded in Design; the open design choices are recorded as Unknowns and
must be answered by the owner before the implementation phase.

## Requirements
- `REQ-001`: Configuration models. Immutable `RepositoryContextConfig` and `RepositoryContextSourceConfig`
  dataclasses; enable flag, sources, file-count and character limits, reload behavior; per-source path,
  required flag, authority, and maximum characters; authority restricted to the approved set; relative
  paths only; duplicate paths and unknown keys rejected; limits validated before any file is read.
- `REQ-002`: Loader. Resolve the repository root and each source; reject absolute paths, root escape,
  root-external symlinks, special files, and unsupported types; enforce per-file and aggregate limits;
  reject UTF-8 decode errors; a missing required source is fatal, a missing optional source a warning;
  reject the whole candidate snapshot when any source contains secret material detected through the
  existing pattern set; never log a secret value; store path, authority, content hash, and immutable
  content; swap only after every source passes; keep the old snapshot for an in-progress turn.
- `REQ-003`: Selection and injection. Split Markdown by heading and text by paragraph, keeping path,
  heading, and authority; in-memory selector only, using the approved BM25 parameters (`k1 = 1.2`,
  `b = 0.75`); prefer `canonical` over `observed` without treating either as System or Developer
  instructions; no adjacent-section merge in the first implementation per the owner decision of 2026-12-01;
  limit by the final token budget, filled in rank order; frame as reference data with fixed boundaries;
  escape role-like headings, control characters, role tags, and Markdown fences; never persist injected
  content in conversation history.
- `REQ-004`: Reload and diagnostics. Extend `/reload` to detect section and source changes and reject
  the whole reload on any invalid source; report source count and aggregate size through `/stats`; add
  token usage to `/context`; add candidate count, selected count, and exclusion reasons to `/debug verbose`;
  expose no content, secrets, or unsafe paths in any of them.
- `REQ-005`: Test coverage for every REQ-001 to REQ-004 behavior named in the issue's Testing
  Expectations, in the test paths that actually exist.

## Implementation Target Files
**Freeze status**: Frozen — all 25 rows `Verified` at freeze; the four rows added by the 2026-12-01
amendments are `Verified`, for 31 rows. The blocking Unknowns were answered by the owner on
2026-12-01 by approving the proposed resolutions in `issues/20261201-104252_unknowns.md`: `UNK-01` approves
the authority set `{canonical, observed}` with default `observed`, `UNK-02` approves the SQLite FTS5 BM25
constants `k1 = 1.2` and `b = 0.75` with no top-k or minimum-score configuration value, and `UNK-03`
approves no section merge in the first implementation. Rows are ordered by implementation sequence and
`Implementation steps` cites them in that 1-indexed order.
Amended 2026-12-01 (scope): added scripts/agent/conversation_state_manager.py — REQ-003 injection has no caller in the current source; handle_memory_injection is the only turn-injection path, so selection cannot reach the turn payload without a row here
Amended 2026-12-01 (fallout): added tests/agent/test_conversation_state_manager.py — New file; REQ-005 requires the caller row's injection behavior to be asserted in the test path that mirrors its source path
Amended 2026-12-01 (scope): added scripts/agent/production_config_validator.py — REQ-001 accepted-key set: the valid production keys are derived from an explicit dataclass list, so the new section's keys are rejected as unknown keys unless the new model is registered here; build_agent_config always runs this validation, so config/agent.toml cannot gain the keys without this row
Amended 2026-12-01 (scope): added tests/agent/test_production_config_validator.py — REQ-005 requires the accepted-key set change to be asserted in the test that covers this module; this row is the companion of scripts/agent/production_config_validator.py — exactly one other row names it in Related Tests, it needs no design decision of its own, and it is listed after that target in Related target files
Amended 2026-12-01 (scope): added scripts/agent/services/models.py — REQ-004 /context state is a dataclass field read by the command handler; the aggregate line has no field to carry it, and models.py was not a target row
Amended 2026-12-01 (scope): added scripts/agent/commands/cmd_context.py — REQ-004 /context output is written by the command handler from ContextStateView fields; without a print here the new aggregate field is never displayed

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify: add `RepositoryContextConfig` and `RepositoryContextSourceConfig` | REQ-001 models are attached to `AgentConfig` through the existing dataclass convention | REQ-001 | File exists (16846 B, under the 24576 B gate); `MemoryConfig` at `scripts/agent/config_dataclasses.py:211` is the sibling model pattern (checked in Step 3) | `tests/agent/test_config_dataclasses.py`, `tests/integration/test_standard_config_integration.py` | Verified — authority set `{canonical, observed}` approved by the owner answer of 2026-12-01 (UNK-01) |
| `scripts/agent/services/config_validators.py` | Modify: add validators for the new keys and the authority restriction | REQ-001 validation runs through the typed-validator module before loading; the authority restriction, duplicate paths, and absolute paths are rejected here, while unknown-key rejection belongs to row 28 | REQ-001 | File exists (17006 B); `validate_memory_retention_days` at `scripts/agent/services/config_validators.py:274` is the sibling validator pattern (checked in Step 3) | `tests/agent/test_config_dataclasses.py`, `tests/agent/services/test_typed_validators.py` | Verified — the approved authority set is `{canonical, observed}` per the owner answer of 2026-12-01 (UNK-01) |
| `scripts/agent/services/config_field_registry.py` | Modify: add registry entries for the new keys | A new key is not hot-reload-classified without a `CONFIG_FIELD_REGISTRY` entry; the issue's reload-behavior field depends on it | REQ-001, REQ-004 | File exists (317 lines); `scripts/agent/services/config_outcome_classification.py` reads the registry and `tests/agent/services/test_config_reload.py:1010` asserts classification per section (checked in Step 3) | `tests/agent/services/test_config_reload_classification.py`, `tests/agent/services/test_config_reload_parity.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify: add `_build_repository_context_config` for the new keys | Each configuration section is read by a builder in this module; a new section has no builder, so its keys cannot reach the typed model | REQ-001 | File exists (12323 B); the module docstring lists the sections it owns and `_build_memory_config` at `scripts/agent/config_section_builders.py:191` is the sibling pattern (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/config_builders.py` | Modify: assemble the Repository Context section in `_assemble_agent_config` and add its key to `_PAYLOAD_SECTIONS` | The reload candidate is built by `build_agent_config`; without assembly and payload rendering a `repository_context` change is invisible to `/reload` | REQ-001, REQ-004 | File exists (9999 B); `_PAYLOAD_SECTIONS` at `scripts/agent/config_builders.py:61`, `_assemble_agent_config` at `:158`, `agent_config_payload` at `:238` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `config/agent.toml` | Modify: add the `repository_context` section keys | The typed-config convention requires the section the models read to exist in the Agent process settings file | REQ-001 | File exists; the Memory section at `config/agent.toml:85-101` is the current pattern for a typed section (checked in Step 3) | `tests/integration/test_standard_config_integration.py` | Verified |
| `scripts/agent/repository_context/models.py` | Create (new): immutable snapshot and source-entry dataclasses | The snapshot contract is the boundary shared by loader, selector, framing, and diagnostics | REQ-002, REQ-003 | New path: `scripts/agent/repository_context/` does not exist (checked in Step 2); the naming follows the package pattern of `scripts/agent/services/` | `tests/agent/repository_context/test_loader.py` | Verified — corrected 2026-12-01: no `test_models.py` row exists; the dataclass immutability and authority constraints are asserted through the loader path, where a candidate is built and swapped |
| `scripts/agent/repository_context/__init__.py` | Create (new): package public API only | The package boundary is a design decision; consumers import the package, not internal modules | REQ-002, REQ-003 | New path (checked in Step 2); the import-layer contract in `skills/DESIGN.md` requires a one-way direction from `agent` to `shared` (checked in Step 3) | `tests/agent/repository_context/test_loader.py` | Verified — corrected 2026-12-01: no `test_models.py` row exists; the public-API import boundary is asserted in the loader test module |
| `scripts/agent/repository_context/loader.py` | Create (new): path resolution, file-type and encoding checks, limits, secret rejection, candidate validation, atomic swap | REQ-002 is the loader's responsibility and has no existing owner | REQ-002 | New path (checked in Step 2); `scripts/agent/secrets_masker.py:58` `detects_secrets()` is the existing detection contract reused here (checked in Step 3) | `tests/agent/repository_context/test_loader.py` | Verified |
| `scripts/agent/context.py` | Modify: hold the active snapshot and expose its aggregate state | REQ-002 and REQ-003 need an active-snapshot owner that a turn reads without mutating, and an in-progress turn keeps the snapshot active at the time it started | REQ-002, REQ-003 | File exists (19767 B); `AppServices` at `scripts/agent/context.py:338` is the service holder, and 15 `scripts/` files import `AgentContext` (checked in Step 3) | `tests/agent/test_context.py`, `tests/agent/test_context_append_message.py` | Verified |
| `scripts/agent/repository_context/selector.py` | Create (new): in-memory BM25 selection, authority preference, budget limiting (no merge in the first implementation), token budget | REQ-003 selection is in-memory only and has no existing owner | REQ-003 | New path (checked in Step 2); the in-memory BM25 approach is `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422`; the parameters are the owner-approved FTS5 constants `k1 = 1.2` and `b = 0.75` (2026-12-01; see Unknowns `UNK-02`) | `tests/agent/repository_context/test_selector.py` | Verified — the selector contract is the owner-approved parameters and the no-merge rule (UNK-02, UNK-03, 2026-12-01) |
| `scripts/agent/repository_context/framing.py` | Create (new): reference framing with fixed boundaries and escaping | REQ-003 instruction isolation must be owned by one module so no consumer can inject repository text as instructions | REQ-003 | New path (checked in Step 2); `scripts/agent/message_schema.py` `ROLE_KEY_WHITELIST` and `TRUSTED_SOURCES` are the existing role-isolation boundary imported through `scripts/agent/context.py` (checked in Step 3) | `tests/agent/repository_context/test_framing.py` | Verified |
| `scripts/agent/services/config_reload.py` | Modify: add the Repository Context step to the commit order | The candidate-snapshot model requires a reload step that rejects the whole reload on any invalid source | REQ-004 | File exists (16631 B); the fixed commit order is documented at `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:65`; `memory` is already a reloadable section path at `scripts/agent/services/config_reload.py:105` (checked in Step 3) | `tests/agent/services/test_config_reload_transaction.py`, `tests/agent/services/test_config_pending_state.py` | Verified |
| `scripts/agent/services/context_view.py` | Modify: add the Repository Context aggregate state for `/context` | `/context` state is built here, not in the command handler; the existing memory status line shows the pattern | REQ-004 | File exists; `_format_memory_status` at `scripts/agent/services/context_view.py:130` and `collect_context_state` at `:155` (corrected 2026-12-01) | `tests/agent/commands/test_cmd_context_refactor.py` | Verified |
| `scripts/agent/commands/cmd_config_stats.py` | Modify: report source count and aggregate size | REQ-004 aggregate diagnostics owner for `/stats` | REQ-004 | File exists (6484 B); `_cmd_stats` at `scripts/agent/commands/cmd_config_stats.py:106`; it already reads memory counters at `:92-96` and `:130-136`, so the Repository Context line is added beside them (checked in Step 3) | `tests/agent/commands/test_cmd_config_char.py` | Verified |
| `scripts/agent/commands/cmd_debug.py` | Modify: add candidate count, selected count, and exclusion reasons to verbose output | REQ-004 verbose diagnostics owner; no Repository Context reference exists in the file today | REQ-004 | File exists (2071 B); `_cmd_debug` at `scripts/agent/commands/cmd_debug.py:35`; no Memory reference found (checked in Step 3) | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify: add the new-model cases | REQ-001 configuration parsing and unknown-key rejection are asserted here | REQ-001, REQ-005 | File exists; it already references `config_validators` (checked in Step 3) | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/services/test_typed_validators.py` | Modify: add validator cases for the new keys and the authority restriction | REQ-001 validator behavior is asserted here | REQ-001, REQ-005 | File exists (checked in Step 3) | `tests/agent/services/test_typed_validators.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify: add the new-section builder and payload-rendering cases | REQ-001 keys must reach the typed model through the section builder, and REQ-004 requires the reload candidate to render the section | REQ-001, REQ-004, REQ-005 | File exists; it asserts per-section builder output (`tests/agent/test_config_builders.py:88`, `:125`) and covers `agent/config_section_builders.py` (checked in Step 3) | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/services/test_config_reload.py` | Modify: add the section-classification case for the new keys | REQ-004 reload behavior is asserted through the registry classification test | REQ-004, REQ-005 | File exists; asserts `CONFIG_FIELD_REGISTRY` classification per section (`:1010-1094`) (checked in Step 3) | `tests/agent/services/test_config_reload.py` | Verified |
| `tests/agent/repository_context/test_loader.py` | Create (new): root escape, symlink, special file, encoding, limits, secret rejection, atomic swap, rollback | REQ-002 security and atomicity acceptance criteria need a dedicated test module | REQ-002, REQ-005 | New path; `tests/` mirrors `scripts/` per `skills/python-test-and-fix/workflow.md` Test structure (checked in Step 3) | `tests/agent/repository_context/test_loader.py` | Verified |
| `tests/agent/repository_context/test_selector.py` | Create (new): BM25 ranking, authority preference, merge rule, budget limits | REQ-003 selection acceptance criteria need a dedicated test module | REQ-003, REQ-005 | New path (checked in Step 3) | `tests/agent/repository_context/test_selector.py` | Verified |
| `tests/agent/repository_context/test_framing.py` | Create (new): prompt-boundary and instruction isolation | REQ-003 framing acceptance criteria need a dedicated test module | REQ-003, REQ-005 | New path (checked in Step 3); `tests/agent/test_secrets_masker.py` is the existing security-test pattern | `tests/agent/repository_context/test_framing.py` | Verified |
| `tests/agent/commands/test_cmd_debug.py` | Modify: add the verbose Repository Context counters | REQ-004 verbose output is asserted here | REQ-004, REQ-005 | File exists (checked in Step 3) | `tests/agent/commands/test_cmd_debug.py` | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify: add the Repository Context state line | REQ-004 `/context` output is asserted here | REQ-004, REQ-005 | File exists; classified by amem001 as a command-handler test that already reads the context view (checked in Step 3) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify: call the package public API for the active turn and append the framed reference block through the existing injection path | REQ-003 injection has no caller in the current source; handle_memory_injection is the only turn-injection path, so selection cannot reach the turn payload without a row here | REQ-003 / N/A: none cites REQ-003 | handle_memory_injection at scripts/agent/conversation_state_manager.py:133, called from scripts/agent/workflow_engine_adapter.py:338; the existing message_schema.py:18-21 memory_injection source and the _memory_injected ephemeral key are reused, so message_schema.py is not modified; `tests/agent/test_memory_injection_recovery.py` already exercises this path and must keep passing | `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_memory_injection_recovery.py` | Verified |
| `tests/agent/test_conversation_state_manager.py` | New file: Create (new): active-turn injection and history non-accumulation assertions for the caller row | New file; REQ-005 requires the caller row's injection behavior to be asserted in the test path that mirrors its source path | REQ-005 / N/A: none cites REQ-005 | New file; tests/ mirrors scripts/ per skills/python-test-and-fix/workflow.md Test structure; the containing directory tests/agent/ exists (checked 2026-12-01) | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/production_config_validator.py` | Modify: add RepositoryContextConfig to the sub-config class list that derives the accepted production key set | REQ-001 accepted-key set: the valid production keys are derived from an explicit dataclass list, so the new section's keys are rejected as unknown keys unless the new model is registered here; build_agent_config always runs this validation, so config/agent.toml cannot gain the keys without this row | REQ-001 / N/A: none cites REQ-001 | _get_valid_production_keys at scripts/agent/production_config_validator.py:146 and its explicit class list at :170-179; build_agent_config calls _run_production_validation (scripts/agent/config_builders.py:146); the file is 16435 B, under the module-size gate (checked 2026-12-01) | `tests/agent/test_production_config_validator.py` | Verified |
| `tests/agent/test_production_config_validator.py` | Modify: add the accepted-key case for the new section keys | REQ-005 requires the accepted-key set change to be asserted in the test that covers this module; this row is the companion of scripts/agent/production_config_validator.py — exactly one other row names it in Related Tests, it needs no design decision of its own, and it is listed after that target in Related target files | REQ-005 / N/A: none cites REQ-005 | File exists (25414 B, 616 lines); TestProductionConfigValidatorUnknownTopLevelKeys at tests/agent/test_production_config_validator.py:198 asserts the accepted-key set by name; tests/agent/test_config_builders.py:410 asserts the same rejection through build_agent_config (checked 2026-12-01) | `tests/agent/test_production_config_validator.py` | Verified |
| `scripts/agent/services/models.py` | Modify: add the Repository Context aggregate field to ContextStateView | REQ-004 /context state is a dataclass field read by the command handler; the aggregate line has no field to carry it, and models.py was not a target row | REQ-004 / N/A: none cites REQ-004 | ContextStateView at scripts/agent/services/models.py:180 is a frozen dataclass built by collect_context_state at scripts/agent/services/context_view.py:155; cmd_context.py:93 prints state.mem_status, so a new defaulted field is the only way the aggregate state reaches /context (checked 2026-12-01) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/commands/cmd_context.py` | Modify: print the Repository Context aggregate line from the context state view | REQ-004 /context output is written by the command handler from ContextStateView fields; without a print here the new aggregate field is never displayed | REQ-004 / N/A: none cites REQ-004 | cmd_context.py:93 prints state.mem_status through write_kv; tests/agent/commands/test_agent_cmd_context.py:673 asserts collect_context_state returns ContextStateView (checked 2026-12-01) | `tests/agent/commands/test_agent_cmd_context.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Decision Detail 24 and `:422` own the persistence boundary, the source-of-truth rule, the fail-closed secret rejection, and the in-memory BM25 delegation | REQ-001, REQ-002, REQ-003 |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | The Repository Context section (`:40-47`) owns the non-persistence rule, the atomic reload rule, active-turn injection, and states that authority values and configuration keys are undefined | REQ-001, REQ-003, REQ-004 |
| `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` | The fixed commit order and the Repository Context reload step (`:60-70`) define how a failed candidate is refused | REQ-004 |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | File ownership and the hot-reloadable scope definition (`CONFIG_FIELD_REGISTRY` entries with `hot_reloadable=True`) gate the reload-behavior field | REQ-001, REQ-004 |
| `scripts/agent/secrets_masker.py` | `SECRET_PATTERNS` (`:17-47`) and `detects_secrets()` (`:58`) are the reused detection contract; no new pattern set is created | REQ-002 |
| `scripts/agent/message_schema.py` | `ROLE_KEY_WHITELIST` and `TRUSTED_SOURCES` are the role-isolation boundary the framing module must not cross | REQ-003 |
| `scripts/agent/factory.py` | Service construction and dependency injection pattern for the new package owner | REQ-002, REQ-003 |
| `tests/agent/test_secrets_masker.py` | Existing security-test pattern for no-secret-in-log assertions | REQ-002, REQ-005 |
| `tests/agent/_config_test_defaults.py` | Shared test defaults for configuration tests in the new test modules | REQ-001, REQ-005 |
| `skills/DESIGN.md` | Import layer contract, No secrets in output, and the Change-impact table applied by this Plan | REQ-002, REQ-003, REQ-004 |
| `rules/coding.md` | Typed-validation convention the configuration rows follow | REQ-001 |
| `plans/done/20261201-092430_amem001_memory-impact-cutover-map.md` | The closed CLI and diagnostics inventory this Plan consumes: `/stats`, `/context`, `/debug verbose`, and `/reload` owners, and the fact that `/stats` already reads memory counters | REQ-004 |

## Acceptance Criteria
- `REQ-001`: An unsafe configuration is rejected before any file is read; an unknown key, an absolute
  path, a duplicate path, and an authority value outside the approved set each fail validation; every new
  key has a registry entry.
- `REQ-002`: Unsafe sources never reach the LLM payload. A root-escape path, a root-external symlink, a
  special file, an unsupported type, a UTF-8 error, an over-limit file or aggregate, and any source with
  detected secret material each reject the whole candidate snapshot; the live snapshot is unchanged after
  a failed reload; no log or diagnostic line contains a secret value; an in-progress turn keeps using the
  snapshot it started with.
- `REQ-003`: Only relevant sections are injected, and Repository Context does not accumulate in
  conversation history. Authority preference changes ranking but never the role of the message; a
  role-like heading, a control character, a role tag, and a Markdown fence are escaped; injected content
  is framed as reference data inside fixed boundaries.
- `REQ-004`: Operators can inspect safe aggregate state through `/stats`, `/context`, and `/debug verbose`
  without `/memory`. Each reports aggregate counts and sizes only; none reports content, secrets, or an
  unsafe path.
- `REQ-005`: Every behavior named in the Testing section has a test, and the validation sequence in
  `rules/toolchain.md` passes.

## Tests
- `REQ-001`: configuration parsing, unknown keys, duplicate paths, absolute paths, authority restriction —
  `tests/agent/test_config_dataclasses.py`, `tests/agent/services/test_typed_validators.py`.
- `REQ-002`: root escape, symlink, special file, encoding, per-file and aggregate limits, secret detection,
  no-secret-in-log, required and optional sources, atomic reload success and rollback, snapshot stability
  for an in-progress turn — `tests/agent/repository_context/test_loader.py`.
- `REQ-003`: BM25 ranking, authority preference, no-merge rule (UNK-03), budget limits, prompt boundary,
  instruction isolation, no accumulation in history — `tests/agent/repository_context/test_selector.py`,
  `tests/agent/repository_context/test_framing.py`, `tests/agent/test_conversation_state_manager.py`
  (row 27, amendment 2026-12-01).
- `REQ-004`: `/reload` rejection of a whole invalid source set, `/stats`, `/context`,
  `/debug verbose` aggregate reporting — `tests/agent/services/test_config_reload.py`,
  `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_cmd_context.py`.
- Validation sequence: `rules/toolchain.md` steps 1 to 9, with the diff-cover baseline recorded in
  Validation plan.

## Documentation Impact
No `docs/*.md` change is required by this Plan. The design intent, security boundaries, reload failure
behavior, and configuration ownership are documented by the docs-manifests-sync issue (amem009), which is
open in `issues/`. The document that names this package is the one `docs/00_index.md`'s Document References
by Task table and `routing.md` map for a new module; the mapping does not exist yet — amem001 recorded the
same gap (`UNK-04` there). The generated-reference domain also has no manifest for the new package, so
`tools/generate_reference_table.py --check` needs a manifest row when amem009 adds the mapping.

## Assumptions
- The authority values `canonical` and `observed` were examples at plan time and are now the approved set
  per the owner decision of 2026-12-01 (`UNK-01`), with per-source default `observed`; the validator
  rejects any value outside the set.
- The secret-pattern set is the existing `SECRET_PATTERNS`; the issue's list describes its categories
  rather than requesting a new set. If the owner wants a Repository Context specific set, that is a plan
  amendment.
- The configuration key names proposed in Design are approved as proposed by the owner decision of
  2026-12-01 (`UNK-06`); the plan defines them because `agent_11_01:47` states the keys are undefined and
  amem001 recorded that amem002's plan owns that definition. No BM25 parameter keys are defined: the
  approved parameters are constants, not configuration values.
- No persisted schema is touched: this Plan creates no table, no FTS index, no vector index, and no
  migration, so `rules/persisted-schema-change.md` does not apply.
- Each new package file stays under the 24576 B module-size gate; the existing targets are 16846, 17006,
  9491, 12323, 9999, 19767, 7027, 6484, and 2071 B with headroom, so no baseline entry is added or
  regressed.
- No dependency upgrade is planned, so the `pip-audit` findings recorded in Validation plan are
  informational for this Plan.
- amem009 is a downstream consumer of this Plan's output, not a prerequisite: this Plan claims no `docs/`
  row and no `routing.md` row, so `tools/compute_plan_dependency_order.py` reports it as ready and the
  documentation and manifest rows for the new package are recorded only in Documentation Impact.
- The turn injection through row 26 reuses the existing `memory_injection` trusted source and the
  `_memory_injected` ephemeral key (`scripts/agent/message_schema.py:18-21`); no new source is registered,
  so `scripts/agent/message_schema.py` stays a reference file and gets no target row (owner decision of
  2026-12-01, Step 3a G4). If a Repository Context specific source is later required, that is a plan
  amendment.
- The active snapshot is populated on first use by row 26; the package is not constructed in
  `scripts/agent/factory.py` or the `startup_*` modules, so `AppServices` gains an additive optional
  snapshot reference and no constructor change, which keeps Decision D1's no-signature-change rule
  (owner decision of 2026-12-01, Step 3a). `scripts/agent/factory.py` remains a reference file.
- The approved authority set is defined once as a module-level constant in row 2
  `scripts/agent/services/config_validators.py`, not in `scripts/agent/constants.py`, which holds only the
  default tables and is not a target row (owner decision of 2026-12-01, Step 3a G2).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The approved authority value set. `agent_11_01:47` states the values are undefined and names `canonical` and `observed` only as examples | No approval record in `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` or `docs/23_agent/` defines the set | Resolved by owner decision on 2026-12-01: the set is `{canonical, observed}`, enforced as a literal-set membership check per the `validate_tool_policy_mode` convention (`scripts/agent/services/config_validators.py:199`), the set defined once as a module-level constant in row 2, per-source default `observed`, and an unapproved value rejected at validation time. Owner decision of 2026-12-01: the set lives in the validator that enforces it, not in `scripts/agent/constants.py`, which holds only the default tables and is not a target row | True |
| UNK-02 | The approved BM25 parameters (k1, b, top-k, and the minimum-score threshold) | ADR-008 delegates the parameters to `agent_11_01`, but `agent_11_01` and `agent_11_02` state only the engine and the RRF merge, with no parameter values; `docs/23_agent/agent_08_02_configuration-llm-rag.md:45` excludes search-stage parameters from Agent configuration | Resolved by owner decision on 2026-12-01: `k1 = 1.2` and `b = 0.75`, the SQLite FTS5 hard-coded ranking constants, are the approved values so in-memory selection matches the required persistent FTS index; no top-k value (selection fills the per-turn token budget in rank order) and minimum-score `0`; no BM25 configuration keys | True |
| UNK-03 | The section-merge rule ("when appropriate") | No repository definition of an adjacency or merge rule for Repository Context sections; the only documented merge is the RRF rank merge for Episodic search (`agent_11_02:84`) | Resolved by owner decision on 2026-12-01: no merge in the first implementation; each selected section is framed individually. A merge rule may be added later as a separate decision | False |
| UNK-04 | Whether the approved secret-pattern set is the existing `SECRET_PATTERNS` or a Repository Context specific set | None — the existing set's categories cover the issue's list (`scripts/agent/secrets_masker.py:17-47`) | Resolved by repository evidence for this Plan: reuse `detects_secrets()`. Recorded as an assumption; only an owner statement of a different set would change it | False |
| UNK-05 | Reload-behavior options beyond the atomic candidate-snapshot model | None — resolved: `agent_11_01:45` and `agent_07_06:60-70` define candidate validation, whole-reload rejection, active-snapshot retention, and application to subsequent turns only | Resolved by repository evidence; the reload step follows that documented model | False |
| UNK-06 | The proposed configuration key names and whether they are approved | None at plan time — `agent_11_01:47` states the keys are undefined; amem001 `UNK-04` assigns the definition to this Plan | Owner approval of the names proposed in Design; the plan proposes them and does not present them as approved values | False |

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/config_dataclasses.py` | Modify | Medium | 13 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium | 6 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_builders.py` | Modify | Medium | 7 | High (94% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Medium | 20 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `scripts/agent/repository_context/models.py` | Create | Medium | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/repository_context/__init__.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/repository_context/loader.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | High | 10 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/repository_context/selector.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/repository_context/framing.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/services/config_reload.py` | Modify | Medium | 4 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/services/context_view.py` | Modify | Medium | 2 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_config_stats.py` | Modify | Low | 1 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_debug.py` | Modify | Low | 1 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_typed_validators.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Medium | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/repository_context/test_loader.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/repository_context/test_selector.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/repository_context/test_framing.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_debug.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | Medium — one caller (`scripts/agent/workflow_engine_adapter.py:338`) and the existing injection tests `tests/agent/test_memory_injection_recovery.py` reach `handle_memory_injection` (checked 2026-12-01) | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Create | Low (new test module) | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/agent/production_config_validator.py` | Modify | Not assessed (amendment 2026-12-01) | N/A | N/A | Not assessed (amendment 2026-12-01) |
| `tests/agent/test_production_config_validator.py` | Modify | Not assessed (amendment 2026-12-01) | N/A | N/A | Not assessed (amendment 2026-12-01) |
| `scripts/agent/services/models.py` | Modify | Medium — `ContextStateView` is read by 43 `scripts/` and 28 `tests/` files; the change is one defaulted field (checked 2026-12-01) | 8 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_context.py` | Modify | Low — the handler is reached through the command registry and asserted by `tests/agent/commands/test_agent_cmd_context.py` | 2 | High (100% single author) | not applicable (rsynced) |

## Design

### Module boundary (Decision D1)
- **Package path**: `scripts/agent/repository_context/`.
- **Responsibility**: owns the Repository Context snapshot — loading, validation, selection, and framing.
  No other module reads repository files for context.
- **Public API**: the frozen snapshot object with immutable section entries (path, heading, authority,
  content, content hash), a selection function returning framed reference blocks, and aggregate counters
  for diagnostics. Consumers import the package's public API only.
- **Dependency direction**: the package imports `shared` and `agent` model modules; `agent` services and
  command handlers import the package. Nothing in the package imports `agent.commands`, so no cycle is
  introduced. `lint-imports` reports 9 contracts kept, 0 broken at the evidence revision, and the package
  is inside the `agent` root package, so no new contract is needed; `scripts/agent/repository_context/`
  must not import `mcp_servers` (`agent-no-mdq`).
- **Alternatives considered**: placing the loader in `scripts/agent/services/`. Rejected because the
  services layer owns configuration and lifecycle, not content selection, and the issue names a new
  package; also rejected because the secret-rejection and framing rules are content rules that would
  scatter across services.
- **Compatibility impact**: `AgentContext` gains one held snapshot reference, exposed through an additive
  read-only accessor rather than a changed constructor signature (`scripts/agent/context.py` is imported by
  15 `scripts/` files). The only existing behavior that changes is the active turn payload, where row 26
  appends the framed reference block; no other caller changes behavior.
- **Reversibility**: the whole package is additive; reverting the phase removes the package and the
  accessor.

### Configuration contract (Decision D2)
Proposed section in `config/agent.toml` and the matching dataclasses, approved by the owner decision of
2026-12-01 (UNK-06). No concrete values are recorded here beyond the key names, per `skills/DESIGN.md` Docs
content policy the values belong in the configuration reference:

- `repository_context_enabled` — enable flag.
- `repository_context_sources` — the source list, each entry with `path`, `required`, `authority`,
  `max_chars`.
- `repository_context_max_files` — file-count limit.
- `repository_context_max_total_chars` — aggregate character limit.
- `repository_context_reload_behavior` — reload behavior; the only approved behavior is the atomic
  candidate-snapshot model documented at `agent_11_01:45`, so the key is a single-value setting retained
  for the issue's field, and the authority field is restricted to the approved set `{canonical, observed}`
  per the owner decision of 2026-12-01 (UNK-01), with per-source default `observed`.

Alternatives considered: one flat key per source. Rejected because duplicate-path and unknown-key
rejection require a structured source list, and the typed-validation convention in `rules/coding.md`
validates structured entries through `scripts/agent/services/config_validators.py`.

Compatibility impact: new keys require `CONFIG_FIELD_REGISTRY` entries before `/reload` can classify
them; `tests/agent/services/test_config_reload.py:1010-1094` asserts classification per section, so the
new section must be added to that test's expected set. No existing key is renamed or retired by this Plan;
retired Memory keys stay out of scope until amem008.

### Snapshot contract (Decision D3)
- A candidate snapshot is built off to the side, validated as a unit, and swapped only when every source
  passes; a failed candidate never reaches the active state (the documented reload model).
- The active snapshot is immutable after swap. An in-progress turn holds the snapshot reference it
  started with, so a swap during a turn does not change that turn's injected content.
- Validation order is fixed: configuration validation, then path resolution, then file-type and encoding,
  then limits, then secret detection. A failure at any stage rejects the whole candidate; the first stage
  that fails names the source, not its content, so a secret value is never reported.
- Data ownership: the snapshot owns content and hashes; no repository file is mutated; nothing is written
  to SQLite, JSONL, FTS, or a vector index.
- Initial state: the snapshot is empty until the first turn builds it through row 26, so no startup wiring is
  added and `scripts/agent/factory.py` and the `startup_*` modules stay reference files (owner decision of
  2026-12-01, Step 3a).

Alternatives considered: per-source partial activation. Rejected by the issue's constraint and ADR-008's
fail-closed rule.

### Selection and framing contract (Decision D4)
- Selection is in-memory only, ranking candidate sections with the approved BM25 approach. Parameters are
  the owner-approved SQLite FTS5 hard-coded constants `k1 = 1.2` and `b = 0.75` (2026-12-01), so
  in-memory ranking matches the required persistent FTS index; selection fills the per-turn token budget
  in rank order (no top-k value) with minimum-score `0`, and no BM25 parameters become configuration keys
  per `docs/23_agent/agent_08_02_configuration-llm-rag.md:45`. The contract (rank, authority preference,
  budget) is implemented with the approved values; no merge is applied in the first implementation per the
  owner decision of 2026-12-01 (UNK-03).
- Authority preference orders equal-scoring candidates without changing the message role. Repository text
  is always reference data, never a System or Developer instruction.
- Framing writes fixed boundaries around each injected section and escapes role-like headings, control
  characters, role tags, and Markdown fences before the payload is built. The escape step is a boundary,
  not a filter applied after framing.
- Injected content is not appended to conversation history.
- The caller row (26) appends the block through the existing `memory_injection` path, reusing that trusted
  source and the `_memory_injected` ephemeral key (`scripts/agent/message_schema.py:18-21`); no new source
  is registered, so `scripts/agent/message_schema.py` is not modified (owner decision of 2026-12-01, Step 3a).

### Predictable fallout check (Step 3)
- Module size gate: 24576 B per `scripts/` file, baseline-gated. Every existing target is below the gate
  with headroom; new package files must stay below it. No baseline change is planned.
- Pinned counts: no test pins a count on `CONFIG_FIELD_REGISTRY` length; the registry tests assert
  membership and per-section classification (`tests/agent/services/test_config_reload.py:1010-1094`), so
  adding entries does not break an assertion, but the section-expectation test must be extended for the
  new section.
- Skill size: no covered instruction file gains text from this Plan.
- Tool inventory: no `tools/*.py` is added or removed.
- Generated blocks: the new package has no contract manifest row yet; `tools/generate_reference_table.py
  --check` will require the manifest row that amem009 adds. Recorded in Documentation Impact.
- Consumers of the changed shared symbols: `AgentConfig` is referenced by 30 `tests/` files and 14
  `scripts/` files. The change is additive (one new optional section), so no existing consumer changes,
  but the blast radius is recorded in Risks.

### Dependency graphing (Step 3, Path B)
Concrete list of files that require changes: the 31 `Implementation Target Files` rows, including the
2026-12-01 amendment rows 26 to 31. The call
direction is: `config/agent.toml` → `scripts/agent/config_section_builders.py` (key reading) →
`scripts/agent/config_builders.py` (assembly and reload payload) →
`scripts/agent/config_dataclasses.py` (models) → `scripts/agent/services/config_validators.py`
(per-field validation) → `scripts/agent/services/config_field_registry.py` (classification) →
`scripts/agent/services/config_reload.py` (commit step) → `scripts/agent/repository_context/loader.py`
(candidate build) → `scripts/agent/context.py` (active snapshot) →
`scripts/agent/repository_context/selector.py` and `scripts/agent/repository_context/framing.py`
(turn payload) → `scripts/agent/services/context_view.py`, `scripts/agent/commands/cmd_config_stats.py`,
`scripts/agent/commands/cmd_debug.py`, `scripts/agent/commands/cmd_context.py` (diagnostics output).
`scripts/agent/repository_context/models.py` is the
shared data type at the center of that chain, and `scripts/agent/services/models.py` is the state-view data
class that carries the `/context` aggregate field from row 14 to the print in `cmd_context.py`. `lint-imports` reports 9 contracts kept, 0 broken at the
evidence revision, so no new contract is required; the new package sits inside the `agent` root package and
must not import `mcp_servers` (`agent-no-mdq`).

### Consumer scan (Step 3, Path B)
`uv run python tools/scan_change_consumers.py --seed AgentConfig` and `--seed CONFIG_FIELD_REGISTRY` at the
evidence revision; candidates classified as required by `rules/toolchain.md`:

- Target rows: the configuration and reload test files that assert the section set or its classification —
  `tests/agent/test_config_dataclasses.py` (row 17), `tests/agent/services/test_typed_validators.py`
  (row 18), `tests/agent/test_config_builders.py` (row 19), `tests/agent/services/test_config_reload.py`
  (row 20).
- Reference rows: `scripts/agent/services/config_field_registry.py` reads the registry through
  `validate_section_fields` (`scripts/agent/services/config_field_registry.py:302`) and
  `scripts/agent/services/config_outcome_classification.py`, which are not modified here;
  `scripts/agent/factory.py` is the service-construction pattern; `tests/agent/_config_test_defaults.py`
  is the mirrored-defaults pattern and becomes a modification target only if the new section requires a
  value a fixture must supply.
- Not affected: the remaining test files that reference `AgentConfig` build it through the shared fixture
  defaults and assert tool policy, audit, safety-tier, or formatter behavior rather than the configuration
  section set, so an added optional section does not change their assertions. This is a read-through
  judgment, not a per-file verification.
- Documentation candidates (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/00_index.md`) are reference rows;
  the index and manifest rows for the new package are amem009's.

### Historical analysis (Step 3, Path B)
`Churn (30d)` and `Bus Factor` are filled per row by `tools/fill_affected_areas.py` and recorded in the
Affected areas table. Measured churn on the existing modification rows is highest on `config/agent.toml`
(20 commits), `scripts/agent/config_dataclasses.py` (13), `scripts/agent/context.py` (10), and
`scripts/agent/services/config_field_registry.py` (9); every existing row is `High` bus factor (one author
above 70 percent), so none has a second reviewer. The new package and test files have no history
(`N/A (new)`).

### Operational dependency inspection (Step 3, Path B)
No MCP server, database file, or persisted schema is touched, so no lock check applies. `pip-audit` was
run at the evidence revision and reported existing findings unrelated to this Plan (`wcmatch 8.5.2`,
`werkzeug 3.1.8`); no dependency upgrade is planned, so they are informational. No listening-socket check
is needed because no port or process ownership changes.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order.

1. **Phase 1: Configuration models, validators, registry, builders, and keys (rows 1 to 6, plus amendment rows 28 and 29)**
   - [ ] Add `RepositoryContextConfig` and `RepositoryContextSourceConfig` (REQ-001; row 1
     `scripts/agent/config_dataclasses.py`) — authority field restricted to the approved set
     `{canonical, observed}`, default `observed` (owner decision of 2026-12-01).
   - [ ] Add validators for the new keys, unknown-key, duplicate-path, absolute-path, and authority
     rejection (REQ-001; row 2 `scripts/agent/services/config_validators.py`).
   - [ ] Add `CONFIG_FIELD_REGISTRY` entries for the new keys (REQ-001, REQ-004; row 3
     `scripts/agent/services/config_field_registry.py`).
   - [ ] Add the section builder for the new keys (REQ-001; row 4
     `scripts/agent/config_section_builders.py`).
   - [ ] Assemble the section and render it in the reload payload (REQ-001, REQ-004; row 5
     `scripts/agent/config_builders.py`).
   - [ ] Add the section keys to the configuration file (REQ-001; row 6 `config/agent.toml`).
   - [ ] Modify: add RepositoryContextConfig to the sub-config class list that derives the accepted production key set (REQ-001; `scripts/agent/production_config_validator.py`) — amendment 2026-12-01
   - [ ] Modify: add the accepted-key case for the new section keys (REQ-005; `tests/agent/test_production_config_validator.py`) — amendment 2026-12-01
2. **Phase 2: Snapshot package and active snapshot (rows 7 to 10)**
   - [ ] Create the snapshot and source-entry dataclasses (REQ-002, REQ-003; row 7
     `scripts/agent/repository_context/models.py`) — authority field restricted to the approved set
     `{canonical, observed}` (owner decision of 2026-12-01).
   - [ ] Create the package public API (REQ-002, REQ-003; row 8
     `scripts/agent/repository_context/__init__.py`).
   - [ ] Implement path resolution, file-type and encoding checks, limits, secret rejection through
     `detects_secrets()`, candidate validation, and atomic swap (REQ-002; row 9
     `scripts/agent/repository_context/loader.py`).
   - [ ] Hold the active snapshot and expose aggregate state through a read-only accessor (REQ-002,
     REQ-003; row 10 `scripts/agent/context.py`).
3. **Phase 3: Selection and framing (rows 11 to 12, plus amendment row 26)**
   - [ ] Implement in-memory BM25 selection with the approved constants `k1 = 1.2` and `b = 0.75`,
     authority preference, budget filling in rank order, and no merge in the first implementation (REQ-003;
     row 11 `scripts/agent/repository_context/selector.py`; values approved by the owner decision of
     2026-12-01).
   - [ ] Implement reference framing with fixed boundaries and escaping (REQ-003; row 12
     `scripts/agent/repository_context/framing.py`).
   - [ ] Modify: call the package public API for the active turn and append the framed reference block through the existing `memory_injection` path (REQ-003; row 26 `scripts/agent/conversation_state_manager.py`) — amendment 2026-12-01. First use builds the initial snapshot here; no factory or startup-module change.
4. **Phase 4: Reload integration and diagnostics (rows 13 to 16, plus amendment rows 30 and 31)**
   - [ ] Add the Repository Context step to the reload commit order with whole-reload rejection (REQ-004;
     row 13 `scripts/agent/services/config_reload.py`).
   - [ ] Add the aggregate state line for `/context` (REQ-004; row 14
     `scripts/agent/services/context_view.py`).
   - [ ] Add source count and aggregate size to `/stats` (REQ-004; row 15
     `scripts/agent/commands/cmd_config_stats.py`).
   - [ ] Add candidate count, selected count, and exclusion reasons to `/debug verbose` (REQ-004; row 16
     `scripts/agent/commands/cmd_debug.py`).
   - [ ] Modify: add the Repository Context aggregate field to ContextStateView (REQ-004; `scripts/agent/services/models.py`) — amendment 2026-12-01
   - [ ] Modify: print the Repository Context aggregate line from the context state view (REQ-004; `scripts/agent/commands/cmd_context.py`) — amendment 2026-12-01
5. **Phase 5: Tests (rows 17 to 25, plus amendment row 27)**
   - [ ] Configuration parsing and unknown-key tests (REQ-001, REQ-005; row 17
     `tests/agent/test_config_dataclasses.py`).
   - [ ] Validator tests for the new keys and the authority restriction (REQ-001, REQ-005; row 18
     `tests/agent/services/test_typed_validators.py`).
   - [ ] Section-builder and payload-rendering tests (REQ-001, REQ-004, REQ-005; row 19
     `tests/agent/test_config_builders.py`).
   - [ ] Section-classification test for the new keys (REQ-004, REQ-005; row 20
     `tests/agent/services/test_config_reload.py`).
   - [ ] Loader security, atomicity, and rollback tests (REQ-002, REQ-005; row 21
     `tests/agent/repository_context/test_loader.py`).
   - [ ] Selection tests (REQ-003, REQ-005; row 22 `tests/agent/repository_context/test_selector.py`).
   - [ ] Framing tests (REQ-003, REQ-005; row 23 `tests/agent/repository_context/test_framing.py`).
   - [ ] Verbose Repository Context counters (REQ-004, REQ-005; row 24
     `tests/agent/commands/test_cmd_debug.py`).
   - [ ] The `/context` state line (REQ-004, REQ-005; row 25
     `tests/agent/commands/test_agent_cmd_context.py`).
   - [ ] Create (new): active-turn injection and history non-accumulation assertions for row 26 (REQ-003, REQ-005; row 27 `tests/agent/test_conversation_state_manager.py`) — amendment 2026-12-01
6. **Phase 6: Deployment and verification**
   - [ ] Hand off to `skills/deploy/SKILL.md` for the `scripts/` and `config/` sync of the files in rows 1
     to 16 and row 26. Prerequisite: the change is committed and pushed first, and deploying is the user's decision
     (approval gate). (REQ-001 to REQ-004; rows 1 to 16 and row 26.)

### Release units
N/A: no release unit — each phase passes validation alone; Phase 1 does not depend on Phase 2 or later.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py` | Unit + integration config test | `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/services/test_typed_validators.py tests/integration/test_standard_config_integration.py -v` | New models validate; unknown key, duplicate path, absolute path, and unapproved authority are rejected before loading |
| `scripts/agent/services/config_field_registry.py` | Unit classification test | `uv run pytest tests/agent/services/test_config_reload_classification.py tests/agent/services/test_config_reload_parity.py -v` | New keys are classified and the new section is listed in the expected set |
| `scripts/agent/repository_context/loader.py` | Unit, with a fixture root under the test isolation root | `uv run pytest tests/agent/repository_context/test_loader.py -v` | Escape, symlink, special-file, encoding, limit, and secret cases reject the whole candidate; live snapshot unchanged after a failed reload |
| `scripts/agent/repository_context/selector.py` | Unit | `uv run pytest tests/agent/repository_context/test_selector.py -v` | Ranking with `k1 = 1.2`, `b = 0.75`, authority preference, budget filling in rank order, and no merge behave as the approved values define them (owner decision of 2026-12-01) |
| `scripts/agent/repository_context/framing.py` | Unit | `uv run pytest tests/agent/repository_context/test_framing.py -v` | Role-like headings, control characters, role tags, and fences are escaped; no injected content enters history |
| Architecture and security gates | Static | `PYTHONPATH=scripts uv run lint-imports`; `uv run bandit -r scripts/ -c pyproject.toml -ll` | 9 contracts kept, 0 broken; no high or medium findings |
| Module size gate | Static | `uv run python tools/check_module_size.py --top 5` | No new violation; new package files stay under 24576 B |
| Coverage | Diff-scoped | `uv run pytest tests/ -n logical --cov=scripts --cov-report= -m "not integration and not production_paths_allowed and not repo_scan"`, `uv run coverage xml`, `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | Baseline measured at the evidence revision: 17106 passed, 4 skipped, no failure; `diff-cover` reports no diff lines because the working tree equals `master`, so the current diff-scoped number is undefined rather than a percentage. The Plan raises it to the 90% threshold in `rules/toolchain.md` Completion checklist once its own lines are in the diff |
| Full suite | Integration-free | `uv run pytest -n logical -m "not repo_scan" -v` | No new failure; the pinned registry and command tests still pass |

## Risks
- **Risk**: `AgentConfig` is referenced by 30 `tests/` files and 14 `scripts/` files, so a change to the
  shared configuration dataclass has a blast radius above the `rules/toolchain.md` rule-of-thumb threshold.
  → **Mitigation**: the change is additive — one new optional section with no existing field changed; run
  the existing configuration tests before adding the new ones, and keep the new models separate from the
  legacy Memory models until amem008 retires them.
- **Risk**: path confinement can be bypassed by a symlink that resolves outside the root, or by a special
  file, and a partial rejection would activate an unsafe snapshot. → **Mitigation**: validate the whole
  candidate as a unit before any swap, resolve paths before reading, and test the escape, symlink, and
  special-file cases as the first cases in the loader test module.
- **Risk**: secret material can leak through a diagnostic line that names a source or prints a content
  excerpt. → **Mitigation**: diagnostics report counts and sizes only; the failing source is named by key,
  never by value, per `skills/DESIGN.md` No secrets in output.
- **Risk**: injecting repository text as instructions would elevate untrusted content to a role.
  → **Mitigation**: framing owns the boundary and the escape step runs before the payload is built; no
  consumer may call the selector and format the result itself.
- **Risk**: a snapshot swap during an in-progress turn mixes two turns' context. → **Mitigation**: the
  active snapshot is immutable after swap and a turn keeps the reference it started with; a dedicated test
  asserts snapshot stability.
- **Risk**: implementing the authority restriction or the BM25 parameters before the approved values exist
  would invent approved values, which the issue forbids. → **Mitigation**: `UNK-01` and `UNK-02` are
  `Blocking? = True`; the implementation phase stops until the owner answers.
- **Risk**: every existing modification row is single-author (`High` bus factor, 88 to 100 percent of its
  commits in the last 30 days per `tools/fill_affected_areas.py`), so a change to the configuration assembly
  path has no second reviewer and no prior test pattern for a new section. → **Mitigation**: land each
  Phase 5 test in the same commit as its target row so the behavior is pinned by assertion rather than by
  review, and keep each row's change additive.
- **Risk**: `pip-audit` reports existing vulnerabilities in `wcmatch 8.5.2` and `werkzeug 3.1.8` unrelated
  to this Plan. → **Mitigation**: no dependency upgrade is planned by this Plan; the findings are recorded
  as informational.
- **Risk**: `detect_stale_references.py` reports a known `source_missing` false positive for `/stats`
  wording, so a stale-reference gate run on this Plan may need a reviewed exception. → **Mitigation**: the
  Plan cites `/stats` as a command name, not a source symbol; the exception is recorded here.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: rows 1 to 6 — configuration models, validators, registry entries, section builder, assembly, and `config/agent.toml` keys | Completed | — | 2026-12-01T18:14:27+09:00 | closed at batch end 2026-12-01. Rows 1-6 and amendment row 28 executed and archived. Row 29 has no procedure document; its accepted-key case for the new section landed inside row 28's procedure in tests/agent/test_production_config_validator.py. |
| 2 | Phase 2: rows 7 to 10 — snapshot models, package API, loader, and the active snapshot in context | Completed | — | 20261201-181211 |  |
| 3 | Phase 3: rows 11 to 12 — selection and framing | Completed | — | 20261202-074459 | row 26 executed and archived; rows 11 and 12 stay open at their test steps because companion rows 22 and 23 have no procedure documents, so tests/agent/repository_context/test_selector.py and test_framing.py were not created. 2026-12-02: rows 11 and 12 closed at their test steps; companion rows 22 and 23 written as the companion test files of procedures 11 and 12, so the test gap this row recorded is closed. Selector idf form aligned to SQLite FTS5. |
| 4 | Phase 4: rows 13 to 16 — reload integration and the three diagnostics | Completed | — | 20261201-181211 |  |
| 5 | Phase 5: rows 17 to 25 — tests | Completed | — | 20261202-074459 | rows 17, 19, 20, 21, 25 executed and archived; rows 18, 24, 27 landed as the companions of rows 2, 16, 26. Rows 22 and 23 remain open (no procedure documents). Row 21's repo_scan cases are deselected by the local and full runs and were covered by running the module directly. 2026-12-02: rows 22 and 23 written as companions of procedures 11 and 12; every file in rows 17 to 25 now has an archived procedure as target or companion. |
| 6 | Phase 6: deployment hand-off for rows 1 to 16 and verification | Pending | — | — | Deploy is the user's decision |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | UNK-01 — the approved authority value set was undefined in the repository (rows 1, 2, 7) | Yes | 2026-12-01 — owner approved the proposed resolution: set `{canonical, observed}`, default `observed`, literal-set check per the `validate_tool_policy_mode` convention, defined once as a module-level constant in row 2 `scripts/agent/services/config_validators.py`, unapproved values rejected at validation |
| 3 | UNK-02 — the approved BM25 parameters were undefined in the repository (row 11) | Yes | 2026-12-01 — owner approved the proposed resolution: FTS5 hard-coded constants `k1 = 1.2`, `b = 0.75`; no top-k or minimum-score configuration value; budget filled in rank order. UNK-03 likewise resolved: no merge in the first implementation |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-115837_01_scripts_agent_config_dataclasses.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_02_scripts_agent_services_config_validators.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_03_scripts_agent_services_config_field_registry.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_04_scripts_agent_config_section_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_05_scripts_agent_config_builders.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_06_config_agent.toml.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_07_scripts_agent_repository_context_models.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-115837_08_scripts_agent_repository_context___init__.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-115837_09_scripts_agent_repository_context_loader.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-115837_10_scripts_agent_context.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-115837_11_scripts_agent_repository_context_selector.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-115837_12_scripts_agent_repository_context_framing.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-115837_13_scripts_agent_services_config_reload.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-115837_14_scripts_agent_services_context_view.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-115837_15_scripts_agent_commands_cmd_config_stats.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-115837_16_scripts_agent_commands_cmd_debug.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-115837_17_tests_agent_test_config_dataclasses.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-115837_19_tests_agent_test_config_builders.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-115837_20_tests_agent_services_test_config_reload.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-115837_21_tests_agent_repository_context_test_loader.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-115837_25_tests_agent_commands_test_agent_cmd_context.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-115837_26_scripts_agent_conversation_state_manager.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-115837_28_scripts_agent_production_config_validator.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-115837_30_scripts_agent_services_models.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-115837_31_scripts_agent_commands_cmd_context.py.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261127-085930_amem002_repository-context-implementation.md` (archived; cited from `d89696cdc2e6d70e993de841eb1c905626581dc0`)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-104252
- **Evidence revision**: 93e23248b13630567cf118ddda6a6d17c480e01d
- **Evidence re-verified**: 2026-12-01, Step 3a — all cited files checked against this revision; the plan's original revision was `d89696cdc2e6d70e993de841eb1c905626581dc0` and the source issue is now archived under `issues/done/`
- **Related target files**: 31 rows, `Frozen`, `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`, `scripts/agent/services/models.py`, `scripts/agent/commands/cmd_context.py` — `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/config_builders.py`, `config/agent.toml`, `scripts/agent/repository_context/models.py`, `scripts/agent/repository_context/__init__.py`, `scripts/agent/repository_context/loader.py`, `scripts/agent/context.py`, `scripts/agent/repository_context/selector.py`, `scripts/agent/repository_context/framing.py`, `scripts/agent/services/config_reload.py`, `scripts/agent/services/context_view.py`, `scripts/agent/commands/cmd_config_stats.py`, `scripts/agent/commands/cmd_debug.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/services/test_typed_validators.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload.py`, `tests/agent/repository_context/test_loader.py`, `tests/agent/repository_context/test_selector.py`, `tests/agent/repository_context/test_framing.py`, `tests/agent/commands/test_cmd_debug.py`, `tests/agent/commands/test_agent_cmd_context.py`, `scripts/agent/conversation_state_manager.py`, `tests/agent/test_conversation_state_manager.py`, `scripts/agent/production_config_validator.py`, `tests/agent/test_production_config_validator.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (Configuration bullet); `rules/coding.md` typed-validation convention | `scripts/agent/config_dataclasses.py` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1; row 17 `tests/agent/test_config_dataclasses.py` | Confirmed by owner decision 2026-12-01 (UNK-01) |
| REQ-001 | Required Changes (Configuration bullet); unknown-key and duplicate-path rejection | `scripts/agent/services/config_validators.py` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1; row 18 `tests/agent/services/test_typed_validators.py` | Confirmed by owner decision 2026-12-01 (UNK-01) |
| REQ-001 | Required Changes (Configuration bullet); `scripts/agent/services/config_field_registry.py:302` `validate_section_fields` | `scripts/agent/services/config_field_registry.py` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-001 | Required Changes (Configuration bullet); `scripts/agent/config_section_builders.py:191` sibling builder | `scripts/agent/config_section_builders.py` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1; row 19 `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (Configuration bullet); `scripts/agent/config_builders.py:158` assembly | `scripts/agent/config_builders.py` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1; row 19 `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (Configuration bullet); `config/agent.toml:85-101` section pattern | `config/agent.toml` | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1; `tests/integration/test_standard_config_integration.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes (Configuration bullet) — authority restricted to the approved set | `scripts/agent/repository_context/models.py` | Phase 2, Step 2 | AC REQ-001 | Validation plan row 3 | Confirmed by owner decision 2026-12-01 (UNK-01) |
| REQ-002 | Required Changes (Loader bullet); `scripts/agent/secrets_masker.py:17-47` and `:58` | `scripts/agent/repository_context/loader.py` | Phase 2, Step 2 | AC REQ-002 | Validation plan row 3; row 21 `tests/agent/repository_context/test_loader.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (Loader bullet) — stored path, authority, content hash, immutable content | `scripts/agent/repository_context/models.py` | Phase 2, Step 2 | AC REQ-002 | Validation plan row 3 | Confirmed by owner decision 2026-12-01 (UNK-01) |
| REQ-002 | Required Changes (Loader bullet); import-layer contract in `skills/DESIGN.md` | `scripts/agent/repository_context/__init__.py` | Phase 2, Step 2 | AC REQ-002 | Validation plan row 6 (`lint-imports`) | Confirmed by repository evidence |
| REQ-002 | Required Changes (Loader bullet) — keep the old snapshot for an in-progress turn | `scripts/agent/context.py` | Phase 2, Step 2 | AC REQ-002 | Validation plan row 3; snapshot-stability case in row 21 | Derived from confirmed evidence |
| REQ-003 | Required Changes (Selection bullet); `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:422` | `scripts/agent/repository_context/selector.py` | Phase 3, Step 3 | AC REQ-003 | Validation plan row 4; row 22 `tests/agent/repository_context/test_selector.py` | Confirmed by owner decision 2026-12-01 (UNK-02, UNK-03) |
| REQ-003 | Required Changes (Selection bullet); `scripts/agent/message_schema.py` role boundary | `scripts/agent/repository_context/framing.py` | Phase 3, Step 3 | AC REQ-003 | Validation plan row 5; row 23 `tests/agent/repository_context/test_framing.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes (Selection bullet) — path, heading, and authority kept per section | `scripts/agent/repository_context/models.py` | Phase 2, Step 2 | AC REQ-003 | Validation plan row 3 | Confirmed by owner decision 2026-12-01 (UNK-01) |
| REQ-003 | Required Changes (Selection bullet) — the turn reads the active snapshot without mutating it | `scripts/agent/context.py` | Phase 2, Step 2 | AC REQ-003 | Validation plan row 3; `tests/agent/test_context.py` | Derived from confirmed evidence |
| REQ-003 | Required Changes (Selection bullet); package boundary as the consumer contract | `scripts/agent/repository_context/__init__.py` | Phase 2, Step 2 | AC REQ-003 | Validation plan row 6 (`lint-imports`) | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md:60-70` | `scripts/agent/services/config_field_registry.py` | Phase 1, Step 1 | AC REQ-004 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `scripts/agent/config_builders.py:238` payload rendering | `scripts/agent/config_builders.py` | Phase 1, Step 1 | AC REQ-004 | Validation plan row 1; row 19 `tests/agent/test_config_builders.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `scripts/agent/services/config_reload.py:105` reloadable section path | `scripts/agent/services/config_reload.py` | Phase 4, Step 4 | AC REQ-004 | Validation plan row 7; row 20 `tests/agent/services/test_config_reload.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `scripts/agent/services/context_view.py:130` | `scripts/agent/services/context_view.py` | Phase 4, Step 4 | AC REQ-004 | Validation plan row 7; row 25 `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `scripts/agent/commands/cmd_config_stats.py:106` | `scripts/agent/commands/cmd_config_stats.py` | Phase 4, Step 4 | AC REQ-004 | Validation plan row 7; `tests/agent/commands/test_cmd_config_char.py` | Confirmed by repository evidence |
| REQ-004 | Required Changes (Reload and diagnostics bullet); `scripts/agent/commands/cmd_debug.py:35` | `scripts/agent/commands/cmd_debug.py` | Phase 4, Step 4 | AC REQ-004 | Validation plan row 7; row 24 `tests/agent/commands/test_cmd_debug.py` | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (configuration parsing and unknown keys) | `tests/agent/test_config_dataclasses.py` | Phase 5, Step 5 | AC REQ-001 | Validation plan row 1 | Derived from confirmed evidence (test path corrected: `tests/agent/config/` does not exist) |
| REQ-005 | Testing Expectations (authority restriction) | `tests/agent/services/test_typed_validators.py` | Phase 5, Step 5 | AC REQ-001 | Validation plan row 1 | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (section builder and payload rendering) | `tests/agent/test_config_builders.py` | Phase 5, Step 5 | AC REQ-001, AC REQ-004 | Validation plan row 1 | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (`/reload` whole-set rejection) | `tests/agent/services/test_config_reload.py` | Phase 5, Step 5 | AC REQ-004 | Validation plan row 7 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (root escape, symlink, special file, encoding, limits, secret detection, atomic reload, rollback) | `tests/agent/repository_context/test_loader.py` | Phase 5, Step 5 | AC REQ-002 | Validation plan row 3 | Derived from confirmed evidence (test structure rule in `skills/python-test-and-fix/workflow.md`) |
| REQ-005 | Testing Expectations (BM25 ranking, authority preference, adjacent merge, budget limits) | `tests/agent/repository_context/test_selector.py` | Phase 5, Step 5 | AC REQ-003 | Validation plan row 4 | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (prompt boundary and instruction isolation) | `tests/agent/repository_context/test_framing.py` | Phase 5, Step 5 | AC REQ-003 | Validation plan row 5 | Derived from confirmed evidence |
| REQ-005 | Testing Expectations (`/debug verbose` counters) | `tests/agent/commands/test_cmd_debug.py` | Phase 5, Step 5 | AC REQ-004 | Validation plan row 7 | Confirmed by repository evidence |
| REQ-005 | Testing Expectations (`/context` token usage and state line) | `tests/agent/commands/test_agent_cmd_context.py` | Phase 5, Step 5 | AC REQ-004 | Validation plan row 7 | Confirmed by repository evidence |
| REQ-003 | Amendment 2026-12-01: REQ-003 injection has no caller in the current source; handle_memory_injection is the only turn-injection path, so selection cannot reach the turn payload without a row here | scripts/agent/conversation_state_manager.py | Phase 3 | N/A: none cites REQ-003 | tests/agent/test_conversation_state_manager.py | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-01: New file; REQ-005 requires the caller row's injection behavior to be asserted in the test path that mirrors its source path | tests/agent/test_conversation_state_manager.py | Phase 5 | N/A: none cites REQ-005 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-001 | Amendment 2026-12-01: REQ-001 accepted-key set: the valid production keys are derived from an explicit dataclass list, so the new section's keys are rejected as unknown keys unless the new model is registered here; build_agent_config always runs this validation, so config/agent.toml cannot gain the keys without this row | scripts/agent/production_config_validator.py | Phase 1 | N/A: none cites REQ-001 | tests/agent/test_production_config_validator.py | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-01: REQ-005 requires the accepted-key set change to be asserted in the test that covers this module; this row is the companion of scripts/agent/production_config_validator.py — exactly one other row names it in Related Tests, it needs no design decision of its own, and it is listed after that target in Related target files | tests/agent/test_production_config_validator.py | Phase 1 | N/A: none cites REQ-005 | tests/agent/test_production_config_validator.py | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-01: REQ-004 /context state is a dataclass field read by the command handler; the aggregate line has no field to carry it, and models.py was not a target row | scripts/agent/services/models.py | Phase 4 | N/A: none cites REQ-004 | tests/agent/commands/test_agent_cmd_context.py | Confirmed by repository evidence |
| REQ-004 | Amendment 2026-12-01: REQ-004 /context output is written by the command handler from ContextStateView fields; without a print here the new aggregate field is never displayed | scripts/agent/commands/cmd_context.py | Phase 4 | N/A: none cites REQ-004 | tests/agent/commands/test_agent_cmd_context.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261201-115837 -->
