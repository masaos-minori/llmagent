## Goal

State the four config-path resolution modes of `scripts/shared/runtime_paths.py` as supported modes instead of "Legacy" comments, and honor the declared `dict_path` argument of `resolve_sudachi_dict_path` (REQ-003 path modes; REQ-014 reported conflict resolved by the Plan's recommended option).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the module comments and the four resolver docstrings, plus the precedence body of `resolve_sudachi_dict_path`.
- Out of scope: removing any fallback, changing any other resolver's precedence, editing `docs/10_adr/adr_02_01_002_platform-config-isolation.md`.

## Assumptions

- No caller passes `dict_path` today (`scripts/rag/repository.py:46`, `scripts/rag/ingestion/chunk_splitter.py:215`); honoring it is additive, so no existing call changes behavior.
- `deploy/start_agent.sh:312` exports `LLMAGENT_CONFIG_DIR`; `deploy/init_db.sh:155` resolves through the repository-root branch, so that branch is a supported mode, not a compatibility leftover (`UNK-02`).
- Module size stays under the 32768 B gate, so no split is needed.

## Design decisions

- Comment wording: each `Legacy repository-root ...` comment becomes a mode statement naming the deployment it serves (`uv run` development), keeping the constant and its use unchanged (REQ-003).
- `resolve_sudachi_dict_path` honors `dict_path` as the first precedence step, matching the sibling resolvers `resolve_config_dir`, `resolve_registry_dir` and `resolve_repo_root`, which all honor their explicit argument first (REQ-014, `UNK-05` recommended option).
- An explicit argument is returned as a `Path` without an existence check, exactly as the sibling resolvers do; only the environment branch fails fast through `_assert_env_path`.

## Alternatives considered

- Narrow or remove the `dict_path` parameter: rejected because it changes a public signature without owner decision, and the Plan records removal only with caller evidence.
- Keep the "Legacy" wording and only document the modes in `docs/`: rejected because the module is where a reader resolves the precedence, and `REQ-003` requires the statement in the module.

## Implementation
### Target file
`scripts/shared/runtime_paths.py`

### Procedure

- Replace the four "Legacy repository-root ..." comments at `scripts/shared/runtime_paths.py:34`, `:40`, `:45`, `:50` with mode statements that name the mode each constant serves.
- In each resolver docstring, state the precedence as supported modes: explicit argument, `LLMAGENT_*` environment variable, compiled-adjacent root, repository-root development mode (`:71-73`, `:91-93`, `:111-113`).
- Add the argument branch to `resolve_sudachi_dict_path` before the environment branch, and name the argument in its precedence list (`:128-137`).

### Method

- `resolve_sudachi_dict_path` body: insert `if dict_path is not None: return Path(dict_path)` as the first statement of the body at `scripts/shared/runtime_paths.py:138`, keeping the existing environment, compiled and `"core"` branches in their current order.
- Docstring for `resolve_sudachi_dict_path`: change the precedence sentence to "Precedence: ``dict_path`` argument > ``LLMAGENT_SUDACHI_DICT`` (must exist) > compiled default > the literal ``"core"``".
- Do not rename any constant, do not change any return type, and do not add validation to the explicit-argument branch.

### Details

- Precedence order stays identical for `resolve_config_dir` (`:78-84`), `resolve_registry_dir` (`:97-104`) and `resolve_repo_root` (`:117-124`); only the wording of the final branch changes.
- The module docstring's "remaining backward compatible with ``uv run``" line stays: the repository-root mode is described as the development mode, not as compatibility.
- Keep the `Literal["core"]` return type: `Path(dict_path)` is already inside `Path | Literal["core"]`.

## Compatibility considerations

- 16 importers read these resolvers; none pass `dict_path`, so no call site changes.
- The signatures are unchanged, so mypy reports no new error and `lint-imports` keeps `shared-is-leaf`.
- Every target is rsynced by `deploy/deploy.sh`; no `cp` line changes.

## Security considerations

- Explicit arguments are still resolved without opening anything, and the environment branch keeps its fail-fast `FileNotFoundError` (`_assert_env_path`), so no path-traversal or silent-fallback surface is added.

## Rollback considerations

- Revert the commit: the change is additive wording plus one precedence branch, with no data or configuration migration.

## Validation plan

- `uv run pytest tests/shared/test_runtime_paths.py` (row `09` of the same Plan adds the mode and argument-precedence cases).
- `uv run ruff format && uv run ruff check && uv run mypy` for the module.
- `uv run lint-imports` — `shared-is-leaf` KEPT.

## Completion criteria

- Each of the four resolution modes is named as a supported mode in the module text, with no fallback removed.
- `resolve_sudachi_dict_path` returns the caller-supplied `dict_path` ahead of the environment branch, and its docstring states that precedence.
- The existing 14 resolver tests pass unchanged, and the row `09` tests pass.

## Out of Scope

- Deleting the repository-root branch (explicitly out of scope in the Plan).
- Extending the unknown-key or ownership rules of other shared modules.
- Editing approved ADRs: an ADR conflict is reported, not edited (REQ-014).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-030520 | 20261211-120000 |  |
| 2 | Run the paired test procedure `implementations/20261211-001217_09_tests_shared_test_runtime_paths.py.md` | Completed | 20261211-030520 | 20261211-120000 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-030520 | 20261211-120000 |  |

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
- **Requirement ID**: `REQ-003` (path-resolution modes stated as supported modes), `REQ-014` (report and resolve the recorded implementation-versus-design conflict)
- **Source issue**: `issues/20261204-102136_shared001_config-isolation-secret-safety.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-143845_shared001_config-isolation-secret-safety.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-001217
- **Related target files**: `scripts/shared/runtime_paths.py`
