## Goal

Follow the move through `tests/mcp_servers/git/test_git_security_compliance.py`: read `PostconditionResult`
from `scripts/mcp_servers/git/write_reconciliation.py` and repoint the two `monkeypatch.setattr` module-object
sites that patch `query_remote_ref_shas` onto the `repository_state` module object onto the new module, so the
two-remote authorization cases keep intercepting the real query (REQ-006: test-side follow-through; AC-2, AC-7).

## Scope
**Release unit**: extraction-and-follow

- In scope: the module-level import at `:33` and the two patch sites at `:3012` and `:3061-3065`, plus the two
  function-local import lines that bind the module objects (`:2989`, `:3043`).
- Out of scope: every other case — the file's error-code pins (`GIT_DOMAIN_ERROR_CODES` inventory), the 19
  cases ADR-012 cites, and the 11 function-local `from mcp_servers.git.repository_state import RepositoryState`
  lines (e.g. `:1126`, `:1206`, `:3190`), which stay because `RepositoryState` stays (REQ-002).

## Assumptions

- Anchors verified at HEAD `5500478af` (file 144,326 B): `:33` is
  `from mcp_servers.git.repository_state import PostconditionResult, RepositoryState`; `:2989` and `:3043` bind
  `repository_state` via `from mcp_servers.git import format_output, git_server, repository_state`; the patch
  sites are `monkeypatch.setattr(repository_state, "query_remote_ref_shas", ..., raising=False)` at `:3011-3013`
  and `:3060-3065`.
- `raising=False` is why a left-behind target fails silently instead of loudly: the patch would set a new
  attribute on `repository_state` while the moved code reads its own module global — the exact failure mode
  AC-7 exists to catch, and the reason these sites are mandatory edits.

## Design decisions

- Patch the defining module object (`write_reconciliation`) rather than convert the sites to string-target
  `patch()`: the cases pass function answers (`answer`, a lambda over `facts`) that must land where the moved
  `_reconcile_push` looks up `query_remote_ref_shas` (the Plan's row-10 wording: "repoint ... onto the new module").

## Alternatives considered

- Leaving the sites with `raising=False` as an inert extra attribute: rejected — the two-remote cases would
  then run a real `git ls-remote` against fixture remotes and the authorized-set assertion (`queried` list)
  would no longer hold; `tools/check_mock_patch_targets.py` also flags the stale name (AC-7).

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`

### Procedure
1. Split `:33`: keep `RepositoryState` from `mcp_servers.git.repository_state`; import `PostconditionResult`
   from `mcp_servers.git.write_reconciliation`.
2. At `:2989` and `:3043`, extend the local import to
   `from mcp_servers.git import format_output, git_server, repository_state, write_reconciliation` (the
   module object is needed for `monkeypatch.setattr`).
3. Repoint the first argument of the two patch sites from `repository_state` to `write_reconciliation`
   (`:3012` and `:3061`), keeping each `answer`/lambda, its `facts` mapping, and `raising=False` unchanged.

### Method
- Mechanical follow-through; the two cases are the authorization proof that the bounded query answers only a
  remote the identity gate already accepted, so re-run them in isolation before the full census.

### Details
- The surrounding neutralizations stay untouched: only the query interception point moves.
  `format_output` is patched at `tests/mcp_servers/git/test_git_security_compliance.py:2999-3004`.
  `format_output` is patched again at `tests/mcp_servers/git/test_git_security_compliance.py:3054-3059`.
- `PostconditionResult` is named by these classes' assertions (the `postcondition_unverifiable` gap for an
  unauthorized remote name); the repointed import keeps those pins identical.

## Compatibility considerations

- This is the highest-churn git test file (12 commits in 30 days, Affected areas row): land this edit in the
  Phase 3 batch so no concurrent change carries the old target; `tools/check_mock_patch_targets.py` runs in
  the same batch.

## Security considerations

- `N/A: no assertion is weakened; the authorized-set (`queried`) assertions and the rejection pins stay byte-identical.`

## Rollback considerations

- `N/A: revert the commit` (unit `extraction-and-follow`: revert with the Phase 2/3 members together).

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -q`: unchanged pass count (AC-2).
- `uv run python tools/check_mock_patch_targets.py`: no finding for `query_remote_ref_shas` on either site;
  no `# mock-patch-ok:` dismissal added (AC-7).
- Full census `uv run pytest tests/mcp_servers/git/ -p no:randomly -q` at `581 passed, 0 failed` and
  `uv run python tools/compare_test_baseline.py` at `new failures: 0` (AC-2).

## Completion criteria

- No `monkeypatch.setattr` in the file names `query_remote_ref_shas` on `repository_state` anymore,
  `PostconditionResult` resolves from the new module, and the two-remote authorization cases pass with their
  recorded `queried` assertions.

## Out of Scope

- Editing any other patch site, fixture, or case in the file (REQ-006 invariant), including the
  `RepositoryState` function-level imports and the error-code inventory pins.
- The other test modules (`_06`, `_08`, `_11`) and the companions of `_03`/`_04`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Split `:33`, extend the two local imports, and repoint the two `monkeypatch.setattr` targets | Completed | 20261213-190030 | 20261213-190030 | REQ-006 REQ-006 import split at 33, both monkeypatch sites repointed onto write_reconciliation |
| 2 | No new tests: the moved-component cases stay in this file | N/A | — | — | AC-2 AC-2 no new tests, moved cases stay in this file |
| 3 | Run the validation sequence (`rules/toolchain.md`) plus the mock-patch gate | Completed | 20261213-190030 | 20261213-190030 | AC-7 AC-7 pass, 83 passed, no mock-patch finding and no dismissal added |
| 4 | No documentation edit in this document: the spec citation removal is document `_12` | N/A | — | — | N/A: docs row has its own document |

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
- **Requirement ID**: REQ-006 (test-side references follow the moved names), REQ-009 (census unchanged, no case renamed or deleted)
- **Source issue**: `issues/20261212-113251_gitrecon001_extract-git-write-reconciliation.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-073522_gitrecon001_extract-git-write-reconciliation.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-134308
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
