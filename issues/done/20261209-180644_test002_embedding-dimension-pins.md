# Implement the embedding-dimension startup check the documentation states

## Priority
Medium

## Summary
Two pins in `tests/agent/test_startup_memory_failures.py` carry an unconditional `skip` for a behavior the
Agent startup documentation states as current, while no implementation exists for it. The maintainer
decided on 2026-12-09 that the documented startup check is a live requirement, so the startup validation
path gains the dimension check, `config/agent.toml` gains the dimension key, and the two pins become
executable.

## Background
- The two pins are `tests/agent/test_startup_memory_failures.py:102` and `:115`, each
  `@pytest.mark.skip(reason="Feature not implemented: memory_embed_dim validation")` (Evidence:
  `Explicit in code`, Confidence High).
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52` states that
  embedding dimension mismatches are treated as startup failures to prevent vector search data
  corruption (Evidence: `Documentation only`, Confidence High).
- `memory_embed_dim` appears in no file under `scripts/`, `config/`, or `docs/` other than this issue's
  source report, so there is no implementation and no configuration key for the behavior the pins assert
  (Evidence: `Explicit in code`, Confidence High). The field was removed by commit `72939b553`
  (`plans/done/20260804-110548_plan.md:69`), and `scripts/agent/memory/store.py:29` keeps only an optional
  `embed_dim` parameter with no consumer.
- `embedding_dimensions` appears nowhere under `scripts/`: no startup source name produces it. The DB-side
  dimension is the code constant `get_embedding_dims()` (`scripts/db/store_protocols.py:27`), not a
  configuration key, and `docs/21_rag/rag_05_01-configuration-reference.md:55` states that the embedding
  dimension is not a config key (Evidence: `Explicit in code`, Confidence High).
- The pins read the dimension pair through the module helper: `ctx.cfg.memory.memory_embed_dim`
  (`tests/agent/test_startup_memory_failures.py:57`) and the value returned by the patched
  `db.config.build_db_config` (`:75`), which today is a `MagicMock` attribute because `DbConfig`
  (`scripts/db/config.py:36`) has no dimension field (Evidence: `Explicit in code`, Confidence High).
- The mismatch pin asserts both a `FATAL` outcome for source `embedding_dimensions` and that
  `_check_services()` raised (`:110-112`); the match pin asserts no exception and an `OK` outcome
  (`:123-125`). The severity contract itself exists — `StartupCheckStatus` has `OK`, `WARNING`, `FATAL`,
  `SKIPPED` (`scripts/agent/shared/health_models.py:77`) — so the pins are written against a real shape
  with no dimension check (Evidence: `Explicit in code`, Confidence High).
- The class docstring cites `docs/23_agent/agent_10_01_...startup-and-health.md` with an ellipsis, which
  does not resolve to a file (Evidence: `Explicit in code`, Confidence High).
- This finding is `F-002` of `docs/test_audit_report.md`, Task `T-002`.

## Problem
A documented protection against vector-search data corruption has no implementation and no live
verification. The pins record the expectation permanently as skipped, so a reader of the test suite sees
coverage that never executes, and a reader of the documentation sees behavior the system does not perform.

## Reason for Change
The mismatch is already in the repository and no automated check reports it: `tools/check_adr_invariant_matrix.py`
reports a skip-family marker only for a test node cited by an invariant-matrix row, and neither this
module nor its requirement is cited there. Timing matters because the decision turns permanently dead pins
into live verification of a data-corruption guard, and once the check exists the pins stop being a
documentation-only claim.

## Implementation Intent
The direction is settled by the maintainer's 2026-12-09 decision: `config/agent.toml` gains the dimension
key in the Memory section, the startup validation path gains the dimension check for source
`embedding_dimensions`, and the two pins run. Ownership stays as it is: `MemoryConfig` owns the key, the
configuration field registry owns its validation entry, `check_services()` owns the startup check, the test
module owns its pins, and the governance inventory owns the record of the decision. Fix the unresolvable
citation.

## Target Files or Areas
- `config/agent.toml`
- `scripts/agent/config_dataclasses.py` (`MemoryConfig`)
- `scripts/agent/config_section_builders.py`
- `scripts/agent/services/config_field_registry.py`
- `scripts/agent/services/config_validators.py`
- `scripts/db/config.py` (`DbConfig`, populated from `get_embedding_dims()`, per the maintainer's 2026-12-09 decision)
- `scripts/agent/startup_validation.py`
- `tests/agent/test_startup_memory_failures.py`
- `tests/agent/test_config_builders.py` (Memory section builder pins)
- `tests/agent/test_config_dataclasses.py` (field and validator boundary pins)
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
- `docs/23_agent/agent_08_03_configuration-tools-memory.md`
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` (Memory key table and reload class)
- `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (generated row for the new validator)
- `docs/21_rag/rag_05_01-configuration-reference.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Add the dimension key to the Memory section of `config/agent.toml`, with the `MemoryConfig` field, the
  section-builder read, the field-registry entry, and its validator, matching the shape of the sibling
  `memory_embed_*` keys.
