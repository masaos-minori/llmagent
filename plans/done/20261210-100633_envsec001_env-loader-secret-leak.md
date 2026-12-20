## Goal
- Stop both `.env` parsers (`deploy/load_env.sh` and the copy in `deploy/start_agent.sh`) from printing a rejected line, which can hold a secret, and report its line number and the reason instead; keep the two parsers identical and pin the behavior, including the `start_agent.sh` copy, with tests.

## Priority
High

## Scope
- **In-Scope**: the rejected-line warning in both parsers (line number, reason, no content); a secret-absence test for each parser; a test that keeps the two parse loops identical; one documentation sentence in the guide's `.env` section.
- **Out-of-Scope**: which variables are required and how `.env` precedence works; valid-line handling (quote stripping, comment and blank lines, command-substitution rejection, the no-override rule); the config-root choice of `deploy/setup_services.sh`; Python-side secret handling in `scripts/shared/`; rotating any credential that may already be in a log (an operator action); deploying `load_env.sh` to `/opt/llm/` (decided against, see Design).
- **Dependencies**: N/A: none. No open issue or plan targets these files; the LLM readiness gate issue touches `deploy/setup_services.sh` only.

## Background
- Both parsers run `echo "[WARN] Skipping unsafe .env line (not KEY=value): ${line}" >&2` for every non-comment line that fails the `KEY=value` pattern: `deploy/load_env.sh:46` and `deploy/start_agent.sh:82`. They are the only places in `deploy/` that print the raw line (`rg '\$\{line\}' deploy/*.sh`).
- Reproduced again in this cycle: a temporary `.env` holding `EVENTBUS_AUTH_TOKEN = s3cr3t-token-value` made both `deploy/load_env.sh` (sourced) and the `parse_env_file` text extracted from `deploy/start_agent.sh` print the full line to stderr, exit 0.
- The `parse_env_file` loop bodies of the two files are identical; `deploy/load_env.sh` keeps the permission warning inside the function and `deploy/start_agent.sh` keeps it after the function (`deploy/start_agent.sh:103-116`). `collect_required_env_vars` is identical in both (function diff, checked in Step 3).
- `deploy/deploy.sh:216` copies only `deploy/start_agent.sh` to `/opt/llm/`, and in production `start_agent.sh` sets `REPO_ROOT` to `/opt/llm` (`:35-41`), where `deploy/load_env.sh` does not exist. `deploy/setup_services.sh:30` sources `deploy/load_env.sh` from the checkout.
- `deploy/start_agent.sh` returns early when sourced (`:32-34`), before it defines `parse_env_file` (`:57`), so a test cannot get the copy by sourcing the script.
- `tests/deploy/test_load_env_gate.py` (12 tests, all pass at HEAD) covers `load_env.sh` only; `test_unsafe_line_is_skipped_with_a_warning` asserts the warning text with the non-secret line `export BAD=1` and never checks that content is absent. The gate test `test_missing_variable_aborts_and_names_it` requires the required-variable gate to name the missing variable in stderr, which is by design.

## Problem
- A mistyped credential line (spaces around `=`, a leading `export`, a missing `=`) is rejected and printed in full, so the secret reaches the terminal, any captured log, and shell history capture. The production launcher has the same defect and no test.

## Reason for Change
- A credential in logs is a security-sensitive defect with a trivial trigger, in the production launcher. The fix is small and changes no valid-line behavior.

## Implementation Intent
- Replace the message in both parsers with the line number and the reason, and add a line counter to each loop. Keep the two copies instead of deploying the shared loader: the launcher is deployed standalone, and sourcing the loader there needs a deploy change, a new copied file, and a changed source path. Guard against drift with a test that compares the two parse loops, plus a behavior test for each parser.

