## Goal
Create tests for the Writer section of the service script and the copy line in the deployment script (REQ-007).

## Scope
**Release unit**: N/A: not part of a release unit
One new test file under `tests/deploy/`.

## Assumptions
- The Plan's phases apply in order (protocol and configuration, server and entry point, client Writer and bindings, service scripts, documents, verification), so a row may rely on every earlier row of the Plan.
- The service script is not sourceable as a whole, so the test extracts the marked Writer section (between the two `audit-writer` marker comments) into a driver script with the variables the section needs, as `tests/deploy/test_setup_services_eventbus.py` runs its sandbox copy.
- Static assertions read the script texts, since they are small and stable.

## Design decisions
- Static: the Writer section appears before the Event Bus start in `deploy/setup_services.sh`; the run directory is created with mode 0700; `deploy/deploy.sh` contains the copy line for the configuration file.
- Behavior: run the extracted section against a temporary run directory, store and configuration with a stand-in start and check command, asserting the directory mode, the abort on a failing check and the skip on `AUDIT_WRITER_START=0`.

## Alternatives considered
Running the whole service script was rejected: it needs LLM health servers and an Event Bus, which the other test already covers.

## Implementation
### Target file
`tests/deploy/test_setup_services_audit_writer.py` (new)
### Procedure
1. Create `tests/deploy/test_setup_services_audit_writer.py` with the static assertions above.
2. Add a driver helper that extracts the marked section into a temporary script with DEPLOY_RUN, `DEPLOY_LOGS`, `DEPLOY_SCRIPTS` and the retry variables set, and runs it with `bash`.
3. Cases: a passing stand-in check yields a ready line and a 0700 run directory; a failing check exits non-zero with the FATAL message; `AUDIT_WRITER_START=0` skips the section.

### Method
pytest with `tmp_path` and `subprocess.run`; the stand-in commands are small shell snippets, not the real Writer.

### Details
- Reuse the repository root and sandbox helpers pattern of the Event Bus test; do not import from it.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit (new file).

## Validation plan
- `uv run ruff format`, `uv run ruff check` and `uv run mypy` on the file.
- `uv run pytest tests/deploy/test_setup_services_audit_writer.py -q` with at least one collected test.
- `git add -N` the new file, then `uv run python tools/run_validation_gates.py`.

## Completion criteria
- The static and behavior cases pass against the service and deployment scripts (REQ-007).

## Out of Scope
- The scripts themselves (their own rows) and the Event Bus gate tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261207-110826 | 20261207-110826 | validated: ruff, mypy, bandit, lint-imports, targeted tests, full suite (1 inherited failure outside this plan), diff-cover 98% |
| 2 | Add or update tests per Validation plan | Completed | 20261207-110826 | 20261207-110826 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261207-110826 | 20261207-110826 |  |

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
- **Requirement ID**: REQ-007 (tests for the Writer start section and the copy line)
- **Source issue**: `issues/20261207-093603_auditwriter001_audit-writer-process-ipc.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-095623_auditwriter001_audit-writer-process-ipc.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-102141
- **Related target files**: `tests/deploy/test_setup_services_audit_writer.py`