- Record the dimension check in `check_services()` under source `embedding_dimensions`, with `FATAL` for a
  mismatch as `agent_10_01` states.
- Un-skip the two pins; they must pass without changing what they assert.
- Register the decision in `governance_03` Part 1 as a `document-code-mismatch` entry (Area Agent), with the
  implementation as the Recommended Action.
- Rewrite the class docstring citation to the resolvable document basename.
- Keep every other pin in the module unchanged; the module's severity-mapping pins run today and must keep
  running.

## Constraints
- The documented severity is `FATAL`; the test cannot redefine it.
- The pins patch `db.config.build_db_config` (`tests/agent/test_startup_memory_failures.py:75`). Superseded by
  the maintainer's 2026-12-09 decision recorded in Unresolved Questions: the check reads the DB-side dimension
  from the typed `DbConfig`, and the helper supplies it through its fixture, so the patch target is replaced by
  a fixture value. The pins' assertions are unchanged.
- `tests/agent` is a taxonomy-classified area, so the module's classification and citation stay as they are
  unless the pins change kind.
- `scripts/agent/` and `config/agent.toml` are the generated-reference domain, so
  `uv run python tools/generate_reference_table.py --check` (ADR-015 INV-01) must pass after the validator
  is added, and `config/**/*.toml` edits are checked by `tools/check_config_comment_length.py`
  (`rules/tool-gates.md`).
- Do not change the RAG-side dimension source, which stays the `get_embedding_dims()` constant.

## Acceptance Criteria
- The decision is recorded in `governance_03` and the entry's status reflects it.
- The two pins execute and pass, and no unconditional skip remains in the module.
- `uv run pytest tests/agent/test_startup_memory_failures.py -q` reports no skipped pin after the change.
- The citation in the class docstring resolves to an existing document, and
  `uv run python tools/detect_stale_references.py` reports nothing for the module.
- `uv run python tools/check_adr_invariant_matrix.py` and the docs gates report no finding after the change.

## Testing Expectations
- Unit pins for the mismatch case (`FATAL`) and the match case (`OK`), which are the two existing pins, plus
  a pin that the check runs during the startup pipeline.
- A pin for the new configuration key: the field-registry validator accepts the documented type and the
  section builder reads it, per the existing `memory_embed_*` pins.
- Run the module and the full suite per `rules/toolchain.md`.
- Documentation consistency: the governance inventory entry, the Agent startup document, the memory
  configuration document, and the configuration reference must agree; run
  `uv run python tools/run_validation_gates.py` after `git add -N` for any new file.

## Documentation Impact
Documentation must be updated for the decision and for the new key: `governance_03` Part 1 gains the Known
Issue entry, `agent_10_01` keeps its claim which then matches an implementation, the configuration
reference gains the key row and its statement that the dimension is not a config key must be limited to the
RAG side, and `agent_08_03_configuration-tools-memory.md` gains the key. No file list, symbol table, or
implementation-location mapping is added, per `skills/DESIGN.md` Docs content policy — remove. The citation
fix is a resolvable reference, not new content.

