## Goal
- Correct the required=false subprocess sentence in `mcp_06_03`, state the posture checks the `mcp_05_03` table omits, and remove the date from `agent_08_04`.

## Priority
Low

## Scope
- **In-Scope**: One sentence in each of three documents.
- **Out-of-Scope**: The tool-level chapters, the hard-coded server counts, and any code change.
- **Dependencies**: N/A: none.


## Background
- Review scope: the 39 files of `docs/22_mcp/`. Mechanical checks were clean (`uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_content_policy.py`); every cited path exists; every anchor link resolves; the closed health reason vocabulary of `mcp_06_10` equals `HEALTH_DEGRADED_REASON_CODES` in `scripts/shared/mcp_health_contract.py`; every `server.*` check id named in the docs exists in code (ad hoc scripts of this review, Derived). Tool-level chapters `mcp_04_01`, `mcp_04_02`, `mcp_04_03`, `mcp_04_05`, and the mdq tool surface of `mcp_04_04` were not compared with code line by line.
- Finding 1 (`docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` line 22): the text says `A required=false subprocess server that fails to start is therefore not reached by that rule, because the subprocess phase aborts first`. `scripts/shared/mcp_config.py` (the `ValueError` at lines 188 to 192) rejects `required = false` together with `startup_mode = "subprocess"` at config load, so no such server can exist; `docs/22_mcp/mcp_06_02_mcpserverconfig-fields-agenttoml-mcp_servers.md` (lines 58 to 59) states the rejection correctly. The two documents do not agree on whether the combination is representable (Explicit in code: `rg -n "required=false is not supported" scripts/shared/mcp_config.py`).
- Finding 2 (`docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` line 63): the startup security validation table is introduced as covering the security-boundary settings of shell-mcp, git-mcp, cicd-mcp, and github-mcp, but `scripts/mcp_servers/git/git_security.py` (lines 177 to 197) also reports `server.read_only_mode` (`not_applicable` when `read_only=true`, otherwise `ok`) and `server.protected_branch_config` (`ok`), and neither is in the table. The shell checks `server.sandbox_contract`, `server.sandbox_option_support`, and `server.sandbox_version_policy` are also absent; the sandbox contract is described in `mcp_05_02` (line 69) and its reason codes in `mcp_06_10`, so only the check ids are missing from the table. `read_only` is a high-impact setting (`mcp_06_08`).
- Finding 3 (`docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` line 73): the sentence `No server is classified non-required in registry/component_mandatoriness.yaml as of 2026-11-10` carries a date; the fact is derivable from the registry (all ten rows of the table at lines 61 to 70 are `required`). A dated snapshot goes stale silently. This file is outside the reviewed folder; it was found while comparing `mcp_06_03` with it.
- Adversarial note for the implementer: `agent_08_04` also states that `ADR-004 Decision Group 7 and INV-09 currently describe behavior no configuration triggers`; keep that statement, only the date wording is in scope.
- Adversarial verification (2026-12-24, issue-to-plan): all three findings are confirmed. Finding 1: `mcp_06_09` and `mcp_06_02` are consistent with the rejection; only `mcp_06_03` line 22 is not. Finding 2 is wider than first stated but the fix stays small: `REQUIRED_CHECK_IDS` in `scripts/shared/security/posture_contract.py` requires 17 check ids that no document names (shell `server.sandbox_contract`, `sandbox_option_support`, `sandbox_version_policy`, `capability_support`; git `read_only_mode`, `protected_branch_config`; cicd `backend_available`; the rag-pipeline, mdq, and web-search checks; and `common.own_config_only` and `common.published_tools`). `mcp_05_03` already says the table is limited to the boundary settings of four servers and that other checks exist, so only the shell and git ids inside that stated scope are a gap; the others are covered by the generic sentence and need no change. Finding 3: the date is the only dated wording in that sentence; the registry file itself carries no date.

## Problem
Two chapters describe behavior or coverage inaccurately, and one statement is a dated snapshot of a registry fact.

## Reason for Change
Low: each error misleads only a reader of that paragraph, but they are cheap to fix.

