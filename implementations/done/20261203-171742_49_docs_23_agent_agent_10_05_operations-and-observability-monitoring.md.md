## Goal

Record the capacity monitoring specification: the metric names, the revalidation rule, the report-only metrics, and the readiness behavior, with no numeric thresholds in prose (REQ-007, REQ-008, REQ-011, AC-1, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`.

## Assumptions
- Numeric values stay unconfirmed (UNK-01) and are registered in the governance inventory by Plan row 50, so this document names the metrics and the rules, not the values.
- The values live in the owning configuration files, which is the canonical source the document points to.
- Correction on the keyword wording: this file's Front Matter has `tags`, not a keywords field, and its keywords live in the `## Keywords` section, so the additions are two tags and the Keywords entries; nothing else in the Front Matter changes.
- `integrity_state` is a member of the closed metric-name set, so the metric list names it even though it is a condition the caller supplies rather than a measured numeric value; its unit is recorded as `state`.
- The existing `Dedup Store Capacity Status` row already owns the dedup report-only statement and the `ok`/`warning`/`fail` status vocabulary, so the new section does not restate that vocabulary; it records only that the dedup keys have no default and gate nothing, which is the same decision (D-6).
- Placement: the new section sits between the partial-completions section and `## Troubleshooting`, because the readiness and revalidation rules are monitoring content and the existing table rows in the earlier section reach it by the same concern.

## Design decisions
- The specification states the revalidation rule as two consecutive normal samples plus one integrity confirmation, and states that an integrity failure is critical immediately, because that is the behavior the vocabulary implements.
- Backup age is recorded as report-only with no producer in this repository, so the document does not describe an alert that cannot fire.

## Alternatives considered
- N/A: this document owns the Agent monitoring specification; the per-store policy belongs to the DB document (Plan row 47).

## Implementation
### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
### Procedure
- Add a capacity monitoring section with the metric names, the severity direction, the revalidation rule, the report-only metrics, and the readiness behavior.
- Point to the owning configuration files for the values.
### Method
- Follow the existing section style of this document; the Front Matter and Keywords section gain the new keywords only.
### Details
- One paragraph names the unit contract: absolute units with the unit in the key, one quantity per metric.
- What was written: the section names the seven metrics of the closed set, the unit contract, the severity direction with the low-water exception, the revalidation rule (two consecutive normal samples plus one integrity confirmation, integrity failure critical at once), the readiness behavior, the report-only metrics, and the pointer to the owning configuration files per store. Keywords gain the new entries; the Front Matter gains only the two new tags. No numeric threshold appears (AC-2, AC-5).

## Compatibility considerations
- No claim in this document about the number of SQLite databases, so the consistency check for that claim is unaffected.
- Verified against `HEAD`: `check_docs_consistency.py --domain agent` reports one warning about `/db command` in `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, which this row does not touch, and `tools/detect_stale_references.py` reports `source_missing` for `/stats`, a false positive that also occurs against the `HEAD` version of this file.

## Security considerations
- N/A: documentation only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`, including `check_docs_consistency.py --domain agent`
- `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py`

## Completion criteria
- The monitoring specification names every metric in scope, states the revalidation rule and the report-only metrics, and contains no numeric threshold (AC-1, AC-5).

## Out of Scope
- The per-store policy, the ADR index row, and the numeric values.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-04 | 2026-12-04 | Capacity Monitoring section added between the partial-completions section and Troubleshooting: the seven metrics of the closed set, the unit contract, the severity direction with the free_disk low-water exception, the revalidation rule, the readiness behavior, the report-only metrics, and the pointer to the owning configuration files. No numeric value written. Corrections: the front matter has tags rather than a keywords field, so the keyword additions are the Keywords section plus two new tags. |
| 2 | Run the documentation checkers (`rules/tool-gates.md`) | Completed | 2026-12-04 | 2026-12-04 | check_docs_quality, check_docs_structure, check_docs_content_policy, check_docs_consistency --domain agent, check_docs_japanese, check_metadata_field_policy, manage_frontmatter add-missing pass; run_validation_gates passes for the changed files. check_docs_consistency reports one pre-existing warning about /db command in a generated reference file this row does not touch, and detect_stale_references reports the /stats false positive that also occurs against HEAD. |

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
- **Requirement ID**: `REQ-007`, `REQ-008`, `REQ-011`, `AC-1`, `AC-5`
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
