## Goal
Read the shared path normalization at startup posture and tool availability, and return condition codes instead of `[DENIED]` text (REQ-002, one normalization; REQ-005, code-carrying rejection).

## Scope
**Release unit**: normalization set

## Assumptions
- The reason pair is the shared `Rejection` (code + detail) defined in `scripts/mcp_servers/git/errors.py` (the row that owns the rejection contract), and `OK_REJECTION` is the pair a passed guard reports. Procedures 04 and 06 use the same shape.
- This module does not own path normalization; it calls the single form defined by `repository_state.py` (another row of this Plan), which this module already imports, so the import graph stays acyclic.
- The fail-closed empty-list convention stays: an empty `allowed_repo_paths` denies all and is checked before containment.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency with the sibling Git MCP plans on the shared test module.

## Design decisions
- Posture, availability, and request time read the same normalized value, so a path accepted at one stage cannot be rejected at another.
- The returned reason is the registered code (`path_not_allowed`, `validation_error`) plus redacted detail, not a `[DENIED]` string.

## Alternatives considered
- Normalizing at request time only: rejected, the startup posture check would still disagree, which is the drift the Plan removes.

## Implementation
### Target file
`scripts/mcp_servers/git/git_security.py`
### Procedure
In `is_within_allowed_paths()`, replace the local `os.path.normpath(resolved)` (`:66`) with the shared normalization call, and return codes for the four rejections.
### Method
Keep the function's `(ok, reason)` shape; the code is the first element of the contract the caller reads. Use the canonical value stored by config load rather than re-resolving.
### Details
Current shape (`:59,64,74` plus the allowlist entry): `[DENIED] allowed_repo_paths is empty`, `[DENIED] repo_path not in allowed paths`. Four `[DENIED]` sites in this module.

### Companion test files
- `tests/mcp_servers/git/test_git_security.py`
  - Procedure: replace exact-message assertions with code assertions and add the equivalent-spelling cases.
  - Validation: `uv run pytest tests/mcp_servers/git/test_git_security.py`.

## Compatibility considerations
Tests that assert `[DENIED]` text change in the companion rows; the human-readable message remains as detail, so operator logs keep their content.

## Security considerations
No relaxation: containment and the fail-closed empty-list rule are unchanged; only the spelling of the reason changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_security.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_security.py tests/mcp_servers/git/test_git_security_validation.py` | Posture, availability, and request time return the same code |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
One normalization value is read at config load, posture, availability, and request time, and every rejection here carries a registered code.

## Out of Scope
The normalization functions (other rows of this Plan) and the remote-identity rule (the formatter row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-150833 | 20261211-150833 | is_within_allowed_paths() reads repository_state.normalize_path() and returns Rejection(code, detail); the four sites now carry path_not_allowed (empty list, unresolvable path, not in allowed paths), read_only_denied, protected_branch_denied. The function-level PurePosixPath import moved to the module imports; os is no longer used. |
| 2 | Add or update tests per Validation plan (companion) | N/A | — | — | Companion test rows are other Plan rows (procedures 16 and the missing test_git_security.py row). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-150833 | 20261211-174200 | Fast gates pass for this file except the allowed red: repository_state has no normalize_path() yet (procedure 06 owns it). Full sequence deferred to the normalization-set end-of-unit run. normalization set end run: full suite 150 failed / 19130 passed / 1 skipped, every failure a sibling-plan row or the pre-existing memory-surface inventory failures; diff-cover 90% (exit 0). |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. Documentation rows are other Plan rows (procedures 10, 11, 12). |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 1 | `normalize_path()` is procedure 06's deliverable; this row calls it, so the module reports `Module has no attribute "normalize_path"` until that row lands. | No | — |
| 3 | `scripts/mcp_servers/git/git_service.py:134` keeps the `tuple[bool, str]` annotation while the delegate now returns `tuple[bool, Rejection]`. `git_service.py` is a Reference File of this Plan (MUST NOT be modified) and a target row of sibling plan gitreview002, which runs after this Plan, so the annotation is not changed here. | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-002` (one path normalization), `REQ-005` (stable condition codes)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_security.py`, `tests/mcp_servers/git/test_git_security.py`
