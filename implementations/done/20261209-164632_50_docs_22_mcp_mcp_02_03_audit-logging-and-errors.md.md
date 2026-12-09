## Goal
Rename `_audit_log_safe()` in the audit-write failure paragraph (`REQ-004`, `REQ-009`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- This file is also a target of the open Shell procedure batches (shellmcp004, shellmcp005, shellmcp006; UNK-01 of the Plan). Execute this procedure after those batches, re-read the file first, and locate each edit by symbol or text, not by the line numbers cited here.
- Phase 7; after row 14. The paragraph (line 75 at plan time) says git-mcp wraps its append in `_audit_log_safe()`.

## Design decisions
- Replace the helper name with `_emit_audit_event()`; keep the statement that git-mcp reports the refusal rather than propagating it.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`

### Procedure
1. Replace `_audit_log_safe()` with `_emit_audit_event()` in the paragraph.

### Method
- Single-token replacement; no other wording changes.

### Details
- `rg -n _audit_log_safe docs` prints nothing afterwards (AC-4).

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_compat_shims.py`

## Completion criteria
- No document names `_audit_log_safe`.

## Out of Scope
Other paragraphs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the document as described in Implementation > Procedure/Method/Details | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` (Validation plan) | Completed | 20261210-010216 | 20261210-010216 | Closed 2026-12-10 in memo3 batch: Phase 7 landed; docs rg criteria clean; reference-table/docs-consistency/skill-size gates clean |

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
- **Requirement ID**: `REQ-004`, `REQ-009`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`
