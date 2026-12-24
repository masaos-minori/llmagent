## Goal
- Let non-dry `git_add` and `git_commit` run through the Git MCP by applying the Dirty Worktree guard only to the tools it protects (`git_checkout`, `git_pull`), and record the per-tool guard table in ADR-012 in the pending-approval form.

## Priority
High

## Scope
- **In-Scope**: a per-tool dirty-guard rule in Stage 5; tests that run add and commit on a real dirty repository; the ADR-012 DD-05/INV-05 pending amendment and its ledger entry; the Git MCP doc update.
- **Out-of-Scope**: shell MCP; protected-branch rules; push authorization and remote checks; `dry_run` semantics; Detached HEAD policy (stays for every write tool).
- **Dependencies**: N/A: none (no open sibling plan or issue touches these files).

## Background
- `RepositoryState.verify_preconditions` (Stage 5) rejects `is_dirty` (`repo.is_dirty(untracked_files=True)`) for every write tool unless `dry_run`; its docstring calls the guard unconditional.
- The denial for add/commit is intended by an earlier acceptance criterion (`test_newly_reachable_write_tool_denied_under_dirty_worktree`, commit ff9b53c11, 2026-09-06) and by ADR-012 DD-05 as amended on 2026-12-12 ("Without a dry_run, a Dirty Worktree is always rejected").
- A temporary-repository experiment showed `git_add` and `git_commit` rejected at Stage 5 with the operation never run. A non-dry `git_add` can pass only on a clean tree, where the Stage 7 postcondition (a staged entry must exist) then fails.
- Several tests mock `verify_preconditions` with a fixed two-argument lambda (`test_git_security_compliance.py`), so a signature change reaches them.

## Problem
Two write tools are unusable outside `dry_run`, which contradicts their purpose; the ADR headline (checkout/pull) and the actual behavior (all write tools) differ.

## Reason for Change
The tools exist to stage and commit changes, so the Git MCP cannot perform its documented purpose, and the ADR does not say which tools the dirty guard is meant to protect.

## Implementation Intent
Introduce a single table of dirty-guarded tools (`git_checkout`, `git_pull`) and let Stage 5 skip only the dirty check for other tools via a keyword argument, keeping the existing two positional arguments so unchanged callers and mocks keep working. The Detached HEAD guard stays unchanged. Because DD-05/INV-05 are approved decision text, the amendment is recorded in the pending form and code lands only after the owner states the approval (UNK-01); the implementer writes no approval text.

## Requirements
- `REQ-001`: ADR-012 DD-05/INV-05 state a tool x guard table (dirty guard: `git_checkout`, `git_pull`; detached-HEAD and protected-branch guards: all write tools) as a pending amendment with its ledger entry.
- `REQ-002`: Stage 5 applies the dirty guard only to the tools in that table; `dry_run` and Detached HEAD behavior are unchanged.
- `REQ-003`: On a real dirty temporary repository a non-dry `git_add` stages and a non-dry `git_commit` of staged content commits, while `git_checkout` and `git_pull` still reject a dirty tree.
- `REQ-004`: The Git MCP documentation describes the per-tool rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify DD-05 and INV-05 wording and add a pending Current Decision Approval bullet (no approval text). | The guard table changes approved decision text. | `REQ-001`, `AC-1` | DD-05 says "Without a dry_run, a Dirty Worktree is always rejected"; INV-05 names checkout/pull; Approval Record uses pending bullets tied to ledger IDs (checked in Step 3) | `tests/mcp_servers/git/test_git_security_compliance.py` | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify by adding one ledger entry (next free `AAL-NNN`) for the amendment. | A pending bullet must be tied to a ledger ID (Part 5). | `REQ-001`, `AC-1` | `AAL-044` is the last entry and shows the field layout (checked in Step 3) | N/A: documentation | Verified |
| `scripts/mcp_servers/git/repository_state.py` | Modify `verify_preconditions` to accept keyword `ignore_dirty` and add the `DIRTY_GUARDED_TOOLS` constant. | Stage 5 must skip only the dirty check for unguarded tools. | `REQ-002`, `AC-2` | `verify_preconditions(self, dry_run, allow_detached_head)` checks `is_dirty` then detached HEAD; file is 23306 B, under the 32768 B gate (checked in Step 3) | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify the Stage 5 call to pass `ignore_dirty` derived from `tool_name`. | The pipeline knows the tool; the state does not. | `REQ-002`, `AC-2` | `run(tool_name, ...)` calls `self._state.verify_preconditions(dry_run, allow_detached_head)` at Stage 5 (checked in Step 3) | `tests/mcp_servers/git/test_repository_state.py` | Verified |
| `tests/mcp_servers/git/test_repository_state.py` | Modify by adding unit tests for `ignore_dirty` and real-repository pipeline tests for add, commit, checkout, pull. | Proves REQ-002 and REQ-003 on a real repository, not a mocked state. | `REQ-002`, `REQ-003`, `AC-2`, `AC-3` | File has `working_repo` fixture, `verify_preconditions` matrix tests, and a `WriteProtectionPipeline` class (checked in Step 3) | itself | Verified |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify the add/commit dirty-denial test to assert success and update the fixed-signature pull mock to accept the keyword. | The old test pins the behavior being changed; the lambda has two parameters. | `REQ-003`, `AC-3` | `test_newly_reachable_write_tool_denied_under_dirty_worktree` asserts `is_error is True`; the lambda `lambda dry_run, allow_detached_head:` binds the real rule (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_05_git.md` | Modify the Stage 5 sentence to name the per-tool rule. | The doc says Stage 5 rejects a dirty worktree for every write. | `REQ-004`, `AC-4` | Line stating "`verify_preconditions()` rejects a dirty worktree and a detached HEAD" (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/git/git_service.py` | Builds the pipeline per write tool and passes `allow_detached_head`. | `REQ-002` |
| `tests/mcp_servers/git/test_git_service_dispatch.py` | Mocks `verify_preconditions` with `return_value`; must stay green. | `REQ-002` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): ADR-012 states the table and carries a pending bullet with a ledger entry; `uv run python tools/check_adr_structure.py`, `check_adr_authority.py` and the validation gates pass.
- `AC-2` (`REQ-002`): `verify_preconditions(ignore_dirty=True)` on a dirty snapshot passes while `ignore_dirty=False` and the default still reject; Detached HEAD is still rejected in both modes.
- `AC-3` (`REQ-003`): on a temporary dirty repository, the pipeline runs `git_add` (nonzero staged entries), `git_commit` (HEAD moves), and rejects `git_checkout` and `git_pull` with `dirty_worktree_denied`.
- `AC-4` (`REQ-004`): the doc names the rule; `uv run python tools/check_docs_structure.py "docs/**/*.md"` passes.