## Requirements
- `REQ-001`: `parse_env_file` in `deploy/load_env.sh` prints, for a rejected line, a warning containing the phrase `Skipping unsafe .env line`, the line number, and the reason, and never the line, its key, or its value.
- `REQ-002`: `parse_env_file` in `deploy/start_agent.sh` prints the same warning under the same rule.
- `REQ-003`: Valid-line behavior is unchanged: valid `KEY=value` lines load, comment and blank lines are skipped, quotes are stripped as today, an already exported variable wins, command substitution is not executed, and the permission warning and the required-variable gate behave as before.
- `REQ-004`: Tests pin the behavior: a secret-absence test for each parser (the `start_agent.sh` copy exercised from its extracted function text) and a test that the two parse loops are identical.
- `REQ-005`: The deployment guide's `.env` section states that a rejected line is reported by number and never printed.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `deploy/load_env.sh` | Add a line counter to the `parse_env_file` loop and replace the rejected-line message with number and reason only | `:46` prints `${line}`; reproduced (checked in Step 2) | REQ-001, REQ-003; AC-1, AC-3 | `deploy/load_env.sh:25-46` (checked in Step 2 and Step 3) | `tests/deploy/test_load_env_gate.py` | Verified |
| `deploy/start_agent.sh` | Make the same change in its copy of `parse_env_file`, keeping the loop identical to the first file | `:82` prints `${line}`; the copy cannot be sourced (guard at `:32-34`, function at `:57`) (checked in Step 2) | REQ-002, REQ-003; AC-2, AC-3 | `deploy/start_agent.sh:57-91` (checked in Step 3) | `tests/deploy/test_load_env_gate.py` | Verified |
| `tests/deploy/test_load_env_gate.py` | Add a secret-absence test for each parser, a parity test of the two loops, and keep every existing assertion | Only `load_env.sh` is covered and no test checks content absence (checked in Step 3) | REQ-004; AC-4 | `tests/deploy/test_load_env_gate.py:119-127` (the unsafe-line test) and `:68-76` (the gate names the variable) (checked in Step 3) | `tests/deploy/test_load_env_gate.py` | Verified |
| `docs/90_deployment/deployment_01_deployment.md` | Add one sentence to section 2.5.1 about the rejected-line report | The section describes the loader but not what a rejected line does (checked in Step 3) | REQ-005; AC-5 | `docs/90_deployment/deployment_01_deployment.md:208-216` (checked in Step 3) | `tools/check_docs_content_policy.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `deploy/setup_services.sh` | Sources `deploy/load_env.sh` (`:30`) and calls `parse_env_file` (`:180`); MUST NOT change | REQ-003 |
| `deploy/deploy.sh` | Copies only `deploy/start_agent.sh` to `/opt/llm/` (`:215-217`), which is why the parser is duplicated; MUST NOT change | REQ-002 |
| `tests/deploy/test_setup_services_eventbus.py` | Another consumer of the loader through `setup_services.sh`; its behavior must stay green | REQ-003 |
| `rules/env.md` | Architecture rule for `deploy.sh` copy lines; no new file is deployed, so no `cp` line is added | REQ-002 |

## Acceptance Criteria
- AC-1 (REQ-001): feeding `EVENTBUS_AUTH_TOKEN = s3cr3t-token-value` to `parse_env_file` of `deploy/load_env.sh` prints a warning with the phrase, the line number, and the reason, and neither `s3cr3t-token-value` nor `EVENTBUS_AUTH_TOKEN` appears in its stdout or stderr. This narrows the Issue's wording: the required-variable gate may still name `EVENTBUS_AUTH_TOKEN` in its own message when that variable is missing (a variable name, by design), so the test calls the parser without the gate.
- AC-2 (REQ-002): the same holds for the parser extracted from `deploy/start_agent.sh`.
- AC-3 (REQ-003): the 12 existing tests of `tests/deploy/test_load_env_gate.py` pass with no assertion changed, and `tests/deploy/test_setup_services_eventbus.py` still passes.
- AC-4 (REQ-004): the new tests fail before the change and pass after it; the parity test fails when the two loops differ.
- AC-5 (REQ-005): the guide sentence is present and `uv run python tools/check_docs_content_policy.py --strict` and the deployment-domain docs checker pass.
- AC-6: `bash -n deploy/load_env.sh deploy/start_agent.sh` exits 0.

## Tests
- REQ-001, REQ-002: two secret-absence tests running only `parse_env_file` (no gate) on a file with a spaced `KEY = value` secret line, a leading-`export` line, and a no-`=` line; assert warning present with line numbers, secret and key absent.
- REQ-004: a parity test extracting each `while IFS= read -r line` loop up to `done < "${env_file}"` and comparing the text.
- REQ-003: the existing tests and the Event Bus gate tests.
- Mutation check: restore the old message and confirm the new tests fail.

## Documentation Impact
- `docs/90_deployment/deployment_01_deployment.md` section 2.5.1 gets one sentence stating that a line not in `KEY=value` form is skipped with a warning that gives its line number and never its content (REQ-005; documentation target named through `docs/00_index.md` Document References by Task, deployment row). No inventory is added.

## Assumptions
- Keeping two copies is preferred over deploying `deploy/load_env.sh` (decided in Design from the deploy wiring); the copies are protected by the parity test, so a later consolidation remains possible.
- The warning names no key. A key name such as a token variable can itself identify a credential, and the parser has no need for it; the Issue left this open and the Plan closes it this way.
- The reproduction value `s3cr3t-token-value` is a dummy used in tests and is not a real credential.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether logs already on the deployment host contain a rejected token line | No host log was read; only the repository was inspected | Operator checks the host logs and rotates any exposed credential; not part of this change | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `deploy/load_env.sh` | Modify | Medium: sourced by `deploy/setup_services.sh` | 0 | High (100% single author) | not applicable (not rsynced) |
| `deploy/start_agent.sh` | Modify | Medium: the production launcher | 3 | High (100% single author) | not applicable (not rsynced) |
| `tests/deploy/test_load_env_gate.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `docs/90_deployment/deployment_01_deployment.md` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Findings recorded from Step 2 and Step 3 (checked by command and source): (1) the leak reproduces in both parsers; (2) the `start_agent.sh` copy cannot be sourced by a test because its function is defined after the early-return guard, so the Issue's "add a test that sources it" is replaced by extracting its function text; (3) the Issue's "key name absent from stdout and stderr" cannot hold for a required variable because the gate names it by design, so AC-1 limits the check to the parser; (4) the duplication exists because only `start_agent.sh` is deployed to `/opt/llm/`.
- Design decision: keep two copies. Deploying `load_env.sh` would add a `cp` line to `deploy/deploy.sh`, change where the launcher sources it in production (`REPO_ROOT` is `/opt/llm`), and widen the change to a deployment-wiring change for a log-message fix. The parity test makes drift fail in CI instead.
- Message shape: `[WARN] Skipping unsafe .env line ${lineno} (not KEY=value); its content is not logged.` The counter is `lineno=$((lineno + 1))` at the top of the loop (not `((lineno++))`, which returns non-zero at 0 under `set -e`).
- Path B record: no Python import graph applies (shell); the dependency graph is the caller list above (`deploy/setup_services.sh`, `deploy/start_agent.sh`, `tests/deploy/test_load_env_gate.py`, `tests/deploy/test_setup_services_eventbus.py`, the guide); no `.importlinter` contract concerns `deploy/`; operational: no port, database, or lock is involved and `pip-audit` does not apply.
- Predictable fallout (checked in Step 3): `tools/check_module_size.py` scans `scripts/` and `tools/` only, so no size gate applies to the target files; no inventory, count, or generated block changes; no tool or skill file is touched.
- Quality baseline (Step 5): `N/A: no Python target under scripts/ or tools/`; the test file is validated by the tests and `ruff` per `rules/toolchain.md`.

