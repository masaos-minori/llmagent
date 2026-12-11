## Goal
Make the authoritative protected-branch check read the one normalization, and emit condition codes on pre- and post-condition rejections (REQ-002, one normalization; REQ-005, codes; REQ-006, agreement with the early check).

## Scope
**Release unit**: normalization set

## Assumptions
- The reason pair is the shared `Rejection` (code + detail) defined in `scripts/mcp_servers/git/errors.py` (the row that owns the rejection contract), and `OK_REJECTION` is the pair a passed guard reports. Procedures 04 and 05 use the same shape.
- Because the module now owns the path form, `snapshot()` stores the normalized value in `path`, so the pipeline, the audit record, and the post-condition comparison read the same form config load stored (REQ-002). This is an intended behaviour change: a symlinked or `~`-spelled input now appears in `state.path` in canonical form.
- This module owns the path-normalization function because it is the package's leaf module and every stage already imports it; `git_security.py` (another row) calls it, so no cycle is created (`skills/DESIGN.md` Import layer contract).
- Branch normalization stays the authoritative `refs/heads/<name>` lower form; the owner moves to `git_ref_validation.py` (another row) and this module calls it.
- `postcondition_unverifiable` separates an evidence gap from `postcondition_mismatch`; the write-outcome-evidence plan uses these two names, so the distinction must survive here.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; this Plan defines the codes first.

## Design decisions
- Normalization functions are pure in the sense that they hold no state: `normalize_branch_name()` is a pure string form, and `normalize_path()` reads the filesystem only to resolve symlinks, which is the same read `git_security._resolve_repo_path()` already performs, so the two stages agree on one value.
- Rejections carry the code as data; the message remains redacted detail.
- Post-condition codes follow one rule: an evidence gap (a value that cannot be read) is `postcondition_unverifiable`, a failed comparison between the pre- and post-operation snapshots is `postcondition_mismatch`.

## Alternatives considered
- Keeping `_matches_protected` as the normalization owner: rejected, it is a consumer of the branch form, and the early check cannot import a state module.

## Implementation
### Target file
`scripts/mcp_servers/git/repository_state.py`
### Procedure
Add the module's own canonical path form and read it at the snapshot, call the branch normalization in `_matches_protected()`, and return codes at the four `[DENIED]` sites.
### Method
Add `normalize_path()` (new) as the single path form, used by `snapshot()` when it stores the path and by `git_security.py` (another row of this Plan); keep `_normalize_branch_name()` (`:316-323`) as a thin call to the shared function in `git_ref_validation.py` (procedure 04). Rejections carry `refspec_not_allowed` (ref-option injection), `protected_branch_denied`, `dirty_worktree_denied`, or `detached_head_denied`; post-condition rejections carry `postcondition_unverifiable` or `postcondition_mismatch`.
### Details
Verification against the current source corrected two claims: this module has no `os.path.normpath` call (the local form the Plan names is `git_security.py:66`, another row, which now calls `normalize_path()`), and it has no path rejection, so `path_not_allowed` does not appear here — the four sites are `verify_authorization()` (ref option, protected branch) and `verify_preconditions()` (dirty worktree, detached HEAD). `_normalize_branch_name` lowercases and prefixes `refs/heads/`; `_matches_protected` normalizes the protected entries and never matches an unset list, which the fail-closed convention requires.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-151359 | 20261211-151359 | normalize_path() added as the package's single path form and read at snapshot(); _normalize_branch_name() is now a thin call to git_ref_validation.normalize_branch_name(); the four sites and the postcondition branches return Rejection with the codes recorded in Method. |
| 2 | Add or update tests per Validation plan (companion) | N/A | — | — | Companion test rows are other Plan rows (this row has no procedure document in the processed list; the sibling plan gitreview007 procedures cover them). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-151359 | 20261211-174200 | Fast gates pass (ruff/format, bandit, lint-imports 10 kept, 12 static checkers). Targeted run tests/mcp_servers/git/test_repository_state.py is 39 failed / 99 passed: every failure is a text pin on the reason value, owned by the sibling plan gitreview007 rows. Full sequence deferred to the normalization-set end-of-unit run. normalization set end run: full suite 150 failed / 19130 passed / 1 skipped, every failure a sibling-plan row or the pre-existing memory-surface inventory failures; diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Type findings remain in Reference Files of this Plan that read the reason as text: `write_protection_pipeline.py:180,191,254` and `git_service.py:134`. Both are target rows of sibling plan gitreview002 (`20261211-093707_05`, `20261211-093707_02`), which runs after this Plan, so they are not modified here. | No | — |
| 3 | `format_output.py:128,189` call `GitPolicyError` with one argument, which the code-carrying signature (procedure 02) now requires; that row is procedure 07 of this Plan. | No | — |
| 3 | Text pins in `tests/mcp_servers/git/test_repository_state.py` (38 failures) and `tests/mcp_servers/git/test_git_write_postconditions.py` (1 failure) read the reason as a string; both rows are covered by sibling plan gitreview007 procedures (`20261211-131037_3`, `20261211-131037_4`). | No | — |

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
