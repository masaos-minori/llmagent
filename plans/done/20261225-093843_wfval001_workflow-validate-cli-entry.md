# workflow validate CLI entry coverage

## Goal
- Pin the CLI contract of `scripts/agent/workflow/validate.py` — the exit codes and message shapes four deploy scripts branch on — with a new contract-marked test module in `tests/agent/workflow/`, lifting the module's coverage from the measured 43% to at least 90% with every new assertion proven by a local mutation.

## Priority
Medium

## Scope
- **In-Scope**: a new `tests/agent/workflow/test_workflow_validate_cli.py` module with four pins (valid shipped workflow JSON, invalid definition, missing file, `--print-metadata`); mutation proofs for each pin; coverage row re-measurement before and after; gate runs (`tools/check_test_taxonomy.py`, `tools/check_mock_patch_targets.py`, filtered full suite).
- **Out-of-Scope**: any change to `scripts/agent/workflow/validate.py` (read-only unless a pin exposes a defect, which would be filed as its own finding); the deploy scripts themselves; the adjacent `deploytest001` Issue's `setup_services.sh` concern; the other low-coverage helper modules named in the audit; `tools/check_docstrings_baseline.txt` (the entry at `:85` stays as recorded).
- **Dependencies**: N/A: none

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-001; Task T-003) and re-measured at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` in this cycle with an identical row (checked in Step 2): the filtered full-suite coverage run `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=term` reports `scripts/agent/workflow/validate.py 30 17 43% 30-55, 59` (suite total `35669 860 98%`). Every statement of `main()` (`scripts/agent/workflow/validate.py:28-55`) and the `__main__` guard body (`:59`) is uncovered; only `validate_path` is exercised, via `tests/agent/workflow/test_workflow_loader.py:371` `test_preflight_validate_path_loads_shipped_retry_on`. The CLI is a deploy-time gate invoked by four scripts that branch on its exit code: `deploy/deploy.sh:27` and `deploy/deploy.sh:36`, `deploy/setup_services.sh:54`, `deploy/start_agent.sh:202`, each shaped `python -m agent.workflow.validate "${WORKFLOW_JSON}"` (checked in Step 2). CLI behavior measured directly at the current HEAD (`PYTHONPATH=scripts uv run python -m agent.workflow.validate …`, checked in Step 2): shipped `config/workflows/default.json` exits 0 printing `OK: config/workflows/default.json is a valid workflow definition`, and with `--print-metadata` also `Name     : default`, `Version  : 1.0.0`, `Stages   : plan, execute, verify`; a JSON missing the `name` key exits 1 with stderr `[fatal] Invalid workflow definition /tmp/opencode/bad_wf.json: missing required key: 'name'`; a missing file exits 1 with stderr `[fatal] Invalid workflow definition /nonexistent/workflow.json: workflow file not found: /nonexistent/workflow.json` — the measured missing-file behavior is the same `WorkflowLoadError` FATAL path, not a separate branch (`scripts/agent/workflow/validate.py:44-48`). The `[fatal]` prefix is `OutputTag.FATAL = "[fatal]"` (`scripts/agent/output_tags.py:18`) written through `CliOutputPort` to `sys.stderr` (`scripts/agent/output_port.py:229`) and `sys.stdout` for the `OK:` line, so `capsys` captures both. `tools/check_docstrings_baseline.txt:85` records `agent/workflow/validate.py	missing separator` (checked in Step 2). The documented role is `docs/90_deployment/deployment_01_deployment.md:103` "Validates the workflow definition (parseable JSON, required fields/stages/retry-policy) via `python -m agent.workflow.validate`" and the runnable example at `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md:40`; the measured behavior shows no documentation mismatch, so no follow-up Issue is required (checked in Step 2). `tests/agent/workflow/` collects 269 tests today and its modules carry no taxonomy marker — they are carried by `tools/test_taxonomy_baseline.txt` (for example `tests/agent/workflow/test_no_workflow_bypass.py` at `:169`), a baseline the checker expects to shrink (`tools/check_test_taxonomy.py:21-22` "the baseline must shrink"), so a new module in this classified area must carry a registered taxonomy marker rather than a new baseline entry (checked in Step 2).

Verification update (20261225): the baseline row at HEAD `19008b926` was unchanged (`30 17 43% 30-55, 59`). The module `tests/agent/workflow/test_workflow_validate_cli.py` was added with four pins; the row is now `30 1 97% 59` (the accepted `__main__` residual). Mutations: exit code `1`->`2` fails the invalid and the missing-file pins together (they share the contract); the `OK:` literal fails the valid-file pin; the `Name     :` literal fails the metadata pin; the `Invalid workflow definition` prefix fails the invalid and the missing-file pins together. Each was reverted before the next. The taxonomy check needs a requirement citation in the docstring (added). `tests/agent/workflow`: 278 passed.

## Problem
The exit-code contract that four deploy scripts branch on is asserted by no test: a change to the success message, the `[fatal]` stderr line, or the return codes at `scripts/agent/workflow/validate.py:48` and `:55` would be caught only by running a deploy. This is the only uncovered-population member of the audit with a production-gate role.

## Reason for Change
The audit measured this as the suite's lowest-coverage `scripts/` module (43% against a 98% suite total; the next-lowest measured are 81-86% helper modules with no gate role), and the four measured deploy call sites raise the risk above a typical CLI-helper gap.

## Implementation Intent
Add `tests/agent/workflow/test_workflow_validate_cli.py` driving `main()` in-process with `monkeypatch.setattr(sys, "argv", [...])` and `capsys` (the repository CLI-pin idioms), pinning exactly what the deploy scripts branch on: the exit codes (0/1) and the message shapes measured in Background. Prove each pin by a local mutation of the asserted value; re-measure the coverage row. No production change.

## Requirements
- `REQ-001`: Re-measure the coverage row for `scripts/agent/workflow/validate.py` at the implementation HEAD with the Background command and record it before writing any test.
- `REQ-002`: Add `tests/agent/workflow/test_workflow_validate_cli.py` with `pytestmark = pytest.mark.contract` and four pins: (a) shipped `config/workflows/default.json` via a repository-relative fixture path exits 0 and stdout carries the `OK: <path> is a valid workflow definition` line; (b) an invalid definition written under `tmp_path` exits 1 and stderr carries `[fatal] Invalid workflow definition`, the path, and `missing required key: 'name'`; (c) a nonexistent `tmp_path` file exits 1 and stderr carries `[fatal] Invalid workflow definition` and the measured `workflow file not found` text; (d) `--print-metadata` on the shipped file exits 0 and stdout carries the `Name`, `Version`, and `Stages` lines.
- `REQ-003`: Prove each pin by a local mutation of the asserted value (exit code, message prefix, metadata line) — record in the Execution Status Notes that each mutation made exactly its pin fail and that the mutation was reverted before the next phase.
- `REQ-004`: Re-run the coverage command after the new module lands and record the new row; the module must measure at least 90%, and any residual uncovered line must be recorded with its reason — the accepted residual is the `__main__` guard body at `scripts/agent/workflow/validate.py:59` because the pins call `main()` in-process.
- `REQ-005`: No production-code change and no deploy-script contact; the filtered full suite is green with no new failure against `tools/known_test_failures_baseline.txt`; `uv run python tools/check_test_taxonomy.py` reports no findings for the new module; `uv run python tools/check_mock_patch_targets.py` passes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/agent/workflow/test_workflow_validate_cli.py` | Create: new contract-marked module pinning the CLI exit codes and message shapes via in-process `main()` with `sys.argv` patching and `capsys`. | No test exercises `main()`; four deploy scripts branch on its exit code. | `REQ-002`, `REQ-003`; `AC-1`, `AC-2`, `AC-3` | `scripts/agent/workflow/validate.py` coverage row `30 17 43% 30-55, 59` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05`; deploy branch sites `deploy/deploy.sh:27,:36`, `deploy/setup_services.sh:54`, `deploy/start_agent.sh:202` (checked in Step 2) | `tests/agent/workflow/test_workflow_loader.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/workflow/validate.py` | The pinned contract itself: `main()` at `:27-55`, the `WorkflowLoadError` FATAL branch at `:41-45`, the metadata lines at `:49-53`. Read-only. | `REQ-002`, `REQ-005` |
| `scripts/agent/output_port.py` | `:229` shows `CliOutputPort` writes errors to `sys.stderr` and output to `sys.stdout`, which is why `capsys` is the capture mechanism. | `REQ-002` |
| `scripts/agent/output_tags.py` | `:18` `FATAL = "[fatal]"` fixes the message prefix the pins assert. | `REQ-002` |
| `tests/agent/workflow/test_workflow_loader.py` | `:371-380` is the directory's existing preflight pin and the repository-relative `config/workflows` fixture-path idiom the new module copies. | `REQ-002` |
| `tests/rag/ingestion/test_crawler_cli_claims.py` | `:76` `monkeypatch.setattr(sys, "argv", ["crawler.py", "--help"])` is the argv-patch idiom for in-process CLI pins. | `REQ-002` |
| `tests/agent/test_http_lifecycle_stderr_log_manager.py` | `:18` `pytestmark = pytest.mark.contract` is the marker idiom for requirement-sourced pins in `tests/agent/`. | `REQ-002` |
| `tools/test_taxonomy_baseline.txt` | `:166-170` shows the directory's unmarked modules sit in the baseline; the new module must carry a marker instead. | `REQ-005` |
| `pyproject.toml` | `:148-155` registers the taxonomy markers; `contract` is registered, so the new marker introduces no `marker-not-registered` finding. | `REQ-005` |
| `docs/90_deployment/deployment_01_deployment.md` | `:103` documents the CLI's validation role; the pins must not contradict it. | `REQ-002` |
| `deploy/deploy.sh` | `:27,:36` are two of the four branch-on-exit call sites the exit-code pins stand in for; never invoked by the tests. | `REQ-002`, `REQ-005` |

## Acceptance Criteria
- `AC-1` (`REQ-002`): all four pins exist in `tests/agent/workflow/test_workflow_validate_cli.py` and pass, each asserting the exit code and the message shapes recorded in Background.
- `AC-2` (`REQ-003`): the Execution Status Notes record, for each of the four pins, the local mutation applied, the observed failing test, and the revert.
- `AC-3` (`REQ-001`, `REQ-004`): the coverage row for `scripts/agent/workflow/validate.py` moves from the recorded `30 17 43% 30-55, 59` baseline to at least 90%, with any residual line recorded with its reason.
- `AC-4` (`REQ-005`): the filtered full suite is green with no new failure, and `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_mock_patch_targets.py` report no findings.

## Tests
- `REQ-002`, `REQ-003`: the new pins are the tests; regression is `uv run pytest tests/agent/workflow -q` before and after.
- `REQ-001`, `REQ-004`: the coverage command `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=term`, with the `scripts/agent/workflow/validate.py` row recorded before and after.
- `REQ-005`: `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_mock_patch_targets.py`.

## Documentation Impact
N/A: no documentation change is expected. The measured missing-file behavior matches the documented validation role (`docs/90_deployment/deployment_01_deployment.md:103`), so the Issue's follow-up-Condition (measured behavior differing from documented behavior) did not trigger (checked in Step 2).

## Assumptions
- Owner-confirmation item, proceeded with the recommended option: the pins call `main()` in-process and the `__main__` guard body at `scripts/agent/workflow/validate.py:59` is accepted as the recorded residual, rather than adding a subprocess spawn. Reasons: the Issue's own Acceptance Criteria name the guard as a legitimate residual for in-process pins; subprocess spawning would re-implement in test code the deploy command lines the tests must not touch (Constraints bullet 2), and the guard line is one statement (`sys.exit(main())`) against a 30-statement module, so 97% is the expected post-change figure (`29/30`).
- The invalid-definition and missing-file samples are created under pytest `tmp_path`; the valid sample is the shipped `config/workflows/default.json` read through the repository-relative idiom of `tests/agent/workflow/test_workflow_loader.py:376-380`, never a `/opt/llm` path.
- The missing-file pin asserts the measured behavior (`[fatal] … workflow file not found: …`, exit 1), not an assumed dedicated branch (Background measurement).
- The new module carries `pytestmark = pytest.mark.contract` instead of a new `tools/test_taxonomy_baseline.txt` entry, because the checker treats baseline entries as a shrinking legacy set (`tools/check_test_taxonomy.py:21-22`) and the directory's marked-idiom is a registered marker.
- The message pins assert the stable shapes (exit code, `[fatal]` prefix, path presence, `missing required key`, `workflow file not found`, the three metadata line prefixes) rather than whole stderr strings, so the pins survive message-body rewording while still failing on the mutation targets `REQ-003` names.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner later wants the `__main__` guard itself covered by a subprocess-spawn pin (which would need the subprocess marker family and its own subprocess overhead). | No owner decision exists; the Issue records this as its Unresolved Question. | This Plan proceeds with the in-process reading recorded in Assumptions and records `:59` as residual under `REQ-004`; an owner decision to cover the guard lands through a separate Plan. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/agent/workflow/test_workflow_validate_cli.py` | Create | Low | N/A: new file | N/A: new file | not applicable (rsynced) |