## Implementation steps
1. **Phase 1: Change the shared loader and the launcher copy**
   - [ ] Add the line counter and the new message to the loop of `parse_env_file` (REQ-001, REQ-003; `deploy/load_env.sh`)
   - [ ] Make the identical change to the copy, keeping the two loops textually identical (REQ-002, REQ-003; `deploy/start_agent.sh`)
2. **Phase 2: Pin the behavior**
   - [ ] Add the two secret-absence tests and the parity test, keeping the existing tests unchanged (REQ-004; `tests/deploy/test_load_env_gate.py`)
3. **Phase 3: Documentation**
   - [ ] Add the one sentence to section 2.5.1 (REQ-005; `docs/90_deployment/deployment_01_deployment.md`)
4. **Phase 4: Deployment & Verification**
   - [ ] Run `bash -n`, the targeted tests, the mutation check, the docs checkers, and `uv run python tools/run_validation_gates.py --full`; commit and push first, then hand off to `skills/deploy/SKILL.md` because `deploy/start_agent.sh` is copied to `/opt/llm/` by `deploy/deploy.sh`, and deploying is the user's decision (REQ-001 to REQ-005; `deploy/start_agent.sh`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `deploy/load_env.sh`, `deploy/start_agent.sh` | Shell syntax | `bash -n deploy/load_env.sh deploy/start_agent.sh` | exit 0 |
