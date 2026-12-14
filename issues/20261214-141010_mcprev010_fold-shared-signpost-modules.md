# Fold the two code-free agent/shared signpost modules into the package docstring

## Priority
Low

## Summary
`scripts/agent/shared/enums.py` (192 B) and `scripts/agent/shared/exceptions.py` (274 B) contain no code: each is a module docstring that says "No public enums" / "No public exceptions" and points at the canonical home of each kind. Nothing imports either module. Fold both pointers into the `scripts/agent/shared/__init__.py` docstring, which already states the package's purpose and import rules, and delete the two files. This is the batch's sub-2KB consolidation item.

## Background
The two files in full:

- `scripts/agent/shared/enums.py` (192 B):
  ```
  """scripts/agent/shared/enums.py

  No public enums. Canonical sources:
    - ExtractionDecision, RetrievalMode -> agent.memory.enums
    - RiskLevel, ApprovalDecisionType   -> agent.tool_enums
  """
  ```
- `scripts/agent/shared/exceptions.py` (274 B):
  ```
  """scripts/agent/shared/exceptions.py

  No public exceptions. Canonical sources:
    - command errors  -> agent.commands.exceptions
    - service errors  -> agent.services.exceptions
    - memory errors   -> agent.memory.exceptions
    - tool errors     -> agent.tool_exceptions
  """
  ```
- No import of either module exists anywhere: `rg -n "agent\.shared\.(enums|exceptions)" scripts tests docs tools registry` returns no match. They are the only two modules in `scripts/` containing the string "No public" (`rg -n "No public" scripts` returns exactly those two docstring lines).
- The package itself is otherwise real code: `scripts/agent/shared/` holds `__init__.py` (266 B), `health_models.py` (12295 B), `models.py` (1135 B, `ApprovalGrant`), `retry_helper.py` (3675 B). `health_models`, `models`, and `retry_helper` all have production importers; the two stubs do not.
- `scripts/agent/shared/__init__.py` already carries the package contract as prose:
  ```
  """scripts/agent/shared/__init__.py

  Cross-cutting enums, exceptions, and models for the agent layer.

  Import rules:
    - May import from shared/ (external only) and stdlib.
    - Must NOT import from agent/commands/, agent/services/, agent/memory/, or agent/repl.
  """
  ```
  Nothing enforces those rules statically: `rg -n "agent\.shared" .importlinter` returns no match, and `rg -n "agent/shared|agent\.shared" tools` matches only the baseline files (`tools/check_docstrings_baseline.txt:68-73`) and an unrelated comment in `tools/check_known_deviation_sync.py:69`. The prose is the only enforcement; the same gap for the wider `agent` package is recorded in `issues/20261214-111830_sessrev006_move-session-stat-helpers.md:14,73`.
- Gate bookkeeping for the two stubs: `tools/check_docstrings_baseline.txt:69-70` grandfather them as `missing separator`. `tools/check_docstrings.py` treats a baseline entry whose file no longer has the violation as stale and fails the run (`check_docstrings.py:13-15`, stale reporting at `:219-232`), so deleting a stub requires removing its baseline line in the same change. Current gate state: `uv run python tools/check_docstrings.py` reports "OK - no new violations (258 grandfathered in the baseline)".
- Neither stub is a manifest entry: `rg -n "shared/enums|shared/exceptions" registry/manifests/*.yaml` returns no match, and `registry/manifests/agent_api.yaml`'s `scripts/agent/shared/` rows are `health_models.py` only (`:1781` onward). The generated index therefore lists only real symbols from that package (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:259-271` shows `health_models.py`, `models.py`, `retry_helper.py`), so removing the stubs does not change generated content.
- Neighbor that already claims one stub's future: `issues/20261214-092807_startuprev001_remove-startup-circular-import.md:7` relocates `StartupInterrupted` from `scripts/agent/startup.py` into `scripts/agent/shared/exceptions.py`, and its Target Files list names `scripts/agent/shared/exceptions.py` as the "new home" (`:27`), describing it today as "currently holds only a placeholder docstring ('No public exceptions')".
(Explicit in code plus the `rg` results above, Confidence: High.)

## Problem
Two files whose entire content is a pointer are the clearest sub-2KB consolidation case in this batch: they are 466 B of prose that a reader reaches only by guessing a module name, and both claim a slot in a naming convention (`enums.py`, `exceptions.py`) while containing neither kind of object.

The naming convention is the reason they survive. The repository splits each subsystem into `models.py` / `enums.py` / `exceptions.py` (`scripts/agent/{commands,memory,services,shared}/`, `scripts/rag/`, `scripts/shared/llm_exceptions.py`, `scripts/agent/tool_{models,enums,exceptions}.py`), so an absent `agent/shared/enums.py` would look like an omission, and someone re-adding a shared enum would plausibly create it. The stub pre-empts that by stating where each kind already lives. A docstring in the package `__init__.py` states the same thing at the place a reader of that package actually opens, and it is the file that already documents the package's import contract, so the signpost and the contract end up in one place instead of three files two of which hold nothing.

