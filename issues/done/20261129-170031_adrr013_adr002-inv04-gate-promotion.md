Generated at: 20261129-170031

# Decide whether to promote ADR-002 INV-04 to a Blocking verified row

## Priority
High

## Summary
Record the maintainer decision on whether ADR-002 INV-04 (Agent configuration is connection-only; an enabled server resolving to an empty connection token aborts startup) moves from `Non-Blocking` / `Not verified` to `Blocking` / `Confirmed` in the ADR invariant matrix now that the REQ-001 and REQ-002 boundary tests have landed, and apply the mechanical edits the decision implies.

## Background
Filed as the UNK-01 work item of `plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md` (Phase 2 exit, 2026-11-29). Confirmed state: the boundary tests landed in `tests/agent/test_security_audit_config_isolation.py` (3 new tests, `contract` marker, all passing); `docs/10_adr/adr_01_index.md` carries the `ADR-002 INV-04` row as `Integration Test` / `CI` / `Non-Blocking` / `Not verified`; `registry/manifests/invariant_coverage.yaml` carries 64 entries with that status. `docs/10_adr/adr_02_01_002_platform-config-isolation.md` `### Approval Record` records the task-level approval (AAL-032) that the INV-04 row stays Non-Blocking and Not Verified until a complete automated test proves the amended contract, so the gate value is explicitly the maintainer's to decide.

## Problem
The approved fail-closed security boundary is registered at the lowest verification posture even though its two Agent-side boundary tests now pass. If the maintainer's intent is enforcement, the row understates the verified state and CI keeps treating a leak of a server-owned setting as advisory; if the intent is to keep it advisory until further evidence, the row is correct and should be recorded as a deliberate state rather than an open gap.

## Reason for Change
The Plan that landed the row and tests explicitly hands this decision to the maintainer at Phase 2 exit and forbids itself from writing approval text; leaving it unanswered keeps the invariant measurable but unenforced indefinitely.

## Implementation Intent
Decision first, mechanical edits second. If promotion is approved: append a new Current Decision Approval bullet to ADR-002 `## Approval`, flip the matrix row to `Blocking` / `Confirmed` citing the landed test node ids, record matching `### Automated Tests` body evidence in ADR-002, move `ADR-002 INV-04` from the Pipeline Mapping Summary `Not verified` row to the CI-confirmed row, regenerate the manifest, re-accept the `adr_01_index.md` size ceiling in the same commit, and update the pinned unique cited-node count in `tests/test_run_cited_adr_tests.py`. If declined: record the decline in `## Approval` so the `Not verified` row stands as a deliberate state. Keep the INV-04 contract text byte-identical in both outcomes.

## Target Files or Areas
- docs/10_adr/adr_02_01_002_platform-config-isolation.md
- docs/10_adr/adr_01_index.md
- registry/manifests/invariant_coverage.yaml
- tools/_docs_size_exceptions.py
- tests/test_run_cited_adr_tests.py
- tests/agent/test_security_audit_config_isolation.py (citation source only)

## Required Changes
- Obtain and record the maintainer decision (promote or decline).
- On promotion: add the approval bullet, flip the matrix row and summary row, add body test evidence, regenerate the manifest, re-accept the ceiling, update the cited-node pin, run the gate set.
- On decline: add the approval bullet recording the deliberate Non-Blocking state; no matrix or manifest change.

## Constraints
- Existing `## Approval` bullets and the INV-04 contract text stay byte-identical; only a new Current Decision Approval bullet is added (check_adr_structure.py pending-approval-bullet rules apply).
- Matrix citation rules bind the promotion path: an index-row `path.py::node` citation requires ADR body evidence (tools/_adr_matrix_core.py `check_index_only_evidence`), and a `Not verified` row recorded as `Blocking` fails tools/check_adr_invariant_matrix.py, so status and citations must change together.
- tests/test_run_cited_adr_tests.py asserts the unique cited-node count equals 107; any promotion citation changes that pin.
- docs/10_adr/adr_01_index.md sits exactly at its SIZE_EXCEPTIONS ceiling, so any row growth needs a same-commit ceiling re-acceptance.
- In-flight plans touch the same files (see Dependencies); re-measure the ceiling and re-confirm the pin after they land.