| `tests/deploy/test_load_env_gate.py` | Unit (shell-driver) | `uv run pytest tests/deploy/test_load_env_gate.py tests/deploy/test_setup_services_eventbus.py -q` | all pass; new tests included |
| `deploy/load_env.sh`, `deploy/start_agent.sh` | Mutation | restore the old message in one copy, run the new tests | they fail; restore the change |
| `docs/90_deployment/deployment_01_deployment.md` | Docs | `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_consistency.py --domain deployment` | exit 0 |
| all targets | Full | `uv run python tools/run_validation_gates.py --full` | pass |

## Risks
- **Risk**: the two copies drift apart → **Mitigation**: the parity test compares the parse loops (REQ-004).
- **Risk**: a `set -e` interaction in the new counter changes the loop's behavior → **Mitigation**: use `lineno=$((lineno + 1))`, covered by the existing valid-line tests and the new tests.
- **Risk**: the warning text change breaks a consumer that matches it → **Mitigation**: the phrase `Skipping unsafe .env line` is kept; `rg` found no other consumer outside the existing test.
- **Risk**: the exposed token already sits in host logs → **Mitigation**: recorded as UNK-01 for the operator; rotation is outside this change.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Change the loader and the launcher copy in `deploy/load_env.sh` and `deploy/start_agent.sh` | Completed | — | 20261210-110007 |  |
| 2 | Add the secret-absence and parity tests in `tests/deploy/test_load_env_gate.py` | Completed | — | 20261210-110007 |  |
| 3 | Add the guide sentence in `docs/90_deployment/deployment_01_deployment.md` | Completed | — | 20261210-110007 |  |
| 4 | Deployment and verification (shell syntax, tests, mutation check, gates, commit, push, deploy hand-off) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-103944_01_deploy_load_env.sh.md | 1 | Procedure | Completed | — | — |
| implementations/20261210-103944_02_deploy_start_agent.sh.md | 1,4 | Procedure | Completed | — | — |
| implementations/20261210-103944_03_tests_deploy_test_load_env_gate.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261210-103944_04_docs_90_deployment_deployment_01_deployment.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095529_envsec001_env-loader-secret-leak.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-100633
- **Evidence revision**: f37b2e375a2fc5c56e93a71179a28e43055ec9c5
- **Related target files**: `deploy/load_env.sh`, `deploy/start_agent.sh`, `tests/deploy/test_load_env_gate.py`, `docs/90_deployment/deployment_01_deployment.md`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes; `deploy/load_env.sh:46` | `deploy/load_env.sh` | 1 | AC-1 | secret-absence test | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes; `deploy/start_agent.sh:82` | `deploy/start_agent.sh` | 1 | AC-2 | extracted-function test, parity test | Confirmed by repository evidence |
| REQ-003 | Issue Constraints | `deploy/load_env.sh` | 1, 4 | AC-3 | existing 12 tests | Explicit in issue |
| REQ-003 | Issue Constraints | `deploy/start_agent.sh` | 1, 4 | AC-3 | existing tests, parity test | Explicit in issue |
| REQ-004 | Issue Testing Expectations; guard at `deploy/start_agent.sh:32-34` | `tests/deploy/test_load_env_gate.py` | 2 | AC-4 | mutation check | Derived from confirmed evidence |
| REQ-005 | Issue Documentation Impact | `docs/90_deployment/deployment_01_deployment.md` | 3 | AC-5 | docs checkers | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-103944 -->
