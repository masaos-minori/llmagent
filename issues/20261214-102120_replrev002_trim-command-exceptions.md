# Trim the unused command-exception vocabulary

## Priority
Low

## Summary
`scripts/agent/commands/exceptions.py` declares three exception classes no production handler ever raises: `CommandRenderingError` (line 21), `UnknownTierError` (line 53), and `UnknownPresetError` (line 40). Delete the two with zero references, and decide explicitly whether `UnknownPresetError` stays as a documented test probe or goes with a test repoint.

## Background
Live, raised classes in the same module (Explicit in code, Confidence: High):
- `CommandParseError`, `CommandValidationError`, `CommandDispatchError` — imported and raised by handlers, classified by `CommandRegistry._emit_command_error` (`registry.py:155-166`).
- `UnknownSubcommandError` — raised at `cmd_debug.py:84`, `cmd_session.py:508`, `cmd_mcp.py:432`.
- `UnknownPresetError` — no raiser anywhere in `scripts/`; referenced only by `tests/agent/commands/test_command_registry_dispatch.py:14,68` as a synthetic `side_effect` to prove the `[usage]` rendering path, and by `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:83` as an example of a `[usage]`-rendered subclass.
- `UnknownTierError` — zero references in `scripts/`, `tests/`, `tools/`, `docs/` beyond its own definition (the doc line above also names it). The tier display path uses a lookup fallback instead: `cmd_mcp.py:173` renders `TIER_LABELS.get(r.tier, r.tier.value)`, so an unrecognized tier is silently passed through rather than rejected.
- `CommandRenderingError` — zero references anywhere. The only rendering failure that actually raises is `CliOutputPort.write_table`, which raises a plain `ValueError` (`commands/output_port.py:141-145`), and `_emit_command_error`'s final `else` branch renders that as `[error]` (`registry.py:165`).

## Problem
The module advertises a domain-exception vocabulary that the command layer does not use (Explicit in code, Confidence: High). Two consequences:
- Readers of `exceptions.py` assume tier validation and rendering failures have defined error contracts; neither exists, and the tier path currently accepts unknown values silently.
- The generated reference API lists three public classes as part of the command subpackage surface (`docs/23_agent/agent_14_reference-api-subpackages-generated.md:55` for `UnknownPresetError`), making them look like supported API.

## Reason for Change
An unused exception class is not harmless boilerplate here: it implies behavior (rejecting unknown tiers, classifying rendering failures) that the REPL does not implement, and it keeps a doc paragraph describing a contract that no code enforces.

## Implementation Intent
- Delete `CommandRenderingError` and `UnknownTierError` from `exceptions.py`.
- For `UnknownPresetError`: keep it only if the repository wants a documented `[usage]`-subclass example; otherwise delete it and repoint `tests/agent/commands/test_command_registry_dispatch.py:68` to a live class that renders identically (`UnknownSubcommandError` or `CommandValidationError`), preserving the test's intent that a command-domain error renders as `[usage]`.
- Update `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md:83` so its subclass examples name only classes that exist.

## Target Files or Areas
- `scripts/agent/commands/exceptions.py`
- `tests/agent/commands/test_command_registry_dispatch.py` (only if `UnknownPresetError` is deleted)
- `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` (line 83 subclass examples)

## Required Changes
- Remove `CommandRenderingError` (lines 21-22) and `UnknownTierError` (lines 53-62).
- Decide and record the `UnknownPresetError` outcome (delete + test repoint, or keep with a one-line comment naming its role as a documented probe).
- Fix the doc sentence so it no longer cites deleted classes.

## Constraints
- `_emit_command_error`'s classification behavior must not change: the same exceptions must still render as `[usage]`, `sqlite3.Error` still renders with the partial-effect note, and everything else still renders as `[error]`.
- The `[usage]`-rendering test in `test_command_registry_dispatch.py` must keep asserting the same observable output after any repoint; do not weaken it to a broader `Exception`.
- Do not add tier validation to close the gap `UnknownTierError` implied; that is a feature decision outside this issue.

## Acceptance Criteria
- `rg "CommandRenderingError|UnknownTierError" scripts tests docs` matches nothing outside `issues/` history.
- `rg "UnknownPresetError"` either matches nothing, or matches `exceptions.py` plus its test and doc usage with the retention comment present.
- `tests/agent/commands/test_command_registry_dispatch.py` passes with the same assertions it makes today.

## Testing Expectations
- No new test behavior required; existing command-registry dispatch tests plus the full suite pass.
- `uv run ruff check` and `uv run mypy --no-namespace-packages` on `scripts/agent/commands/`.

## Documentation Impact
`docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` line 83 must be updated (it names the deleted classes). `docs/23_agent/agent_14_reference-api-subpackages-generated.md` and `agent_13_reference-api-generated.md` are regenerated by the docs gate; the stale-claim gate must show no remaining reference to removed classes.

## Out of Scope
- Adding unknown-tier rejection to the `/mcp` or config tier display paths.
- Introducing a rendering-error contract for `CliOutputPort.write_table`.
- The duplicated command-test harness classes (separate issue).

## Dependencies
- None. Shares only `registry.py` documentation context with `issues/20261214-102124_replrev006_fix-registry-dispatch-lookup.md`; no code overlap.

## Unresolved Questions
- Whether `UnknownPresetError` should be retained as the documentation example for `[usage]`-rendered subclasses (`不明`; the issue is resolved by the implementer recording the choice, and the doc line must match whichever choice is taken).

## AI Implementation Instruction
Deletion plus, if needed, one test repoint. Do not reclassify existing live exceptions, and do not introduce new exception classes as "replacements".

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102120
- **Related target files**: `scripts/agent/commands/exceptions.py`, `tests/agent/commands/test_command_registry_dispatch.py`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`