## Implementation Intent
In `mcp_06_03` say that `McpServerConfig` rejects `required = false` for a subprocess server at config load, so the start phase never meets a non-required server; in `mcp_05_03` add rows for the git-mcp and shell checks that the table's stated scope contains but omits (read `git_security.py` and the shell static helpers first), or add one sentence naming the checks the table leaves out; in `agent_08_04` drop `as of 2026-11-10` and keep the rest of the sentence.

## Requirements
- `REQ-001`: the three statements are accurate and consistent with `mcp_06_02`, `REQUIRED_CHECK_IDS`, and the registry.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` | Modify line 22. | It describes a configuration that `McpServerConfig` rejects. | `REQ-001`, `AC-1` | Line 22; `mcp_config.py` lines 188-192 (checked in Step 3) | N/A: documentation | Verified |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify the table or the sentence after it (line 63). | The table's scope contains git and shell checks it omits. | `REQ-001`, `AC-1` | Lines 45-63; `posture_contract.py` REQUIRED_CHECK_IDS (checked in Step 3) | N/A: documentation | Verified |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Modify line 73 by dropping the date. | The registry fact needs no date. | `REQ-001`, `AC-1` | Line 73; the registry table lines 61-70 (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/mcp_config.py` | The config-load rejection. | `REQ-001` |
| `scripts/shared/security/posture_contract.py` | `REQUIRED_CHECK_IDS`. | `REQ-001` |
| `scripts/mcp_servers/git/git_security.py` | Behavior of the two git checks. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the three statements are corrected; `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_consistency.py --domain agent`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-001`: documentation checks only.

## Documentation Impact
- Three documents (`REQ-001`).

## Assumptions
- Seventeen required check ids are named in no document; only the shell and git ids inside the table's stated scope are in scope here, because `mcp_05_03` already says other checks exist.
- The `agent_08_04` table is edited outside its generated guard block.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether to add rows or a sentence in `mcp_05_03`. | Depends on how the rows read next to the existing table. | Prefer the sentence if rows would make the table a full posture inventory. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` | Modify | Low | N/A | N/A | none |
| `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | Modify | Low | N/A | N/A | none |
| `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: three small rewordings. Rejected: listing all 17 omitted ids.
- Path A: three documentation files (checked in Step 3).
- Consumer scan: no test reads these sentences.

## Implementation steps
1. **Phase 1: Text**
   - [ ] Update the sentence in `mcp_06_03` (`REQ-001`; `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md`).
   - [ ] Update the table or note in `mcp_05_03` (`REQ-001`; `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`).
   - [ ] Update the date in `agent_08_04` (`REQ-001`; `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`).
2. **Phase 2: Verification**
   - [ ] Run the checks in Validation plan and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-001`; `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| the edited documents | Documentation checks | `uv run python tools/check_docs_structure.py "docs/22_mcp/*.md"`, `uv run python tools/check_docs_consistency.py --domain mcp`, `uv run python tools/check_docs_consistency.py --domain agent` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: the table grows into a full inventory of check ids → **Mitigation**: the intent prefers one explanatory sentence.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the three documents | Completed | — | 20261224-140054 |  |
| 2 | Verify | Completed | — | — | gates 18 Pass, full suite no new failure |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-140039_01_docs_22_mcp_mcp_06_03_long-running-http-operation-startup_modesubprocess.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140039_02_docs_22_mcp_mcp_05_03_fail-open-fail-closed-and-risk-tiers.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-140039_03_docs_23_agent_agent_08_04_configuration-mcp-approval-obs.md.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-133844_mcpdoc001_mcp-docs-three-corrections.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-134745
- **Evidence revision**: 2fc9bff331e0dbc2c699a908e084aa5f91771b7d
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/22_mcp/mcp_06_03_long-running-http-operation-startup_modesubprocess.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` | 1 | AC-1 | N/A: documentation only | Verified |
| REQ-001 | Issue Required Changes (adversarially re-verified) | `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md` | 1, 2 | AC-1 | N/A: documentation only | Verified |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-140039 -->
