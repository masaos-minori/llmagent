## Goal
- Remove the four trailing `# noqa: E402` directives that suppress nothing (REQ-001), so the E402 comment in `pyproject.toml` no longer relies on them.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the four import lines at the top of `scripts/agent/commands/cmd_config.py`.
- Plan: `plans/20261221-095348_cmdrev003_dead-e402-suppressions.md`, row 1.

## Assumptions
- Verified while writing this procedure: `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands` reports exactly four `RUF100` findings (lines 21, 23, 24, 25 of this file, `non-enabled: E402` because E402 is in the repository ignore list) and nothing else.
- The four imports stay in place and in the same order; only the trailing directives are removed.
- Order: implement before the `pyproject.toml` document of this Plan (`implementations/20261221-103354_02_pyproject.toml.md`), whose comment states that this file no longer carries the pragmas.
- No other Plan targets this file.

## Design decisions
- Delete only the directives; do not reformat the imports or change the import order.

## Alternatives considered
N/A: single cleanup.

## Implementation
### Target file
`scripts/agent/commands/cmd_config.py`

### Procedure
1. Delete the trailing `  # noqa: E402` from the four import lines (`shared.config_field_types`, `agent.commands.cmd_config_display`, `agent.commands.cmd_config_stats`, `agent.services.exceptions`).
2. Alternatively run `uv run ruff check --extend-select RUF100 --fix scripts/agent/commands/cmd_config.py` and confirm the diff is exactly the four directives.

### Method
- Verify before and after with `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands`; it must report no finding afterwards.

### Details
- Do not touch the `TYPE_CHECKING` block or any other line.

## Compatibility considerations
N/A: lint-configuration and comment text only; no runtime behavior change.

## Security considerations
N/A: documentation-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run ruff check --extend-select RUF100 --output-format concise scripts/agent/commands`
- `uv run ruff check scripts/agent/commands`
- `uv run python tools/run_validation_gates.py` (includes the suppression checker for `scripts/`)

## Completion criteria
- `rg -n "noqa: E402" scripts/agent/commands` returns nothing.
- `uv run ruff check --extend-select RUF100 scripts/agent/commands` and `uv run ruff check scripts/agent/commands` report no finding.

## Out of Scope
- Enabling `RUF100` repo-wide, the remaining E402 findings in `scripts/eventbus/`, `tests/`, and `tools/` (separate debt), removing the `E402` ignore entry, and the `E501` entry.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the four trailing `# noqa: E402` directives | Completed | 20261221-184500 | 20261221-192129 | Changed: scripts/agent/commands/cmd_config.py; the four directives removed; RUF100 clean afterwards; confirmed the four imports are plain top-level imports (not real E402 sites), consistent with the unused-directive finding |
| 2 | Run the documentation validation gates (`rules/tool-gates.md`) | Completed | 20261221-184500 | 20261221-192129 | Gates Pass; targeted test_agent_cmd_config.py 52 passed; batch-end full suite 20303 passed, diff coverage 100% |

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
- **Requirement ID**: `REQ-001` (no `noqa: E402` remains under `scripts/agent/commands/`), `REQ-004` (ruff stays clean)
- **Source issue**: issues/20261221-031937_cmdrev003_dead-e402-suppressions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-095348_cmdrev003_dead-e402-suppressions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-103354
- **Related target files**: `scripts/agent/commands/cmd_config.py`
