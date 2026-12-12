## Goal
Pin the two redaction forms the Git boundary produces, so the document and the tests agree on which layer keeps a raw path out of a record (REQ-005, AC-5).

## Scope
**Release unit**: guard and branch tests

## Assumptions
- The single value-normalization authority is in `scripts/audit_store/events.py` and hashes a value only when it already has path or URL shape; the Git boundary's `requested_target` is the output of the local mask at `scripts/mcp_servers/git/git_server.py:180-192`, which is `***` or `***` plus the last two segments and never starts with `/`, so it is carried as text. Verified at HEAD `31b542d65`: the authority returns the masked text unchanged and hashes a raw absolute path.
- The existing pins in this module cover the token-shaped and URL-shaped forms for other consumers at `tests/mcp_servers/test_audit_redaction.py:123`, `:142`, `:172` and the helper's hash branch at `TestPathIdentifier` at `:181`; none of them runs through the Git boundary, so this row adds that case.
- `tests/audit_store/test_events.py:199` already pins the authority's hash branch for a raw path value, so the new case does not re-decide that rule; it records which layer produces which form for the Git boundary.
- The persisted form asserted here is the masked text, not a hash (UNK-02, confirmed by the owner on 20261212 with the recommended option): the mask runs before the single normalization authority, whose `carry_value()` matches only a value already in path or URL shape. The case pins both forms so the choice stays visible.
- This row is a standalone document because no other row names it in its `Related Tests` cell.
- Plan-level overlap (`tools/check_plan_target_overlaps.py`): compatible — no sibling plan edits this module.

## Design decisions
- The case builds the guard with the git service key through `build_audit_fixture(service="git")`, so the record it reads is the one the Git boundary's shape would produce, while the module stays a unit test of the shared contract rather than a server integration test.
- The assertions are on the persisted value form, not on the mask helper itself: no raw path segment may appear, and the two forms are asserted separately so a future change that moves hashing from the authority to the boundary is visible.

## Alternatives considered
- Asserting that the masked value is re-hashed: rejected — the authority does not hash it, so such a case would fail against the current contract and would encode a rule the Plan explicitly does not add.
- Adding the case in `tests/mcp_servers/git/test_git_security_compliance.py`: rejected — that row already owns the record-content assertion for live calls, and this module is where the two forms are pinned.

## Implementation
### Target file
`tests/mcp_servers/test_audit_redaction.py`
### Procedure
Add `TestGitBoundaryRequestedTarget (new)` after `TestPathIdentifier` at `tests/mcp_servers/test_audit_redaction.py:181`, with two cases: `test_the_masked_value_the_git_boundary_supplies_is_carried_as_text (new)` asserts the persisted `requested_target` equals the masked form with no raw path segment, and `test_a_raw_absolute_path_reaching_the_authority_is_carried_as_sha256_hex (new)` asserts a raw path-shaped value entering the same field is 64 hexadecimal characters and does not contain the path.
### Method
Both cases emit through the guard built on the git-key fixture and read the persisted `details_json` entry, following the existing guard cases at `tests/mcp_servers/test_audit_redaction.py:41-57`; the masked value is supplied as the boundary produces it and the raw value as the boundary would have supplied it before the mask.
### Details
Current shape at HEAD `31b542d65`: the module is 228 lines with `TestAuditEmission` at `:40`, `TestHashQueryValue` at `:88`, `TestRedactUrl` at `:106`, `TestPathIdentifier` at `:181`; the module fixture at `:24` binds the web-search service key, so the Git case needs its own fixture call.

Line drift recorded at execution (20261212): the module is 295 lines (11,634 B); `TestAuditEmission` is at `:42`, `TestHashQueryValue` at `:90`, `TestRedactUrl` at `:108`, `TestPathIdentifier` at `:183`, and the new `TestGitBoundaryRequestedTarget` after it at `:229` with the two cases at `:254` and `:274`. The cited pins inside `TestRedactUrl` are now at `:122`, `:144`, and `:172`, and the authority's hash-branch pin in `tests/audit_store/test_events.py` is at `:223` rather than the recorded `:199`. The module fixture at `:26` binds the web-search key, so the class uses its own `git_audit` fixture built through `build_audit_fixture(service="git")`. 43 cases pass with `-p no:randomly`, ruff clean.

## Compatibility considerations
No existing assertion changes; the module's behavior lock for the other consumers stays as it is. The case is inside the declared release unit because the guard's single emission path is what the test reads.

## Security considerations
N/A: test only; the values are literal paths, not production paths.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Target | Strategy | Command | Expected |
|---|---|---|---|
| `tests/mcp_servers/test_audit_redaction.py` | Unit | `uv run pytest tests/mcp_servers/test_audit_redaction.py` | The masked Git value is carried as text with no raw segment, and a raw path-shaped value is carried as sha256 hex |
| All changed files | Full sequence | `uv run python tools/run_validation_gates.py` | Lint, type, security, and coverage gates pass; diff-cover above 90% on the changed lines |

## Completion criteria
The two forms the Git boundary produces are pinned in this module, and no existing case changed meaning.

## Out of Scope
The record-content assertion for live Git calls (`tests/mcp_servers/git/test_git_security_compliance.py`, a companion of the code row of this Plan), and the normalization authority itself, which is a reference file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212 | 20261212 | Part of the declared release unit. `TestGitBoundaryRequestedTarget` added after `TestPathIdentifier`, both cases emit through the guard on the git-key fixture. |
| 2 | Add or update tests per Validation plan | Completed | 20261212 | 20261212 | This row is the test change; 43 passed with `-p no:randomly`, ruff clean, no existing case changed meaning. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212 | 20261212 | Covered by the batch run of `tools/run_validation_gates.py`; `check_mock_patch_targets.py` and `check_test_taxonomy.py` pass. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation rows are other Plan rows. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: `issues/done/20261207-121309_gitreview005_git-audit-exactly-once.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-082427_gitreview005_git-audit-exactly-once.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111758
- **Related target files**: `tests/mcp_servers/test_audit_redaction.py`
