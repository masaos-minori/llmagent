## Goal

Reword the per-consumer status in the `scripts/shared/tool_constants.py` docstring so membership-based operation-type sub-classification is named as the consumer role, while the declared field remains the authority and the sets still decide no class by themselves (REQ-007, AC-06, D3).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the module docstring of `scripts/shared/tool_constants.py` (`:2-22`) — the "No runtime decision reads them" sentence (`:7-8`) and the "risk classification and retry classification" bullet (`:19-20`).
- Out of scope: every frozenset value in the module; `scripts/agent/tool_policy.py` (read as evidence, not edited); `scripts/shared/tool_routing_validation.py`; `docs/22_mcp/mcp_03_02_tool-registry.md` (MCP-owned, already states the correct role at `:21`).

## Assumptions

- The conflict is real in the repository: the docstring states "No runtime decision reads them" (`scripts/shared/tool_constants.py:7-8`), while `scripts/agent/tool_policy.py:93-105` sub-classifies a declared side-effect class using `DELETE_TOOLS` and `_EXEC_TOOLS` membership (`UNK-05`, resolved by evidence in the Plan).
- The recommended option is the wording fix that matches `docs/22_mcp/mcp_03_02_tool-registry.md:21`: membership is an operation-type sub-classification input; the declared `side_effect_class` remains the authority; disagreement is reported by `check_write_classification()` and changes no decision.
- `scripts/agent/tool_policy.py` and its test pins stay untouched (Risk mitigation: "rewording ... could be read as changing a decision input" is answered by editing wording only).

## Design decisions

- Docstring-only change (REQ-007, per the Plan's UNK-05 recommended option): the two consumers are stated as they actually are — the registry seed and the operation-type sub-classification input — instead of a blanket "nothing reads them".
- The sentence must keep both halves: membership is consulted for sub-classification **and** the sets decide no class by themselves, because the authority is the declared field (ADR-003 Decision Detail #8 / INV-03 as recorded in `docs/22_mcp/mcp_03_02_tool-registry.md:21`). Disagreement is reported by `check_write_classification()`, not applied.
- Report the conflict outcome in the commit message and the Plan's recorded-conflict list (`UNK-05`), not by changing any decision code (REQ-011).

## Alternatives considered

- Change `scripts/agent/tool_policy.py::classify_operation_type()` to stop consulting membership: rejected by the UNK-05 recommended option and by the Plan row (`tool_policy.py` is reference-only); the behavior matches the MCP-owned documentation and the declared-field authority is intact.
- Leave the docstring and file a documentation issue only: rejected, because the Plan row assigns the reword to this file and the current sentence is false at HEAD.

## Implementation
### Target file
`scripts/shared/tool_constants.py`

### Procedure

- Edit only the module docstring (`scripts/shared/tool_constants.py:2-22`); leave every frozenset from `:27` onward byte-for-byte unchanged.
- Replace "No runtime decision reads them." (`:7-8`) with a sentence naming the two actual consumer roles: the one-time import-time registry seed, and membership-based operation-type sub-classification in `agent/tool_policy.py::classify_operation_type()`, with the declared `side_effect_class` remaining the decision authority.
- Update the "risk classification and retry classification" bullet (`:19-20`) so it states that these sets are consulted as a sub-classification input and as drift-report comparison data, and that they decide no class by themselves.

### Method

- Wording targets: keep the existing "Per-consumer status" list structure (`:13-21`); add an "operation-type sub-classification" bullet mirroring `docs/22_mcp/mcp_03_02_tool-registry.md:21` ("membership is a sub-classification input; the declared field is the authority; disagreement is reported by `check_write_classification()`").
- Keep the read-only-frozensets note (`:21-22`) and the `agentcfg003, REQ-007` citation (`:2`).

### Details

- No executable line changes: the file stays at its recorded per-file coverage rate 1.0 and its current size (7823 B, under the 32768 B gate).
- Churn note from the Plan affected-areas table: this file has churn 9 in 30 days; keep the diff to the docstring so review stays mechanical.

## Compatibility considerations

- 27 importers and 18 test files consume the sets; values are untouched, so `tests/shared/test_tool_constants.py` and the drift checks (`check_write_classification()` in `scripts/shared/tool_routing_validation.py`) behave identically (AC-06).
- `scripts/shared/tool_registry.py` seeds from these sets at import time (`scripts/shared/tool_registry.py:19`); that relationship is unchanged.

## Security considerations

- Stating the consumer role truthfully matters for the fail-closed posture: a reader can see that membership influences a sub-classification while the declared tier and class fields remain the safety authority (REQ-007, ADR-004 unchanged).

## Rollback considerations

- Revert the docstring alone; no behavioral coupling exists to any other row.

## Validation plan

- `uv run pytest tests/shared/test_tool_constants.py` — passes; reference data unchanged.
- `uv run pytest tests/shared/test_tool_routing_validation.py tests/shared/test_tool_registry.py` — drift checks unaffected.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run bandit -r scripts/ -c pyproject.toml` — clean.
- `uv run lint-imports` — contracts kept; `uv run python tools/check_docstrings.py` — no new finding.

## Completion criteria

- The docstring names operation-type sub-classification as the consumer role and still states that the sets decide no class by themselves (AC-06).
- No frozenset value changed and `tests/shared/test_tool_constants.py` passes unchanged.
- `UNK-05` remains recorded as a reported conflict resolved by wording, not by a decision-code change (REQ-011).

## Out of Scope

- Any change to `scripts/agent/tool_policy.py` or its tests.
- Any change to the set contents, including adding or removing tool names.
- Editing the MCP-owned pages that describe the same boundary.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-031433 | 20261211-031433 |  |
| 2 | No new tests; confirm `tests/shared/test_tool_constants.py` passes unchanged | Completed | 20261211-031433 | 20261211-031433 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-031433 | 20261211-031433 |  |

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
- **Requirement ID**: `REQ-007` (consumer role stated as it is)
- **Source issue**: `issues/20261204-102137_shared002_runtime-routing-authority.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-151040_shared002_runtime-routing-authority.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-003605
- **Related target files**: `scripts/shared/tool_constants.py`