The cost of keeping them is not only size. `agent/shared/exceptions.py` is currently a file the startup batch plans to fill with a real exception (`startuprev001`), which means the placeholder phase of that file is transitional: leaving a docstring-only file in place invites a third party to write a second pointer next to real code. Recording the merge decision now keeps the two batches from producing `agent/shared/exceptions.py` with code plus `agent/shared/enums.py` with none, which is the state a reviewer would then ask to be undone.

There is also a small but real bookkeeping cost: both stubs occupy lines in the docstring baseline, and a baseline is supposed to shrink (`check_docstrings.py:15` "which keeps the baseline shrinking"). Two entries that grandfather "this file has no docstring separator because it has no code" are entries that can never be fixed by writing a docstring - only by removing the file.

## Reason for Change
The review task for this batch asks for consolidation of sub-2KB files, and this batch's domain - the MCP tool-call path - owns `scripts/agent/shared/` (`health_models.py` is what `/mcp status` and the discovery path read, `models.py` holds `ApprovalGrant`, `retry_helper.py` is `mcprev005`'s target). These two files are the only modules in that path with no code at all, so they are the only merge candidate in the domain that carries no design tradeoff: nothing is imported, nothing is exported, and no manifest or generated document names them.

The other sub-2KB files in the domain are rejected rather than merged, and that decision is recorded here so it is not re-litigated per file: `agent/services/enums.py` (886 B, four real `StrEnum` classes), `agent/tool_models.py` (1094 B), `agent/tool_enums.py` (1259 B), `agent/tool_exceptions.py` (1969 B), `agent/tool_call_identity.py` (1571 B), `shared/tool_lifecycle.py` (815 B, `LifecycleProtocol` plus `ServerCooldownError` consumed by `shared/tool_executor.py:27`, `shared/tool_transport_invoker.py:35`, and `agent/lifecycle_router.py:20`), and `shared/tool_spec.py` (1540 B) all contain real declarations and sit in the `models`/`enums`/`exceptions` convention or in a documented role. Merging them would trade a consistent repository-wide layout for four fewer files; merging the two stubs trades nothing.

## Implementation Intent
Move the pointers up one level and delete the files:
- Extend `scripts/agent/shared/__init__.py`'s module docstring so it carries both canonical-source lists, keeping the existing "Import rules" block intact. Preserve the existing pointer wording (the mapping from kind to canonical home is the content being preserved, not rewritten).
- Delete `scripts/agent/shared/enums.py`.
- Handle `exceptions.py` according to which batch lands first: if `startuprev001` has already landed, `agent/shared/exceptions.py` contains `StartupInterrupted` and is not a stub - keep it and fold only `enums.py`; if this issue lands first, delete the stub and leave `startuprev001`'s target file to be created with real code when that work runs.
- Remove the two `missing separator` lines for the deleted files from `tools/check_docstrings_baseline.txt` (regenerate with `--update-baseline` and confirm the diff removes only the intended lines).

## Target Files or Areas
- `scripts/agent/shared/__init__.py` (docstring)
- `scripts/agent/shared/enums.py` (delete)
- `scripts/agent/shared/exceptions.py` (delete, unless `startuprev001` has filled it)
- `tools/check_docstrings_baseline.txt` (lines 69-70)

## Required Changes
- Both canonical-source pointer lists must survive the change, in `agent/shared/__init__.py`.
- The `agent/shared/` import-rule block in the same docstring must stay unchanged.
- The docstring baseline must shrink by exactly the entries for the deleted files.

## Constraints
- Do not delete the signpost content. The pointers exist to stop duplicated enums and exceptions from reappearing in `agent/shared/`; the change relocates them, it does not drop them. If a maintainer states the pointers themselves are unwanted, stop and report that instead of removing them.
- Sequence with `issues/20261214-092807_startuprev001_remove-startup-circular-import.md`, which edits `agent/shared/exceptions.py`: land one before the other, never in the same commit, and re-verify that file's content before deleting it.
- Do not merge the stubs into `agent/shared/models.py` or `agent/shared/health_models.py`: those are symbol-carrying modules and the convention this repository follows keeps symbol-free prose out of them.
- Do not add an `__all__`, import, or re-export to `agent/shared/__init__.py` as part of this change; the package's import rules are the contract being documented, and a new runtime import from `agent/shared/` into `agent.tool_enums` or `agent.memory.enums` would violate them (`agent/shared/__init__.py` "May import from shared/ (external only) and stdlib").
- `tools/check_docstrings.py`'s stale-entry rule means a partial change (deleting a file but leaving its baseline line) fails the gate: file and baseline entry move together.
- Do not touch `agent/services/enums.py`, `agent/tool_models.py`, `agent/tool_enums.py`, `agent/tool_exceptions.py`, or `agent/tool_call_identity.py` in this change; they are real-declaration modules and are listed as rejected candidates above, not as targets.
- Keep the change file-count-only apart from the docstring: no symbol moves, no import rewiring, no behavior change.

