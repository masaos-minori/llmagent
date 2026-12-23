# Git Commit and Sync - Edge Cases

Loaded only when `workflow.md` names a section here: the full Phase 9 report, or the rebase.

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

Use when Phase 1 shows uncommitted changes in the main tree that this session did not make.

1. `git fetch`; `git worktree add -b <branch> <dir> origin/master` with `<dir>` outside the repository.
2. In `<dir>`: `uv sync --dev --system-certs` (a few seconds with a warm `uv` cache). `.testmondata` is absent there, so targeted test selection is wider.
3. Read `memo*.md` by its absolute path in the main tree; do not copy it.
4. Run Phases 1-6 in `<dir>`. Sync as Phase 7 (`git fetch`, then `git rebase origin/master`; abort and report on conflict); push with `git push origin HEAD:master`.
5. `git worktree remove <dir>` without `--force`, then `git worktree list` to confirm none is left behind. If removal refuses, report it; do not force.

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
