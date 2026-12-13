## Goal

Update the citation comment in `tests/agent/test_secrets_masker.py` so it names the new home of
`_redact_remote_url` (the comment at `:296` states `_redact_remote_url in mcp_servers/git/repository_state.py`;
after the move that statement is false), keeping the secrets-masking contract statement itself unchanged
(REQ-006: test-side references follow the moved name; AC-6: no stale claim survives).

## Scope
**Release unit**: extraction-and-follow

- In scope: the one comment line at `tests/agent/test_secrets_masker.py:296`.
- Out of scope: every masking case in the file — none of them imports or patches the moved helper (the file
  lives under `tests/agent/` and asserts on redaction output, not on module wiring).

## Assumptions

- The comment text at HEAD `5500478af` is `_redact_remote_url in mcp_servers/git/repository_state.py."""`
  (verified by direct read); it is prose inside a docstring, not an import, so only the path token changes.

## Design decisions

- Re-point the citation rather than delete it: the comment exists to say which module redacts before logging,
  and after the move the accurate home is `mcp_servers/git/write_reconciliation.py` (document `_01`).

## Alternatives considered

- `N/A: no second candidate — deleting the citation would drop the pointer the secrets contract documents to.`

## Implementation
### Target file
`tests/agent/test_secrets_masker.py`

### Procedure
1. Change the path token in the `:296` comment from `mcp_servers/git/repository_state.py` to
   `mcp_servers/git/write_reconciliation.py`; keep the sentence and every other line unchanged.

### Method
- One-line edit; no test execution change.

### Details
- Land the edit in the Phase 3 batch with the other test-side rows so no intermediate state carries a false
  claim.

## Compatibility considerations

- `N/A: comment-only change; no import, patch target, or assertion changes in the file.`

## Security considerations

- `N/A: the statement's substance (credential redaction before any log or audit field) stays asserted; only the named home changes.`

## Rollback considerations

- `N/A: revert the commit.`

## Validation plan

- `uv run pytest tests/agent/test_secrets_masker.py -q`: unchanged pass count (the file runs in the full
  suite; no case names the moved module).
- `uv run python tools/detect_stale_references.py` and `tools/check_docs_consistency.py` see no stale claim
  pointing at the old home (AC-6).

## Completion criteria

- The file contains no remaining statement placing `_redact_remote_url` in `repository_state.py`, and its
  masking cases pass unchanged.

## Out of Scope

- Any change to masking cases, fixtures, or the masker itself (`scripts/` code is not touched by this row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `:296` citation comment | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 citation comment repointed, sentence unchanged |
| 2 | Run the validation: the file's own pytest run and the stale-reference check | Completed | 20261213-190030 | 20261213-190030 | AC-6 AC-6 pass, 99 passed, stale-reference check clean on the file |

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
- **Requirement ID**: REQ-006 (test-side references follow the moved names)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `tests/agent/test_secrets_masker.py`
