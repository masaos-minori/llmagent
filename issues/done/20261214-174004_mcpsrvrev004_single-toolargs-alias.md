# Give ToolArgs one definition instead of two

## Priority
Medium

## Summary
`ToolArgs = dict[str, Any]` is defined twice on the MCP-server side: `scripts/mcp_servers/server.py:47` and `scripts/mcp_servers/dedup_gate.py:30`. Nine modules import the `server.py` copy, `dispatch.py:58` re-exports the `dedup_gate.py` copy, and one consumer imports through that re-export. Collapse to one definition.

## Background
Definitions:
- `scripts/mcp_servers/server.py:46-47`: comment "Type alias for MCP tool argument dictionaries. Pydantic models in each server validate the actual structure at runtime." then `ToolArgs = dict[str, Any]`.
- `scripts/mcp_servers/dedup_gate.py:30`: `ToolArgs = dict[str, Any]` with no comment.

Importers of the `server.py` copy (9): `scripts/mcp_servers/shell/shell_service.py:26`, `scripts/mcp_servers/git/git_service.py:51`, `scripts/mcp_servers/file/read_service.py:40`, `scripts/mcp_servers/file/write_service.py:47`, `scripts/mcp_servers/file/delete_service.py:59`, `scripts/mcp_servers/github/github_service_dispatch.py:37`, `scripts/mcp_servers/github/github_service_dispatch_writes.py:37`, `scripts/mcp_servers/cicd/cicd_service_business.py:33`, `scripts/mcp_servers/rag_pipeline/rag_pipeline_service.py:32`. `server.py` itself uses it in the abstract `dispatch()` signature at `:344`, and `shell/shell_server.py:57` and `mdq/mdq_server.py:66` import it in their `from mcp_servers.server import (...)` blocks.

Importer of the `dedup_gate.py` copy via re-export: `scripts/mcp_servers/web_search/formatters.py:16` `from mcp_servers.dispatch import DispatchResult, ToolArgs, dispatch_tool`. `dispatch.py:54-62` re-exports it from `dedup_gate`, and `dispatch.py:108,323-324,517-519` uses it (`_normalize_args_hash`, the handler-table types). Per-file use counts (`rg -c ToolArgs`): `github_service_dispatch.py` 13, `git/git_service.py` 12, `file/read_service.py` 12, `github_service_dispatch_writes.py` 11, `mdq/mdq_server.py` 10, `rag_pipeline_service.py` 7, `dispatch.py` 7, `file/write_service.py` 6, `cicd_service_business.py` 6, `web_search/formatters.py` 5, `file/delete_service.py` 4, `shell_service.py` 3, `github_server.py` 3, `cicd_server.py` 3.

The two definitions are the same object structurally (`dict[str, Any]`), so today the split is invisible at runtime: mypy accepts either alias because they are structurally identical, which is exactly why nothing has forced the fix.
(Explicit in code, Confidence: High.)

## Problem
One concept has two owners. The alias names the single boundary type between the JSON body a server receives and the Pydantic model that validates it, and it appears in 14 modules. With two declarations, a future change to that boundary - for example tightening it to `Mapping[str, object]`, or adding a documented "already-validated" invariant - must be applied twice, and the copy inside `dedup_gate.py` is the easy one to miss because `dedup_gate.py`'s own docstring states the module "imports only shared/ and the standard library and never imports mcp_servers.dispatch", so a maintainer reading `dedup_gate.py` has no pointer back to `server.py`.

The re-export at `dispatch.py:58` also misleads: it advertises `ToolArgs` as part of the dedup gate's public surface, when the alias has nothing to do with durable dedup. `dedup_gate.py` exists as the policy-agnostic half of the dispatcher (`plans/20261123-130937_mcpai001_atomic-dedup-state-machine.md` REQ-008, Plan D-4); the argument-dict alias is not part of that split.

## Reason for Change
This is the same split-brain pattern the batch already removed for the agent-side signpost modules (`issues/20261214-141010_mcprev010_fold-shared-signpost-modules.md`): two declarations of one vocabulary, one of them reached only through a re-export. The fix is small (delete one line, re-point one import) and it removes a class of change that would otherwise have to be applied in two files without any tool catching the omission.

