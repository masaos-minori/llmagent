## Goal
- Renumber the stage comments in `scripts/agent/startup_validation.py` to the actual pipeline order and bring the one documentation citation of a numbered comment into agreement.

## Priority
Low

## Scope
- **In-Scope**:
  - Comment-only renumbering in `scripts/agent/startup_validation.py`: config-stage comments become 1 (MCP authentication check), 2 (Component mandatoriness cross-check), 3 (Routing tier drift); runtime-stage comments become 4 (Embedding dimension agreement), 5 (Service readiness), 6 (MCP tool discovery and validation), 7 (RAG consistency).
  - Updating the single documentation citation `("1b. MCP authentication check")` to `("1. MCP authentication check")` in the startup documentation.
- **Out-of-Scope**:
  - Any logic change or stage reordering (issue Constraints and AI Implementation Instruction).
  - The alternative form that drops numbering in favor of stage names; the issue offered both, and renumbering is chosen here because the documentation already cites the numbered comment form, so the citation form stays intact. Recorded as a decision, not a blocker.
  - The ADR reference "6. Non-Persistence of Startup Validation Results", which is the ADR's own section heading, not a code comment citation.
- **Dependencies**: N/A: none.

## Background
The `check_config` split is recorded in the archived procedure `implementations/done/20261104-142300_01_scripts_agent_startup_validation.py.md`; the comments kept pre-split numbering. At HEAD `003da1d63`, `check_config` comments read `# 1b. MCP authentication check`, `# 3. Component mandatoriness cross-check`, `# 5b. Routing tier drift`; `check_services` comments read `# 1c. Embedding dimension agreement`, `# 2. Service readiness`, `# 4. MCP tool discovery and validation (consolidated)`, `# 6. RAG consistency`. The startup documentation lists the config-only stage contents as `mcp_auth`, `component_mandatoriness`, `routing_drift` and the runtime stage contents as `embedding_dimensions`, `readiness`, `mcp_tool_discovery`, `rag_consistency`, and cites `mcp_auth` with its comment text `("1b. MCP authentication check")`. The code execution order matches the documentation's stage contents order, so renumbering to 1-7 in execution order makes comments, code, and documentation agree.

## Problem
Stage comment numbers disagree with the actual pipeline order: `1b` and `5b` sit in the config stage among `3`, and `1c` starts the runtime stage after them, so a reader mapping startup stages to documentation gets numbers that no longer describe order.

## Reason for Change
Documentation/code mismatch; low-risk comment-only fix that restores one-to-one agreement between comment numbers, execution order, and the documentation stage list.

## Implementation Intent
Renumber the seven stage comments to the current execution order (config stage 1-3, runtime stage 4-7), keeping each comment's stage name text unchanged, then update the one documentation citation to the new number.

## Requirements
- `REQ-001`: The seven stage comments in `scripts/agent/startup_validation.py` are numbered 1 through 7 in execution order, comment-only, with no stage reordering and no comment text changes other than the numbers.
- `REQ-002`: The documentation citation of the MCP authentication check comment matches the renumbered comment.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify: renumber the seven stage comments to execution order (config stage 1-3, runtime stage 4-7) | The comments carry pre-split numbers `1b`, `3`, `5b` in `check_config` and `1c`, `2`, `4`, `6` in `check_services`, which no longer match the pipeline order | REQ-001; AC-1 | `scripts/agent/startup_validation.py` stage comment lines checked in Step 3; function boundaries confirmed: `check_config` contains the `1b`/`3`/`5b` comments, `check_services` contains the `1c`/`2`/`4`/`6` comments, in that order | `tests/agent/test_startup_validation.py` (no behavior change; existing tests must keep passing) | Verified |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify: update the one citation `("1b. MCP authentication check")` to `("1. MCP authentication check")` | The documentation cites the numbered comment verbatim, so it must agree with the renumbered comment | REQ-002; AC-2 | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` `mcp_auth` entry cites `("1b. MCP authentication check")` (checked in Step 3); no other `docs/` citation of a numbered stage comment found (checked in Step 3) | `uv run python tools/run_validation_gates.py` doc-quality gate | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_index.md` | Task-scope mapping for the startup documentation target ("Agent startup / verification / troubleshooting") | REQ-002 |
| `implementations/done/20261104-142300_01_scripts_agent_startup_validation.py.md` | Records the `check_config` split that made the numbers stale; read to confirm the current order is the intended one, not to re-execute | Background; REQ-001 basis |

## Acceptance Criteria
- AC-1 (REQ-001): No stage comment number contradicts the pipeline order: reading the comments top to bottom yields 1, 2, 3 within `check_config` and 4, 5, 6, 7 within `check_services`.
- AC-2 (REQ-002): The documentation's citation of the MCP authentication check comment equals the renumbered comment text.

