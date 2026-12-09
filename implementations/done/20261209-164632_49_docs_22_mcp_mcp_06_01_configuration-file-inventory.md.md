## Goal
Remove `audit_log_path` from the Shell empty-value list (`REQ-009`; `Plan`: plans/20261209-131458_auditsql006_legacy-audit-removal-sync.md)

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Phase 7. The list is in the Shell startup-validation paragraph (line 136 at plan time): `An empty value is allowed only for `default_cwd`, `execution_user`, `audit_log_path`, `env_allowlist`, `env_denylist`, and `auth_token`.`

## Design decisions
- Remove one item and keep the grammar: `... `execution_user`, `env_allowlist`, `env_denylist`, and `auth_token``.

## Alternatives considered
N/A: single mechanical edit; no alternative needed (Plan D-rows record the decisions).

## Implementation
### Target file
`docs/22_mcp/mcp_06_01_configuration-file-inventory.md`

### Procedure
1. Edit the sentence as described.

### Method
- Documentation in English, current-specification wording.

### Details
- `rg -n audit_log_path docs/22_mcp/mcp_06_01_configuration-file-inventory.md` prints nothing afterwards.

## Compatibility considerations
Documentation only.

## Security considerations
N/A.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_docs_structure.py <this file>` (repo-root path), `uv run python tools/check_docs_content_policy.py`, `uv run python tools/check_compat_shims.py`

## Completion criteria
- The empty-value list matches `_EMPTY_ALLOWED_KEYS` after row 4.

## Out of Scope
Other sections.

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
- **Related target files**: `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`
