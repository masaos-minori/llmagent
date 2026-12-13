## Goal

Restate what `RepoPathMixin` enforces now that every Git request model is registered at the boundary,
so the docstring describes the enforcement that actually runs instead of enforcement the handler does
not perform (REQ-009, AC-5).

## Scope
**Release unit**: N/A: no release unit

- Commit grouping: rows 1-5 and 14 land as one commit (the Plan's commit grouping, not a declared release unit).

- Docstring text only: no field, no `model_config`, and no model changes.

## Assumptions

- Row 1 (`scripts/mcp_servers/git/git_tools.py`) lands in the same commit, which is what makes the
  claim true; today the docstring describes enforcement that does not run
  (`scripts/mcp_servers/git/git_models.py:246-252`).
- `extra="forbid"` (`scripts/mcp_servers/git/git_models.py:254`) and the rejection text it produces
  (`scripts/mcp_servers/tool_validators.py:83-85`) are not changed by this document.

## Design decisions

- State the boundary as the enforcing point, and cite the registry as the mechanism, so the docstring
  matches the same contract `docs/22_mcp/mcp_04_05_git.md` carries after row 10.

## Alternatives considered

- Deleting the enforcement sentence: rejected, `REQ-004` is the requirement the mixin is the carrier
  of, and removing the sentence would erase the claim rather than correct it.

## Implementation
### Target file
`scripts/mcp_servers/git/git_models.py`

### Procedure

- Rewrite the `RepoPathMixin` docstring (`scripts/mcp_servers/git/git_models.py:247-251`) so it says:
  `extra="forbid"` (REQ-004) makes an undeclared argument a typed argument-validation rejection, and
  because `scripts/mcp_servers/git/git_tools.py` registers each Git model under its tool name, the
  published schema and the boundary `CallToolRequest.validate_args()` check enforce the same set.

### Method

- One docstring block; no code line changes, no import changes, and no new symbol.

### Details

- The models that inherit the mixin are `GitStatusRequest` .. `GitPushRequest`
  (`scripts/mcp_servers/git/git_models.py:246-362`), all ten of which row 1 registers, so the sentence
  applies to the whole module.

## Compatibility considerations

- `tests/mcp_servers/git/test_git_models.py` asserts the `extra` policy through the typed error the
  load reports and pins no message text (its module docstring states this), so a docstring rewrite
  changes no test outcome.
- No size or complexity gate moves: `scripts/mcp_servers/git/git_models.py` keeps its recorded
  `radon` values and its size (the module-size gate is byte-based; a docstring rewrite must be checked
  against it in `rules/toolchain-extras.md`; the module is under 32768 B after the rewrite).

## Security considerations

- Removes a claim that a reader could rely on: the docstring no longer suggests undeclared arguments
  are caught inside a handler.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/mcp_servers/git/test_git_models.py -q` — unchanged outcome.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/ tools`.
- `uv run python tools/check_docs_consistency.py --domain mcp` after row 10, to confirm the doc and the
  docstring state one contract.

## Completion criteria

- The `RepoPathMixin` docstring names the boundary check and the registration that makes it run, and no
  sentence in this module claims enforcement that no code performs.

## Out of Scope

- The registration (row 1), the rejection text (row 2), the test corrections (rows 3, 14), and the
  documentation rows (10-13).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the `RepoPathMixin` docstring | Completed | 20261213-233447 | 20261213-233447 | Files: `scripts/mcp_servers/git/git_models.py`. Rewrote the `RepoPathMixin` docstring to state the boundary check that registration now performs, no field or model change. Step 3b corrected the `rules/quality-gates.md` citation to `rules/toolchain-extras.md`, the real location of the complexity and module-size gates. |
| 2 | Add or update tests per Validation plan | N/A | — | — | no test change is in scope |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261213-233447 | 20261213-233447 | `check_module_size.py` green, the module is 15074 B, under the 32768 B byte gate. `tests/mcp_servers/git/test_git_models.py` green, it pins no docstring text. Gates green. Full suite 19636 passed / 1 skipped, diff-cover 100 percent on the changed scripts lines. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | docs are rows 10-13 |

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
- **Requirement ID**: `REQ-009` (stated contracts match delivered behavior), `AC-5`
- **Source issue**: `issues/done/20261212-172109_gitreq001_request-model-registration-gap.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-144240_gitreq001_request-model-registration-gap.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-193355
- **Related target files**: `scripts/mcp_servers/git/git_models.py`
