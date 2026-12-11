## Goal
Validate `allowed_repo_paths` at config load and add the `extra` policy to the Git request models (REQ-001, config-load root rule; REQ-004, model policy).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; this row is the first definition of the shared contract and the pull-preview plan re-reads the file before editing.
- Roots must exist at load (fail closed), per the Plan's UNK-02 recommendation; the request-time containment check stays.
- Per UNK-04 the recommended rule canonicalizes a `~` entry at load and fails on a relative, non-canonical, or duplicate entry; the recorded decision is stated in the config inventory document.

## Design decisions
- Config load is the single validation boundary (`rules/coding.md`, validate at system boundaries); later stages consume the already-canonical value instead of re-normalizing it.
- The `extra` policy is `forbid`, so an undeclared argument is a typed argument-validation rejection rather than a silently defaulted field.

## Alternatives considered
- Keeping `expanduser` and normalizing at request time: rejected, it is the drift the Plan removes (four stages read the same policy).
- `extra="ignore"`: rejected, it would let an undeclared argument reach the handler with a default.

## Implementation
### Target file
`scripts/mcp_servers/git/git_models.py`
### Procedure
In `GitConfig.from_dict`, replace `os.path.expanduser` with one canonicalization call and add the load-time checks; add `model_config = ConfigDict(extra="forbid")` to the request models.
### Method
For each entry: expand `~`, resolve to a canonical absolute path, reject a duplicate of an earlier entry, reject a nonexistent path, and keep the empty-list fail-closed convention. Store the canonical form so posture, availability, and request time read the same value.
### Details
Current shape (`:72,88`): `allowed_repo_paths=[os.path.expanduser(str(p)) for p in allowed]`; `load()` already rejects an empty `protected_branches`, which is the convention to follow. No `model_config` exists anywhere in the module today.

## Compatibility considerations
A configuration that works today with a relative or duplicate root now fails at load; the shipped example (`~/llmagent`) still passes because `~` is canonicalized. The `extra` change turns previously accepted undeclared arguments into rejections, which is the documented contract change.

## Security considerations
Fail-closed: an unverifiable root is refused at the stage the documentation names, and `forbid` closes the undeclared-argument path.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `scripts/mcp_servers/git/git_models.py` | Unit | `uv run pytest tests/mcp_servers/git/test_git_models.py` | Relative, duplicate, and nonexistent roots fail at load; an undeclared argument is refused |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, coverage gates pass |

## Completion criteria
Config load is the only place a root is validated, every stored root is canonical, and the model policy rejects undeclared arguments.

## Out of Scope
The path-normalization function itself (another row of this Plan) and the remote-identity rule (the formatter row).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Add or update tests per Validation plan | Pending | — | — | Tests are other Plan rows. |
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
- **Requirement ID**: `REQ-001` (load-time root validation), `REQ-004` (published schema and `extra` policy)
- **Source issue**: `issues/done/20261207-121310_gitreview006_git-policy-config-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-072357_gitreview006_git-policy-config-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-091411
- **Related target files**: `scripts/mcp_servers/git/git_models.py`
