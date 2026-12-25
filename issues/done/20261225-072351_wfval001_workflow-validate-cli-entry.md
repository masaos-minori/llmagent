# workflow validate CLI entry point has no test coverage

## Priority
Medium

## Summary
`scripts/agent/workflow/validate.py` measures 43% line coverage: its `main()` CLI body — argument parsing, the exit-1 error path, the `OK:` stdout line, and `--print-metadata` output — is exercised by no test, while four deploy scripts call this CLI as a validation gate. Pin the CLI contract in `tests/agent/workflow/`.

## Background
Measured at HEAD `7a3976450` during the 2026-12-25 whole-suite test audit (`docs/test_suite_audit_report.md`, Finding F-001; Task T-003). The coverage row in the filtered full-suite run (`uv run pytest tests/ -n logical -m "not integration and not production_paths_allowed and not repo_scan" -q --cov=scripts --cov-report=term-missing`) reads `scripts/agent/workflow/validate.py 30 17 43% 30-55, 59`: every statement of `main()` (`scripts/agent/workflow/validate.py:28-55`) and the `__main__` guard (`:59`) is uncovered. Only `validate_path` (`:22-25`) is exercised, via `tests/agent/workflow/test_workflow_loader.py:371` `test_preflight_validate_path_loads_shipped_retry_on`. The CLI is a deploy-time gate invoked by `deploy/deploy.sh:27`, `deploy/deploy.sh:36`, `deploy/setup_services.sh:54`, and `deploy/start_agent.sh:202` (`python -m agent.workflow.validate "${WORKFLOW_JSON}"`), each of which branches on the process exit code. The documented behavior is in `docs/23_agent/agent_10_04_operations-and-observability-validation-and-troubleshooting.md` and `docs/90_deployment/deployment_01_deployment.md`. `tools/check_docstrings_baseline.txt:85` records the module's docstring baseline entry.

## Problem
The exit-code contract that four deploy scripts branch on is asserted by no test: a change to the success message, the `FATAL` stderr line, or the return codes at `scripts/agent/workflow/validate.py:48` and `:55` would be caught only by running a deploy. The only uncovered-population member of the audit with a production-gate role.

## Reason for Change
The audit measured this as the suite's lowest-coverage `scripts/` module (43%; the next-lowest measured are 81-86% helper modules with no gate role), and the deploy-call-site measurement raises the risk above a typical CLI-helper gap.

## Implementation Intent
Add pins for the CLI surface in `tests/agent/workflow/` (a new `test_workflow_validate_cli.py` or the existing loader module, per the directory's style): invoke `main()` with a valid shipped workflow JSON (exit 0, stdout `OK:` line), an invalid definition (exit 1, stderr carrying `OutputTag.FATAL` and the path), a missing file (measured actual behavior, recorded not assumed), and `--print-metadata` (the three metadata lines). No production change is expected; if a pin exposes a real defect, file it as its own finding.

## Target Files or Areas
- `tests/agent/workflow/` (new companion defs for the CLI)
- `scripts/agent/workflow/validate.py` (read-only; edit only if a pin exposes a defect, which would re-scope this Issue)

## Required Changes
- Re-measure the coverage row at the implementation HEAD.
- Add CLI pins for the four conditions above, driving `main()` via `monkeypatch.setattr(sys, "argv", ...)` or argv patching consistent with `tests/agent/` CLI-pin idiom (`CliOutputPort` capture via capsys or the port's sink, matching the module under test).
- Confirm each pin fails under a local mutation of the value it asserts (exit code, message prefix).
- Re-run coverage and record the new percentage row.

## Constraints
- No production behavior change without a separate finding.
- Pins must not touch `deploy/` scripts or real workflow JSON paths outside fixtures (production-path isolation applies).
- The shipped workflow JSON used as the valid sample must be read from the repository fixture set, not from `/opt/llm`.

## Acceptance Criteria
- `scripts/agent/workflow/validate.py` measures at least 90% in the same coverage command; any residual uncovered line is recorded with its reason (the `__main__` guard at `:59` is a legitimate residual only if pins call `main()` directly rather than spawn the module).
- Four pinned conditions each fail when their asserted value is mutated locally and pass otherwise.
- The filtered full suite is green; `tools/check_test_taxonomy.py` reports no findings for the new defs.

## Testing Expectations
The new pins are the tests. Regression: `uv run pytest tests/agent/workflow -q` and the coverage re-measurement. `tools/check_mock_patch_targets.py` (a `tests/` gate per `rules/tool-gates.md`) must pass.

## Documentation Impact
None expected. If the measured missing-file behavior differs from the documented validation behavior in `docs/23_agent/agent_10_04_...validation-and-troubleshooting.md`, that mismatch is filed as a follow-up Issue rather than fixed silently.

## Out of Scope
- The other low-coverage modules named in the audit (81-86% helpers).
- The deploy scripts themselves (`tests/deploy/` gate tests are a separate family; `issues/20261224-175013_deploytest001_setup-services-test-disk.md` owns a `setup_services.sh` concern).
- `tools/check_docstrings_baseline.txt:85` (the docstring baseline entry stays as recorded).

## Dependencies
None blocking. Adjacent to `issues/20261224-175013_deploytest001_setup-services-test-disk.md` (open, different surface); no shared target file.

## Unresolved Questions
- Whether spawning `python -m agent.workflow.validate` as a subprocess is required to also cover the `__main__` guard, or whether calling `main()` in-process suffices and `:59` is accepted as residual. Needs confirmation during the Plan.

## AI Implementation Instruction
Pin exactly what the deploy scripts branch on: exit codes and the message shapes. Prove every new assertion with a mutation. Do not change `validate.py`; if a pin reveals a defect, stop and record it as an Unknown with the measured behavior.

## Traceability
- **Workflow phase**: `test-audit` (whole-suite audit of 2026-12-25, Task T-003 / Finding F-001)
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261225-072351
- **Related target files**: `tests/agent/workflow/`, `scripts/agent/workflow/validate.py`
