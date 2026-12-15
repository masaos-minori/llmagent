# Collapse the duplicated writer interface in the CLI output layer

## Priority
Medium

## Summary
The REPL's output layer defines the same writer surface twice — `WriterBase` (an ABC of `NotImplementedError` stubs in `scripts/agent/cli_view.py:24-69`) and the `OutputPort` protocol (`scripts/agent/commands/output_port.py:14-107`) — and `CLIView` then re-declares sixteen methods whose bodies only forward to an internally constructed `CliOutputPort`. Give the writer surface one owner and wire a single output port through the REPL.

## Background
- `scripts/agent/cli_view.py` (9079 B): `WriterBase(ABC)` (line 24) declares `write_token`, `write_compress_notice`, `write_turn_start`, `write_turn_end`, `write_llm_error`, `write_progress`, `clear_progress`, `write_warning`, `write_fatal`, `write_turn_not_persisted`, `write_startup_banner` (lines 32-69), each raising `NotImplementedError`. `CLIView(WriterBase)` (line 72) is its only subclass in `scripts/` (Explicit in code).
- `WriterBase` is never used as an annotation, parameter type, or `isinstance` check in production: `rg "WriterBase" scripts` matches only its definition and `class CLIView(WriterBase)`. Its only consumers are `tests/test_cli_view.py:16,421,428,470,475,486` (test doubles `PartialWriter` / `FullWriter` and `isinstance` assertions) (Explicit in code, Confidence: High).
- Production consumers annotate the concrete class instead: `view: CLIView` appears in `startup.py:53`, `startup_banner.py:37`, `startup_validation.py:188`, `startup_component_init.py:33`, `startup_reporter.py:62`, `startup_mcp_starter.py:50`, `factory.py:85,144,175`, `startup_prompt_setup.py:19`, `repl_input_loop.py:72`, `resource_shutdown_coordinator.py:134`.
- `CLIView.__init__` (lines 81-96) accepts `port: OutputPort | None` and defaults to constructing its own `CliOutputPort()` (line 94). Its `port` property (lines 98-101) is read only by `tests/test_cli_view.py:293,299`.
- Sixteen `CLIView` methods are pure forwarding (Explicit in code): `write_compress_notice` (138), `write_turn_start` (142), `write_turn_end` (146), `write_llm_error` (150), `clear_progress` (159), `write_warning` (187), `write_fatal` (191), `write_turn_not_persisted` (195), `write_startup_banner` (199), `write` (213), `write_table` (217), `write_error` (221), `write_success` (225), `write_no_data` (229), `write_validation_error` (233), `write_kv` (237), `write_file` (241), `write_stderr` (245). Only `write_token` (133) and `write_progress` (154) add behavior (they call `stop_spinner()` first), and only `setup_readline` (103), `write_history` (126), `start_spinner` (163), `stop_spinner` (180) are genuinely terminal-management code.
- The spinner bypasses the port entirely: `_spin()` prints with `print(f"\r  {frame} {msg}...", ...)` (line 174) and `stop_spinner` prints the clear sequence directly (line 184), while everything else is routed through `self._port` (Explicit in code).
- The process constructs several independent `CliOutputPort` instances (Explicit in code): `cli_view.py:94` (via `repl.py:81`, which passes no port), `commands/registry.py:69` reached through `CommandRegistry(self._ctx)` at `startup_component_init.py:112`, and the class-level default `_out: OutputPort = CliOutputPort()` at `commands/mixin_base.py:51`. `CLIView` already implements every `OutputPort` protocol member structurally.

