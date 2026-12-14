## Goal
`REQ-001`, `REQ-002`: regenerate the subpackage reference so `StartupInterrupted` appears under `scripts/agent/shared/exceptions.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Added to the Plan by a fallout amendment after the first procedure pass: `StartupInterrupted` moves from `scripts/agent/startup.py` (top-level list) to `scripts/agent/shared/exceptions.py` (subpackage list), so the manifest and both generated references change.
- Generated: never hand-edit. One generator run rewrites the manifest and both references; procedures 12, 13 and 14 are satisfied by the same run.
- Run only after procedures 01-07 and 09 (the code and test moves) are implemented, because the generator reads live sources.
- Overlap judgment: compatible overlap with the startuprev007, startuprev008 and startuprev009 Plans on the generated files; the last regeneration wins, and unrelated drift is reported, not attributed here.

## Design decisions
- Regenerate with the repository generator.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (hand-edit the generated files).

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure
Regenerate `docs/23_agent/agent_14_reference-api-subpackages-generated.md` with the generator.

### Method
1. Run `uv run python tools/generate_reference_table.py --manifests` (skip if another procedure of this Plan already ran it).
2. Inspect the diff of `registry/manifests/agent_api.yaml`, `docs/23_agent/agent_13_reference-api-generated.md` and `docs/23_agent/agent_14_reference-api-subpackages-generated.md`: expected is the `StartupInterrupted` entry moving from `scripts/agent/startup.py` to `scripts/agent/shared/exceptions.py`; unrelated drift from other uncommitted work is reported, not committed.
3. Run `uv run python tools/generate_reference_table.py --check`; expect exit 0.

### Details
The subpackage reference lists `scripts/agent/shared` symbols (for example `retry_helper.py`).

## Compatibility considerations
Documentation only.

## Security considerations
N/A: generated file.

## Rollback considerations
N/A: revert the commit (regenerating also restores it).

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The subpackage reference has a `scripts/agent/shared/exceptions.py` row for `StartupInterrupted`; `--check` exits 0.

## Out of Scope
Hand edits; other generated files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator and inspect the diff (Method 1-3) | Completed | 20261214-194343 | 20261214-194343 | Implemented in this batch; validated: ruff, mypy, lint-imports, bandit; 213 targeted tests, full suite 19674 passed; two unrelated tests flaked under parallel run and pass alone; diff-cover 100% |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261214-194343 | 20261214-194343 | generator --check, gates |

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
- **Requirement ID**: `REQ-001`, `REQ-002` (generated output follows the move; amended in as a fallout row)
- **Source issue**: issues/20261214-092807_startuprev001_remove-startup-circular-import.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174430_startuprev001_remove-startup-circular-import.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-181800
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
