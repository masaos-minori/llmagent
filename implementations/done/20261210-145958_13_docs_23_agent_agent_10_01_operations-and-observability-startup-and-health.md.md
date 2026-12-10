# Name the embedding-dimension check in the startup-stage document

## Goal

Name `embedding_dimensions` in the runtime-stage enumeration and record its stage exception, which is what `REQ-007`
and the Plan's UNK-02 decision require of this document.

## Scope
**Release unit**: N/A: not part of a release unit

In scope:
- Extend the runtime-stage enumeration and the FATAL-skip sentence in the paragraph at
  `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:60`.

Out of scope: the check itself (Procedure 7) and the Key Constraints claim at `:52`, which stays as written. See Out of
Scope.

## Assumptions

- The paragraph states the stage rule as "A check that reads only configuration belongs to the config-only stage, and
  a check that needs a running service belongs to the runtime stage"
  (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:60`), and Procedure 7's check reads
  only configuration but runs in the runtime stage (Explicit in document).
- `check_services()` already returns the pipeline on a FATAL before running the remaining runtime checks
  (`scripts/agent/startup_validation.py:240-241, 275-276`), so a stage-skip sentence naming a new FATAL source
  matches existing behavior (Plan UNK-02 decision).

## Design decisions

- Keep the check in the runtime stage and document it as the recorded exception to the stage rule (Plan UNK-02 option
  adopted at `plans/20261209-201423_test002_embedding-dimension-pins.md:169-173`): the pins call
  `startup._check_services()`, so moving the check to the config-only stage would change what the Issue forbids
  changing.
- The enumeration edit and the exception clause are one paragraph edit, so the stage rule and its exception stay in one
  place.

## Alternatives considered

- Move the check to `check_config()` and document it as a config-only check: rejected by Plan Design
  `plans/20261209-201423_test002_embedding-dimension-pins.md:236-238` (the pins call the runtime-stage entry point).
- Leave the stage rule unqualified and add only the source name: rejected. The rule sentence would then contradict the
  enumeration two sentences earlier, which is the class of mismatch Procedure 16 registers.

## Implementation

### Target file
`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Procedure

1. Add `embedding_dimensions` to the runtime-stage enumeration
   (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:60`).
2. Extend the FATAL-skip sentence in the same paragraph, and add the exception clause after the stage-rule sentence.
3. Run the documentation checkers (`rules/tool-gates.md`).

### Method

Three edits inside one paragraph. No heading, table, or link changes.

### Details

before (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:60`, the two sentences):

```
The runtime stage (`readiness`, `mcp_tool_discovery`, `rag_consistency`) needs running services and runs after the servers are started and verified; it skips tool discovery and the RAG check on any runtime-stage FATAL (readiness or tool discovery).
```

after:

```
The runtime stage (`embedding_dimensions`, `readiness`, `mcp_tool_discovery`, `rag_consistency`) needs running services and runs after the servers are started and verified; it returns before the readiness probe on an `embedding_dimensions` FATAL, and skips tool discovery and the RAG check on any other runtime-stage FATAL (readiness or tool discovery).
```

before (same paragraph, final sentence):

```
A check that reads only configuration belongs to the config-only stage, and a check that needs a running service belongs to the runtime stage.
```

after:

```
A check that reads only configuration belongs to the config-only stage, and a check that needs a running service belongs to the runtime stage. The `embedding_dimensions` check is the recorded exception to that rule: it reads only the typed configuration, but it runs first in the runtime stage so that a dimension mismatch aborts startup before a service is probed or any tool is published.
```

## Compatibility considerations

- Requires Procedure 7: the source label `embedding_dimensions` must exist in the pipeline before the enumeration
  names it.
- The Key Constraints claim at `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52`
  ("Embedding dimension mismatches are treated as startup failures to prevent vector search data corruption") needs no
  edit: Procedure 7 makes it true, which is the point of the Issue.
- The severity table's FATAL row (`docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:64`)
  describes the abort as raising `RuntimeError` in `StartupOrchestrator._finish_validation_stage()`
  (`scripts/agent/startup.py:200-213`); the pipeline-level early return is documented by the edited sentence, so the
  table needs no change.

## Security considerations

N/A: the edit is descriptive.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- Commands: `uv run python tools/check_docs_consistency.py --domain agent`, `uv run python tools/check_docs_structure.py`,
  `uv run python tools/detect_stale_references.py implementations/20261210-145958_13_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md`.
- Pairing: `uv run pytest tests/agent/test_startup_memory_failures.py tests/agent/test_startup_severity_classification.py -q`
  after Procedures 7 and 10, which is where the documented severity is asserted.
- Final gate: `uv run python tools/run_validation_gates.py`, then `uv run pre-commit run --all-files`.

## Completion criteria

- The runtime-stage enumeration names `embedding_dimensions`, the skip semantics are stated for its FATAL, and the
  stage-rule exception is recorded (AC-007).
- The document keeps its existing Key Constraints claim about dimension mismatches unchanged.

## Out of Scope

- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:52`: the claim stays as written.
- `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md:62-67`: the severity table stays
  unchanged.
- `scripts/agent/startup_validation.py`: Procedure 7 owns the check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the runtime-stage enumeration, skip sentence, and exception clause | Completed | 20261210-183000 | 20261210-183000 | Lands after Procedure 7 |
| 2 | Run the documentation checkers named in Validation plan | Completed | 20261210-183000 | 20261210-183000 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | |

## Traceability

- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-007`
- **Source issue**: `issues/20261209-180644_test002_embedding-dimension-pins.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261209-201423_test002_embedding-dimension-pins.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: `20261210-145958`
- **Related target files**: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`
