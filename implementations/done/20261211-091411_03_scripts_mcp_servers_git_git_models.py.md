## Goal
Validate `allowed_repo_paths` at config load and add the `extra` policy to the Git request models (REQ-001, config-load root rule; REQ-004, model policy).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — sequencing dependency; this row is the first definition of the shared contract and the pull-preview plan re-reads the file before editing.
- Roots must exist at load (fail closed), per the Plan's UNK-02 recommendation; the request-time containment check stays.
- Per UNK-04 the recommended rule canonicalizes a `~` entry at load and fails on a relative, non-canonical, or duplicate entry; the recorded decision is stated in the config inventory document.
- `normalize_path()` (row 06, not yet landed at this row's `seq`) is assumed to expand a leading `~` and return the canonical absolute path, because this row's Procedure replaces `os.path.expanduser` with that single call; the load-time rules compare the raw entry against the returned form so a relative or non-canonical spelling is refused rather than resolved.
- Load-time failures raise `shared.config_field_types.ConfigFieldTypeError` with the field path `allowed_repo_paths[<index>]` and the content rule name, matching the `shell_models.py` precedent (`:203,219`), so the test row asserts the typed config-load error rather than message text.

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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-142300 | 20261211-143600 | Files: scripts/mcp_servers/git/git_models.py; 3a: freshness flag is the issue committed after plan revision; plan frozen enumeration governs code names |
| 2 | Add or update tests per Validation plan | N/A | — | — | Tests are other Plan rows. N/A: tests are other Plan rows (row 14). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-174200 | 20261211-174200 | Gates pass except the allowed red in Blocker Log; awaiting the end-of-plan-batch full-suite run. plan-batch end run: full suite 124 failed / 19157 passed / 1 skipped: every failure is a sibling-plan row or the pre-existing memory-surface inventory failures; no failure in this unit files. diff-cover 90% (exit 0). diff-cover on this file 95.8%. The allowed red in the Blocker Log is resolved. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. N/A: documentation rows are other Plan rows. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 3 | Allowed red, batch mode (plan batch): `uv run pytest tests/mcp_servers/git/test_git_models.py` fails at collection with `ImportError: cannot import name 'normalize_path' from 'mcp_servers.git.repository_state'`, and mypy reports the same `attr-defined`. Both are attributed to `normalize_path()`, created by row 06 of the same Plan (`scripts/mcp_servers/git/repository_state.py`), which runs later in `seq` order. A second allowed red is the existing characterization cases at `tests/mcp_servers/git/test_git_models.py:25,38`, which now fail because a relative entry, a duplicate, and a nonexistent root are refused at load; row 14 updates them. Resolved by the end-of-plan-batch full-suite run. | No (awaits end-of-plan-batch run) | — |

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
