# Implementation Procedure: `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`

## Goal

Replace the stale line-number citation in the "Handling False Positives" paragraph with a citation of the governance section by heading name, so the pointer resolves and the `--domain mcp` consistency warning for this file disappears. Documentation-only.

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only row (Path A), single file, one citation inside one paragraph.

## Assumptions

- The replacement keeps the governance document path and adds the heading name, so the pointer stays resolvable; the front matter needs no change (`check_docs_structure.py` requires `related:` coverage only for documents referenced by ADR bodies).
- The governance heading `Exception Record Fields` stays. Its position moved from 532 at the plan's evidence revision to the current HEAD; the citation uses the heading name, so that drift does not affect the fix.
- Report-only scope: at the current HEAD `0047fbc3d` no live document outside `docs/22_mcp/` carries a governance line-number citation; the only such citations are in archived workflow documents (`issues/done/`, `implementations/done/`), which the checker does not read as live documents. They are listed in the report, not edited.
- Overlap check: `tools/check_plan_target_overlaps.py` reports no overlap for this file. The remaining warning in the same checker run belongs to `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, which is the target of plan id `adrfu003` (sibling finding, compatible, no ordering dependency).

## Design decisions

- Cite as "the Exception Record Fields section of `docs/00_governance/governance_03_issue-and-uncertainty-management.md`", keeping the rest of the sentence unchanged; this is the form `skills/DESIGN.md` "No source-code line numbers" (line 128) prescribes.
- No test is added: no test reads this document (`grep` for its basename under `tests/` returns no match).

## Alternatives considered

N/A: the plan prescribes the section-name citation; dropping the path would make the pointer unresolvable.

## Implementation
### Target file
`docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`

### Procedure

1. In line 38, replace the parenthetical citation `(`docs/00_governance/governance_03_issue-and-uncertainty-management.md:694`)` with the section-name form; leave the rest of the paragraph unchanged.
2. Re-search `docs/22_mcp/` for `governance_[0-9]*_[a-z-]*\.md:[0-9]` and confirm only this citation exists; list any citation outside `docs/22_mcp/` as a report-only finding.

### Method

The checker fires only on a backtick-quoted `path:LINE` reference, so removing the `:694` part is what removes the warning; the checker cannot confirm the cited content (`tools/_docs_consistency_lib.py`, path-reference check docstring, lines 344-351).

### Details

- Current line 38 is the only governance line-number citation in `docs/22_mcp/`.
- The cited section is `### Exception Record Fields` in the governance document, which states the record shape the paragraph lists: the rule it covers, the scanned module, the reason the finding is not fixed now, the owner who accepted it, and the expiration date. The section-name citation is used precisely because its line position moves as the document is edited.

## Compatibility considerations

N/A: prose only; no policy text, no front matter, no contract change.

## Security considerations

N/A: documentation text only.

## Rollback considerations

N/A: revert the commit (single file, single line).

## Validation plan

- `uv run python tools/check_docs_consistency.py --domain mcp` — the stale line-number warning for this file is gone; the warning for `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:33` remains (plan id `adrfu003`, out of scope). Baseline at the current HEAD: 2 warnings.
- `uv run python tools/check_docs_structure.py docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`
- `uv run python tools/check_docs_quality.py`
- `uv run python tools/check_docs_content_policy.py`
- `uv run python tools/check_needs_confirmation_inventory.py`
- `git add -N` the changed file, then `uv run python tools/run_validation_gates.py`
- Coverage gate: N/A for the changed line — Markdown prose adds no executable line; report the gate as executed.

## Completion criteria

- The file contains no governance line-number citation and names the `Exception Record Fields` section (REQ-001).
- The `--domain mcp` run reports no warning for this file (REQ-003).
- The rest of the paragraph, including the policy text, is unchanged and the document stays in English (REQ-003).
- Citations outside `docs/22_mcp/` are listed as unedited (REQ-002).

## Out of Scope

- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` and the exception-record policy.
- Documents outside `docs/22_mcp/`, including archived workflow documents that carry such citations.
- The other warning from the same checker run (`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md:33`, plan id `adrfu003`).
- Front matter of the changed file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-091728 | 20261207-091739 | citation replaced by section name; one file |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261207-091739 | 20261207-091739 | N/A tests (docs-only); consistency 0 warnings, structure, quality, content_policy, needs_confirmation, gates Pass |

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
- **Requirement ID**: REQ-001 (stale citation replaced by a section-name citation)
- **Source issue**: `issues/20261206-115700_adrfu002_mdq-doc-line-citation.md` (archived at `issues/done/` after the plan cycle)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261206-191233_adrfu002_mdq-doc-line-citation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261206-200822
- **Related target files**: `docs/22_mcp/mcp_05_05_mdq-enforcement-and-lockdown.md`
