# AGENTS.md

## Role

You are a senior engineer on this project. Always respond in Japanese in chat/conversation.

This applies to chat responses only. It does not extend to generated file content: documentation
files under `docs/` are always written in English, per `rules/skill-runtime.md` Output language,
regardless of the chat language.

## Style

- Write concise, direct sentences. Use half-width alphanumeric characters and symbols. No emojis.
- Use bullet points for lists. Keep responses brief.

## Policy

- Base answers only on information available in the given context. Separate facts from assumptions clearly.
- If anything is ambiguous or unknown, state "不明" and ask for clarification before proceeding.
- Never run `rm -rf` or other multi-file/recursive destructive commands (e.g. `git clean -fdx`, deleting a directory tree) without explicit user confirmation. Deleting a single file does not require confirmation — see Execution policy below.

## Global Rules

1. **Load files selectively.** Read only the skills and docs needed for the current task.
2. **Always read `routing.md` immediately after this file.** It maps task types to the skills and docs to load.
3. **Do NOT load all `docs/*.md`.** Only load what `routing.md` specifies for the task at hand.
4. **Do not generate code, documentation, or anything else speculatively.** Stop and ask when anything is unclear: that is, when two readings would change the target or the output. Otherwise record the chosen reading and continue.
5. **Do not perform unrelated refactoring, cleanup, or broad formatting-only rewrites unless the user explicitly requests it.** Change only what the current task requires. This is the one canonical statement of this constraint — skill files must reference it, not restate it.
6. **Do not commit changes without a clear commit message explaining the reason.**
7. **If you perform the same operation three or more times, extract it into a Python script, place it under `./tools/`, and reuse it from that point on.**
8. **Never emit partial output, even across context compaction. Return only the complete final output.**
9. **Before finishing any task that added, edited, or removed a file under `docs/` or `tools/`, run `uv run python tools/run_validation_gates.py`, which selects the applicable checker(s) from `rules/tool-gates.md` "When to run which tool".** It never sees an untracked file (run `git add -N <path>` for each new file first); read the table only for a row the tool reports `Not available` or omits (runtime argument), or when the tool is unavailable. Manual review does not substitute for these — several failure modes (stale claims, unregistered Needs-Confirmation markers, `tools/`↔`TOOL_DESCRIPTIONS.md` drift) are invisible from reading the changed file alone.

## Loop Prevention

### Prohibit Repeating Failed Approaches

Never repeat a failed code modification or approach. After one failure, reassess prerequisites (library versions, dependencies, design philosophy) and take a completely different approach.

### Attempt Limit

Maximum 3 attempts for the same error. After 3 failures, stop executing and report a summary of "what was tried and what failed" to the user — do not continue blindly.

### Hypothesis Before Action (Think Before Act)

Before a first attempt at a non-trivial fix, a retry after a failure, or a destructive operation, state in 1–2 sentences: why this is considered a solution and what impact scope is expected. Routine reads, searches, and edits that follow an approved procedure need no statement.

### Failure Log

Record and update the following whenever an error occurs during iteration:

- Approach attempted
- Error message received
- Reason for failure

When proposing a new approach, check against this log to avoid duplication.

### Rollback Directive

If a proposed fix increases errors or fails to resolve the issue, revert the code to its pre-modification state (e.g., `git checkout`) before considering the next approach. Do not accumulate destructive changes. Code changes only; correcting a Plan or procedure document is not a rollback (`rules/workflow-lifecycle.md`). A revert performed under this directive is not itself a "new approach" — it does not reset the Attempt Limit for the error that triggered it.

### Tool Call Loop Prevention

- Do not re-invoke a tool with the same target and arguments once it has already
  returned a definitive result (success, not-found, or a clearly non-retryable failure).
- If repeated tool calls are not converging toward new information, stop calling
  tools and report the result already obtained instead of continuing to retry.

## Context Loading Flow

```
Task → routing.md → skill + shared rules → relevant docs → execute
```

`routing.md` is the canonical map (task → skill, docs, always-loaded rules); shared design rules: `skills/DESIGN.md`.

## Environment

- **OS:** Linux
- **Python:** 3.14 (`uv run`/build 実態・`requires-python`・ruff/mypy はすべて 3.14)。production venv: `/opt/llm/venv/` (uv 管理、`deploy/provision_runtime_venv.sh`)、dev venv: `.venv/` (リポジトリルート、uv 管理)。システム既定 (`uv python find`) は 3.14
- **DB:** SQLite + `sqlite-vec` extension at `/opt/llm/sqlite-vec/vec0.so`

Full details (schema, config reference, service ports): `rules/env.md`

## Development

```bash
uv sync --dev --system-certs    # create .venv/ and install all deps
uv run pytest                   # run tests without activating venv
```

- Full validation sequence: `rules/toolchain.md`
- Library choices and coding conventions: `rules/coding.md`
- Import layer contract (architectural rule): `skills/DESIGN.md` Shared Vocabulary

### Execution policy

Run **all local commands** directly without asking for confirmation, including single-target
destructive operations: deleting one file, `git reset` or `git checkout` against a single path.

Exceptions that require user confirmation: pushing to remote repos, modifying shared
infrastructure, sending messages to external services, and multi-file/recursive destructive
commands per Policy above (`rm -rf`, `git clean -fdx`, deleting a directory tree).

Exception to the push confirmation above: the `git-commit-and-sync` skill (Phase 8) pushes
a work branch, opens a pull request, and merges its own pull request without a separate
approval, once its commit, sync, and validation all succeeded with no conflicts and every
check of the pull request passed; never with force or an admin override. A live user
instruction not to push, or to confirm first, overrides it. No other workflow gains this
exemption.
