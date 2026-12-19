# Decide whether to keep the removed-key replacement hints and the generated Removed Key Migration table

## Priority
Medium

## Summary
The Agent configuration validator keeps a mapping of four removed keys to replacement guidance, and a reference generator renders it into a generated "Removed Key Migration Reference" table with its own manifest. Decide with the owner whether this guidance is still supported contract or obsolete migration material, then either keep and justify it or remove it at its sources, together with the generated artifacts, while keeping unknown-key rejection.

## Background
- `scripts/agent/production_config_validator.py` defines `_REMOVED_KEY_REPLACEMENTS` with four removed `config/agent.toml` keys, and the fatal unknown-key error reads it to name a replacement. The key is still rejected; the mapping only supplies the hint (Explicit in code).
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` contains an auto-generated "Removed Key Migration Reference" table "generated from `_REMOVED_KEY_REPLACEMENTS`" between guard comments (Explicit in docs).
- `tools/_agent_config_migration.py`, the `agent_config_migration` domain in `tools/generate_reference_table.py`, and `registry/manifests/agent_config_migration.yaml` produce and register that table (Explicit in code).
- Deleting only the Markdown table would be undone by the generator on the next run, and deleting the validator would also remove unknown-key rejection, so the removal has to start at the sources (Strongly implied by code).
- Whether the project still treats old keys as a supported migration path is not recorded. Source: consolidated notes in `memo-issue.md` (ADR-CLEAN-09), re-verified on 2026-12-19; its dependency on the capability-contract issue is not carried over because the two touch different files.

## Problem
A reader sees a migration table in current configuration documentation and may conclude that old keys are still handled or migrated. The code only rejects them with a hint. If current-only configuration is the supported contract, the table, the manifest, and the generator domain are obsolete material that must be maintained by hand-free regeneration for no benefit.

## Reason for Change
The generated table and its generator add maintenance surface and a misleading signal, and the cost grows each time reference generation or the ADR-015 manifest inventory is touched. It is non-critical documentation and structure clarity, so Medium.

## Implementation Intent
Obtain the owner's decision first. If the guidance is kept, document the reason in one place and leave code and generator unchanged. If it is obsolete, remove the replacement mapping's hint path, the generator domain, the manifest, and the generated table in one change, starting from the sources and regenerating guarded blocks, and keep generic unknown-key rejection and current-key validation intact. Do not delete any ADR-015 decision or approval record; correct only a stale implementation statement.

## Target Files or Areas
- `scripts/agent/production_config_validator.py`
- `tools/_agent_config_migration.py`
- `tools/generate_reference_table.py`
- `registry/manifests/agent_config_migration.yaml`
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
- `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` (names the removed per-tool maps)
- `docs/91_security/security_01_architecture-and-trust-boundaries.md` (lists `approval_dry_run_tools` as the enforcement for approval dry-run)
- `docs/10_adr/adr_02_07_015_docs-reference-document-class-disposition.md` (lists the `agent_config_migration` domain)
- `config/documentation_canonical_sources.toml`
- `tools/TOOL_DESCRIPTIONS.md`
- `tests/tools/test_generate_reference_table.py`
- `tests/agent/test_production_config_validator.py`

## Required Changes
- Record the owner's decision: keep the hints, or remove them.
- If removing: delete the mapping hint path, the generator domain and its private module, the manifest, and the canonical-source entry together; regenerate the affected guarded blocks with `uv run python tools/generate_reference_table.py --manifests`; never hand-edit between guard comments.
- Correct `docs/91_security/security_01_architecture-and-trust-boundaries.md` regardless of the decision: its approval dry-run row names `approval_dry_run_tools`, a key the validator rejects as removed; state the current source (the per-tool preview capability in the tool catalog) by name and describe the policy, not a key list.
- Align `agent_08_04_configuration-mcp-approval-obs.md` with the decision, and, if the domain is removed, remove it from the generated-reference domain list of ADR-015 as a stale implementation statement without touching the decision or its approval records.
- Update `tools/TOOL_DESCRIPTIONS.md` and any tool-gate row that names the removed domain, and run `uv run python tools/check_tool_descriptions_sync.py`.
- Update tests so that an old key is still rejected with a fatal unknown-key error, with or without a hint according to the decision.

## Constraints
- Unknown-key rejection and current-key validation MUST remain.
- Do not migrate, reset, or rewrite production configuration.
- Do not change `/opt/llm`; this issue does not deploy.
- Do not delete ADR-015 decisions or approval records.

## Acceptance Criteria
- The decision is recorded, and code, generator, manifest, and docs all agree with it.
- If removed: no `agent_config_migration` domain, manifest, canonical-source entry, or generated table remains, the generator does not recreate them, and an old key is still rejected.
- If kept: one documented reason exists and no code or generator is changed.
- In either case, `security_01_architecture-and-trust-boundaries.md` no longer names a removed key as a current control.
- `uv run pytest tests/tools tests/agent/test_production_config_validator.py`, `uv run python tools/generate_reference_table.py --manifests` followed by `git diff` showing no unexpected drift, `uv run python tools/check_contract_drift.py`, `uv run mypy`, `uv run ruff check`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Update the validator test so each formerly mapped key is rejected, and the generator tests so the removed domain is no longer expected. Run the reference-generation drift check and the documentation gates.

## Documentation Impact
Yes. The Removed Key Migration section of `agent_08_01_configuration-loading-agent-config.md` is removed or justified, `agent_08_04_configuration-mcp-approval-obs.md` and ADR-015 are aligned with the decision, and the stale `approval_dry_run_tools` row in `security_01_architecture-and-trust-boundaries.md` is corrected. State the current-schema policy and failure behavior, not a key list.

## Out of Scope
- Changing `config/agent.toml` content or adding keys.
- The capability and discovery contract (`issues/20261219-092849_adrclean003_capability-element-validation.md`).
- Other generated reference tables.

## Dependencies
N/A: none. No open issue or plan covers the removed-key table; archived work only touched it incidentally.

## Unresolved Questions
- Does the owner still support old-key guidance for operators, or is current-only configuration the contract? (不明.)
- Does any other consumer, such as a deploy script, read the manifest or the mapping? (Needs confirmation by search before removal.)

## AI Implementation Instruction
Do not start removal without the recorded decision. Change sources first and regenerate; never hand-edit guarded blocks. Keep each commit to one concern. Stop and report if the unknown-key rejection test fails after any edit.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-092850
- **Related target files**: `scripts/agent/production_config_validator.py`, `tools/_agent_config_migration.py`, `tools/generate_reference_table.py`, `registry/manifests/agent_config_migration.yaml`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`
