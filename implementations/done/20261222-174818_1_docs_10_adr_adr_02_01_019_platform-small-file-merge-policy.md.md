## Goal
Correct the ADR-019 disposition of `agent/workflow/validate.py`: annotate its Dead-code flags row with the live `python -m agent.workflow.validate` deploy usage, extend the rationale to cover run-as-module launch paths, and record the re-verification (REQ-001 to REQ-003; REQ-004 gates).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Docs-only, inventory-side annotation (Plan Design D1): the numbered Decision text is not rewritten and the Accepted status and scan-revision wording stay intact.
- Live usage verified at this pass: `deploy/deploy.sh:27` and `:36` invoke `python -m agent.workflow.validate`; the same command is documented in `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md:50` and `docs/90_deployment/deployment_01_deployment.md:103`.
- The re-verification note carries the date and HEAD of the pass in which this procedure is executed (`git rev-parse --short HEAD`, current date), not the Plan-writing date.
- The `validate.py` docstring already records the entry-point role, so no `scripts/` edit is made.

## Design decisions
- The new third column is named `Note`; the two other rows (`agent/tool_models.py`, `agent/error_injection_service.py`) get an empty cell (`|`-aligned, no text) so the table stays well formed and their disposition is untouched.
- The rationale gains exactly one sentence, appended to the "Zero-importer leaves are reported for dead-code review" bullet: graph evidence cannot see `python -m <module>` launch paths, and a module launched that way by deploy scripts or documented in operations docs is an entry-point use regardless of `__main__.py` naming; the fan-in reading stays the primary rule.

## Alternatives considered
- Rewrite Decision 3 and 4: rejected (Plan D1), it would alter accepted decision text and trigger the ADR preservation warning.
- Edit the `validate.py` docstring: rejected (Plan D2), it already states the role.

## Implementation
### Target file
`docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`

### Procedure
- In `### Dead-code flags (0 production importers; dead-code review, not merge policy)` change the header to `| Module | Prod importers | Note |` with a matching separator row, give the first two rows an empty `Note` cell, and set the `agent/workflow/validate.py` row's `Note` to: `entry point: launched as python -m agent.workflow.validate by deploy/deploy.sh (required workflow-artifact validation, two steps) and documented in the agent operations doc; fan-in 0 reflects graph blindness to run-as-module launches, not dead code`.
- Append the single rationale sentence to the zero-importer bullet in the Rationale section.
- At the end of the Implementation References notes, add a dated `Re-verified <date> at HEAD <hash>` paragraph in the existing convention: `agent.workflow.validate` has fan-in 0 in `tools/scan_import_graph.py` and two `python -m` launches in `deploy/deploy.sh` (cite the current line numbers), which confirms its Dead-code flags row is an entry-point annotation, not a deletion candidate.

### Method
- Locate each place by its text (`### Dead-code flags`, `Zero-importer leaves are reported`, the last `Re-verified` paragraph), not by line number; keep the original scan-revision sentences byte-identical.

### Details
- Re-read `deploy/deploy.sh` for the current line numbers before writing the note; use the real HEAD hash and the execution date.
- Do not change any count (15 `__init__.py`, 2 `__main__.py`, 31 leaves, 1785 B).

## Compatibility considerations
N/A: documentation only; no link, anchor, or count changes.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`.
- `uv run python tools/check_adr_preservation.py` (no ERROR; a Decision-text WARNING is not expected because no Decision line is edited; if one fires, rerun with `--expect-change` and a `--reason` naming the re-verification note).
- `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The `validate.py` row carries the entry-point note citing `deploy/deploy.sh`; the rationale has the one added sentence; the dated re-verification note exists; the ADR gates pass without ERROR (AC for REQ-001 to REQ-004).

## Out of Scope
- Re-deciding ADR-019 rules, the other fan-in 0 rows, the Decision list text, and any `scripts/` change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `Note` column to the Dead-code flags table and annotate the `agent/workflow/validate.py` row | Completed | 20261222-215816 | 20261222-215816 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 2 | Add the run-as-module launch-path sentence to the zero-importer rationale bullet | Completed | 20261222-215816 | 20261222-215816 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 3 | Append the dated re-verification note to Implementation References | Completed | 20261222-215816 | 20261222-215816 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |
| 4 | Run the ADR gates (`check_docs_structure.py`, `check_adr_preservation.py`, `run_validation_gates.py`) | Completed | 20261222-215816 | 20261222-215816 | Implemented 2026-12-22; targeted tests, gates, diff-cover passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` (row annotation), `REQ-002` (one rationale sentence), `REQ-003` (re-verification note), `REQ-004` (ADR gates pass)
- **Source issue**: issues/20261221-020102_flowrev006_validate-deploy-entry-point.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-223523_flowrev006_validate-deploy-entry-point.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174818
- **Related target files**: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