## Tests
- Not required (comment-only, per the issue's Testing Expectations). Existing tests must keep passing as a no-behavior-change check: `uv run pytest tests/agent/test_startup_validation.py`.

## Documentation Impact
Documentation must be updated for REQ-002 in the startup-validation doc named by `docs/00_index.md`'s "Document References by Task" table for the "Agent startup / verification / troubleshooting" task scope: the `mcp_auth` citation `("1b. MCP authentication check")` becomes `("1. MCP authentication check")`. No other documentation claim changes; the ADR reference "6. Non-Persistence of Startup Validation Results" is an internal section heading and is not affected.

## Assumptions
- Renumbering is chosen over the stage-name form offered by the issue because the documentation already cites the numbered-comment form; choosing the other form would rewrite more documentation for the same agreement. Recorded as a decision under the standing instruction to proceed with the recommended option.
- Comment text other than numbers is unchanged, so no documentation entry quotes any other stage comment.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: no unresolved question; the issue lists none, and the two offered forms are resolved by the decision above | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/startup_validation.py` | Modify (comments only) | Low: comment-only, no behavior change | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/`, so the comment change reaches production on the next deploy; no `deploy.sh` line change is needed) |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Modify | Low | N/A: Path A | N/A: Path A | not applicable (`deploy.sh` syncs `scripts/` and `registry/`, not `docs/`) |

## Design
- Decision (renumber, recommended): renumber the seven stage comments to execution order 1-7; keep comment name text unchanged. The stage-name alternative is recorded as rejected for this Plan because the documentation's citation style already assumes the numbered form.
- Path A classification: 2 target files; comment-only change; no public or runtime-facing interface change; no schema change; no consumer scan needed.
- New numbering mapping: `1b` to 1, `3` to 2, `5b` to 3 (config stage); `1c` to 4, `2` to 5, `4` to 6, `6` to 7 (runtime stage). The mapping preserves each comment's stage name, so the documentation stage list and the code comment names already agree; only numbers change.
- Cross-plan overlap judged in Step 8b: `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` is also targeted by `plans/20261219-220841_startuprev001_routing-drift-dead-check.md`. Judged non-contradicting: that Plan adds a reportability statement about `routing_drift`, this Plan updates the `mcp_auth` citation number; different items in the same section, no shared claim. Implement in either order.

## Implementation steps
1. **Phase 1: Renumber comments**
   - [ ] Renumber the seven stage comments in `scripts/agent/startup_validation.py` to 1-7 in execution order per the mapping in Design (REQ-001; row 1).
2. **Phase 2: Documentation citation**
   - [ ] Update the `mcp_auth` citation in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` to the renumbered comment text (REQ-002; row 2), per the task-scope mapping in `docs/00_index.md`.
3. **Phase 3: Verification**
   - [ ] Confirm AC-1 by reading the comments in file order, then run the no-behavior-change check and the fast validation gates for rows 1 and 2 (REQ-001, REQ-002): `uv run pytest tests/agent/test_startup_validation.py`, then `uv run python tools/run_validation_gates.py` (`git add -N` is not needed; both files are tracked).
   - [ ] No behavior or configuration change, so the comment change reaches production only through the regular `scripts/` rsync on the next deploy; no separate deployment step is planned here.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/startup_validation.py` | Static baseline (comment-only, no new behavior) | `uv run radon cc scripts/agent/startup_validation.py -s`; `uv run vulture scripts/agent/startup_validation.py --min-confidence 80`; `uv run bandit -c pyproject.toml scripts/agent/startup_validation.py` | Baseline recorded in Step 5 (cycle 1): highest complexity C (18) at `check_services`, `check_config` B (7); no vulture or bandit findings; comment-only change cannot alter these numbers |
| `scripts/agent/startup_validation.py` | Diff-scoped coverage | `rules/toolchain.md` section 7 sequence without `--fail-under` | Baseline recorded in Step 5: no measurable diff-coverage lines at HEAD `003da1d63`; comment-only changes produce no executable diff lines, so the section 7 threshold of 90 percent is not applicable to this Plan's change; the existing no-behavior-change test run stands as the check |
| `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | Documentation gate | `uv run python tools/run_validation_gates.py` | Doc-quality gate passes; the updated citation matches the renumbered comment; no stale claim introduced |
| Existing test suite for the module | Unit (regression) | `uv run pytest tests/agent/test_startup_validation.py` | Pass; no behavior change |

## Risks
- **Risk**: A comment-only change cannot be locked by a test, so a future edit could reintroduce a stale number. → **Mitigation**: The documentation citation is the only machine-checkable agreement point and the doc-quality gate covers it; the comment order itself is verified in Step 3 of this Plan.
- **Risk**: Renumbering could conflict with test names or fixtures that mirror comment numbers. → **Mitigation**: Step 3 checked that no test asserts stage-comment content; existing tests must keep passing unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Renumber the seven stage comments in `scripts/agent/startup_validation.py` (row 1) | Completed | — | 20261220-075738 |  |
| 2 | Update the `mcp_auth` citation in `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` (row 2) | Completed | — | 20261220-075738 |  |
| 3 | Confirm comment order, run the no-behavior-change test, and run the fast validation gates (rows 1 and 2) | Completed | — | 20261220-075738 | Comment order 1-7 confirmed; coverage suite 20205 passed; diff-cover 100 percent; gates Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker | N/A: no blocker | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-230727_01_scripts_agent_startup_validation.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261219-230727_02_docs_23_agent_agent_10_01_operations-and-observability-startup-and-health.md.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261219-215117_startuprev005_stale-stage-comments.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-223013
- **Evidence revision**: 003da1d637776ccbb7073bfa348eb2aaa31662ab
- **Related target files**: `scripts/agent/startup_validation.py`, `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/startup_validation.py` | 1 | AC-1 | `tests/agent/test_startup_validation.py` | Confirmed by repository evidence |
| REQ-002 | Documentation Impact | `docs/23_agent/agent_10_01_operations-and-observability-startup-and-health.md` | 2 | AC-2 | Validation plan documentation gate row; AC-2 | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-230727 -->
