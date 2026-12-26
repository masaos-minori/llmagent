# Git Commit and Sync - Edge Cases

Loaded only when `workflow.md` or `SKILL.md` names a section here: the full Phase 9 report, the push route, the worktree, or the rebase.

### Security-Fix trailer

A commit that fixes a security defect carries `Security-Fix: {one-line summary}` in its trailer
block, next to the attribution trailer. `tools/list_pending_deploy.py` marks such a commit while it
is not deployed. Do not put exploit details in the summary.

### Phase 9: full report

Use this report when the run had any deviation.

Report:
- branch and commit SHA; staged files; commit message
- pre-push recheck result (proceeded, already on upstream, or remote advanced, with the SHAs)
- sync result (already up to date, fast-forwarded, rebased, aborted due to a rebase conflict with the conflicted paths, or skipped because no upstream exists); pre-rebase SHA only when a rebase ran
- validation result (Phase 4 gates, and status/diff review or tests after a successful sync)
- unrelated gate failures ignored under Phase 4's rule (gate, command, exit code), if any
- push result (or reason push was skipped)
- other commits published (in the pre-push `@{u}..HEAD` list, not created by this run), if any
- remaining uncommitted changes (and whether Phase 6's check found any unstaged file temporarily missing)
- stop conditions triggered, with explanation; warnings

### Parallel session worktree

Use in every cycle that writes files, from its start. The claim and release rules are in the
"Session worktree and claim" section of `rules/workflow-lifecycle.md`. Changes this session
already made in the main tree are moved only on the user's decision.

1. Take or reuse the claim as that section states.
2. In `<dir>`: `uv sync --dev --system-certs` (a few seconds with a warm `uv` cache). `.testmondata` is absent there, so targeted test selection is wider.
3. Read `memo*.md` by its absolute path in the main tree; do not copy it.
4. Do the cycle's work in `<dir>`, then run Phases 1-6 there. Sync as Phase 7 (`git fetch`, then `git rebase origin/master`; abort and report on conflict); then publish with `### Phase 8: pull request route`.
5. After a merged route, release the claim as that section states. After a route that did not finish, keep the branch and the worktree and report them. Never force a removal.

### Phase 8: pull request route

Changes reach `master` only through a pull request whose checks passed.

1. Prerequisite: `timeout 30 gh api user --silent` exits 0; it proves authentication only, not the pull request write permission. Otherwise stop and report the run as not finished; the commit stays local. The token comes from the `GH_TOKEN` environment variable or from `gh auth login --insecure-storage` (stored in a plain file); reading a desktop keyring hangs without a session bus. Never print the token.
2. Branch: `work/{id}-{short SHA}` with the id of the work item, else `work/{short SHA}`; a new name per push, because a rebase merge leaves the old remote branch behind with different commits. Run `git push origin HEAD:refs/heads/{branch}`. A rejection stops the run; never force.
3. Pull request: reuse an open one for the branch (`timeout 60 gh pr view {branch} --json state,url`), else `timeout 60 gh pr create --base master --head {branch} --title "$(git log -1 --format=%s)" --body "$(git log --format='- %s' @{u}..HEAD)"`, the body ending with the session's pull request attribution line when one exists. A failure ends the run as not finished: report the message of `gh`, and for `Resource not accessible by personal access token` that the token needs the pull request write permission. It publishes every commit in `@{u}..HEAD`; list the ones this run did not create.
4. Checks: `timeout 540 gh pr checks {branch} --watch --fail-fast` (tool timeout 600000 ms). Exit 0: passed. A "no checks reported" answer, exit 8, or exit 124: run again, at most 3 runs, waiting 30 s after "no checks reported". Any other non-zero exit: failed. After 3 runs with neither a pass nor a failure: unknown.
5. Merge only after exit 0: `timeout 60 gh pr merge {branch} --rebase --match-head-commit {pushed SHA}`, where `{pushed SHA}` is the full `git rev-parse HEAD`. Never `--admin`, `--auto`, or `--delete-branch`. If rebase merging is refused, stop and report; do not choose another method.
6. Confirm `gh pr view {branch} --json state` reports the merged state, then `git fetch`.
7. Report: the run is finished only when merged. Otherwise report it as not finished, with the pull request URL and the failed or unknown checks. A direct push to `master` happens only on a live instruction of the user for this run, and is reported as bypassing the checks.

### Rebase (only when histories have diverged)

Before rebasing, confirm both preconditions hold:

- **Working tree is clean**: `git status --porcelain --untracked-files=no` returns no
  output (tracked changes only; untracked files do not block a rebase). Re-check; MUST NOT
  assume Phase 6 made it true.
- **Upstream branch exists**: already confirmed above.

If either precondition fails, stop and report why the rebase cannot proceed — MUST NOT
rebase against a dirty tree and MUST NOT rebase without a resolvable upstream. No
`stash`/`autostash` workaround is allowed.

A dirty tree is expected when Phase 2 left unrelated modified files unstaged. In that case
the commit exists locally but is unpushed; report:
- `Committed locally; sync skipped because tracked files are modified: <paths>.`
- the options for the user: commit or discard those changes themselves, then re-invoke
  this skill

Because the histories have diverged, a push would be rejected as non-fast-forward. Skip
Phase 8 entirely in this case (do not attempt the push) and go to Phase 9.

Record the pre-rebase SHA (the `git rev-parse HEAD` output from the classification step)
so it can be reported.

```bash
git rebase @{u}
```

Plain, non-interactive, onto the branch's own upstream only: never `rebase -i` or
`rebase --onto`.

With no conflicts, continue to Post-Sync Validation.

If the rebase reports a conflict, capture the conflicted files before aborting:

```bash
git diff --name-only --diff-filter=U
```

Then abort immediately:

```bash
git rebase --abort
```

Stop. MUST NOT push. Report `Rebase onto @{u} failed with conflicts. Rebase aborted; branch restored to its pre-rebase state.` plus the conflicted file paths captured above.

Never continue, skip, or manually resolve the rebase, however small or textual the conflict looks. See `skills/git-commit-and-sync/SKILL.md`, section "Core rules".