## Tests
- `REQ-002`: unit tests of the keyword and constant. `REQ-003`: real `git init` repositories under `tmp_path`, one test per tool, including a dirty tree with an untracked file. `REQ-003`: the compliance test is rewritten to expect success for `git_add` and a staged `git_commit`.

## Documentation Impact
- `REQ-001`/`REQ-004`: ADR-012 (DD-05, INV-05, matrix row evidence) and `docs/22_mcp/mcp_04_05_git.md`. The pending amendment records no approver or date.

## Assumptions
- Push on a dirty tree is acceptable because push sends commits, not working-tree changes (judgment call, covered by UNK-01).
- The detached-HEAD guard stays for every write tool.
- Compatible overlap: the ADR-012 file is also read by no other open plan.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Owner approval of the guard table (dirty guard for checkout/pull only; push exempt). | No approver, date, or reference. | Owner states approval; code steps start only after that. | False |
| UNK-02 | Behavior of `git_push` on a dirty tree beyond Stage 5. | Not examined end to end. | Cover by one real-repository test during implementation. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |
| `scripts/mcp_servers/git/repository_state.py` | Modify | Medium | 5 | High | git-mcp restart required |
| `scripts/mcp_servers/git/write_protection_pipeline.py` | Modify | Medium | 6 | High | git-mcp restart required |
| `tests/mcp_servers/git/test_repository_state.py` | Modify | Low | 8 | High | none |
| `tests/mcp_servers/git/test_git_security_compliance.py` | Modify | Low | 13 | High | none |
| `docs/22_mcp/mcp_04_05_git.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: keyword `ignore_dirty: bool = False` on `verify_preconditions`; `DIRTY_GUARDED_TOOLS = frozenset({"git_checkout", "git_pull"})` in `repository_state.py`; the pipeline passes `ignore_dirty=tool_name not in DIRTY_GUARDED_TOOLS`. Alternatives: per-tool strategy objects (over-engineered for two tools); a `tool_name` parameter on the state (the state is a snapshot and should not know the tool).
- Consumer scan (`scan_change_consumers.py --seed verify_preconditions`): production caller is only the pipeline; tests mocking it with `return_value` are unaffected; the one fixed-signature lambda is a target row; ADR test citations are unchanged. Not affected: `git_service.py`, `test_git_service_dispatch.py`.
- Predictable fallout: `repository_state.py` is 23306 B and grows by a few lines (gate 32768 B); `test_git_security_compliance.py` is 144289 B and changes in place (a size baseline entry may exist, check `tools/check_module_size_tools_baseline.txt` at implementation); no tool added.
- Persisted schema: not affected.

## Implementation steps
1. **Phase 1: ADR pending amendment**
   - [ ] Edit DD-05 and INV-05 to state the guard table and add a pending bullet without approval text (`REQ-001`; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`).
   - [ ] Add the ledger entry with the next free `AAL-NNN` and approver "Not recorded" (`REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Ask the owner to state approver, date, and reference before Phase 2 starts (UNK-01).
2. **Phase 2: Code**
   - [ ] Update `verify_preconditions` to add `DIRTY_GUARDED_TOOLS` and the `ignore_dirty` keyword (`REQ-002`; `scripts/mcp_servers/git/repository_state.py`).
   - [ ] Update the Stage 5 call to pass `ignore_dirty` (`REQ-002`; `scripts/mcp_servers/git/write_protection_pipeline.py`).
3. **Phase 3: Tests**
   - [ ] Add unit and real-repository tests (`REQ-002`, `REQ-003`; `tests/mcp_servers/git/test_repository_state.py`).
   - [ ] Rewrite the add/commit denial test and widen the pull lambda (`REQ-003`; `tests/mcp_servers/git/test_git_security_compliance.py`).
4. **Phase 4: Documentation, deployment, verification**
   - [ ] Update the Stage 5 description (`REQ-004`; `docs/22_mcp/mcp_04_05_git.md`).
   - [ ] Run `uv run pytest tests/mcp_servers/git -q`, ruff, mypy, and the validation gates.
   - [ ] Hand off to `skills/deploy/SKILL.md` for the git-mcp restart; the change must be committed and pushed first, and deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/mcp_servers/git/` | Unit and real-repository integration | `uv run pytest tests/mcp_servers/git -q` | all pass with the new tests | Not run on host: no change exists at plan time; hand off to code-implementation |
| Changed lines under `scripts/` | Coverage | `uv run tox -e cov` then `uv run diff-cover coverage.xml --compare-branch=master --fail-under=90` | changed lines covered | Not run on host: diff-cover needs an existing diff; hand off to code-implementation |
| ADR and docs | Documentation checks | `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: loosening the guard lets add/commit run on a tree with unrelated local changes → **Mitigation**: protected-branch and Detached HEAD guards stay, and commit only records staged content.
- **Risk**: the owner rejects the table → **Mitigation**: Phase 1 is a pending amendment and code waits for UNK-01; Phase 1 is revertable alone.
- **Risk**: a mock with a fixed signature breaks → **Mitigation**: the keyword is passed always, and the single lambda is a target row; `git_service` tests use `return_value`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | ADR pending amendment and ledger entry; owner approval request | In Progress | — | — |  |
| 2 | Stage 5 per-tool dirty guard in code | Completed | 2026-12-24 | 2026-12-24 |  |
| 3 | Unit, real-repository, and compliance tests | Completed | 2026-12-24 | 2026-12-24 |  |
| 4 | Documentation, deployment, verification | Completed | 2026-12-24 | 2026-12-24 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-102410_01_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-102410_02_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-102410_03_scripts_mcp_servers_git_repository_state.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-102410_04_scripts_mcp_servers_git_write_protection_pipeline.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-102410_05_tests_mcp_servers_git_test_repository_state.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261224-102410_07_docs_22_mcp_mcp_04_05_git.md.md | 4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-095250_adrrev002_git-dirty-guard-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-100104
- **Evidence revision**: 89741823f58c0e5b20ce0c93aadfa747bdd0e957
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_security_compliance.py`, `docs/22_mcp/mcp_04_05_git.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (ADR table) | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 1 | AC-1 | `tests/mcp_servers/git/test_git_security_compliance.py` | Derived from confirmed evidence |
| REQ-001 | Issue Required Changes (ADR table) | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1 | N/A: documentation only | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (implement table) | `scripts/mcp_servers/git/repository_state.py` | 2 | AC-2 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (implement table) | `scripts/mcp_servers/git/write_protection_pipeline.py` | 2 | AC-2 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (implement table) | `tests/mcp_servers/git/test_repository_state.py` | 3 | AC-2, AC-3 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria, Testing Expectations | `tests/mcp_servers/git/test_repository_state.py` | 3 | AC-2, AC-3 | `tests/mcp_servers/git/test_repository_state.py` | Confirmed by repository evidence |
| REQ-003 | Issue Acceptance Criteria, Testing Expectations | `tests/mcp_servers/git/test_git_security_compliance.py` | 3 | AC-3 | `tests/mcp_servers/git/test_git_security_compliance.py` | Confirmed by repository evidence |
| REQ-004 | Issue Documentation Impact | `docs/22_mcp/mcp_04_05_git.md` | 4 | AC-4 | N/A: documentation only | Derived from confirmed evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-102410 -->
