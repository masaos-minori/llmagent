# Merge commands/models.py into cmd_config_stats

## Priority
Low

## Summary
Fold scripts/agent/commands/models.py into its only production importer scripts/agent/commands/cmd_config_stats.py.

## Background
ADR-019 lists scripts/agent/commands/models.py as an approved merge candidate with scripts/agent/commands/cmd_config_stats.py as the target. Each merge needs per-candidate owner approval. The earlier cmdrev batch re-verified the candidate and executed no merge.
Verification (2026-12-23, adversarial re-check): Confirmed. models.py is 832 bytes (1046 in the ADR-019 row), its only production importer is cmd_config_stats.py:19, and no test, tool or deploy script imports it. ADR-019 lists it as a candidate; no merge is approved yet. The generated rows in registry/manifests/agent_api.yaml and docs/23_agent/agent_14_reference-api-subpackages-generated.md change by regeneration.

## Problem
Explicit in code (rg, 2026-12-23): the file is under 2 KB, holds only StatsViewModel, and has one production importer. The merged file stays well under the 32768-byte gate.

## Reason for Change
The owner asked for small files to be considered for merging.

## Implementation Intent
Move the content into the target, delete the module, and retarget imports.

## Target Files or Areas
- scripts/agent/commands/models.py
- scripts/agent/commands/cmd_config_stats.py
- tools/check_docstrings_baseline.txt

## Required Changes
- Move StatsViewModel and delete the module.
- Drop the module's docstring baseline row.
- Regenerate manifests and reference tables; do not hand-edit them.

## Constraints
Behavior must not change. Owner approval is required by ADR-019 before the merge.

## Acceptance Criteria
- The module is gone and rg finds no old path in code or tests.
- tools/check_module_size.py and lint-imports pass.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Path references in docs/23_agent generated tables; record the merge per ADR-019.

## Out of Scope
Other ADR-019 candidates.

## Dependencies
Do after issues/20261223-003822_cmdref002_config-display-stale-sources.md, which removes StatsViewModel.rag_db_configured in the same two files.

## Unresolved Questions
Recommended option: approve this merge. ADR-019 requires a per-candidate owner approval; this recommendation is not that record. The implementer records the approval in the plan, citing the owner's instruction, before moving code.

## AI Implementation Instruction
Record the approval first, then move the class unchanged.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003827
- **Related target files**: scripts/agent/commands/models.py, scripts/agent/commands/cmd_config_stats.py, tools/check_docstrings_baseline.txt
