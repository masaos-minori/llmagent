## Goal
`REQ-004`: bring the agent API manifest, the source of the generated reference, in line with the moved class.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Added to the Plan by a fallout amendment: the manifest lists `PromptSetup` under `file: scripts/agent/startup_prompt_setup.py`.
- Written by the same generator run as procedure 06.

## Design decisions
- Regenerate; never hand-edit.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
Regenerate `registry/manifests/agent_api.yaml` (the same run as procedure 06).

### Method
1. After procedures 01-02, run `uv run python tools/generate_reference_table.py --manifests` (skip if procedure 06 already ran it).
2. Confirm the `PromptSetup` entry now has `file: scripts/agent/startup.py`.
3. Run `uv run python tools/generate_reference_table.py --check`; expect exit 0.

### Details
Report unrelated manifest drift instead of committing it.

## Compatibility considerations
A generated registry file; no runtime effect.

## Security considerations
N/A: generated registry file.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py` (contract manifest gate).

## Completion criteria
- No manifest entry names `scripts/agent/startup_prompt_setup.py`; `--check` exits 0.

## Out of Scope
Hand edits; other manifests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate and inspect the diff (Method 1-3) | Completed | — | — | REQ-004 written by the same generator run as procedure 06; the PromptSetup entry now has file: scripts/agent/startup.py; --check exit 0. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | generator --check, gates generate_reference_table.py --check exit 0; contract manifest gate green in run_validation_gates.py. |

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
- **Requirement ID**: `REQ-004` (amended in as a fallout row, Step 3c)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `registry/manifests/agent_api.yaml`
