## Goal
- Update the Implementation References entry to `scripts/agent/workflow/attempt_ops.py` (`REQ-006`).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one path mention in one sentence.

## Assumptions
- Execution preconditions: the flowrev005 procedures are executed first (`lease_expires_from()` then uses the shared timestamp helper); locate by content and stop and report if `attempt_ops.py` still hand-writes the timestamp literal. Execution order across this Plan's procedures (document numbers follow the Plan's target-row order): 01 first (the moved functions exist in `attempt_ops.py` while `idempotency_ops.py` still exists), then 02 with its companion tests, 03, 06, then 08 with its companion test (repoint, then delete the module), then 09 and 10 (one regeneration), then 11, 12, 13 (docs); code and tests in one commit, docs and regeneration in the same commit.
- Step 3a re-run at HEAD: the three functions, the importers and the doc mentions are as the Plan lists them (the manifest and generated rows are located by content). Overlap judgments (Step 2): flowrev001 edits the same `state_store.py` import block, two of the same test files and the same generated files (compatible; whichever lands second rebases its import lines; regenerate the generated files last); flowrev003, 004, 006, 008, 010, 012, 017, 018 edit other regions of the shared files; `agent_03_03` is also edited by the flowrev010 Plan and the flowrev015 procedures (other sentences).


## Design decisions
- Wording unchanged except the module name.

## Alternatives considered
N/A: the Plan records the alternatives.

## Implementation
### Target file
`docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`

### Procedure
1. Edit the mention. 2. Run the docs and ADR gates.

### Method
- Change the path of the entry for `begin_stage_if_new()` only; no invariant text, no test citation changes.

### Details
- `rg "idempotency_ops" docs` returns nothing afterwards.
- Executed at HEAD: the entry is at line 281, matching the Plan citation, and only its path changed.
- Recorded as a finding: `check_adr_reference.py` inspects only files cited by `docs/10_adr/adr_01_index.md`'s Invariant Matrix, so moving this Implementation References entry to `attempt_ops.py` does not require an ADR marker in that module, which carries none. The gate reports no issues.
- `check_adr_structure.py` prints three pre-existing warnings for `adr_02_01_002_platform-config-isolation.md`, unrelated to this change; the other gates report no issues.

## Compatibility considerations
N/A: no contract change

## Security considerations
N/A: no trust boundary

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_adr_invariant_matrix.py`; `uv run python tools/check_adr_reference.py`; `uv run python tools/check_adr_structure.py`; `uv run python tools/check_docs_quality.py`; `uv run python tools/check_docs_consistency.py --domain agent`; `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The mention names `attempt_ops.py` (`REQ-006`).

## Out of Scope
- Invariant text.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the mention | Completed | 20261218-131546 | 20261218-131546 | Line 281 matched the citation; only the path changed, no invariant text or test citation change. |
| 2 | Run the documentation and ADR checkers (`rules/tool-gates.md`) | Completed | 20261218-131546 | 20261218-131546 | ADR matrix, reference, structure, docs quality and agent consistency checks pass; check_adr_reference inspects only Invariant Matrix citations, so no ADR marker is required in attempt_ops.py. |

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
- **Requirement ID**: `REQ-006`
- **Source issue**: issues/20261214-135102_flowrev002_merge-attempt-lease-ops.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261216-202745_flowrev002_merge-attempt-lease-ops.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-191856
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
