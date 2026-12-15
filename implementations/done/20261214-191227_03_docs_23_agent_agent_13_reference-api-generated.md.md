## Goal
`REQ-001`, `REQ-003`: regenerate the reference so it no longer lists `HistoryManagerResult` and shows `init_tracer` with its new return type.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The file is generated: never hand-edit between the guard comments (the header says so). The same generator run also rewrites `registry/manifests/agent_api.yaml` (procedure 04).
- Run it only after the `scripts/agent/factory.py` procedure (seq 01) is implemented, because it reads live sources.
- Overlap judgment (Plan Assumptions): compatible overlap with the startuprev007 and startuprev009 Plans on this generated file; the last regeneration wins.

## Design decisions
- Use the repository generator, not an edit.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives for the URL item (consume `ctx.conv.llm_url`, move the assignment, a derived property).

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
Regenerate `docs/23_agent/agent_13_reference-api-generated.md` with the generator.

### Method
1. After seq 01 is implemented, run `uv run python tools/generate_reference_table.py --manifests`.
2. Inspect `git diff docs/23_agent/agent_13_reference-api-generated.md registry/manifests/agent_api.yaml`: only the `HistoryManagerResult` row/entry removal and the `init_tracer` signature change (`-> TracerProtocol`) are expected.
3. If the diff holds unrelated drift (other symbols changed by other uncommitted work), stop and report; do not commit unrelated regeneration.

### Details
Do not hand-edit the file; the manifest and this file are one generator run, so procedure 04 is satisfied by the same run.

## Compatibility considerations
Documentation only; no runtime effect.

## Security considerations
N/A: no input, credential or permission handling changes.

## Rollback considerations
N/A: revert the commit (regenerating again also restores it).

## Validation plan
`uv run python tools/generate_reference_table.py --manifests && uv run python tools/generate_reference_table.py --check`; `uv run python tools/check_docs_structure.py docs/23_agent/agent_13_reference-api-generated.md`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- `rg "HistoryManagerResult" docs` matches nothing; `init_tracer` row shows `-> TracerProtocol`; `--check` exits 0.

## Out of Scope
Hand edits; other generated documents.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the generator after seq 01 and inspect the diff (Method 1-3) | Completed | 20261215-095738 | 20261215-095738 | REQ-001, REQ-003 the generator run that this step owns was performed in the seq 01 cycle, because the reference gate and the pre-commit hook compare scripts/agent/ against the committed manifest; the diff was exactly the expected scope, the HistoryManagerResult row removed and the init_tracer signature changed to -> TracerProtocol, with no unrelated drift, so Method 3 required no report and nothing was withheld; completion criteria verified against current source: rg "HistoryManagerResult" docs matches nothing and the docs row shows def init_tracer(ctx) -> TracerProtocol |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261215-095738 | 20261215-095738 | generator --check, docs gates generate_reference_table.py --check exits 0 with No drift found; check_docs_structure.py on the generated file passes; run_validation_gates passes; this cycle added no content change because the generated file was committed in the seq 01 cycle |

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
- **Requirement ID**: `REQ-001`, `REQ-003` (generated reference follows the code)
- **Source issue**: issues/20261214-092814_startuprev008_tighten-factory-builder-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-175114_startuprev008_tighten-factory-builder-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-191227
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