## Acceptance Criteria
- A dated task-level Current Decision Approval bullet in ADR-002 `## Approval` records the decision outcome.
- On promotion: the matrix row reads `Blocking` / `Confirmed` with citations backed by `### Automated Tests` body evidence; the manifest entry shows `Confirmed`; `tools/check_adr_invariant_matrix.py`, `tools/check_adr_reference.py`, `tools/check_adr_preservation.py --base <pre-change commit>`, `tools/check_docs_structure.py docs/10_adr/adr_01_index.md`, `tools/generate_adr_authority.py --check`, and `tests/test_run_cited_adr_tests.py` all pass.
- On decline: the decline is recorded and the existing gate set still passes with no matrix or manifest change.

## Testing Expectations
Documentation consistency checks: the gate set above plus `tools/run_validation_gates.py`. Test updates: `tests/test_run_cited_adr_tests.py` pin only on the promotion path. No new runtime behavior, so no new unit tests are implied by this issue.

## Documentation Impact
ADR-002 `## Approval` (new bullet), the invariant matrix row and Pipeline Mapping Summary in `docs/10_adr/adr_01_index.md` (promotion path only), and the generated manifest (regenerated, never hand-edited). No `docs/2*` operational doc is affected.

## Out of Scope
Rewriting the INV-04 contract or any other ADR-002 text; changing `scripts/` implementation; the behavioral-test decision (issues/20261129-170032_adrr014_adr002-inv04-behavioral-test.md); the governance ledger decision (issues/20261129-170033_adrr015_adr002-inv04-ledger-entry.md).

## Dependencies
- plans/20261128-213005_adrr008_adr009-verification-gaps.md -- sequence: it adds ADR-009 cited rows and manifest entries to the same files; apply its landings first, then re-measure the ceiling and the cited-node pin for this issue.
- plans/20261128-220018_adrr009_db-separation-mdq.md, plans/20261128-223708_adrr010_agent-memory-schema.md, plans/20261128-230626_adrr011_adr-stable-decision-ids.md, plans/20261129-092633_adrr012_migrate-adr-008-decision-items-to-stable-dd-nn-identifiers.md -- sequence only: they also edit `docs/10_adr/adr_01_index.md`; re-verify the INV-04 row against current source after they land.
- issues/20261129-170032_adrr014_adr002-inv04-behavioral-test.md -- depends on: the promotion asks whether the landed tests fully prove INV-04; that judgment is recorded in this sibling issue and should be resolved first.

## Unresolved Questions
- Whether the maintainer judges the landed REQ-001 and REQ-002 tests to be the "complete automated test" the AAL-032 approval bullet conditions on. 不明
- Whether the new approval bullet must cite a ledger identifier (check_adr_structure.py requires pending approval bullets to cite an existing ledger ID) and which task reference the maintainer will name. 不明

## AI Implementation Instruction
This is a decision-gated issue: MUST NOT apply the promotion path before the maintainer's decision is recorded. Apply only the enumerated mechanical edits, in one commit per path with the size-ceiling re-acceptance when the promotion path runs. Do not edit `registry/manifests/*` by hand (regenerate via `tools/generate_reference_table.py --manifests`). Do not touch the INV-04 contract text or unrelated ADR sections. Stop and report if an in-flight sibling plan has already changed the ceiling, the pin, or the INV-04 row.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261128-200358_adrr007_adr002-inv04-coverage.md
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261129-170031
- **Related target files**: docs/10_adr/adr_02_01_002_platform-config-isolation.md, docs/10_adr/adr_01_index.md, registry/manifests/invariant_coverage.yaml, tools/_docs_size_exceptions.py, tests/test_run_cited_adr_tests.py, tests/agent/test_security_audit_config_isolation.py
