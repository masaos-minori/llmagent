## Goal
`InjectionPolicy` has no unused prefix field (REQ-002).

## Scope
**Release unit**: cleanup
- In scope: `scripts/agent/memory/injection.py`.
- Out of scope: Labelling of snippets.

## Assumptions
- memref001 (vector-disabled ingestion) and memref002 (trimming stage) are already implemented, so the retriever, injection module, and test module are in their post-change state.
- In production the event is persisted after the lookup, so it can never be its own stored candidate; the exclusion argument protected only the index-less test path.
- `FtsRetriever._recency_days` is read by scoring and stays.

## Design decisions
- Delete the ignored inputs; require the dedup index; read the policy threshold directly.

## Alternatives considered
N/A: the Plan Design chose constants over a zero-argument function.

## Implementation
### Target file
`scripts/agent/memory/injection.py`

### Procedure
Delete the `format_prefix_episodic` field of `InjectionPolicy`.

### Method
Edit the file.

### Details
Only the field line; `max_episodic` and `max_snippet_length` stay. `rg -n format_prefix_episodic scripts tests` returns nothing after the companion test edit.

### Companion test files
- `tests/agent/memory/test_memory_injection_security.py`
  - Procedure: Delete `test_injection_policy_format_prefix_matches_constant` and `test_canonical_path_does_not_reuse_the_policy_prefix`; the label equality case already fixes the snippet text.
  - Validation: `uv run pytest tests/agent/memory/test_memory_injection_security.py -q -p no:randomly`: pass.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: no `format_prefix_episodic` remains.

## Out of Scope
- Labelling of snippets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153810 | 20261223-153810 | Implemented; tests pass |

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261223-003119_memref005_memory-unused-parameters.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015045_memref005_memory-unused-parameters.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-152821
- **Related target files**: `scripts/agent/memory/injection.py`, `tests/agent/memory/test_memory_injection_security.py`
