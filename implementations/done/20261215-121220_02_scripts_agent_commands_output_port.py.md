## Goal
Add the private helper, delegate, extend the class docstring (``REQ-001`, `REQ-002`, `REQ-003``).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: Add the private helper, delegate, extend the class docstring. Not in scope: the other documents of this Plan.

## Assumptions
- Both public names and both protocol members stay: they carry call-site intent and have 12 production callers (the Issue's claim of an MCP-server consumer is unsupported).
- No `OutputTag` value is added; success and no-data lines stay untagged by design.
- The existing tests compare `captured.out.strip()`, so the indent is unpinned; the new test pins it without `strip()`.
- The merged-section comments at `output_port.py:45,97,165,222` are not disturbed.
- `cli_view.py` wrappers need no edit here.

## Design decisions
- One private helper holds the untagged format.

## Alternatives considered
Collapsing `write_success` and `write_no_data` into one public method was rejected (renames a protocol member).

## Implementation
### Target file
`scripts/agent/commands/output_port.py`

### Procedure
1. Complete the companion test first. 2. Add `def _write_untagged(self, text: str) -> None: print(f"  {text}")` to `CliOutputPort`. 3. Make `write_success` and `write_no_data` each call `self._write_untagged(text)` (keep their docstrings). 4. Add one sentence to the `CliOutputPort` class docstring: success and no-data lines intentionally carry no `OutputTag`; tags are reserved for the error, usage, warn, fatal, and context classes. 5. Keep the first docstring line unchanged.

### Method
Edit the file, then run the focused tests after each step.

### Details
Current lines `output_port.py:110-131`. Name created here: `_write_untagged` (new).

### Companion test files
- `tests/test_output_port.py`
  - Procedure: Add `test_untagged_messages_share_one_format` (new): with `capsys`, call `write_success("x")` and `write_no_data("x")` on a `CliOutputPort` and assert each prints exactly `"  x\n"` (no `strip()`). Keep the two existing prefix tests unchanged.
  - Validation: `uv run pytest tests/test_output_port.py` passes.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/test_output_port.py tests/test_cli_view.py tests/agent/commands -q`
- `uv run ruff check scripts tests`, `uv run mypy --no-namespace-packages scripts/agent/commands/output_port.py`, `uv run python tools/generate_reference_table.py --check`
- `rg -n 'print\(f"  \{text\}"\)' scripts/agent/commands/output_port.py` matches exactly one line

## Completion criteria
- The change is applied and the validation commands pass.

## Out of Scope
- New tags, collapsing the two methods, `write_kv`, the `CLIView` forwarding layer.
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the change in this file | Completed | 20261215-185003 | 20261215-185003 | Step2 clean; Files: scripts/agent/commands/output_port.py, tests/test_output_port.py (parity test compares unstripped output) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-185003 | 20261215-185003 |  |
| 3 | Update documentation: none expected (generated summaries use the first docstring line, unchanged) | Completed | 20261215-185003 | 20261215-185003 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261214-102128_replrev010_dedup-output-port-writes.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-115408_replrev010_dedup-output-port-writes.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-121220
- **Related target files**: `scripts/agent/commands/output_port.py`, `tests/test_output_port.py`