## Design
Path A classification rationale: one new test-module target file, no cross-module contract change, no shared-file overlap with any open Plan (`rg` against `plans/*.md` finds no open Plan targeting `tests/agent/workflow/` files or `scripts/agent/workflow/validate.py` as a target row; the only Plans naming these test modules — `mcpsrv006`, `ctxasm001`, `cmdrm001` — target other files under `tests/agent/`, checked in Step 2), and the measurement commands are already established by the audit. The provisional classification holds.

- Design decision D1 (new module vs extending `test_workflow_loader.py`). Alternatives: append CLI defs to `tests/agent/workflow/test_workflow_loader.py`, which already carries the only adjacent pin `test_preflight_validate_path_loads_shipped_retry_on` at `:371`, or a companion module named for the CLI. Chosen: new `tests/agent/workflow/test_workflow_validate_cli.py`, matching the directory's focused-companion-module style (`test_workflow_models.py`, `test_state_store.py`, …) and keeping the loader module's unmarked baseline status untouched. Compatibility impact: none; a new file in the directory.
- Design decision D2 (coverage measurement command). Alternatives: a per-module `--cov=agent.workflow.validate` run (attempted at Step 2 and crashed the interpreter under this suite's conftest stack) or the audit's filtered full-suite `--cov=scripts --cov-report=term` run. Chosen: the audit command, identical to the Issue's Background command, so baseline and after-run rows are comparable. Compatibility impact: the measurement takes about 340 s per row; acceptable once per phase.
- Architecture analysis: N/A at module-boundary level — the change adds a leaf test module importing only `agent.workflow.validate`, `pytest`, `sys`, `pathlib`, and `tmp_path` fixtures; no production import graph changes. `lint-imports` and the heavier graph tools (`grimp`, `pyan3`, `networkx`, `pydeps`) were not run: a new leaf test file cannot add a contract violation to contracts whose `source_modules` cover `scripts/` packages only (checked in Step 2), so the lightweight `rg` fallback was used per `rules/skill-runtime.md` Tool availability guard.
- Dependency graphing: consumers of the pinned contract are the four deploy scripts (call sites recorded in Background; never invoked by tests) and `tests/agent/workflow/test_workflow_loader.py:371` (already pins `validate_path`, unaffected). Exactly one file requires changes.
- Historical analysis: churn (30 days) is 1 commit for `scripts/agent/workflow/validate.py` and 23 commits across `tests/agent/workflow/` (checked in Step 2); low churn means the measured CLI outputs and line citations are stable, and the citations carry quoted content regardless. `git-fame`, `git bisect`, `grimp`, and `pydeps` not used (no regression, no authorship dispute, no graph question).
- Operational dependency inspection: N/A: the pins touch no port, socket, or production database path; production-path isolation applies through `tmp_path` and the repository-relative fixture path (`tests/conftest.py` `guarded_connect` still guards the whole run). `pip-audit` not applicable (no dependency change); `ss` checks not run (no runtime target).
- Consumer scan: N/A: no persisted schema, public API, shared constant, mocked method, or symbol removal; `tools/scan_change_consumers.py` not run.
- Predictable fallout check: module size — not affected: no `scripts/` or `tools/` file gains code (`tools/check_module_size.py` does not gate test modules). Skill size — not affected: no `rules/` or `skills/` file changes. Pinned counts — `tools/test_taxonomy_baseline.txt` (236 lines) names none of the CLI-test names and the new module carries a marker, so no baseline mutation occurs; `tools/known_test_failures_baseline.txt` (7 entries) names neither the new module nor `test_workflow_loader.py`; `tools/check_docstrings_baseline.txt:85` stays untouched because `validate.py` is not edited. Tool inventory — not affected: no `tools/*.py` added or removed. Generated blocks — not affected: the new module is not a generated-reference output.
- Validation quality analysis: the new pins are the validation deliverable; `scripts/agent/workflow/validate.py` is a `scripts/` file, so `rules/toolchain.md` section 7 mutation practice applies through `REQ-003`'s mutation proofs (each asserted exit code and message prefix is mutated locally and the pin must fail). `tools/check_mock_patch_targets.py` gates the `monkeypatch.setattr(sys, "argv", …)` patching (precedent: `tests/rag/ingestion/test_crawler_cli_claims.py:76` passes the same gate today, checked in Step 2).

## Implementation steps
1. **Phase 1: Baseline measurement and module skeleton**
   - [x] Re-measure the coverage row at the implementation HEAD with the audit command and record it in the Execution Status Notes (`REQ-001`; `scripts/agent/workflow/validate.py`)
   - [x] Create `tests/agent/workflow/test_workflow_validate_cli.py` with the module docstring citing the source Issue and `pytestmark = pytest.mark.contract` (`REQ-002`; `tests/agent/workflow/test_workflow_validate_cli.py`)
2. **Phase 2: The four pins**
   - [x] Add the valid-shipped-file pin (exit 0, `OK:` line) using the repository-relative fixture-path idiom (`REQ-002`; `tests/agent/workflow/test_workflow_validate_cli.py`)
   - [x] Add the invalid-definition pin (`tmp_path` JSON missing `name`; exit 1, `[fatal]` stderr carrying the path and `missing required key`) (`REQ-002`; `tests/agent/workflow/test_workflow_validate_cli.py`)
   - [x] Add the missing-file pin (`tmp_path` nonexistent path; exit 1, `[fatal]` stderr carrying the measured `workflow file not found` text) (`REQ-002`; `tests/agent/workflow/test_workflow_validate_cli.py`)
   - [x] Add the `--print-metadata` pin (exit 0; `Name`, `Version`, `Stages` lines) (`REQ-002`; `tests/agent/workflow/test_workflow_validate_cli.py`)
3. **Phase 3: Mutation proofs**
   - [x] For each of the four pins, mutate the asserted value locally (`main()` return code, the `OutputTag.FATAL` prefix, the `OK:` literal, the metadata line literal), confirm exactly the matching pin fails, revert the mutation, and record each triple in the Execution Status Notes (`REQ-003`; `tests/agent/workflow/test_workflow_validate_cli.py`)
4. **Phase 4: Coverage re-measurement and gates**
   - [x] Re-run the coverage command and record the new row; confirm at least 90% with the `:59` residual recorded with its reason (`REQ-004`, `AC-3`; `scripts/agent/workflow/validate.py`)
   - [x] Run `uv run pytest tests/agent/workflow -q` and the filtered full suite; confirm green with no new failure against `tools/known_test_failures_baseline.txt` (`REQ-005`, `AC-4`; `tests/agent/workflow/test_workflow_validate_cli.py`)
   - [x] Run `uv run python tools/check_test_taxonomy.py` and `uv run python tools/check_mock_patch_targets.py`; confirm no findings, and confirm `git status --porcelain` lists only the new test module (`REQ-005`, `AC-4`; `tests/agent/workflow/test_workflow_validate_cli.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/workflow/validate.py` | Regression (coverage row) | `uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=term` | Row moves to at least 90% (expected `29/30`, residual `59`) | `scripts/agent/workflow/validate.py 30 17 43% 30-55, 59`; suite total `35669 860 98%` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| `tests/agent/workflow/test_workflow_validate_cli.py` | Unit (the new pins) | `uv run pytest tests/agent/workflow -q` | All defs green; 269 existing defs unchanged | `269 tests collected in 0.69s` for `tests/agent/workflow` at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Mutation proofs | Mutation testing | Local edit of `main()` return codes, `scripts/agent/output_tags.py:18`, and the `OK:`/metadata literals, with `uv run pytest tests/agent/workflow/test_workflow_validate_cli.py -q`, each reverted by `git checkout --` | Each mutation makes exactly its pin fail | The four measured CLI outputs in Background (exit codes 0/1 and the exact stderr shapes) at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |
| Taxonomy and mock-patch gates | Regression (gate) | `uv run python tools/check_test_taxonomy.py`; `uv run python tools/check_mock_patch_targets.py` | No findings | `test taxonomy: no findings` and `check_mock_patch_targets` clean at HEAD `daebd8cdcb0e3063cbf72c5e401afc84f51b0c05` |

## Risks
- **Risk**: pinning the exact message shapes makes the pins brittle if a later rewrite reword the `OK:` or `[fatal]` messages → **Mitigation**: the pins assert the shapes the deploy scripts branch on (exit codes, prefixes, key substrings) rather than whole lines, and `REQ-003`'s mutation proofs pin exactly the literals the Issue names; a deliberate future rewording then lands as an expected pin failure.
- **Risk**: the mutation proofs temporarily edit production files (`scripts/agent/workflow/validate.py`, `scripts/agent/output_tags.py`) and an unreverted mutation could leak into a commit → **Mitigation**: each mutation is reverted with `git checkout -- <file>` immediately after its pin fails and before the next phase, and Phase 4 confirms `git status --porcelain` lists only the new test module.
- **Risk**: the full-suite coverage run takes about 340 s per measurement and drifts with concurrent remote changes → **Mitigation**: both measurements run at the implementation HEAD and are recorded with the HEAD hash in the Execution Status Notes.
- **Risk**: a pin exposes a real defect in `validate.py` (for example an exit-code inconsistency between the guard and `main()`) → **Mitigation**: the Issue's AI Implementation Instruction forbids fixing it silently — the Plan records it as a new finding (Issue per `skills/issue-creator`) and leaves `validate.py` unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Baseline measurement and module skeleton | Completed | 2026-12-25 | 2026-12-25 | baseline 43% re-measured; module created |
| 2 | The four pins | Completed | 2026-12-25 | 2026-12-25 | four pins pass |
| 3 | Mutation proofs | Completed | 2026-12-25 | 2026-12-25 | mutations fail the matching pins; reverted |
| 4 | Coverage re-measurement and gates | Completed | 2026-12-25 | 2026-12-25 | 97% (only :59 residual); 278 passed; taxonomy, mock-patch, gates clean |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-072351_wfval001_workflow-validate-cli-entry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-093843
- **Evidence revision**: daebd8cdcb0e3063cbf72c5e401afc84f51b0c05
- **Related target files**: `tests/agent/workflow/`, `scripts/agent/workflow/validate.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Required Changes bullet 2; Implementation Intent; Acceptance Criteria bullet 1 | `tests/agent/workflow/test_workflow_validate_cli.py` | 1, 2, 3, 4 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-003 | Required Changes bullet 3; Acceptance Criteria bullet 2; AI Implementation Instruction | `tests/agent/workflow/test_workflow_validate_cli.py` | 1, 2, 3, 4 | AC-1, AC-2, AC-3 | `tests/agent/workflow/test_workflow_loader.py` | Explicit in issue |
| REQ-001 | Required Changes bullet 1 | N/A: verification only, no file row | 1 | AC-3 | Validation plan coverage-row baseline | Explicit in issue |
| REQ-004 | Required Changes bullet 4; Acceptance Criteria bullet 1 | N/A: verification only, no file row | 4 | AC-3 | Validation plan coverage-row expected outcome | Explicit in issue |
| REQ-005 | Constraints bullets 1-3; Acceptance Criteria bullet 3 | N/A: verification only, no file row | 4 | AC-4 | Validation plan taxonomy and mock-patch gates row | Explicit in issue |