## Problem
- Two interface definitions describe the same eleven-method writer surface, with different contracts: `WriterBase` requires subclass implementations, `OutputPort` is a structural protocol, and `CliOutputPort` is the only implementation used by either (Explicit in code, Confidence: High). A new output method must be added in three places (protocol, ABC stub, implementation) before `CLIView` can forward it.
- The forwarding layer means the "separation of concerns between terminal management and output formatting" stated in the `CLIView` docstring (lines 73-77) is not actually observable in the call graph: `repl_input_loop.py`, `startup.py`, and the shutdown coordinator all call the forwarding wrappers, and the spinner writes straight to stdout, so the port boundary is enforced inconsistently (Strongly implied by code).
- Multiple independent `CliOutputPort` instances per process make the port look injectable while production never injects one; a test that wants to capture all REPL output must patch several objects (`tests/test_cli_view.py:164-171` mocks a port via the `TestDelegationVerification` fixtures, `tests/agent/test_repl.py:314` mocks the registry's output separately) (Explicit in code, Confidence: Medium).

## Reason for Change
The output layer sits under every REPL-visible behavior (startup banner, turn streaming, command tables, shutdown reporting). Removing one of the two interface definitions and wiring one port instance reduces the number of places a formatting change has to touch from three to one.

## Implementation Intent
Recommended shape (the maintainer decides between the two options below and records the choice):
- Option A (default): delete `WriterBase` and make `CLIView` a plain class that structurally satisfies `OutputPort` (it already does). Keep its delegating methods only where they add spinner or terminal behavior; for the pure-forwarding methods, keep the wrappers only while a consumer still calls them through the view, and remove a wrapper in the same change as repointing its last consumer to `view.port`.
- Option B: keep `WriterBase` as the documented view contract and delete the `OutputPort`/`CliOutputPort` duplication instead by making `CliOutputPort` the single implementation of `WriterBase`.
- In both options: construct one `CliOutputPort` in `AgentREPL.__init__` (`repl.py:81`), pass it as `CLIView(list(self.SLASH_COMMANDS), port=self._out)`, and reach the same instance in `startup_component_init.py:112` as `CommandRegistry(self._ctx, self._view.port())`, so the REPL process has one port instance for the view and the command registry.
- Route the spinner's writes through the port (`OutputPort` gains a progress-line contract) or document explicitly that terminal-control writes bypass the port.

## Target Files or Areas
- `scripts/agent/cli_view.py` (`WriterBase`, the forwarding methods, spinner writes)
- `scripts/agent/repl.py` (line 81, port construction and injection)
- `scripts/agent/startup_component_init.py` (line 112, registry construction)
- `scripts/agent/commands/output_port.py` (`OutputPort`, `CliOutputPort`, the merged Writer/Export sections)
- `tests/test_cli_view.py` (WriterBase doubles and `port` assertions), `tests/test_output_port.py`, `tests/agent/test_repl.py`

## Required Changes
- One interface definition of the writer surface remains in `scripts/agent`.
- One `CliOutputPort` instance serves the view and the command registry in the REPL process.
- `CLIView` keeps its real responsibilities: readline setup/history (`103`, `126`), spinner (`163`, `180`), and the progress/token spinner-aware writes (`133`, `154`).

## Constraints
- `docs/23_agent/agent_07_01_cli-and-commands.md` and the CLI chapters describe `CLIView` and `OutputPort` responsibilities; the surviving design must be documented consistently with them (`rules/skill-runtime.md` stale-claim gate).
- `tests/test_cli_view.py` (18317 B, 54 tests) asserts `isinstance(view, WriterBase)` and `isinstance(view.port, CliOutputPort)`; if `WriterBase` is deleted those assertions must be replaced with protocol-based ones (`isinstance(view, OutputPort)` requires the protocol to be `runtime_checkable`, which is currently a plain `Protocol` at `output_port.py:14`) rather than deleted.
- Startup call order must not change: readline setup happens once in `startup_component_init.py:62` and history save happens in `resource_shutdown_coordinator.py:216`; this issue changes wiring, not lifecycle ownership.
- Output must stay byte-identical: `[error]` / `[usage]` / `[warn]` / `[fatal]` prefixes come from `OutputTag` constants (`commands/output_port.py:127,135`), and the spinner clear sequence and progress-line writes are user-visible.
- Do not change the library-side default ports (`scripts/agent/tool_output.py:15`, `scripts/agent/services/export_formatter.py:73`, `scripts/agent/workflow/validate.py:30`): those are runtime-layer defaults covered by other review scopes.

## Acceptance Criteria
- Exactly one of `WriterBase` or the `OutputPort`-as-declared-separate-surface duplication remains: `rg "class WriterBase" scripts` matches nothing (Option A) or `rg "class OutputPort" scripts/agent/commands/output_port.py` matches nothing (Option B), and no consumer references the deleted name.
- `rg "CliOutputPort(" scripts/agent` shows at most one construction reachable from `AgentREPL.__init__` for the view/registry pair (plus the unchanged library-side defaults).
- `/help`, `/mcp status`, the startup banner, turn streaming, and shutdown reports produce identical output, verified by the existing test expectations.

## Testing Expectations
- Repointed `tests/test_cli_view.py` assertions (no reduction in the 54 existing tests), `tests/test_output_port.py`, and `tests/agent/test_repl.py` pass.
- Add one test asserting the view and the command registry share the same port object (`registry._out is view.port`), which is the observable outcome of the single-instance wiring.
- Full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages`.

## Documentation Impact
Update the CLI/commands chapter that describes the writer/output-port split (`docs/23_agent/agent_07_01_cli-and-commands.md` and its subchapters) so it names the surviving interface; regenerate `docs/23_agent/agent_13_reference-api-generated.md` and `agent_14_reference-api-subpackages-generated.md`.

## Out of Scope
- Terminal-UI features (spinner frames, history length, completer behavior).
- The library-layer `CliOutputPort` defaults listed in Constraints.
- The identical `write_success` / `write_no_data` bodies (separate issue).

## Dependencies
- Larger than the other REPL issues: land after `issues/20261214-102119_replrev001_remove-mixin-passthrough-inits.md` and `issues/20261214-102124_replrev006_fix-registry-dispatch-lookup.md` so `CommandRegistry.__init__` and the mixin bases are already settled.
- Related to `issues/20261214-102128_replrev010_dedup-output-port-writes.md`, which handles the output-port method-level duplication; either order, the second rebases.

## Unresolved Questions
- Which interface survives, `WriterBase` or `OutputPort` (`不明`; a maintainer decision is required, and Option A is the default recommendation here).
- Whether `OutputPort` should become `runtime_checkable` to support protocol-based test assertions (`Needs confirmation`, low impact).

## AI Implementation Instruction
Interface-collapse change with wiring, not a behavior change. Do not delete a forwarding method before its last consumer is repointed, and do not change any printed string.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102127
- **Related target files**: `scripts/agent/cli_view.py`, `scripts/agent/repl.py`, `scripts/agent/startup_component_init.py`, `scripts/agent/commands/output_port.py`, `tests/test_cli_view.py`, `tests/test_output_port.py`