## Out of Scope
- The rule that reports permanently skipped pins outside the invariant matrix, which is
  `issues/20261209-180645_test003_skip-marker-rule-scope.md`.
- `tests/agent/test_context.py`'s permanently-true `skipif`, which that issue covers as a case.
- The shared test-stub fixture and the conftest manifest coverage.
- A startup check for any other service, or changing the severity mapping for other failures.

## Dependencies
- Depends on the maintainer's decision, which is recorded in Unresolved Questions; nothing in the
  repository blocks the work itself.
- See also `issues/20261209-180645_test003_skip-marker-rule-scope.md`: once that rule exists, the pins of
  this issue stop being invisible, so the un-skip and the rule can land in either order.
- No open issue or plan touches `tests/agent/test_startup_memory_failures.py`; the procedures that
  referenced it are archived under `implementations/done/` (`20261110-154603_29_...`,
  `20261120-154254_26_...`), so there is no in-flight conflict.

## Unresolved Questions
- Is the embedding-dimension startup failure still a requirement, or is the documented claim a record of an
  intention that was never adopted? Resolved by the maintainer on 2026-12-09: it is a requirement, so the
  startup validation path gains the dimension check and the two pins become executable.
- If it is a requirement, which component owns the dimension source: the configuration file, the DB
  configuration, or the embedding client. Resolved by the maintainer on 2026-12-09: the configuration file,
  so `config/agent.toml` gains the key and the configuration reference documents it.
- Whether the two pins were written as skipped coverage on purpose, as the reason string suggests, or as pins
  expected to run once the feature lands. `不明`; the implementation decision makes the pins run either way, so
  this is a question about the original intent, not about the current work.
- Whether the `FATAL` path must raise as well as record an outcome, because the mismatch pin asserts
  `exc is not None` while the pipeline records severity without raising (`scripts/agent/startup_validation.py`).
  Resolved by the maintainer on 2026-12-09: it raises. The dimension check records `FATAL` and then propagates
  as `RuntimeError`, matching the required-service failure shape in
  `scripts/agent/services/mcp_health.py:494-515`; the pin's `exc is not None` assertion is kept.
- Which object supplies the DB-side dimension, because the pins patch `db.config.build_db_config` while
  `DbConfig` has no dimension field. Resolved by the maintainer on 2026-12-09: `DbConfig` gains the dimension
  field, populated from `get_embedding_dims()`, and the check compares `cfg.memory.memory_embed_dim` with the
  typed `DbConfig` the process already built; the test helper supplies the DB-side dimension through its
  fixture instead of patching `db.config.build_db_config`. Assertions are unchanged, so the pin shape (patch
  target) changes while what each pin asserts does not.

## AI Implementation Instruction
Implement the direction the maintainer recorded: the configuration key, the `MemoryConfig` field, the
field-registry entry and validator, the startup dimension check, and the un-skipped pins. Do not change what
any pin asserts, and do not redefine the severity. Read the DB-side dimension from the typed `DbConfig` field,
supplied by the test fixture, per the maintainer's 2026-12-09 decision. Keep changes limited to the files
named above; do not rewrite unrelated pins in the module. Preserve the module's existing classification
marker and citation.

## Traceability
- **Workflow phase**: issue-creator (from test-audit Tasks)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261209-180644
- **Related target files**: config/agent.toml, scripts/agent/config_dataclasses.py, scripts/agent/config_section_builders.py, scripts/agent/services/config_field_registry.py, scripts/agent/services/config_validators.py, scripts/db/config.py, scripts/agent/startup_validation.py, tests/agent/test_startup_memory_failures.py, tests/agent/test_config_builders.py, tests/agent/test_config_dataclasses.py, docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md, docs/23_agent/agent_08_03_configuration-tools-memory.md, docs/23_agent/agent_08_01_configuration-loading-agent-config.md, docs/23_agent/agent_14_reference-api-subpackages-generated.md, docs/21_rag/rag_05_01-configuration-reference.md, docs/00_governance/governance_03_issue-and-uncertainty-management.md
