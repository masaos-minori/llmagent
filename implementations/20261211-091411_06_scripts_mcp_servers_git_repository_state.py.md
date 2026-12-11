## Goal
Make the authoritative protected-branch check read the one normalization, and emit condition codes on pre- and post-condition rejections (REQ-002, one normalization; REQ-005, codes; REQ-006, agreement with the early check).

## Scope
**Release unit**: normalization set

## Assumptions
- This module owns the path-normalization function because it is the package's leaf module and every stage already imports it; `git_security.py` (another row) calls it, so no cycle is created (`skills/DESIGN.md` Import layer contract).
- Branch normalization stays the authoritative `refs/heads/<name>` lower form; the owner moves to `git_ref_validation.py` (another row) and this module calls it.
- `postcondition_unverifiable` separates an evidence gap from `postcondition_mismatch`; the write-outcome-evidence plan uses these two names, so the distinction must survive here.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; this Plan defines the codes first.

## Design decisions
- Normalization functions are pure (no I/O, no state): resolve and canonicalize a path, normalize a branch name.
- Rejections carry the code as data; the message remains redacted detail.

## Alternatives considered
- Keeping `_matches_protected` as the normalization owner: rejected, it is a consumer of the branch form, and the early check cannot import a state module.

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`
### Procedure
Replace the local `os.path.normpath` uses with the module's own canonical normalization, call the branch normalization in `_matches_protected()` (`:348-362`), and return codes at the four `[DENIED]` sites.
### Method
Add `normalize_path()` (new) as the single path form and keep `_normalize_branch_name()` (`:316-323`) as a thin call to the shared function. Pre-condition rejections carry `path_not_allowed`, `protected_branch_denied`, `dirty_worktree_denied`, or `detached_head_denied`; post-condition rejections carry `postcondition_unverifiable` or `postcondition_mismatch`.
### Details
Current shape: `_normalize_branch_name` lowercases and prefixes `refs/heads/`; `_matches_protected` normalizes the protected entries and never matches an unset list, which the fail-closed convention requires. Four `[DENIED]` sites in this module.

### Companion test files
- `tests/mcp_servers/git/test_repository_state.py`
  - Procedure: assert the code on pre- and post-condition rejections and replace the conditional assertion forms.
  - Validation: `uv run pytest tests/mcp_servers/git/test_repository_state.py`.

## Compatibility considerations
Widest fan-in in the Git package (six importers), so the change is internal: function shapes stay, only the reason value becomes a code. Tests in `tests/mcp_servers/git/test_git_write_postconditions.py` read the same codes.

## Security considerations
No relaxation: an unset protected list still never matches, and an unverifiable postcondition still fails closed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/repository_state.py` | Unit | `uv run pytest tests/mcp_servers/git/test_repository_state.py tests/mcp_servers/git/test_git_write_postconditions.py` | Pre- and post-condition rejections carry the code; no conditional assertion remains |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
The early and the authoritative protected-branch checks agree on a case-variant or `refs/heads/`-prefixed spelling, and every rejection in this module carries a registered code.

## Out of Scope
The reconciliation and timeout behaviour (the push-verification plan) and the outcome-attribution rules (the write-outcome-evidence plan).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan (companion) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Pending | — | — | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-002` (one path normalization), `REQ-005` (stable condition codes), `REQ-006` (one protected-branch normalization)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/repository_state.py`, `tests/mcp_servers/git/test_repository_state.py`
