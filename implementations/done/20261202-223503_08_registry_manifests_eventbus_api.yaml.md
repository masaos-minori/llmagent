# Implementation Procedure: registry/manifests/eventbus_api.yaml

## Goal
- Regenerate the EventBus API fact manifest so the new public symbol `get_latest_available_seq` (new) is listed (REQ-005 generated inventory).

## Scope
**Release unit**: read-path change and its generated reference outputs

## Assumptions
- Evidence taken from the Plan's recorded revision `f7f7fcce38266111dfb769029b691db3ca98057f`; `check_evidence_freshness.py` reports this file unchanged since that revision.
- The manifest is written by `tools/generate_reference_table.py --manifests`, which reads the live sources, and `--check` exits 1 on drift in CI (`tools/TOOL_DESCRIPTIONS.md`); the file is not hand-edited, so the row content comes from the generator, not from typed text.
- The manifest already lists `scripts/eventbus/retention.py` symbols including `get_earliest_available_seq` (`registry/manifests/eventbus_api.yaml:448-449`), so only one entry is added.
- The generator derives each entry's description from the source docstring, so procedure 01's docstring wording determines the generated text; no description is invented here.

## Design decisions
- Regenerate rather than hand-edit, because the CI gate compares the committed manifest with the live sources and a hand-edited entry can drift from the generator's deterministic output.

## Alternatives considered
N/A: generated output, no design alternative.

## Implementation
### Target file
`registry/manifests/eventbus_api.yaml`

### Procedure
- Run `uv run python tools/generate_reference_table.py --manifests --type eventbus` after procedures 01 and 02 are committed, and commit the result.

### Method
- Nothing to write by hand: the generator adds the entry for the new public symbol in its own ordering, and the guarded block in `docs/24_eventbus/eventbus_08_reference_api.md` (procedure 09) is re-rendered by the same run.

### Details
- Run `uv run python tools/generate_reference_table.py --check --type eventbus` afterwards to confirm no drift remains (AC-005).

## Compatibility considerations
- `tests/tools/test_generate_reference_table.py` is the validation companion named by the Plan row 8; it must still pass after the regenerated entry.
- The regenerated block in `docs/24_eventbus/eventbus_08_reference_api.md` gains one row, which is procedure 09's target; the two must come from the same generator run.

## Security considerations
N/A: generated inventory of public symbols, no security surface.

## Rollback considerations
N/A: revert the commit; re-running the generator after a revert reproduces the previous content.

## Validation plan
- `uv run python tools/generate_reference_table.py --manifests --type eventbus` then `uv run python tools/generate_reference_table.py --check --type eventbus` — the new symbol appears and no drift is reported (AC-005).
- `uv run pytest tests/tools/test_generate_reference_table.py -q` — passes.

## Completion criteria
- The manifest lists `get_latest_available_seq` with the signature and description taken from the source, and `--check` reports no drift between manifest, guarded block, and live sources (AC-005).

## Out of Scope
- No symbol outside `scripts/eventbus/retention.py` is added, and no existing entry is reworded.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is not updated: no Known Issue or Approval Ledger entry is created or closed from this Plan (REQ-007).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest from live sources after procedures 01 and 02 | Completed | 20261203-003600 | 20261203-003700 | Plan Phase 3; REQ-005; Files: registry/manifests/eventbus_api.yaml; regenerated from live sources, the retention.py block gains the get_latest_available_seq row; no hand edit |
| 2 | Run `generate_reference_table.py --check --type eventbus` and the generator's tests | Completed | 20261203-003600 | 20261203-003755 | rules/tool-gates.md row 45 (generated-reference gate); generate_reference_table.py --check passes for the domain; generator tests 33 passed |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | N/A: no standalone Unknown or Risk issue file is filed | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-005` (regenerate the generated outputs the new public symbol enters)
- **Source issue**: `issues/20261127-085932_amem004_eventbus-retention-registry.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261202-215952_amem004_eventbus-retention-registry.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261202-223503
- **Related target files**: `registry/manifests/eventbus_api.yaml`
