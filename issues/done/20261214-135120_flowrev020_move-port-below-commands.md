# Move the output port below the commands layer

## Priority
Medium

## Summary
`OutputPort` and `CliOutputPort` live in `agent/commands/`, the top layer of the agent package, while the modules that depend on them include the workflow package, the services layer, the tool-output helper, and the CLI view - all of which import upward into `commands` to obtain an output abstraction. The port shape and its tag vocabulary are also split across layers (`agent/output_tags.py` sits at the package root; `commands/output_port.py` imports it downward), and the leftover `ExportOutputPort` protocol in `agent/services/io_ports.py` is the fossil of a merge that already folded the export shape into `OutputPort`. Move the port to a layer its consumers can legally sit above, and decide whether the leftover protocol and its manifest entry survive the move.

## Background
- `scripts/agent/commands/output_port.py` (7877 B) declares `@runtime_checkable class OutputPort(Protocol)` - "Interface for writing structured output from slash commands." - with command-display members (`write`, `write_table`, `write_error`, `write_success`, `write_no_data`, `write_validation_error`, `write_kv`), a section commented `# --- Writer Protocol methods (merged) ---` (`write_token`, `write_compress_notice`, `write_turn_start`, `write_turn_end`, `write_llm_error`, `write_progress`, `clear_progress`, `write_warning`, `write_fatal`, `write_turn_not_persisted`, `write_startup_banner`), a section `# --- ExportOutputPort Protocol methods (merged) ---` (`write_file`), and `write_stderr`. `CliOutputPort` implements all of them with `print()`, and the module imports `agent.output_tags.OutputTag`.
- Consumers outside `agent/commands/` that import it:
  - `scripts/agent/tool_output.py:11` `from agent.commands.output_port import CliOutputPort, OutputPort`, with a module-level `_DEFAULT_OUT: OutputPort = CliOutputPort()`.
  - `scripts/agent/cli_view.py:17` imports both; `CLIView.__init__(port: OutputPort | None = None)` defaults to `CliOutputPort()` and exposes `port` as a property typed `OutputPort`.
  - `scripts/agent/services/export_formatter.py:16` imports both and defaults a parameter to `out: OutputPort = CliOutputPort()`.
  - `scripts/agent/workflow/validate.py:16` imports `CliOutputPort` and uses only `port.write_stderr(...)` and `port.write(...)` - a workflow-package CLI wired into deployment (`deploy/deploy.sh`, `deploy/setup_services.sh`, `deploy/start_agent.sh` all run `python -m agent.workflow.validate`).
