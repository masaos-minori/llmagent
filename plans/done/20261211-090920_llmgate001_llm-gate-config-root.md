## Goal
- Make the LLM readiness gate of `deploy/setup_services.sh` probe the `llm_url` and `memory_embed_url` of the configuration file the Agent actually reads (the deployed one, with the checkout copy as the development fallback), report which file it read, and pin the gate's behavior with script-level tests, without changing its mandatory/optional semantics, retry variables, or exit codes.

## Priority
Medium

## Scope
- **In-Scope**: resolve the `agent.toml` read by `read_llm_base` from the deployed configuration directory first and the checkout `config/agent.toml` second, honoring `LLMAGENT_CONFIG_DIR` as the directory override, and print the file used; add `tests/deploy/test_setup_services_llm_gate.py` covering both healthy, `agent-llm` down aborts, `embed-llm` down warns and continues, `embed-llm` down with `LLM_GATE_STRICT=1` aborts, and the path precedence; update the deployment guide sentence that says the endpoints are read from `config/agent.toml` so it names which file wins.
- **Out-of-Scope**: which LLM host values are correct and the difference between the two `llm_url` values in the checked-in files; starting or provisioning LLM services; the Event Bus and Audit Writer gates and the `.env` loader; Python-side configuration resolution; probing other endpoints of the Agent configuration; the `embed_url` key name used in other sentences of the deployment guide.
- **Dependencies**: N/A: none. No open Issue or Plan targets `deploy/setup_services.sh`; the binswap001 Plan also edits the deployment guide, on a different paragraph (compatible overlap, see Assumptions).

## Background
- `read_llm_base` opens `${REPO_ROOT}/config/agent.toml` for `llm_url` and `memory_embed_url` in `deploy/setup_services.sh` (lines 106-117). `REPO_ROOT` is the checkout the script runs from (line 18).
- The Agent started by `deploy/start_agent.sh` reads the deployed configuration: it requires `/opt/llm/config/agent.toml` and exports `LLMAGENT_CONFIG_DIR` set to that directory (line 312; the Issue cited line 309). `deploy/deploy.sh` copies the `config/*.toml` files there. The same script already prefers `/opt/llm/config/eventbus.toml` and falls back to the checkout for the Event Bus (lines 186-190) and reads the workflow JSON from `/opt/llm/config` (line 35), so the LLM gate is the one configuration read that uses the checkout only.
- Gate behavior: `agent-llm` not healthy aborts; `embed-llm` not healthy warns and continues unless `LLM_GATE_STRICT=1`. The deployment guide documents that contract (`docs/90_deployment/deployment_01_deployment.md` lines 159 and 355; the Issue cited 353).
- No test covers the gate: `rg "LLM_GATE_STRICT|read_llm_base|HEALTH_URL_EMBED" tests` returns nothing. `tests/deploy/test_setup_services_eventbus.py` runs the script from a sandbox copy whose `config/agent.toml` points at loopback stubs and whose environment sets `LLMAGENT_CONFIG_DIR` to the sandbox `config` directory; `tests/deploy/test_setup_services_audit_writer.py` only asserts static script text.
- On this host `/opt/llm/config/agent.toml` exists. A design that reads `/opt/llm/config/agent.toml` without an override that the existing Event Bus tests already set would make those tests probe the deployed hosts.

## Problem
The gate answers "is the LLM the Agent will call reachable" from a file the Agent does not read. After an operator edits the deployed configuration, or when the checkout is older than the deployment, the gate can wait on a stale endpoint, abort a healthy start, or pass while the Agent's real endpoint is down. With no tests, a change to either branch also goes unnoticed.

## Reason for Change
`setup_services.sh` is the pre-flight gate of the production start sequence, and its documented guarantee is that the Agent's mandatory LLM is checked. Reading the wrong file defeats that guarantee silently. Nothing fails today; the exposure is a wrong readiness verdict, so the priority is Medium.

