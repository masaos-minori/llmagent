# Implementation Procedure: `tests/mcp_servers/git/test_git_write_postconditions.py`

## Goal
- Rebuild the module's three concrete-repository cases so they prove their Stage 7 postcondition without patching out the remote-authorization gate, delete the three `patch("mcp_servers.git.format_output._authorize_remote")` sites, stop `_config` from declaring a refused remote form as allowed, and add exactly one new passing composition case that runs the unpatched gate against a real repository with accepted-form remote URLs.

## Scope
**Release unit**: N/A: not part of a release unit (the Plan's `### Release units` is `N/A`; each step leaves the module green on its own)

## Assumptions
- All line numbers cited below are at HEAD `3d4600774` (the Plan's Evidence revision). `check_evidence_freshness.py check` reported `changed: 0`; its single `uncommitted:` entry is the staged `close-issue` rename of the source Issue (content unchanged), so no cited code fact needed re-verification at Step 3a.
- The shape split is the owner-approved recommendation recorded in the Plan (`Design`, UNK-01): shape (a) (real local Git operation driven outside the formatter, gate never entered) for the two postcondition cases; shape (b) (full formatter path, gate unpatched, mutating CLI mocked) for the one new composition case.
- Hosts under the RFC 2606 reserved `.invalid` TLD are unroutable; the composition and timeout cases mock every `git` CLI subprocess, so no case can reach a network (Plan Assumption).
- `git pull origin <branch>` against an origin whose ref equals local HEAD reports "Already up to date." and leaves the worktree clean; `_reconcile_pull` (`scripts/mcp_servers/git/repository_state.py:557-588`) then passes on the fresh post snapshot's conflict/merge facts. Rebuild step 2 depends on this; step 2's run confirms it.
- `tools/check_mock_patch_targets.py` accepts `patch("mcp_servers.git.repository_state.query_remote_ref_shas", ...)` because the patch names the defining module and `_reconcile_push` resolves the symbol through module globals at call time; if the gate reports a false positive, the documented `# mock-patch-ok: <reason>` dismissal is the recorded remedy (Plan Risks).

## Design decisions
- Authorization wiring and postcondition evidence are tested by composition, not by substitution: the new case registers an accepted-form `origin` and an unregistered-form-match `mirror` on one real repository, so one case proves both directions — the gate admits the allowlisted identity and refuses the other before any mutating call.
- The rebuilt passing cases assert verdicts (Stage 7 `result.ok`, captured remote-ref equality, `killpg` pid, outcome, and condition pins), never message text (Issue constraint; module comment at `tests/mcp_servers/git/test_git_write_postconditions.py:458-459`).
- The mutating CLI stand-in is a single `MagicMock` installed at `mcp_servers.git.format_output.subprocess.Popen`: it answers fetch, merge, push, and the `_fast_forward_ancestor` `wait()` (returncode 0, `wait` 0, `communicate` `("", "")`), so `format_pull`/`format_push` run end to end without a reachable remote (`scripts/mcp_servers/git/format_output.py:329-377`).
- The push leg's remote-ref evidence is supplied by patching `mcp_servers.git.repository_state.query_remote_ref_shas` at its defining module with `{"refs/heads/master": <local HEAD sha>}`, the key form `_reconcile_push` reads after `_normalize_branch_name` (`scripts/mcp_servers/git/repository_state.py:628-645`).

## Alternatives considered
- Shape (b) for all three cases: rejected — it would replace the module's only real-`git`-objects postcondition evidence with mocked CLI in all three cases and dilute the Stage 7 coverage the module owns (Plan `Design`).
- Shape (c) (relax `_ACCEPTED_REMOTE_SCHEMES`, or a production test-only hook/env switch): forbidden by the Issue's constraints.
- Placing the composition case in `tests/mcp_servers/git/test_format_output.py`: rejected in the Plan (UNK-03) — that module owns gate unit semantics on a mocked repository; AC-4's mutation criterion needs gate + real repository + Stage 7 in one case, which is this module's subject.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_write_postconditions.py`

### Procedure
1. Correct the fixture config: change `_config` (`:82-88`) to take only `repo_dir` and to build `GitConfig(allowed_repo_paths=[repo_dir], read_only=False)` with no `allowed_remote_urls` argument (the field defaults to `[]`, `scripts/mcp_servers/git/git_models.py:149`); drop the `remote_url` parameter from `_service` (`:407-414`) and update its five call sites (`:433`, `:467`, `:482`, `:539`, and any other `_service(repo_dir, "")`). The three guard patches are still in place at this step, so the module stays green (REQ-004).
2. Rebuild `test_passes_without_conflicts` (`:268-285`) in shape (a): keep the `origin_remote` fixture, push the branch to origin with `repo.git.push("origin", branch)` so the remote ref exists and equals HEAD, then run `_run(repo_dir, "git_pull", lambda state: lambda: state.repo.git.pull("origin", branch), requested_branch=branch, requested_remote="origin")` — the public `state.repo` property is what the module already uses (`:299`); keep `assert result.ok is True` and `assert result.post_state is not result.repository_state`; delete the guard patch, its rationale comment (`:274-277`), and the now-unused `req`/`cfg` locals (REQ-001, REQ-005).
3. Rebuild `test_passes_when_the_remote_ref_equals_local_head` (`:326-344`) in shape (a): run the real local `repo.git.push("origin", branch)` (the pattern of `test_fails_when_the_remote_ref_differs_from_local_head` at `:350-352`), then `_run(repo_dir, "git_push", lambda state: lambda: "no push performed", requested_branch=branch, requested_remote="origin")`; assert `result.ok is True`, `result.post_state is not result.repository_state`, and the remote-ref equality evidence Stage 7 read (`git.Repo(origin_remote).head.commit.hexsha == result.post_state.head_commit_hexsha`); delete the guard patch and its comment (`:331-335`) (REQ-002, REQ-005).
4. Rebuild `test_timeout_path_releases_the_handle` (`:491-530`): take only `repo_dir` (drop the `origin_remote` parameter), register `origin` with the module constant `_AUTHORIZED_URL` (new) via `repo.create_remote`, build the case config with `allowed_remote_urls=[_AUTHORIZED_URL]`, keep the `subprocess.Popen` and `os.killpg` patches and every assertion (`killpg` pid, `WriteOutcomeError.outcome == CONFIRMED_NOT_APPLIED`, `condition == _MISMATCH`, `recorded`), delete the guard patch, and rewrite the comment (`:515-516`) to state that the gate is exercised — the registered remote is in an accepted form and its identity is the exact allowlist entry (REQ-003, REQ-005).
5. Add the one composition case (REQ-006) in a new class `TestRemoteAuthorizationComposedWithRealRepositories` (new) after `TestHandleReleaseOnEveryPath`, per the `Details` sketch: unpatched gate, accepted-form `origin` and non-matching `mirror`, one `MagicMock` Popen stand-in, patched `query_remote_ref_shas` for the push leg, unauthorized legs asserting the `remote_not_allowed` code and `popen.assert_not_called()`. Add no new `patch("mcp_servers.git.format_output._authorize_remote")` site anywhere.
6. Check module imports after the rebuilds: `format_pull`/`format_push` (`from mcp_servers.git.format_output import ...`) may become unused; remove only imports ruff reports (`F401`) in this file.

### Method
- Steps 1-5 each end with `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -q` green (22 passed through step 4, 23 after step 5); this keeps every step independently revertable (Plan Assumption).
- Shape (a) never calls `format_pull`/`format_push`, so `_authorize_remote` is not reached and needs no config entry; shape (b) calls them through the service pipeline, so its config carries the exact accepted-form entry.
- `_reconcile_pull` (`scripts/mcp_servers/git/repository_state.py:557-588`) reads only the fresh post snapshot's local facts — no remote query — which is why the rebuilt pull cases need no allowlist entry (Plan UNK-02).
- The composition case's unauthorized legs are the AC-4 detectors: deleting the gate call at `scripts/mcp_servers/git/format_output.py:393` lets the unauthorized pull leg reach the mocked CLI, and at `:438` the unauthorized push leg does, so `popen.assert_not_called()` flips red in both mutation checks.

### Details
- Module-level constants next to `_UNVERIFIABLE`/`_MISMATCH` (`:118-119`):
  ```python
  _AUTHORIZED_URL = "https://origin.invalid/demo.git"
  _UNAUTHORIZED_URL = "https://mirror.invalid/demo.git"
  ```
- Step 4 case body changes at `:492-530`: signature `(self, repo_dir: str) -> None`; after the spy, `repo = git.Repo(repo_dir); repo.create_remote("origin", _AUTHORIZED_URL)`; `cfg = GitConfig(allowed_repo_paths=[repo_dir], read_only=False, allowed_remote_urls=[_AUTHORIZED_URL])`; the `GitService(...)` construction and the `with (spy, patch(...Popen...), patch(...killpg...))` block keep their current shape minus the guard patch; `svc.git_pull({"repo_path": repo_dir, "remote": "origin", "branch": "master"})` unchanged.
- Step 5 sketch (assert verdicts and call counts, not message text):
  ```python
  class TestRemoteAuthorizationComposedWithRealRepositories:
      """REQ-006/AC-4: the unpatched gate and Stage 7 compose on a real repository."""

      @pytest.mark.asyncio
      async def test_gate_and_postcondition_compose_on_a_real_repository(
          self, repo_dir: str
      ) -> None:
          repo = git.Repo(repo_dir)
          repo.create_remote("origin", _AUTHORIZED_URL)
          repo.create_remote("mirror", _UNAUTHORIZED_URL)
          cfg = GitConfig(
              allowed_repo_paths=[repo_dir],
              read_only=False,
              allowed_remote_urls=[_AUTHORIZED_URL],
          )
          svc = GitService(
              allowed_repo_paths=cfg.allowed_repo_paths,
              read_only=cfg.read_only,
              max_log_entries=cfg.max_log_entries,
              _config=cfg,
          )
          proc = MagicMock()
          proc.communicate.return_value = ("", "")
          proc.returncode = 0
          proc.wait.return_value = 0
          with patch(
              "mcp_servers.git.format_output.subprocess.Popen", return_value=proc
          ) as popen:
              result = await svc.git_pull(
                  {"repo_path": repo_dir, "remote": "origin", "branch": "master"}
              )
              assert isinstance(result, str)
              assert popen.called
              popen.reset_mock()
              head_sha = git.Repo(repo_dir).head.commit.hexsha
              with patch(
                  "mcp_servers.git.repository_state.query_remote_ref_shas",
                  return_value={"refs/heads/master": head_sha},
              ) as remote_query:
                  pushed = await svc.git_push(
                      {"repo_path": repo_dir, "remote": "origin", "branch": "master"}
                  )
              assert isinstance(pushed, str)
              assert remote_query.called
              assert popen.called
              popen.reset_mock()
              with pytest.raises(GitPolicyError) as exc_info:
                  await svc.git_pull(
                      {"repo_path": repo_dir, "remote": "mirror", "branch": "master"}
                  )
              assert exc_info.value.code == "remote_not_allowed"
              popen.assert_not_called()
              with pytest.raises(GitPolicyError) as exc_info:
                  await svc.git_push(
                      {"repo_path": repo_dir, "remote": "mirror", "branch": "master"}
                  )
              assert exc_info.value.code == "remote_not_allowed"
              popen.assert_not_called()
  ```
- Verify the service request keys (`remote`, `branch`) against `scripts/mcp_servers/git/git_server.py`'s `git_pull`/`git_push` handlers before running; the timeout case (`:524-526`) already shows the pull keys.
- Rejection shape: the gate raises `GitPolicyError` (`scripts/mcp_servers/git/format_output.py:281-303`), and `WriteProtectionPipeline._execute` propagates a `GitServiceError` from the operation unchanged (`scripts/mcp_servers/git/write_protection_pipeline.py:395-398`), so the unauthorized legs read `pytest.raises(GitPolicyError)` with `exc_info.value.code` — the pattern `tests/mcp_servers/git/test_format_output.py:1054-1056` uses. The `ValueError`-with-`args[0].code` shape (`:456-460`) applies only to pipeline-stage rejections, not to the gate. Add `GitPolicyError` to the existing `mcp_servers.git.errors` import block (`:21-27`). Assert the condition code, never message text.
- Do not touch `test_pull_raises_when_the_merge_conflicts` (`:313`): it stays green either way and its vacuity is a separate owner decision (Plan UNK-04).

## Compatibility considerations
- Tests-only change: no production behavior, public API, or delivered output changes; `docs/22_mcp/mcp_04_05_git.md`'s seven cited failing-case names in this module stay byte-identical (all preserved by the rebuilds).
- No baseline entry is added or removed; the module has no entry in `tools/known_test_failures_baseline.txt` today and must have none after.
- `grep -c "format_output._authorize_remote"` on this file goes from 3 to 0; no other file uses that guard pattern in this module.

## Security considerations
- The accepted-remote-form policy is not widened: `_ACCEPTED_REMOTE_SCHEMES` and `_authorize_remote` are read-only for this procedure (temporary AC-4 mutation edits are reverted with `git checkout`).
- No real network access: every mutating CLI call in the composition and timeout cases runs through the mocked `mcp_servers.git.format_output.subprocess.Popen`; the push leg's remote query is patched; all URLs sit under the unroutable `.invalid` TLD; shape (a) cases use the local bare remote only.

## Rollback considerations
- Each Procedure step leaves the module green, so a failing step reverts with `git checkout tests/mcp_servers/git/test_git_write_postconditions.py` alone; mutation-check edits revert with `git checkout scripts/mcp_servers/git/format_output.py` or `.../repository_state.py` (per `rules/workflow-lifecycle.md` Rollback Directive).

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -v` after each Procedure step, and again with `-p no:randomly` (23 passed / 0 failed, identical result sets) (REQ-001..REQ-006).
- `grep -c "format_output._authorize_remote" tests/mcp_servers/git/test_git_write_postconditions.py` reports 0 (REQ-005).
- `uv run pytest tests/mcp_servers/git/test_format_output.py -q` stays 64 passed / 0 failed (regression guard, REQ-005/REQ-007).
- Mutation check 2 (AC-4): comment out the `_authorize_remote` call at `scripts/mcp_servers/git/format_output.py:393`, run the composition case (must fail), `git checkout scripts/mcp_servers/git/format_output.py`; repeat at `:438`; module green again after each revert.
- Mutation check 1: relax the push ref-equality verdict in `scripts/mcp_servers/git/repository_state.py` so a stale ref passes, run `uv run pytest tests/mcp_servers/git/test_git_write_postconditions.py -k test_fails_when_the_remote_ref_differs_from_local_head` (must fail), `git checkout scripts/mcp_servers/git/repository_state.py`.
- Census: `uv run pytest tests/mcp_servers/git/ -q -p no:randomly` reports 581 passed / 0 failed (before: 580) (REQ-007).
- Full sequence per `rules/toolchain.md`, including `uv run python tools/run_validation_gates.py` (covers `check_mock_patch_targets` and `check_test_taxonomy`) and the baseline comparison (`tools/compare_test_baseline.py`: no new entry, no fixed entry for this module).

## Completion criteria
- AC-1: module reports 0 failed (23 passed after step 5) and the guard-patch grep counts 0.
- AC-2: no fixture or case writes a refused remote form into `allowed_remote_urls`.
- AC-3: the clean pull, push ref-equality, and timeout handle-release facts are each proven by a named passing test with the guard patch removed.
- AC-4: the one new composition case exists, passes, and fails under both gate-call removals.
- AC-5/AC-6: the Plan already records the ownership split and the handover; the implementation adds no second owner of any rule (no new duplicate assertions against `tests/mcp_servers/git/test_format_output.py`).

## Out of Scope
- Production code under `scripts/mcp_servers/git/` (read-only; only the temporary mutation-check edits named in the Validation plan, each reverted).
- `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_git_security.py`, `tests/mcp_servers/git/test_git_approval_independence.py`, `tests/mcp_servers/git/test_git_security_compliance.py`.
- `tools/known_test_failures_baseline.txt` as a modification target (this procedure owns no baseline entry).
- `test_pull_raises_when_the_merge_conflicts` (`:313`) — its vacuous pass is recorded for the owner in the Plan (UNK-04); rebuilding it is not part of this row.
- Any `docs/` edit: the Plan expects re-verification only, not documentation changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261212-224300 | 20261212-225100 | Files: tests/mcp_servers/git/test_git_write_postconditions.py (tests-only; procedures steps 1-6) |
| 2 | Add or update tests per Validation plan | Completed | 20261212-224300 | 20261212-225200 | 23 passed (one new composition case); module green after each procedure step |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-225200 | 20261212-232608 | grep gate 0; census 581; format_output 64; mutation checks 1/2a/2b all detected, reverted via git checkout; full suite 4 known baseline reds, 0 new/fixed; ruff/mypy/lint-imports/ast-grep/bandit/taxonomy/gates pass |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261212-232608 | 20261212-232608 | N/A expected: the Plan's Documentation Impact is `N/A expected`; re-verification of `docs/22_mcp/mcp_04_05_git.md` statements is part of the validation step N/A: no docs/ edit; the 7 failing-case names cited by docs/22_mcp/mcp_04_05_git.md confirmed present |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003, REQ-004, REQ-005, REQ-006, REQ-007
- **Source issue**: `issues/20261211-230212_gittest002_local-remote-postcondition-tests.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261212-221559_gittest002_local-remote-postcondition-tests.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-222232
- **Related target files**: `tests/mcp_servers/git/test_git_write_postconditions.py`