- The port is therefore depended on by four agent modules in three different sub-packages (`agent`, `agent.services`, `agent.workflow`), and only commands-internal modules use it for the purpose its docstring names ("from slash commands").
- No cycle exists today: `scripts/agent/commands/__init__.py` is a docstring-only file, and `rg "agent\.tool_output|agent\.cli_view" scripts/agent/commands` returns no match - so the upward edge is currently harmless at import time. It is, however, unenforced in both directions: `.importlinter`'s ten contracts are all cross-package forbidden contracts (`shared`, `db`, `rag`, `mcp_servers`, `eventbus`, `audit_store`, the agent MCP-config boundary, and the mdq/rag_pipeline boundaries), and none constrains direction between `agent` sub-packages. `agent.workflow -> agent.commands` is invisible to `lint-imports`.
- The tag vocabulary is placed the other way: `scripts/agent/output_tags.py` (777 B, `OutputTag`) sits at the agent package root and is imported by `commands/output_port.py`, i.e. the format constants live below the layer that owns the port that uses them.
- Leftover sibling: `scripts/agent/services/io_ports.py` (445 B) declares `class ExportOutputPort(Protocol)` with `write(content)` and `write_file(content, path, n_messages)`, and its module docstring says "No agent/* imports to prevent circular dependencies." `rg "ExportOutputPort" scripts tests` shows no production consumer: the only script-side references are `commands/output_port.py`'s own `(merged)` comments, and the only test reference is a "Test double implementing ExportOutputPort" in `tests/agent/services/test_export.py:13`. `export_formatter.py` - the services module the protocol was written for - uses `OutputPort` from `commands` instead.
- The merge is deliberate and dated: `issues/done/20260718-114608_agent_output_format_inventory.md` (resolved) recorded the plan "`commands/output_port.py` の `OutputPort` を `cli_view.py` の `Writer` と統合し、出力APIを1系統(Protocol経由)に寄せる" and inventoried `tool_output.py` as reaching `CliOutputPort` through `commands/output_port.py`. The `(merged)` section comments in `output_port.py` are that merge's trace, and `scripts/agent/cli_view.py:24` still defines `class WriterBase(ABC)` ("Allows partial test doubles to satisfy the output interface without implementing all methods") which `CLIView(WriterBase)` inherits.
- Both symbols are manifest-registered public API: `registry/manifests/agent_api.yaml` records `file: scripts/agent/commands/output_port.py` for `OutputPort` and `CliOutputPort` (lines 124-133; the first draft said 164-173) and `file: scripts/agent/services/io_ports.py` for `ExportOutputPort` (line ~1352-1356; the first draft said 1392-1395), re-verified 2026-12-16, and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` renders those rows (lines 63, 65, 192).
(Explicit in code plus manifest inspection, Confidence: High.)

## Problem
The output abstraction is owned by the layer that should own the least of it. `commands` is where slash-command handlers live, and it is the top of the agent package; the port it declares is now the shared output surface for tool-execution display, turn streaming, export formatting, workflow-definition validation, and the CLI view. That means a lower layer cannot get an output port without depending on the command layer: `agent/workflow/validate.py` - a standalone deploy-time validator that deliberately does not start the agent - imports the commands package, and `agent/services/export_formatter.py` does the same. The dependency points the wrong way, and the import-linter contracts cannot see it, so nothing prevents the pattern from spreading to the next workflow or services module that wants to print something.

The consequence is a protocol that every consumer must swallow whole. `validate.py` needs `write` and `write_stderr`; it imports a protocol whose members include table alignment, progress-line erasure, streaming tokens, startup banners, and export file writing. `runtime_checkable` makes that surface load-bearing in another way: `tests/test_cli_view.py` asserts `isinstance(port, OutputPort)`, so any member added to the protocol is a requirement imposed on every output implementation in the codebase, including the test doubles in modules that never render a table.

The split placement makes the confusion concrete: `OutputTag` (the prefix vocabulary the port prints) lives at the agent root, the port lives in `commands`, and the services layer keeps its own now-unused `ExportOutputPort` protocol with a "no agent/* imports to prevent circular dependencies" docstring - a note written to avoid exactly the upward edge that `export_formatter.py` in the same directory takes. So the package contains two answers to "where does the output port live", and one of them is dead code kept alive by a manifest entry and a test double.

There is also a second shape still standing: `cli_view.py`'s `WriterBase` ABC exists so "partial test doubles" can satisfy the output interface, while `OutputPort` is the Protocol that partial doubles are supposed to satisfy. The merge that produced `(merged)` comments removed one protocol but left the ABC and its delegation layer, which `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md` treats separately.

## Reason for Change
This is the last structural item in the workflow batch and the only one whose fix is a placement decision rather than a local cleanup. `flowrev001` and `flowrev002` consolidate modules inside the workflow package; this item is the one that decides which layer the shared output abstraction belongs to, and the `validate.py` case in this batch's own target area (`agent/workflow/`) is the live example.

## Implementation Intent
Relocate the port to a layer that every consumer may import, and make the placement carry the tag vocabulary too:
- Move `OutputPort` and `CliOutputPort` out of `agent/commands/` to the agent package root next to `output_tags.py` (the sibling that already sits there), or to a dedicated lower module if the maintainer prefers a named home. Update all importers (`agent/commands/*`, `agent/tool_output.py`, `agent/cli_view.py`, `agent/services/export_formatter.py`, `agent/workflow/validate.py`) to the new location. Whether a compatibility re-export stays in `agent/commands/output_port.py` is an explicit decision - a shim keeps the manifest row stable but preserves two import paths for one type.
- Decide the protocol's granularity at the same time: either keep one wide protocol (simplest, current behavior) or split it into capability Protocols (text/error output, table output, turn/stream output, export output) so `validate.py` and `tool_output.py` depend on what they call. If split, keep `CliOutputPort` implementing all of them so existing injection sites and `isinstance` assertions keep working.
- Resolve `services/io_ports.py::ExportOutputPort`: delete it (and its `agent_api.yaml` row) now that its shape is a subset of the moved protocol, or make `export_formatter.py` actually use it. Do not leave both.
- Add coverage so the direction cannot drift back: either an `.importlinter` contract forbidding `agent.workflow`/`agent.services` from importing `agent.commands`, or a recorded decision that no such contract is wanted. (The same open question is recorded in the session batch's issues; settle it once.)

## Target Files or Areas
- `scripts/agent/commands/output_port.py` (the moved content)
- `scripts/agent/commands/` import sites (slash-command handlers and `registry.py`, which receives a `CliOutputPort`)
- `scripts/agent/tool_output.py`, `scripts/agent/cli_view.py`, `scripts/agent/services/export_formatter.py`, `scripts/agent/workflow/validate.py`
- `scripts/agent/services/io_ports.py` (delete or actually adopt)
- `scripts/agent/output_tags.py` (placement reference; ideally unchanged)
- `.importlinter` (only if a coverage contract is adopted)
- `registry/manifests/agent_api.yaml` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md` (regenerated, not hand-edited)

## Required Changes
- Move the two classes to a layer below their lowest consumer, and rewrite every import.
- Keep every method name, signature, docstring wording, and printed format byte-identical: the output strings (`OutputTag` prefixes, `[usage]`, `[error]`, `[warn]`, `[fatal]`, two-space untagged lines, `write_table` alignment and separator rule, `write_progress`'s `\r` padding) are the user-visible contract and are asserted by tests.
- Keep `@runtime_checkable` and `CliOutputPort` satisfying `OutputPort` structurally, so `tests/test_cli_view.py`'s `isinstance` checks keep passing.
- Resolve the `ExportOutputPort` leftover in one direction and update the manifest accordingly.
- Keep `agent/workflow/validate.py` runnable as `python -m agent.workflow.validate <path>` with the same exit codes (1 on `WorkflowLoadError`, 0 on success) and the same stderr line shape (`f"{OutputTag.FATAL} Invalid workflow definition {args.path}: {exc}"`), since `deploy/deploy.sh`, `deploy/setup_services.sh`, and `deploy/start_agent.sh` gate deploys on it.

## Constraints
- Import layer contract (`skills/DESIGN.md` "Import layer contract"): layers may only import from themselves and layers below, and the canonical diagram lives in `rules/env.md` Architecture. A move from `commands` to the agent root is a relocation inside the `agent` layer, so no cross-package contract changes; `PYTHONPATH=scripts uv run lint-imports` must stay at 10 kept / 0 broken, and a new intra-agent contract must be added only as its own reviewed change with the count reported.
- Do not introduce a new import edge from `agent/commands/` to a module that imports `agent.commands` (the reason `commands/__init__.py` stays empty today). Keep `agent/commands/__init__.py` docstring-only.
- Do not change output behavior while moving: `issues/20261214-102128_replrev010_dedup-output-port-writes.md` owns the `write_success`/`write_no_data` format-owner change, and `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md` owns the `CLIView` delegation layer. This issue moves files and imports only.
- `OutputTag` must stay the single tag source (`agent/output_tags.py`); do not reintroduce literal tag strings into the port.
- `WriterBase` in `cli_view.py` may stay untouched; removing it is a separate decision (it exists for partial test doubles, and `tests/test_cli_view.py` exercises that role).
- `registry/manifests/agent_api.yaml` must be updated through the generator, not by hand: run `uv run python tools/generate_reference_table.py --manifests --type agent` and then `--check`, and confirm `docs/23_agent/agent_14_reference-api-subpackages-generated.md` rows show the new file paths.
- `tools/check_module_size.py`'s 32768 B ceiling must stay satisfied after the move (the port module is 7877 B today; a split into capability Protocols must not leave any module near the limit).
- Any `docs/` edit must pass `check_docs_quality.py`, `check_docs_structure.py <glob>`, `check_docs_content_policy.py`, and `check_docs_consistency.py --domain agent` per `rules/tool-gates.md`.

## Acceptance Criteria
- `rg "from agent.commands.output_port import" scripts` returns no match outside `agent/commands/` (or no match at all if no shim is kept), and the four non-commands importers point at the new location.
- `agent/workflow/validate.py` and `agent/services/export_formatter.py` no longer import anything from `agent.commands` for output purposes.
- `rg "ExportOutputPort" scripts` returns either no match (deleted) or matches that include a production `export_formatter.py` usage (adopted) - not the current state of "definition plus comments only".
- `uv run python tools/generate_reference_table.py --check` reports no drift, and the reference table's `OutputPort`/`CliOutputPort` rows name the new path.
- `uv run pytest tests/test_cli_view.py tests/agent/commands tests/agent/test_tool_output.py tests/test_export_formatter.py tests/agent/workflow` passes with unchanged expected output strings, and `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json` exits 0.
- `PYTHONPATH=scripts uv run lint-imports` reports 10 contracts kept, 0 broken (or the adopted count if a new contract was added, stated in this issue's resolution).

## Testing Expectations
- Run the output-focused suites first: `uv run pytest tests/test_cli_view.py tests/agent/test_tool_output.py tests/test_output_port.py tests/test_export_formatter.py`, then `uv run pytest tests/agent/commands`, then `uv run pytest tests/agent/workflow`, then `uv run pytest tests/agent` and `uv run pytest tests/`.
- Deploy-path proof: `PYTHONPATH=scripts uv run python -m agent.workflow.validate config/workflows/default.json` (expect exit 0 and the `OK:` line) and the same command against an invalid JSON file (expect exit 1 and the `[fatal]` stderr line).
- Structural proof if the protocol is split: a scratch fake implementing only the narrow protocol is accepted where `validate.py`-style output is needed, and rejected where table output is called.
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`, `uv run python tools/check_module_size.py`, `uv run python tools/check_docstrings.py`, then `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`docs/23_agent/agent_14_reference-api-subpackages-generated.md` rows for `OutputPort`, `CliOutputPort`, and `ExportOutputPort` change their file paths (generated). The narrative docs that mention output formatting - `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` (which shows the `agent.workflow.validate` command) and the agent operations/observability chapters - describe commands and behavior rather than module paths, so the expected change is verifying those commands still resolve; if any chapter names `commands/output_port.py`, update the path. Run the doc gates listed in the Constraints for whatever is edited. `agent_14`'s Keywords/front-matter rules apply to regenerated rows.

## Out of Scope
- The `write_success`/`write_no_data` format owner (`issues/20261214-102128_replrev010_dedup-output-port-writes.md`) and the `CLIView`/`WriterBase` delegation collapse (`issues/20261214-102127_replrev009_collapse-cli-view-delegation.md`).
- Splitting `agent/commands/` itself, or moving slash-command handlers.
- Adding tags to currently untagged messages.
- Merging the agent-side output port with the MCP server side's own output handling (a cross-package change with no current coupling).
- The workflow-package 2KB module merges (`flowrev001`, `flowrev002`): `services/io_ports.py` is outside the workflow package, so its deletion here is a leftover-resolution decision, not part of that merge analysis.

## Dependencies
- Land after `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md` and `issues/20261214-102128_replrev010_dedup-output-port-writes.md` if the owner wants one pass over the output layer: all three edit `output_port.py` and `cli_view.py`. If 020 lands first, both repl items rebase onto the new import path.
- Sequence with the intra-agent import-direction decision recorded in the session batch's issues (`issues/20261214-111833_sessrev009_recheck-stale-lazy-imports.md` and its open question about enforcing intra-agent direction): one policy decision, applied in both places.
- `agent/workflow/validate.py` is excluded from the workflow 2KB merges (`flowrev001`/`flowrev002` target `artifact_ops.py`, `attempt_ops.py`); this issue edits `validate.py`'s imports, so land the merges first or verify no overlap in the diff.

## Unresolved Questions
- Owner decision (2026-12-16, recorded from the batch instruction session): move `OutputPort` and `CliOutputPort` to `scripts/agent/output_port.py` (next to `output_tags.py`), rewrite every importer, keep NO compatibility re-export in `commands/output_port.py` (delete that module), delete `services/io_ports.py::ExportOutputPort` and regenerate the manifest, keep the single wide protocol, and add no new import-linter contract. This resolves the placement, shim, protocol-granularity, and `ExportOutputPort` questions below; `tests/agent/commands/test_removed_commands.py:165` must be repointed to the new path.
- Needs confirmation: which layer the port belongs in. The agent root next to `output_tags.py` is the minimal move; a dedicated output/IO module (or `shared/`) is a larger design step, and `shared/` would make the CLI port available outside the agent layer - `shared-is-leaf` permits `shared` to have no agent imports, and `CliOutputPort` has none today (`不明`: no document states the intended home).
- Needs confirmation: whether a compatibility re-export in `agent/commands/output_port.py` is acceptable. The repository's resolved issues elsewhere treat leftover re-export shims as debt, and `tests/agent/commands/test_removed_commands.py:165` imports the module path directly, so the choice affects tests (`不明`).
- Needs confirmation: whether the wide single protocol is intentional post-merge consolidation (the `(merged)` comments suggest one deliberate merge, and `issues/done/20260718-114608_agent_output_format_inventory.md` records it) or an accepted interim shape awaiting the `WriterBase` removal. If splitting into capability Protocols is rejected, record the wide protocol as accepted debt so the next consumer does not widen it further.
- Needs confirmation: whether `ExportOutputPort`'s manifest row exists because an external consumer (a script under `tools/` or a documented API surface) reads the manifest entry, which would make deletion a contract change rather than dead-code removal.

## AI Implementation Instruction
Move the classes, rewrite imports, and change no printed output and no method name. Prove the deploy CLI still works end to end. Resolve `ExportOutputPort` one way or the other in the same change, and regenerate the manifest and reference table rather than editing them. If a split into capability protocols is attempted, keep `CliOutputPort` satisfying every protocol so no injection site breaks.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-135120
- **Related target files**: `scripts/agent/commands/output_port.py`, `scripts/agent/tool_output.py`, `scripts/agent/cli_view.py`, `scripts/agent/services/export_formatter.py`, `scripts/agent/services/io_ports.py`, `scripts/agent/workflow/validate.py`, `scripts/agent/output_tags.py`, `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
