# Give the untagged command message format one owner in `OutputPort`

## Priority
Low

## Summary
`CliOutputPort.write_success` and `CliOutputPort.write_no_data` produce byte-identical output (`print(f"  {text}")`) through two separately declared protocol members, and `CLIView` forwards both as separate wrappers. Keep the two names but give the untagged two-space format a single implementation, and record why the tag vocabulary leaves these two messages untagged.

## Background
`scripts/agent/commands/output_port.py` (Explicit in code, Confidence: High):
- Protocol members (lines 30-34): `write_success` — "Write a success message prefixed with a space." and `write_no_data` — "Write a no-data message prefixed with a space."
- Implementation (lines 121-131):

```
    def write_success(self, text: str) -> None:
        """Write a success message prefixed with a space."""
        print(f"  {text}")
...
    def write_no_data(self, text: str) -> None:
        """Write a no-data message prefixed with a space."""
        print(f"  {text}")
```

- The neighbouring tagged variants share the `OutputTag` vocabulary instead of literals: `write_error` → `print(f"  {OutputTag.ERROR} {text}")` (line 127) and `write_validation_error` → `print(f"  {OutputTag.USAGE} {text}")` (line 135). `OutputTag` lives in `scripts/agent/output_tags.py` (777 B, shared leaf constants).
- Both names are live at the call sites, in different situations: `write_no_data` is used by `cmd_context.py` (3 occurrences) and `cmd_session.py` (3); `write_success` by `cmd_context.py` (2) and `cmd_session.py` (4). `CLIView` forwards each (`cli_view.py:225`, `229`), and `tests/test_output_port.py` exercises both (6 and 8 occurrences). `tests/mcp_servers/github/test_github_write_outcomes.py` asserts `write_success` from the MCP-server side, so the name is consumed outside `scripts/agent`.

## Problem
- The indent/spacing rule for untagged command output exists twice (Explicit in code). A change such as switching to a `[ok]` tag, or aligning to the `key_width` used by `write_kv`, must be applied in both bodies and in both `CLIView` wrappers.
- Two protocol members with identical behavior make the interface less honest: a caller cannot tell from `OutputPort` whether the difference is presentational (it is not) or semantic (it is only intent at the call site) (Strongly implied by code).
- The tag asymmetry is undocumented: `[error]`, `[usage]`, `[warn]`, `[fatal]`, `[context]` come from `OutputTag`, while success and no-data messages deliberately carry no tag, and nothing in `output_port.py` states that choice (Explicit in code, Confidence: Medium).

## Reason for Change
Small, self-contained dedup in the surface every slash command prints through. It is also the method-level counterpart of the output-layer consolidation in `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md`.

## Implementation Intent
- Add one private formatting helper in `CliOutputPort`, e.g. `def _write_untagged(self, text: str) -> None: print(f"  {text}")`, and make `write_success` and `write_no_data` both call it.
- Keep both protocol members and both names (they carry distinct call-site intent and are asserted by tests in and outside `scripts/agent`).
- Extend the `CliOutputPort` class docstring (lines 110-115) with one sentence recording that success and no-data lines intentionally carry no `OutputTag`, and that tags are reserved for the error/usage/warn/fatal/context classes.

## Target Files or Areas
- `scripts/agent/commands/output_port.py` (`OutputPort.write_success` / `write_no_data` docstrings, `CliOutputPort` lines 121-131)
- `scripts/agent/cli_view.py` (lines 225-231, only if the delegation change in the companion issue repoints them)

## Required Changes
- One implementation of the untagged format inside `CliOutputPort`.
- No call-site renames: every `write_success` / `write_no_data` caller keeps its current method.
- A documented note on the tag/untagged split.

## Constraints
- Output must stay byte-identical for both methods, including the two-space indent and the single trailing newline from `print` (tests assert exact strings in `tests/test_output_port.py`).
- Do not introduce a new `OutputTag` value (for example `[ok]`): that is a user-visible output change requiring a docs and test decision outside this issue.
- The `OutputPort` protocol's member set must not shrink: `tests/mcp_servers/github/test_github_write_outcomes.py` and the MCP-server implementations that satisfy the protocol structurally keep both members.
- Keep the merged section comments (`# --- Writer Protocol methods (merged) ---` at line 80 and `# --- ExportOutputPort Protocol methods (merged) ---` at line 97) accurate; they document the historical merge of the Writer and ExportOutputPort protocols.

## Acceptance Criteria
- `rg "print\(f\"  \{text\}\"\)" scripts/agent/commands/output_port.py` matches exactly one line.
- `write_success` and `write_no_data` bodies each delegate to that one helper.
- `tests/test_output_port.py` passes with unchanged assertions, and the two methods' `tests/` reference counts stay the same.

## Testing Expectations
- No new test behavior required; existing `tests/test_output_port.py`, `tests/test_cli_view.py`, `tests/agent/commands/` message assertions pass.
- Full suite, `uv run ruff check`, `uv run mypy --no-namespace-packages` on `output_port.py`.

## Documentation Impact
`docs/23_agent/agent_07_01_cli-and-commands.md` (output format section) documents which tags appear in command output; confirm it does not claim a success tag. `docs/23_agent/agent_13_reference-api-generated.md` regenerates; the private helper is not part of the public surface.

## Out of Scope
- Adding tags to success/no-data output.
- Collapsing `write_success` / `write_no_data` into one public method (rejected here: it renames a cross-layer protocol member and would churn MCP-server consumers).
- The `CLIView` forwarding layer and the `WriterBase` duplication (companion issue).

## Dependencies
- Related to `issues/20261214-102127_replrev009_collapse-cli-view-delegation.md`; either order, the second rebases. Independent of the registry, mixin, and reserved-command issues.

## Unresolved Questions
- Whether `write_kv`'s two-space indent should also route through the same helper (`Needs confirmation`; `write_kv` currently prints `f"  {k:<{key_width}}: {v}"`, a different format that shares only the indent).

## AI Implementation Instruction
Extract one private helper and delegate; do not rename or remove a protocol member and do not change printed strings.

## Traceability
- **Workflow phase**: `python-code-review` review of the `scripts/agent` REPL runtime path, filed via `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261214-102128
- **Related target files**: `scripts/agent/commands/output_port.py`, `scripts/agent/cli_view.py`
