# Merge agent/constants.py into its only importer

## Priority
Low

## Summary
`agent/constants.py` is under 2 KB and has one production importer.

## Background
- ADR-019 allows merging a leaf module of 2 KB or less only with exactly one production importer; the importer is now `config_dataclasses.py`, while the ADR table still records two.
- `__main__.py` stays as the `python -m agent` entry point; `session_lifecycle.py`, `shared/exceptions.py`, and `shared/models.py` have several importers.

## Problem
A separate module holds constants only one module reads.

## Reason for Change
The owner asked to remove unused and backward-compatibility-only code and to keep the documentation in step.

## Implementation Intent
Move the constants into the importer and delete the module. The owner's 2026-12-23 instruction to merge small files is the per-candidate approval ADR-019 requires.

## Target Files or Areas
- `scripts/agent/constants.py`
- `scripts/agent/config_dataclasses.py`
- `scripts/agent/services/config_validators.py`

## Required Changes

- Move the constants and delete `agent/constants.py`.
- Reword the comment in `services/config_validators.py` that names the module.
- Record the merge in ADR-019 with a dated decision entry; the inventory table stays as the dated measurement.

## Constraints
- Keep observable behavior other than what Required Changes names.

## Acceptance Criteria
- `uv run lint-imports` passes.
- No reference to `agent.constants` remains.

## Testing Expectations
- Targeted tests of the changed modules, the full suite, ruff, mypy, and lint-imports.

## Documentation Impact

Add the ADR-019 decision entry. No `docs/23_agent/` page cites the module (they cite the constant names only).

## Out of Scope
- Behavior changes not named in Required Changes.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Re-verify every unused claim with a repository-wide search, including mock patch strings, before removing anything. Make the smallest change.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-234332
- **Related target files**: `scripts/agent/constants.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/services/config_validators.py`
