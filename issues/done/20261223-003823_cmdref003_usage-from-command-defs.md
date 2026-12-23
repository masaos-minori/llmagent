# Generate command usage text from the command definitions

## Priority
Low

## Summary
Usage strings are written by hand in several handlers although CommandDef already describes every subcommand, and the /session text is already out of date.

## Background
command_defs_list is declared the single source of truth for commands and subcommands, and CommandDef.usages() renders usage lines.
Verification (2026-12-23, adversarial re-check): Corrected.
- Confirmed: the fallback text omits retention and --output; CommandDef.usages() has no production caller; the literals, the two try blocks and the duplicate id parser exist.
- tools/check_docs_consistency.py (commandcontract, GV-023) already renders usage from the definitions, so only the handler literals can drift. Priority lowered: the drift is one help message.
- tests call the handlers directly (not through dispatch()), so raising instead of printing changes what those tests see; test_agent_cmd_session.py asserts "Invalid session ID" and "[usage]".
- "/session purge …" is also a parse_int_arg usage value in db_session_ops.py; "/jobs {sub} <id>" is a further literal in the same mixin.
- plans/done/20261021-110616_plan.md REQ-002 asked the dispatch() boundary to add CommandDef.usages() to the message; the current boundary prints str(exc) only. Rendering the usage in the raised message satisfies the user-facing need; no boundary change is part of this issue.

## Problem
- Explicit in code: the fallback usage message in _SessionMixin._cmd_session() omits the retention subcommand and the --output form.
- Explicit in code (rg over scripts/): CommandDef.usages() has no production caller.
- Explicit in code: '/session list [n]', '/session rename <title>' and '/history [n]' are repeated as literals.
- Explicit in code: an unknown /session subcommand prints a usage string, while /mcp, /debug and /jobs raise UnknownSubcommandError.
- Explicit in code: _session_list() and _cmd_history() catch CommandValidationError only to print what the registry boundary already prints for that exception, and _parse_positive_session_id() duplicates parse_int_arg() with minimum=1.

## Reason for Change
Every new subcommand must be added in several places, and one has already been missed.

## Implementation Intent
Add CommandDef lookup by name and a usage(subcommand) method next to usages(), and use it for every literal including "/jobs <sub> <id>". Invalid arguments raise CommandValidationError and let dispatch() print it. Session ids use parse_int_arg(minimum=1) with the existing "Invalid session ID: must be a positive integer" text.

## Target Files or Areas
- scripts/agent/commands/cmd_session.py
- scripts/agent/commands/cmd_context.py
- scripts/agent/commands/db_session_ops.py
- scripts/agent/commands/command_defs.py
- tests/agent/commands/

## Required Changes
- Add the lookup and replace the literal usage strings.
- Raise UnknownSubcommandError for unknown /session subcommands, with the valid names taken from the definition.
- Remove the redundant try blocks and the separate id parser.
- Update the direct-call tests to expect the exceptions, or route them through dispatch().

## Constraints
Errors stay non-fatal through dispatch(). No job may be registered or approval asked for invalid purge arguments. Accepted arguments do not change; message text may change only where the definitions differ (the purge line gains its option names).

## Acceptance Criteria
- The unknown-subcommand message of /session lists every defined subcommand.
- No hand-written usage literal remains in the handlers.

## Testing Expectations
uv run pytest on the affected test modules, uv run ruff check, uv run mypy --no-namespace-packages scripts/ tests/eventbus tools, PYTHONPATH=scripts uv run lint-imports, and uv run python tools/run_validation_gates.py.

## Documentation Impact
Run tools/check_docs_consistency.py (GV-023 compares the definitions with the docs).

## Out of Scope
Adding or removing commands.

## Dependencies
Coordinate with issues/20261223-003824_cmdref004_split-session-jobs-mixin.md (same file; do this first).

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Do not change accepted arguments.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-003823
- **Related target files**: scripts/agent/commands/cmd_session.py, scripts/agent/commands/cmd_context.py, scripts/agent/commands/db_session_ops.py, scripts/agent/commands/command_defs.py, tests/agent/commands/
