## Goal

State the shared-layer boundaries this Plan fixes in the owned documentation page: config-file ownership and its single normalization rule, the tool-catalog data-read exception, path-resolution modes, value-free validation messages, redaction coverage, and the rollback scope (REQ-013).

## Scope
**Release unit**: N/A: not part of a release unit

Documentation-only change in `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`. No code or test file changes.

## Assumptions

- This is the owned page for `ConfigLoader` and `Logger` (sections 2, 2a, 2b, 3), so it is where the documentation half of `REQ-013` lands; the hot-reload page `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` keeps the operator-facing reload procedure and is not edited by this row.
- The page already states the EventBus exception correctly at section 2a, so that sentence stays and is extended rather than rewritten.
- The Known Limitations block in section 3 already records value-based coverage and the tool-result pass-through gap; `UNK-06` keeps that residual gap, so the block stays and only its mechanism wording changes.

## Design decisions

- State each boundary as one rule sentence per boundary, no inventories: config-file ownership, catalog data read, path-resolution modes, value-free messages, construction-based redaction, per-participant rollback scope (`skills/DESIGN.md` Docs content policy).
- Remove the "migration check" framing from section 2b and describe removed-key rejection as the current rule, matching the message change in `scripts/shared/config_validator.py` (REQ-011).
- Add path-resolution modes and rollback scope as bullets in the sections that already own those modules, rather than creating new sections, so the page keeps its existing structure.

## Alternatives considered

- Move all six statements into a new security page: rejected because the Plan names this page as the owned documentation for these modules, and a second page would give readers two places to keep in sync.
- Leave section 2b's migration wording and only change the code: rejected because the documentation would then contradict the code it documents.

## Implementation
### Target file
`docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`

### Procedure

- Section 2: add one sentence stating that `restrict_to()` authorization and path resolution use one normalization rule (the basename, with `.toml` appended when the name carries no `.toml` or `.json` suffix), so the file a name is authorized for is the file a read reaches.
- Section 2a: add one sentence recording the second documented exception: the tool catalog (`shared/tool_catalog.py`) is data read outside `ConfigLoader`, so no `restrict_to()` authorization applies to that read. Cross-reference `security_01_architecture-and-trust-boundaries.md` as the trust-boundary owner.
- Section 2: add a bullet naming the four supported path-resolution modes (explicit argument, `LLMAGENT_*` environment variable, compiled-binary adjacent root, repository-root development mode) and that `shared/runtime_paths.py` states the precedence.
- Section 2b: replace "migration check" with the current rejection rule, and state that the messages name the keys and the removal action without referencing archived issues.
- Section 3: update the secret-redaction bullet so it states coverage is construction-based: the registered-value and Bearer rules are applied to the emitted line by both formatters, so formatted exception text and context fields are covered regardless of handler or formatter order. Keep the value-based scope sentence and the Known Limitations block, including the residual gap for unregistered secrets in tool response bodies.
- Section 3: add one bullet stating that configuration validation messages never contain the configured value, naming the category and field path instead.
- Add one bullet in section 2 stating the hot-config rollback scope: a snapshot restores only what its participant captured, fields no participant captures are startup-only and need a process restart, and a failed restore is reported as a degraded reload rather than hidden.

### Method

- Read before writing: `docs/91_security/security_01_architecture-and-trust-boundaries.md` for the trust-boundary wording this page cross-references, and `docs/10_adr/adr_02_01_002_platform-config-isolation.md:62`, `:186`, `:261` for the exception list this page must not contradict.
- Re-read `scripts/shared/config_loader.py`, `scripts/shared/logger.py` and `scripts/shared/config_undo.py` after their rows land, so the stated rules match the shipped code rather than the Plan's intent.

### Details

- Keep the existing EventBus sentence verbatim: it is the recorded exception and `REQ-005` requires stating it, not rewording it.
- Keep the "Why tool results are not regex-masked" and "Extending coverage" bullets unchanged.
- Do not add code excerpts or signatures: the page states rules and links to the modules.

## Compatibility considerations

- No code changes, so no test or consumer is affected by this row.
- Documentation gates apply: this page is validated by the documentation gates in `rules/tool-gates.md`, including the link and stale-reference checks.

## Security considerations

- Recording the two exceptions (EventBus explicit path, tool-catalog data read) in the owned page makes the config-read boundary auditable from documentation as well as from code.

## Rollback considerations

- N/A: revert the commit. If a code row is reverted, re-read the module and align the wording in a new commit rather than reverting only the documentation.

## Validation plan

- `uv run python tools/run_validation_gates.py` after `git add -N` for new files, which selects the documentation checkers for a `docs/` change.
- `uv run python tools/detect_stale_references.py` on this file, and `uv run python tools/check_docstrings.py` is not required here because no `scripts/` file changes in this row.

## Completion criteria

- The page states each of the six boundaries in one place, matches the shipped module behavior, and keeps the EventBus exception and the value-based residual gap visible.
- Section 2b no longer describes removed-key rejection as a migration check.

## Out of Scope

- `docs/23_agent/agent_07_06_cli-and-commands-hot-reload.md` and the other agent-side pages.
- Any ADR edit (REQ-014).
- Restructuring the page or its front matter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Read the referenced security page and ADR-002 exception lines | Completed | 20261211-030521 | 20261211-030532 |  |
| 2 | Apply the documentation updates described in Implementation > Procedure | Completed | 20261211-030521 | 20261211-030532 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030521 | 20261211-030532 |  |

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
- **Requirement ID**: `REQ-013` (boundaries stated in the owned documentation), `REQ-005` and `REQ-004` (the two exceptions), `REQ-011` (removed-key wording)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `docs/40_shared/shared_03_01_runtime_and_execution-config-and-logging.md`