## Implementation Intent
Resolve the file the way the Event Bus branch does, with one directory-level override: the configuration directory is `${LLMAGENT_CONFIG_DIR}` when set, otherwise `/opt/llm/config`; the file is `agent.toml` in that directory when it exists, otherwise `${REPO_ROOT}/config/agent.toml`. Print the path used. Keep the mandatory and optional semantics, retry variables, and exit codes. Write the script-level tests first against stub HTTP endpoints, so the precedence tests fail before the change.

## Requirements
- `REQ-001`: `read_llm_base` MUST read `agent.toml` from `${LLMAGENT_CONFIG_DIR:-/opt/llm/config}` when that file exists, and otherwise from `${REPO_ROOT}/config/agent.toml`; with a deployed file present the gate probes its URLs even when the checkout holds different values.
- `REQ-002`: The script MUST print the path of the configuration file it read (Japanese echo text stays Japanese), and the existing `[FATAL]` message for a missing URL MUST name the resolved path instead of the fixed `config/agent.toml`.
- `REQ-003`: The mandatory and optional semantics (`agent-llm` down aborts; `embed-llm` down warns and continues; `LLM_GATE_STRICT=1` aborts on either), the `LLM_HEALTH_RETRIES` and `LLM_HEALTH_INTERVAL` variables, and the exit codes MUST NOT change.
- `REQ-004`: `tests/deploy/test_setup_services_llm_gate.py` MUST assert each of: both healthy; `agent-llm` down aborts; `embed-llm` down warns and continues; `embed-llm` down with `LLM_GATE_STRICT=1` aborts; deployed file wins over the checkout copy; checkout copy is used when the deployed file is absent. It MUST use loopback stub servers and a sandbox directory, contact no real host, and write nothing under `/opt/llm`.
- `REQ-005`: The deployment guide MUST state that the gate reads the deployed `agent.toml` first (the directory named by `LLMAGENT_CONFIG_DIR`, otherwise `/opt/llm/config`) and the checkout copy only when that file is absent, and keep the documented mandatory and optional behavior.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | New file: script-level tests of the LLM gate with loopback stubs and a sandbox copy of the script | No test covers the gate; the precedence tests must fail before the script change | REQ-003, REQ-004; Acceptance Criteria 2, 3 | New file; its directory `tests/deploy/` exists; `rg "LLM_GATE_STRICT\|read_llm_base\|HEALTH_URL_EMBED" tests` returned nothing; stub and sandbox pattern at `tests/deploy/test_setup_services_eventbus.py` lines 58-170 (checked in Step 3) | `tests/deploy/test_setup_services_llm_gate.py` | Verified |
| `deploy/setup_services.sh` | Resolve the `agent.toml` path in `read_llm_base`, print it, and name it in the missing-URL `[FATAL]` message | The gate reads `${REPO_ROOT}/config/agent.toml` (lines 106-117) while the Agent reads the deployed file | REQ-001, REQ-002, REQ-003; Acceptance Criteria 1, 4 | Lines 100-125 of the script; `deploy/start_agent.sh` lines 127, 185, 312; Event Bus precedent at lines 186-190 (checked in Step 3) | `tests/deploy/test_setup_services_llm_gate.py`, `tests/deploy/test_setup_services_eventbus.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Name the file the gate reads and its precedence in the sentence that says the endpoints are read from `config/agent.toml` | Line 159 states the source as `config/agent.toml` only | REQ-005; Acceptance Criterion 5 | Line 159 (checked in Step 2); line 355 troubleshooting row stays valid | N/A: documentation-only | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks.
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical implementation order lives in this table.

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tests/deploy/test_setup_services_eventbus.py` | Stub-server and sandbox pattern to follow; its environment sets `LLMAGENT_CONFIG_DIR` to the sandbox config directory, which keeps it working unchanged | REQ-004 |
| `tests/deploy/test_setup_services_audit_writer.py` | Static text assertions on the script that the edit must keep true | REQ-003 |
| `deploy/start_agent.sh` | Shows that the Agent requires `/opt/llm/config/agent.toml` and exports `LLMAGENT_CONFIG_DIR` | REQ-001 |
| `deploy/load_env.sh` | Sourced by the script; `require_env_vars` aborts the Event Bus phase after the gate, which lets healthy-gate tests stop there | REQ-004 |
| `deploy/deploy.sh` | Copies `config/agent.toml` to the deployed directory | REQ-001 |
| `scripts/shared/runtime_paths.py` | Python-side precedence for `LLMAGENT_CONFIG_DIR`, which the gate mirrors | REQ-001 |
| `config/agent.toml` | Holds the checked-in `llm_url` and `memory_embed_url` keys; read, never edited | REQ-001 |
| `.github/workflows/deploy-scripts-lint.yml` | Runs shellcheck on `deploy/*.sh` in CI (shellcheck is not installed on this host) | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001, REQ-002): with a deployed configuration present, the gate probes the URLs of that file even when the checkout holds different values and prints its path; without it, the checkout file is used.
- AC-2 (REQ-004): the six behaviors of REQ-004 are each asserted by a test; the two precedence tests fail before the script change and pass after it.
- AC-3 (REQ-003, REQ-004): the mandatory/optional semantics, retry variables, and exit codes are asserted unchanged by the abort and warn tests.
- AC-4 (REQ-001, REQ-003): `uv run pytest tests/deploy -q` passes (including the Event Bus gate tests without edits) and `bash -n deploy/setup_services.sh` exits 0.
- AC-5 (REQ-005): the guide states which configuration file the gate reads and its precedence.