## Acceptance Criteria
- `ls scripts/agent/shared/` shows no `enums.py`, and shows no `exceptions.py` unless `startuprev001` has landed and filled it with `StartupInterrupted`.
- `rg -n "No public" scripts` returns no match.
- `rg -n "Canonical sources" scripts/agent/shared/__init__.py` returns a match, and the same file still contains the `Import rules` block.
- `uv run python tools/check_docstrings.py` passes, and its baseline shrinks by the deleted files' entries (`git diff tools/check_docstrings_baseline.txt` shows only removals of `agent/shared/enums.py` and, where the file is deleted, `agent/shared/exceptions.py`).
- `uv run python tools/check_module_size.py` stays ALL OK, and `PYTHONPATH=scripts uv run lint-imports` stays at 10 contracts kept / 0 broken.
- `uv run python tools/generate_reference_table.py --check` passes without regenerating anything.

## Testing Expectations
- No test targets these modules (no importer exists), so the proof is gate-based plus the existing suites: run `uv run pytest tests/agent/shared`, then `uv run pytest tests/agent`, and confirm the counts are unchanged.
- Import sanity: `PYTHONPATH=scripts uv run python -c "import agent.shared, agent.services.mcp_status, agent.tool_approval"` confirms nothing depended on the deleted modules at runtime.
- Gate sequence: `uv run python tools/check_docstrings.py` (expect a stale-baseline failure before the baseline lines are removed - that failure is the confirmation the deletion is visible to the gate), then after removing the lines expect OK; then `uv run python tools/check_module_size.py`, `uv run python tools/check_workitem_structure.py`, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
No document names the two stubs: `rg -n "agent/shared/enums|agent/shared/exceptions|agent\.shared\.enums|agent\.shared\.exceptions" docs` returns no match, and the generated subpackage index lists only real symbols (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:259-271`), which the change does not alter. `docs/23_agent/` documents that describe the `agent/shared/` package layout should be checked for a claim that the package has `enums.py`/`exceptions.py` files; if such a sentence exists it must be updated to the `__init__.py` docstring, and then `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` run for the edited document (`rules/tool-gates.md`). Run `uv run python tools/generate_reference_table.py --check` to confirm no generated table drifts.

## Out of Scope
- Merging `agent/tool_models.py`, `agent/tool_enums.py`, and `agent/tool_exceptions.py`, or `agent/services/enums.py`: real-declaration modules inside the repository-wide `models`/`enums`/`exceptions` convention (see Reason for Change for the rejection reason).
- Adding a static enforcement of the `agent/shared/` import rules to `.importlinter` (`issues/20261214-111830_sessrev006_move-session-stat-helpers.md`).
- `startuprev001`'s `StartupInterrupted` relocation and the lazy-import removal it enables.
- `agent/shared/health_models.py`'s contents, which `mcprev001` and the status path read.

## Dependencies
- Ordering only: `issues/20261214-092807_startuprev001_remove-startup-circular-import.md` writes `agent/shared/exceptions.py`. Land one first and re-read the file before deleting it.
- No dependency on the other `mcprev` items; `mcprev005` touches `agent/shared/retry_helper.py` in the same package but a different file.

## Unresolved Questions
- Needs confirmation: whether the maintainer wants the canonical-source pointers kept at all, or whether they exist only because a previous review demanded a place to record where each enum family lives. If the pointers are meant to be deleted rather than relocated, deleting both files without folding the text is the smaller change and this issue's Implementation Intent is wrong (`不明`).
- Needs confirmation: whether `agent/shared/enums.py` is reserved as the landing spot for a future cross-subsystem enum that the owner intends to add (the file's existence would then be deliberate, and the correct change is to leave it). No document or manifest says so (`不明`).

## AI Implementation Instruction
Move both pointer lists into `scripts/agent/shared/__init__.py`'s module docstring, delete `scripts/agent/shared/enums.py`, delete `scripts/agent/shared/exceptions.py` only if it still contains no code, and remove the matching lines from `tools/check_docstrings_baseline.txt`. Run the docstring gate before and after so the baseline change is confirmed necessary.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-141010
- **Related target files**: `scripts/agent/shared/__init__.py`, `scripts/agent/shared/enums.py`, `scripts/agent/shared/exceptions.py`, `tools/check_docstrings_baseline.txt`
