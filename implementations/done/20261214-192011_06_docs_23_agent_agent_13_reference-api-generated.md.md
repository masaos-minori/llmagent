## Goal
`REQ-004`: regenerate the reference so `PromptSetup` appears under `scripts/agent/startup.py`.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Generated: never hand-edit. The same generator run rewrites `registry/manifests/agent_api.yaml` (procedure 07).
- Run after procedures 01-02.
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev007 and startuprev008 Plans on this generated file; the last regeneration wins.

## Design decisions
- Run the repository generator.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (fold the test file into `tests/agent/test_startup.py`, keep the module).

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
Regenerate `docs/23_agent/agent_13_reference-api-generated.md`.

### Method
1. Run `uv run python tools/generate_reference_table.py --manifests`.
2. Inspect `git diff` of the reference and the manifest: expected is the `PromptSetup` row moving from `startup_prompt_setup.py` to `startup.py` (and any symbols other Plans changed that are already implemented; report unrelated drift instead of attributing it here).
3. Run `uv run python tools/generate_reference_table.py --check`; expect exit 0.

### Details
If another generated page (for example the subpackage reference) changes for symbols of this Plan, include it only if the generator wrote it.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: documentation only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `rg "startup_prompt_setup" docs` matches nothing and the row names `scripts/agent/startup.py`; `--check` exits 0.

## Out of Scope
Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator and inspect the diff (Method 1-3) | Completed | — | — | REQ-004 generator run after procedures 01-02; the reference diff is exactly the PromptSetup row moving from startup_prompt_setup.py to startup.py, no unrelated drift; the summary reflects the Method 4 two-sentence class docstring. Other manifests the generator wrote showed no diff. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | generator --check, docs gates generate_reference_table.py --check exit 0; check_docs_structure.py pass; rg startup_prompt_setup over docs matches nothing; gates pass. |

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
- **Requirement ID**: `REQ-004` (generated reference)
- **Source issue**: issues/20261214-092815_startuprev009_merge-startup-prompt-setup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174918_startuprev009_merge-startup-prompt-setup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-192011
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