## Tests
- `REQ-004`: new `tests/deploy/test_setup_services_llm_gate.py`; each case runs a sandbox copy of `deploy/setup_services.sh` with `LLM_HEALTH_RETRIES=2`, `LLM_HEALTH_INTERVAL=1`, loopback stubs (a 200 `/health` server, a closed port for "down"), a sandbox `LLMAGENT_CONFIG_DIR`, and an unset Event Bus token so a passing gate stops at the Event Bus credential check without starting a service.
- `REQ-001`: precedence cases give the sandbox a deployed `agent.toml` and a differing checkout `config/agent.toml`, assert the deployed stub is the one probed, then remove the deployed file and assert the checkout stub is probed.
- Mutation check: restore the repository-only path and confirm the precedence test fails.
- `REQ-003`: the existing `tests/deploy/test_setup_services_eventbus.py` runs unchanged as the regression check for the resolved path.

## Documentation Impact
`docs/90_deployment/deployment_01_deployment.md` states the source and precedence of the LLM readiness URLs, as boundaries and operator steps only, and keeps the documented mandatory and optional behavior (REQ-005). The target document is located through `docs/00_index.md`'s "Document References by Task" table.

## Assumptions
- The override is `LLMAGENT_CONFIG_DIR` (the variable `deploy/start_agent.sh` exports and `scripts/shared/runtime_paths.py` honors), not a new variable. Evidence: the existing Event Bus tests already set it to the sandbox config directory, and a new variable would make them read the deployed file on this host (Step 3). This resolves the Issue's open question on the variable name.
- The override replaces the `/opt/llm/config` directory instead of adding a third candidate, so that a sandbox without a deployed file falls to the checkout copy even on a host that has `/opt/llm/config/agent.toml`. This differs from the Issue's literal three-step list (override, `/opt/llm/config`, checkout) and is needed to make the "checkout used" case testable and isolated.
- The deployed-versus-checkout order matches the Event Bus precedent; when the deployed file is absent the checkout copy applies silently except for the printed path.
- Compatible overlap with the binswap001 Plan: both edit `docs/90_deployment/deployment_01_deployment.md`, in different paragraphs (line 159 here, line 267 there).
- The Issue's line citations for `start_agent.sh` (309), the guide (353), and `setup_services.sh` (106-117) were checked in Step 2; the current lines are 312 and 355, and the script lines match.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether operators edit the deployed `/opt/llm/config/agent.toml` or edit the checkout and redeploy | No operator statement; decides how often the two files diverge, not the design | None needed; the design covers both | False |
| UNK-02 | Whether the gate should also probe other Agent endpoints from the deployed files | Out of scope in the Issue | A separate Issue if wanted | False |
| UNK-03 | Whether the shellcheck CI job accepts the new variable expansion pattern | shellcheck is not installed on this host | Run `bash -n` locally and rely on `.github/workflows/deploy-scripts-lint.yml`; keep the expansion shellcheck-clean (quoted) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Create | Low: new test module only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `deploy/setup_services.sh` | Modify | High: pre-flight gate of the production start sequence; callers are the operator and the deploy skill | 5 | High (100% single author) | not applicable (not rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low: documentation text | 14 | High (100% single author) | not applicable (rsynced) |

## Design
- Path B (runtime-facing deploy script behavior and a new test module; classified Path B because an environment-variable precedence of a production pre-flight script changes), decided in Step 3.
- Architecture and dependency analysis: the script is a leaf shell script; it sources `deploy/load_env.sh` and calls `uv run python` for TOML reading. References to `setup_services.sh` exist in `deploy/deploy.sh` and `deploy/init_db.sh` only as printed next-step hints, in `rules/env.md`, and in `skills/deploy/`; none parse its output. `lint-imports` and symbol graphs do not apply (no Python module changes).
- Resolution sketch (no code prescribed): resolve the directory as `${LLMAGENT_CONFIG_DIR:-/opt/llm/config}`, pick `agent.toml` there when the file exists, else the checkout copy; pass the resolved path to `read_llm_base` as `sys.argv[1]` as today; echo it in Japanese; name it in the missing-URL `[FATAL]` message.
- Existing-test impact: `test_setup_services_eventbus.py` sets `LLMAGENT_CONFIG_DIR` to the sandbox config directory, which also holds the sandbox `agent.toml`, so it resolves the same file as before and needs no edit (checked in Step 3). `test_setup_services_audit_writer.py` asserts static text only.
- Test design: the script is copied into a tmp sandbox (as the Event Bus test does) because `REPO_ROOT` derives from the script's location; the helpers (stub server, free port) are copied into the new module because `tests/deploy/` is not a package, so the Event Bus test module cannot be imported cleanly.
- Persisted schema check: not applicable (no DDL, schema version, or migration).
- Operational dependency inspection: no port, lock, or process changes; the gate only issues HTTP GETs to the configured hosts, and tests use loopback only. `pip-audit` is not applicable (no dependency change).
- Historical analysis (30 days, commits per file): `deploy/setup_services.sh` 5, `docs/90_deployment/deployment_01_deployment.md` 14, `tests/deploy/test_setup_services_eventbus.py` 5.
- Consumer scan: no persisted schema, public API, or shared constant changes; the new variable usage is an existing variable. Predictable fallout: no Python module grows, no tool is added or removed, no covered instruction file gains text, no pinned count applies — not affected. Python quality baseline: `radon`, `vulture`, `bandit` apply to no Python file under `scripts/` or `tools/` (`N/A: no Python target`); diff-cover: `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Add the gate tests**
   - [ ] Create the sandbox-based gate tests covering the six behaviors and confirm the two precedence tests fail against the current script (REQ-003, REQ-004; `tests/deploy/test_setup_services_llm_gate.py`)
2. **Phase 2: Resolve the configuration path in the script**
   - [ ] Resolve and print the `agent.toml` path in `read_llm_base`'s caller, name it in the `[FATAL]` message, run `bash -n`, and re-run the new and existing deploy tests (REQ-001, REQ-002, REQ-003; `deploy/setup_services.sh`)
3. **Phase 3: Update the guide**
   - [ ] State the file the gate reads and its precedence in the guide sentence (REQ-005; `docs/90_deployment/deployment_01_deployment.md`)
4. **Phase 4: Deployment and verification**
   - [ ] Mutation check (restore the repository-only path, confirm the precedence test fails), `uv run pytest tests/deploy -q`, `bash -n deploy/setup_services.sh`, `uv run python tools/run_validation_gates.py --full`; then hand off to `skills/deploy/SKILL.md` for the production copy: the change must be committed and pushed first, and deploying is the user's decision after its approval gate (REQ-001, REQ-003; `deploy/setup_services.sh`)

### Release units
**Unit**: llm-gate-path | **Phases**: 1, 2 | **Reason**: the Phase 1 precedence tests fail until the Phase 2 script change lands, so the two phases cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/deploy/test_setup_services_llm_gate.py` | Script-level integration with loopback stubs and a sandbox directory | `uv run pytest tests/deploy/test_setup_services_llm_gate.py -q` | Six behaviors pass after Phase 2; two precedence tests fail before it |
| `deploy/setup_services.sh` | Syntax, regression, CI lint | `bash -n deploy/setup_services.sh`; `uv run pytest tests/deploy -q`; shellcheck through `.github/workflows/deploy-scripts-lint.yml` | Exit 0; existing Event Bus gate tests unchanged |
| `docs/90_deployment/deployment_01_deployment.md` | Documentation gates | `uv run python tools/run_validation_gates.py` and `--full` | Pass |

## Risks
- **Risk**: the new path resolution makes the existing Event Bus gate tests read the deployed file on a host that has `/opt/llm/config/agent.toml` → **Mitigation**: the override reuses `LLMAGENT_CONFIG_DIR`, which those tests already set to the sandbox; `uv run pytest tests/deploy -q` is an acceptance criterion.
- **Risk**: a test run contacts a real host or writes under `/opt/llm` → **Mitigation**: every URL is a loopback stub or a closed local port, every directory is the sandbox, and a passing gate stops at the Event Bus credential check before any service starts.
- **Risk**: the gate now probes the deployed file, which may differ from the checkout copy, so a previously passing gate fails or the reverse → **Mitigation**: this is the intended correction; the printed path tells the operator which file decided the verdict, and the guide states the precedence.
- **Risk**: shellcheck, which is not installed on this host, rejects the new expansion in CI → **Mitigation**: quote every expansion, keep the style of the Event Bus block, and check the CI job result after the push (UNK-03).
- **Risk**: slow tests from retry waits → **Mitigation**: `LLM_HEALTH_RETRIES=2` and `LLM_HEALTH_INTERVAL=1` bound each case to a few seconds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the gate tests in `tests/deploy/test_setup_services_llm_gate.py` | Completed | — | — |  |
| 2 | Resolve and print the `agent.toml` path in `deploy/setup_services.sh` | Completed | — | 20261211-095429 |  |
| 3 | Update the guide sentence in `docs/90_deployment/deployment_01_deployment.md` | Completed | — | 20261211-095429 |  |
| 4 | Mutation check, deploy tests, `bash -n`, validation gates, deploy hand-off | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261211-093001_01_tests_deploy_test_setup_services_llm_gate.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261211-093001_02_deploy_setup_services.sh.md | 2,4 | Procedure | Completed | — | — |
| implementations/20261211-093001_03_docs_90_deployment_deployment_01_deployment.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095557_llmgate001_llm-gate-config-root.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261211-090920
- **Evidence revision**: 4d837de2b32e8150849ad213a3a4e7ff62fe1689
- **Related target files**: `tests/deploy/test_setup_services_llm_gate.py`, `deploy/setup_services.sh`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-003 | Issue Constraints 1 | `tests/deploy/test_setup_services_llm_gate.py` | 1 | AC-3, AC-4 | New abort and warn tests; `tests/deploy/test_setup_services_eventbus.py` unchanged | Explicit in issue |
| REQ-004 | Issue Required Changes 2; Testing Expectations | `tests/deploy/test_setup_services_llm_gate.py` | 1 | AC-2, AC-3 | `uv run pytest tests/deploy/test_setup_services_llm_gate.py -q` | Explicit in issue |
| REQ-001 | Issue Required Changes 1; Background (setup_services.sh lines 106-117) | `deploy/setup_services.sh` | 2, 4 | AC-1, AC-4 | New precedence tests; mutation check; `uv run pytest tests/deploy -q` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes 1 (print the path used) | `deploy/setup_services.sh` | 2, 4 | AC-1 | New tests assert the printed path; `bash -n deploy/setup_services.sh` | Explicit in issue |
| REQ-003 | Issue Constraints 1 | `deploy/setup_services.sh` | 2, 4 | AC-3, AC-4 | New abort and warn tests; `tests/deploy/test_setup_services_eventbus.py` unchanged | Explicit in issue |
| REQ-005 | Issue Required Changes 3; Documentation Impact (guide line 159) | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-5 | `uv run python tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261211-093001 -->
