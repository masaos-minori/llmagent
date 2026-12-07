# Repair documentation checks and regenerate the Memory guide, index and API reference

## Priority
Medium

## Summary
Prevent obsolete Memory content from returning by fixing confirmed validator gaps, then update the guide, ADR Index and generated Memory API reference through their owners as one final documentation quality gate.

## Background
- Source: consolidated review memo `memo-issue.md` (MEM-C06, covering GOV-M04 and GOV-L03).
- The memo reports stale filename detection, migration-wording exemptions, a front-matter CLI default discrepancy and generated-reference false positives in the docs checkers. These were reported by earlier tool inspection and were not reproduced in this session: `Needs confirmation`.
- The checker, generator and manifest paths named below exist in the repository (verified in this session).

## Problem
Checkers may allow obsolete content back, and the guide, ADR Index and generated reference may stay stale after curated pages are corrected.

## Reason for Change
This is the last step of the Memory documentation work; running it before the curated pages are settled would regenerate against moving content.

## Implementation Intent
Reproduce each reported validator issue on the current layout, change only confirmed stale globs, CLI wording or obsolete-history exceptions, keep exceptions for protected ADR evidence and guarded generated sections, and regenerate generated content only through its owner tool.

## Target Files or Areas
- `tools/check_docs_quality.py`, `tools/check_docs_content_policy.py`, `tools/check_docs_structure.py`, `tools/check_docs_consistency.py`, `tools/check_docs_japanese.py`
- `docs/23_agent/agent_00_document-guide.md`
- `docs/10_adr/adr_01_index.md`
- Tests under `tests/tools/`
- Read-only: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `tools/generate_reference_table.py`, `registry/manifests/memory_api.yaml`, `docs/00_governance/governance_01_documentation-policy.md`

## Required Changes
- Reproduce reported validator issues before editing any checker.
- Add positive and negative fixture tests for each changed rule.
- Update the Memory API manifest or generator if needed, then regenerate the reference; never hand-edit its protected body.
- Update guide navigation and ADR Index verification status from actually executed evidence, using the prescribed generation workflow for guarded blocks.
- Run structure, front matter, link, content-policy, reference-drift, ADR authority and invariant checks; record commands and failures.
- Final read-through for spelling, duplicate links, missing references and invalid fences.

## Constraints
- A modified `tools/*.py` follows the "Adding a new tool" validation in `routing.md` and the `tools/TOOL_DESCRIPTIONS.md` sync check.
- Do not report a verification as passed without execution.

## Acceptance Criteria
- Each reported checker issue is either reproduced and fixed, or recorded as not reproducible.
- Current documents pass the checks and the generated reference has no drift (`uv run python tools/generate_reference_table.py --check`).
- Markdown is valid, and no verification is reported without execution.
- Commands and exit codes are recorded.
- Blocked changes are reported.

## Testing Expectations
Fixture tests in `tests/tools/` for each changed checker rule; `uv run python tools/run_validation_gates.py`; the ruff, mypy and bandit sequence for changed tool files.

## Documentation Impact
Guide navigation, ADR Index (generated blocks) and generated Memory API reference; kind of information: navigation, verification status, drift state.

## Out of Scope
- Curated design page content (MEM-C05).
- Hand-editing generated blocks.
- Code changes in `scripts/`.

## Dependencies
- Depends on: `issues/20261207-160243_memc005_memory-design-reconcile.md`, `issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md`, `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md`; `issues/20261207-160241_memc003_retention-recurrence-ledger.md` and `issues/20261207-160242_memc004_injection-final-payload-safety.md` results as applicable.
- Receives the ADR Index regeneration handoff from `issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md` and the generated reference handoff from `issues/20261207-160240_memc002_memory-contract-embedding-dedup.md`.

## Unresolved Questions
- `不明`: whether each reported validator issue still reproduces.
- `不明`: which exceptions are formally protected ADR evidence.

## AI Implementation Instruction
Reproduce first, fix only confirmed gaps. Use the owner tool for generated content. Keep changes minimal and report exact commands and results.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-160244
- **Related target files**: the files listed under Target Files or Areas above
