## Goal
- Regenerate the manifest so the two `idempotency_ops.py` entries become `attempt_ops.py` entries (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the generated file only, produced by one regeneration shared with the other generated document; never hand-edited; run after document 08 and after the flowrev001 regeneration if it has landed.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Generated file validated by `--check`.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
1. Run `uv run python tools/generate_reference_table.py --manifests --type agent`. 2. Run `--check`.

### Method
- After regeneration `rg "idempotency_ops" registry docs/23_agent/agent_14_reference-api-subpackages-generated.md` returns nothing.

### Details
- No prose edit.
- Executed at HEAD after the module deletion. The two entries are re-attributed rather than dropped: the manifest's `file:` line for `is_event_processed` and `begin_stage_if_new` changes from `scripts/agent/workflow/idempotency_ops.py` to `scripts/agent/workflow/attempt_ops.py`, so `rg "idempotency_ops" registry` is empty. `_validate_lease_duration` is not listed because the generator emits public API only.
- The entry is at the former line 2392 and 2397 (the Plan cited 2387 and 2392 at the evidence revision).
- The same staging note as the flowrev001 regeneration applies: `--manifests --type agent` writes the manifest, and the guarded doc block is re-rendered from the committed manifest, so the manifest had to be staged before the block updated. `--check` then reports no drift.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/generate_reference_table.py --check`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- No `idempotency_ops.py` entry remains and the check reports no drift (`REQ-005`).

## Out of Scope
- Hand edits.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference | Completed | 20261218-131546 | 20261218-131546 | Regenerated: the two entries are re-attributed to attempt_ops.py rather than deleted; no idempotency_ops entry remains (lines 2392/2397 at execution). |
| 2 | Run the reference check and the validation sequence (`rules/toolchain.md`) | Completed | 20261218-131546 | 20261218-131546 | generate_reference_table.py --check reports no drift after the manifest was staged and the doc block re-rendered; full sequence run once for the batch. |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `registry/manifests/agent_api.yaml`
