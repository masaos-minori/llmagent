## Goal
Update the two `check_test_taxonomy.py` entries to name the `repo_scan` rule and the new report line (`REQ-003`, `REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the summary-table row and the detail-table row for `check_test_taxonomy.py`.

## Assumptions
- The live tree is already normalized by `taudit001`; the rule is expected to report zero hard findings on it (UNK-01), and the decorator/collected counts are re-derived at implementation HEAD.
- The detection predicate is the section 6 boundary in `rules/toolchain.md` (citation-only); the `tmp_path`/`monkeypatch` exclusion clause is honored.

## Design decisions
- Keep the existing row style; describe the two finding categories and the informational count line without restating the predicate.

- Reuse the existing finding list, `ModuleScan`/`RunResult` machinery, and exit codes `0`/`1`/`2`; no new gate wiring (the taxonomy gate is already registered in `tools/_validation_gate_defs.py`).
- Direction 2 uses the AST name-proxy (collected `FunctionDef test*` / `ClassDef Test*`), not a pytest collection run; `pytestmark` entries carry no decorator node.

## Alternatives considered
N/A: decided in the Plan Design.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Extend the summary row (currently `:189`): name the `repo_scan` rule (both directions) and the informational count line.
2. Extend the detail row (currently `:369`): same additions within its existing prose.

### Method
- Follow the style of `tools/check_tool_descriptions_sync.py`-checked rows; no line-count or prose headroom changes elsewhere.

### Details
N/A: two rows.

## Compatibility considerations
- Descriptions must match the implemented checker text; the sync gate compares the tables.

## Security considerations
- Read-only gate: it never modifies a marker or a def; AST parsing only, no imports.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` after the checker change lands.

## Completion criteria
- Both rows name the `repo_scan` categories and the count line; the sync check passes.

## Out of Scope
- `tools/test_taxonomy_baseline.txt`: orthogonal (unclassified-module tracking), no new rows.
- `rules/toolchain.md` and `pyproject.toml`: citation-only, no edits.
- The collection-based "collects zero" edge for a `test`-named def (UNK-02).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the two `check_test_taxonomy.py` rows | Completed | 20261226-224407 | 20261226-224407 | summary and detail rows for check_test_taxonomy.py updated (eight hard-finding categories, the repo_scan predicate with its exclusions, the Problem C checker gate role, the report-only count line); Shared base rows for the extracted tools/_test_taxonomy_repo_scan.py added to both tables following the _docs_content_policy_helpers precedent |
| 2 | Run the documentation checkers (`check_tool_descriptions_sync.py`) | Completed | 20261226-224407 | 20261226-224407 | check_tool_descriptions_sync.py reports No issues found, exit 0 |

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
- **Requirement ID**: `REQ-003`, `REQ-005`
- **Source issue**: issues/20261225-123350_taxyrule001_repo-scan-taxonomy-rule.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-094645_taxyrule001_repo-scan-taxonomy-rule.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-213344
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
