## Goal
- Regenerate the manifest so the `pending_tool_calls` entry disappears (`REQ-004`).

## Scope
**Release unit**: delete-and-regenerate

- In scope: the generated file only, produced by one regeneration shared with the other generated document; never hand-edited; run after document 03.

## Assumptions
- Execution order across this Plan's procedures (document numbers follow the Plan's target-row order; the test rows are companions of document 03): 03 first with its companion tests (the helpers are added and the call sites retargeted while the function still exists, so each step stays green), then the function deletion in the same document, then 04 and 05 (one regeneration); one commit. This Plan lands first of the group that also edits the tool-call state module (flowrev006, flowrev013, flowrev019).
- Step 3a re-run at HEAD: `rg pending_tool_calls` finds the definition, 16 call sites in the state-store tests, 1 in the engine test and the two generated entries, exactly as the Plan recorded. Overlap judgments (Step 2): flowrev006, 013 and 019 edit other functions of the same module and the same two test files; compatible, locate by content. The generated files are regenerated last in the batch.


## Design decisions
- The generator lists every public top-level symbol, so deleting the function drops the entry.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
1. Run `uv run python tools/generate_reference_table.py --manifests --type agent`. 2. Run `--check`.

### Method
- After regeneration `rg "pending_tool_calls" registry docs` returns nothing.

### Details
- No prose edit.

#### Findings

- Ran after document 03. One regeneration shared with document 05: the entry at the former line 2497 is gone
  (`git diff` shows 5 deleted lines, no other manifest change).
- `uv run python tools/generate_reference_table.py --check` reports no drift;
  `uv run pytest tests/tools/test_generate_reference_table.py -q` 34 passed.
- Generator quirk: `--manifests --type agent` writes the manifest but re-renders the guarded doc block from the
  committed manifest, so the shared run had to be a full `--manifests` run after the manifest was written.
- `tools/check_reference_table_drift.py` named in the validation plan does not exist in `tools/`; the reference check
  is `uv run python tools/generate_reference_table.py --check`.
- Batch F full validation sequence (`uv run python tools/run_validation_gates.py --full --base origin/master`): every
  gate passes, including the filtered full pytest run, `diff-cover` at 100% on the 10 changed `scripts/` lines,
  `pre-commit`, `check_workitem_structure.py --archived-status`, `check_docs_structure.py` link reachability, and
  `generate_reference_table.py --check` with no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run pytest tests/tools/test_generate_reference_table.py -q`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The entry is gone and the check reports no drift (`REQ-004`).

## Out of Scope
- Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference | Completed | 20261218-165510 | 20261218-165510 | Shared regeneration run after document 03; the pending_tool_calls entry is gone, no other manifest change. |
| 2 | Run the reference check and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-165510 | 20261218-165510 | generate_reference_table.py --check reports no drift; tests/tools/test_generate_reference_table.py 34 passed. The full sequence is run once for Batch F before commit. |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261214-135108_flowrev008_delete-test-only-query.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-204118_flowrev008_delete-test-only-query.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-192406
- **Related target files**: `registry/manifests/agent_api.yaml`
