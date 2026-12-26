# Context Loading Reference

Maps task type to files that must be loaded. Read this immediately after AGENTS.md.

## Task → skill mapping

Skills can be invoked as slash commands (e.g. `/python-implementation`) or via `Skill("python-implementation")`. The command reads `skills/*/SKILL.md` automatically.

| Task type | Keywords | Load |
|---|---|---|
| Feature / bug fix / new module | add, implement, fix, create, modify | `skills/python-implementation/SKILL.md` + `skills/python-implementation/workflow.md` |
| Debug / root cause | debug, error, exception, crash, trace, log, slow, hang | `skills/python-debug-root-cause/SKILL.md` + `skills/python-debug-root-cause/workflow.md` |
| Lint / type errors / CI fix | lint, ruff, mypy, pyright, type error, CI, pre-commit | `skills/python-lint-typecheck/SKILL.md` + `skills/python-lint-typecheck/workflow.md` |
| Test / pytest / flaky | test, pytest, flaky, coverage, assertion, regression | `skills/python-test-and-fix/SKILL.md` + `skills/python-test-and-fix/workflow.md` |
| Batch run over a target list (review to publication) | batch run, review round, memo list, run the list | `skills/batch-review/SKILL.md` + `skills/batch-review/workflow.md`; each stage then loads its own row |
| Test suite audit (whole-suite, not a single failing test) | test audit, test suite audit, coverage gap, test debt, stabilization plan, QA review | `skills/test-audit/SKILL.md` + `skills/test-audit/workflow.md` |
| Refactor / rename / CST | refactor, rename, restructure, split, move, import cycle | `skills/python-refactoring/SKILL.md` + `skills/python-refactoring/workflow.md` |
| Code review / PR review | review, code review, PR review, findings | `skills/python-code-review/SKILL.md` + `skills/python-code-review/workflow.md` + `skills/DESIGN.md` (Evidence labels, Confidence, Severity) |
| Issue -> plan | raw issue, existing issue file, issues/*.md, plan, design, analyze, assess, spec, ticket | `skills/issue-to-plan/SKILL.md` + `skills/issue-to-plan/quickref.md` + `skills/issue-to-plan/workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order) |
| Plan -> implementation procedure | plan, approved plan, implementation procedure, file-level steps | `skills/plan-to-implementation-procedure/SKILL.md` + `skills/plan-to-implementation-procedure/quickref.md` + `skills/plan-to-implementation-procedure/workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order) |
| Implementation procedure -> code | implementation procedure, execute procedure, implement from procedure, direct route | `skills/code-implementation/SKILL.md` + `skills/code-implementation/quickref.md` + `skills/code-implementation/workflow.md` (Steps on demand, `rules/skill-runtime.md` Pipeline skill loading order); a Plan with `**Implementation route**: direct`: `skills/code-implementation/workflow-direct.md` in place of `workflow.md` |
| Architecture / module design | architecture, module, interface, data model, component | `skills/python-design/SKILL.md` + `skills/python-design/workflow.md` |
| MCP server / new server | mcp server, new server, install server | `skills/mcp-server-add/SKILL.md` + `skills/mcp-server-add/workflow.md` + `rules/env.md` + `docs/22_mcp/mcp_03_01_dispatch-and-routing.md` + `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` + `docs/22_mcp/mcp_06_12_new-mcp-server-addition-checklist.md` + `docs/22_mcp/mcp_03_05_lifecycle-and-new-server.md` + `docs/22_mcp/mcp_06_14_mcp-authentication-setup.md` |
| Deploy / production | deploy, /opt/llm, service restart, init.d | `skills/deploy/SKILL.md` + `skills/deploy/workflow.md` + `rules/env.md` + `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` |
| Event Bus implementation / debug | eventbus, event bus, dlq, sse subscribe, replay | `skills/python-implementation/SKILL.md` + `skills/python-implementation/workflow.md` + `rules/env.md` (add `skills/python-debug-root-cause/SKILL.md` + `workflow.md` for debug/investigation tasks) |
| Sync named design docs with code | sync design docs, implementation intent, document-sync | `skills/document-sync/SKILL.md` + `skills/document-sync/workflow.md` + `skills/python-documentation/workflow.md` |
| Skills / routing reorganization | reorganize skills, Context Loader Pattern, deduplicate rules | `skills/skills-reorg/SKILL.md` + `skills/skills-reorg/workflow.md` |
| Documentation / docs — also matches whenever a file under `docs/` or `skills/` will be created or edited, even with no documentation keyword in the request | document, doc, write docs, readme, changelog, editing `docs/*` or `skills/*` | `skills/python-documentation/SKILL.md` + `skills/python-documentation/workflow.md` |
| Issue creation / GitHub issue | issue, github issue, create issue, convert findings to issue | `skills/issue-creator/SKILL.md` + `skills/issue-creator/workflow.md` |
| Git commit / sync (also for committing/pushing a `tools/` script) | commit, stage, push, pull, fetch, rebase, git sync, conflict, git workflow, commit tool, push tool | `skills/git-commit-and-sync/SKILL.md` + `skills/git-commit-and-sync/workflow.md` |
| Any task on a `tools/*.py` script | new tool, add script, tools/, one-off script, change tool behavior, tool error, tool crash, wrong tool output, tool lint, refactor tool, rename tool, tool test, review tool, document tool, TOOL_DESCRIPTIONS | The skill of the matching row above (debug, lint, refactor, test, review, documentation) applied to the tool. A new or modified script follows `rules/pipeline.md` "Adding a new tool" (load it; lighter validation, not `python-implementation`); `python-implementation` applies only when a tool's runtime behavior changes materially. |

**Documentation row exception**: a `skills/*.md` edit that revises the *procedure
itself* (per that skill's own `## Improvement feedback` section — e.g. correcting a
Step's stop condition, adding a missing branch, fixing a false-positive check) does
not route through `python-documentation`. That skill's own "When to use"/"When not to
use" scope it to documenting existing Python code/architecture behavior, not to
revising workflow instructions — applying its Phase 1-10 procedure to a `workflow.md`
edit is a scope mismatch. This row still applies as normal to any `docs/*.md` edit,
and to a `skills/*.md` edit that documents actual code behavior (e.g. `rules/env.md`
Architecture changes reflected into a skill's evidence).

## Source code layout

Source code lives under `scripts/` (e.g. `scripts/agent/`, `scripts/mcp_servers/`, `scripts/rag/`, `scripts/shared/`, `scripts/eventbus/`, `scripts/db/`). Feature/bug fix, refactor, and debug tasks operate on files under this directory.

Test scripts live under `tests/` (mirroring `scripts/` structure, e.g. `tests/agent/`, `tests/shared/`, `tests/integration/`). Test / pytest / flaky tasks operate on files under this directory.

## Tools and pipeline layout

`rules/pipeline.md` holds: Tools (find a tool, "Adding a new tool", "Retiring a tool", "Checkers by situation", "Cross-source contract checks"), "Workflow files", and "Document workflow directories". Load it only for a task that adds, changes, or retires a `tools/*.py` script, or that needs the pipeline directory layout.

## Docs → task mapping

Load only the docs relevant to the specific task. Do NOT load all `docs/*.md`.

Full task-scope → doc mapping (Domain specs, System overview, Agent, MCP, RAG, DB/Shared, Event Bus): see `docs/00_index.md` "Document References by Task".

## Always load alongside the skill

- `rules/coding.md` — coding conventions and prohibited patterns
- `rules/toolchain.md` — validation sequence (format → lint → type → arch → security → test → coverage)

Exception: `issue-to-plan` and `plan-to-implementation-procedure` produce documents only, so
each loads these two files at the step its own Step 0 names (a Plan or procedure row that
changes code or tests), not at the start. `code-implementation` loads them at the end of its Step 2, only when the cycle changes a file outside `docs/`, `issues/`, `plans/`, and `implementations/`.

## Conditional load

Load in addition to the skill when the task involves:

- `rules/workflow-lifecycle.md` section "Session worktree and claim" — a cycle that writes files, before its first write; its **Main tree** bullet also before reading work items from the main tree
- `skills/DESIGN.md` — any task that touches module boundaries, interfaces, or data models
- `rules/env.md` — service ports, DB schema, config files, or deployment
- `rules/pipeline.md` — a `tools/*.py` change, or the `issues/`/`plans/`/`implementations/` directory layout
- `rules/persisted-schema-change.md` — persisted SQLite schema, DDL, schema version, or migration changes
- `rules/coding-conditional.md` — writing a Plan with a sign-off gate, deprecating or removing a symbol, a Bandit finding, or merging a small module (small-file merge policy)
- `rules/toolchain-extras.md` — a change to a widely referenced symbol (Impact-radius check), a per-domain documentation check, or an extra static analysis
- `rules/tool-gates.md` — only when `tools/run_validation_gates.py` is unavailable, reports `Not available`, or omits a gate for a changed file (see `rules/pipeline.md` "Checkers by situation")

## Multiple task types

If a task spans multiple types, load the union of all required skills and docs.