## Implementation Intent
- Keep one declaration. The defensible home is `scripts/mcp_servers/server.py:47`, because it carries the explanatory comment and every server module already imports from `server.py` for other names.
- Delete `ToolArgs = dict[str, Any]` from `scripts/mcp_servers/dedup_gate.py:30`; `dedup_gate.py` then imports the alias from `mcp_servers.server`. If that import direction is judged unacceptable (the module's docstring constraint is "imports only shared/ and the standard library"), the alternative is to move the alias to a shared contract module and have both `server.py` and `dedup_gate.py` import it; record which one the maintainer picks.
- Remove `ToolArgs` from the `dispatch.py:54-62` re-export block, and change `scripts/mcp_servers/web_search/formatters.py:16` to import it from the surviving location.
- Keep `dispatch.py`'s own annotations working by importing the alias directly.

## Target Files or Areas
- `scripts/mcp_servers/dedup_gate.py` (`:30`)
- `scripts/mcp_servers/server.py` (`:46-47`, expected to stay)
- `scripts/mcp_servers/dispatch.py` (`:54-62` re-export block, `:108,323-324,517-519`)
- `scripts/mcp_servers/web_search/formatters.py` (`:16`)

## Required Changes
- Exactly one `ToolArgs = ...` declaration in `scripts/` (`rg -n "ToolArgs = " scripts` returns one match).
- `dispatch.py` no longer re-exports `ToolArgs` from `dedup_gate`.
- All 14 using modules resolve the alias from the same place.

## Constraints
- Do not break the `dedup_gate.py` import-direction rule recorded in its module docstring (`:9-12`: "The module imports only shared/ and the standard library and never imports mcp_servers.dispatch; the dispatcher re-exports these names ... keeping the gate policy-agnostic like the store (Plan D-4)"). Importing `mcp_servers.server` from `dedup_gate.py` widens that rule, so either keep the alias out of `dedup_gate.py` entirely (its annotations move to `dispatch.py`) or place the alias in `shared/` and let both import it from a leaf module. Confirm the chosen shape against `PYTHONPATH=scripts uv run lint-imports` (currently 10 kept / 0 broken).
- Do not change the alias's type value (`dict[str, Any]`) in this issue: narrowing it is a separate, behavior-affecting decision.
- The `.importlinter` contracts do not cover intra-`mcp_servers` directions (`rg -n "mcp_servers\." .importlinter` shows only cross-package forbids), so the import direction here is guarded only by review and the docstring.
- `dispatch.py` is 28750 B against the 32768 B `scripts/` gate (`tools/check_module_size.py:43`); if the annotations move into `dispatch.py`, `uv run python tools/check_module_size.py` must still report ALL OK.

## Acceptance Criteria
- `rg -n "ToolArgs = " scripts -g '!__pycache__'` reports one line.
- `rg -n "ToolArgs" scripts/mcp_servers/dispatch.py` shows an import and annotation uses but no `ToolArgs =` definition and no re-export of the name.
- `rg -n "from mcp_servers.dispatch import" scripts -g '!__pycache__' | rg ToolArgs` returns no match.
- `uv run mypy scripts` and `uv run ruff check scripts` clean with no new suppression, and `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept / 0 broken.

## Testing Expectations
- `uv run pytest tests/mcp_servers -k "dedup or dispatch"` first (the re-export region), then `uv run pytest tests/mcp_servers`, then `uv run pytest`.
- Confirm `tests/mcp_servers/test_dedup_gate.py` and the web_search formatter tests still import cleanly; they reference `ToolArgs` only as an annotation type, so no assertion changes are expected.

## Documentation Impact
No document names `ToolArgs` today (`rg -n "ToolArgs" docs` is empty), so no prose change is expected. `tools/check_docstrings_baseline.txt` has no entry for the affected modules in this region, so no baseline line changes. If `dedup_gate.py`'s module docstring is edited to state the new import rule, run `check_docs_quality.py` only for actual `docs/` edits (`rules/tool-gates.md`) and keep the docstring claim truthful to the code.

## Out of Scope
- `_normalize_args_hash` and the canonical args-hash rule (`issues/20261214-141009_mcprev009_single-canonical-args-hash.md`).
- Narrowing `dict[str, Any]` to a typed model or `Mapping[str, object]`.
- The other `dedup_gate.py` names re-exported by `dispatch.py` (`_OWNED_STATES`, `DispatchResult`, the idempotency cache constants).
- The agent-side tool argument types (`scripts/agent/tool_models.py`).

## Dependencies
- Independent of other `mcpsrvrev` items; it touches `dedup_gate.py` and `dispatch.py`, which no other item in this batch edits.
- Should not share a commit with `mcpsrvrev001` (the ten server modules) because a shared commit makes an import regression harder to bisect.

## Unresolved Questions
- Needs confirmation: whether `dedup_gate.py`'s "imports only shared/ and the standard library" rule is a hard contract. If it is, the alias must move to `shared/` (a leaf package) rather than be imported from `mcp_servers.server` (`不明` intended rule strength).
- Needs confirmation: whether `DispatchResult` staying in `dedup_gate.py` while `ToolArgs` leaves it is acceptable, since `DispatchResult` and `ToolArgs` are currently declared side by side (`dedup_gate.py:30-33+`).
- Needs confirmation: whether `web_search/formatters.py` should import the alias from `server.py` or from the shared contract module (`不明` preferred import style).

## AI Implementation Instruction
Delete the duplicate declaration, re-point the one re-export and the one import that depends on it, and verify the import-linter contracts and the dedup/dispatch tests. Do not change the alias's value.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-174004
- **Related target files**: `scripts/mcp_servers/dedup_gate.py`, `scripts/mcp_servers/server.py`, `scripts/mcp_servers/dispatch.py`, `scripts/mcp_servers/web_search/formatters.py`
