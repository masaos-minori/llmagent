## Goal
Remove the `audit_log_path is parsed and unused` statement from the Shell configuration bullets (`REQ-009`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- This file is also a target of the open Shell procedure batches (shellmcp004, shellmcp005, shellmcp006; UNK-01 of the Plan). Execute this procedure after those batches, re-read the file first, and locate each edit by symbol or text, not by the line numbers cited here.
- Phase 7; after the code phases. Adversarial finding (Step 3): the plan-time bullet also carries `shell_sandbox_backend selects isolation (below).`, so deleting the whole bullet would drop that sentence; keep it.

## Design decisions
- Change the bullet to `- `shell_sandbox_backend` selects isolation (below).` and keep the neighboring bullets unchanged.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Procedure
1. Edit the bullet at line 80 (plan time): remove `` `audit_log_path` is parsed and unused: the service keeps no dedicated audit file and appends its records through the client. `` and keep ``shell_sandbox_backend` selects isolation (below).``.

### Method
- Documentation in English, current-specification wording only (`rules/skill-runtime.md` Output language); no line numbers or counts.

### Details
- `rg -n audit_log_path docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` prints nothing afterwards.

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_compat_shims.py`

## Completion criteria
- The document no longer mentions `audit_log_path`; the sandbox-backend sentence remains.

## Out of Scope
Other sections of the document.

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
- **Requirement ID**: `REQ-009`
- **Source issue**: issues/20261201-182231_auditsql006_legacy-audit-removal-sync.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261209-164632
- **Related target files**: `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`
