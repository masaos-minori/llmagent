## Goal
State the build and deploy order.

## Scope
**Release unit**: N/A: not part of a release unit
- `skills/deploy/workflow.md` only, for `REQ-004` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Follow the Plan's Design section.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`skills/deploy/workflow.md`
### Procedure
Edit Phase 1b, Phase 2, Phase 3a, and First-run only.
### Method
Name the three build scripts.
### Details
- Phase 1b: build `llmctl` and `eventbus` with their scripts; pass only agent and MCP names in `BUILD_ONLY`; remove the statement that they run from `scripts/`.
- Phase 2: strict is the default.
- Phase 3a: the freshness check now tracks `eventbus`.
- First-run: `build_sqlite_vec.sh`, the three builds, `deploy.sh`, `init_db.sh`, `setup_services.sh`, `start_agent.sh`.
- Failure recovery: no `ls scripts/` step.

## Compatibility considerations
N/A: no public contract; deployment tooling; see the Plan Risks

## Security considerations
N/A: no input or secret is handled

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run python tools/check_skill_size.py`; `uv run python tools/check_skills_references.py`.

## Completion criteria
- The order is stated once.

## Out of Scope
- Every other file; running a build or a deployment on the host.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-155946 | 20261226-155946 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-155946 | 20261226-155946 |  |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261226-113129_flowfix003_deploy-completion-check.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-154811_flowfix003_deploy-completion-check.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-154828
- **Related target files**: `skills/deploy/workflow.md`
