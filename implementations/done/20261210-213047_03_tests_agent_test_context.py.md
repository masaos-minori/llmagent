## Goal
- Replace the hardcoded `@pytest.mark.skipif(True, ...)` on `TestRestrictToUnconditional` in
  `tests/agent/test_context.py` with a computed absence condition on the config file the reason names,
  so the pin runs in the standard suite environment and skips only when that config file is genuinely
  absent.

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: the class decorator (lines 22-24) and the module-level condition that feeds it.
- Out of scope: the pin body (assertions, MCP token setting, `AGENT_RESTRICT_CONFIG` removal in the
  `finally` block); the module's other pins; `scripts/agent/context.py`; the baseline entry in
  `tools/test_taxonomy_baseline.txt`.

## Assumptions
- The asserted behavior is currently implemented: `AgentContext.__init__` calls
  `ConfigLoader.restrict_to("agent.toml")` and builds the agent config (Plan verification against
  `scripts/agent/context.py:417`), so the pin should run and pass once the gate opens. Running it for
  the first time is itself the validation step; if it fails on first execution, stop and report rather
  than weakening the assertions.
- `tests/conftest.py` provisions the isolated root: it copies `config/` (including `agent.toml`) and
  defaults every `MCP_*_AUTH_TOKEN` the module load requires to `test-token` (Plan verification), and
  the pin body already sets those eight tokens itself, so no new environment handling is needed.
- The repository working copy also has a real `config/agent.toml`; direct (non-conftest-isolated)
  runs resolve through `scripts/shared/runtime_paths.py:68 resolve_config_dir()`.

## Design decisions
- Gate on file existence through the shared config-dir resolver (`from shared.runtime_paths import
  resolve_config_dir`), not a raw `Path("config/agent.toml")` relative path: the isolated test root
  and the deployed layout resolve through the same authority the production loader uses, matching the
  model verified in the Plan (`tests/agent/memory/test_memory_vec_session.py:29-32`, which computes
  `not Path(_VEC_SO).exists()` at module level).
- The condition is module-level and evaluated at collection time only; it does not import the agent
  layer or read file contents.
- The reason string is kept (reworded only to describe the gate, not a hardcoded skip), so the
  governance skipped-pin inventory semantics stay stable.

## Alternatives considered
- `pytest.mark.skipif(not os.environ.get("LLMAGENT_CONFIG_DIR"))`: rejected — env presence does not
  prove the named file exists, and the reason names the file, not the variable.
- Deleting the marker entirely: rejected — hosts without a deployed config (the Plan's environment
  matrix) would then fail with a config-load error instead of a documented skip.
- Moving the gate inside the pins (`pytest.importorskip` or a fixture): rejected — the class-level
  marker is the current shape the taxonomy tools read, and a per-test gate multiplies the change.

## Implementation
### Target file
`tests/agent/test_context.py`

### Procedure
- Minimal decorator replacement pattern (extension): add one module-level computed constant, swap the
  decorator's condition expression, keep everything else byte-identical.

### Method
1. Add imports at the top (after `import pytest`): `from pathlib import Path` and
   `from shared.runtime_paths import resolve_config_dir`.
2. Add the module-level gate constant before the class:
   ```python
   _AGENT_TOML = resolve_config_dir() / "agent.toml"
   ```
3. Replace lines 22-24 with:
   ```python
   @pytest.mark.skipif(
       not _AGENT_TOML.is_file(),
       reason="Requires a config directory containing agent.toml (MCP auth tokens are provided by the test harness)",
   )
   ```
   The class definition line and everything below stay unchanged, including the body's
   `import os` (line 30), the MCP token assignments, and the `finally` block that removes
   `AGENT_RESTRICT_CONFIG`.
4. Do not touch the baseline entry `tests/agent/test_context.py` in `tools/test_taxonomy_baseline.txt`
   (Plan Out-of-Scope: no baseline change) and do not add a taxonomy marker to the module.

### Details
- `resolve_config_dir()` honors `LLMAGENT_CONFIG_DIR`, which `tests/conftest.py` sets to the isolated
  root's copied `config/`; on a bare repository invocation it resolves to the repository `config/`.
- The gate is exactly the shape the new checker rule treats as a genuine environment gate
  (`not <expr>.is_file()`), so the new report-only rule must not list this module.

## Compatibility considerations
- Behavior change is intentional and bounded: the pin goes from always-skipped to run-and-pass in the
  standard environment; `uv run pytest tests/agent/test_context.py -q` currently reports 18 passed, 1
  skipped (`SKIPPED tests/agent/test_context.py:28`) and must become 19 passed, 0 skipped.
- The module stays a baseline module (`tools/test_taxonomy_baseline.txt:78`): the taxonomy checker
  treats a baseline module that gains a marker as a finding, so adding a marker here is forbidden.
- `docs/00_governance/governance_03_*` skipped-pin inventory entry stays until the quarterly review
  (Plan Out-of-Scope).

## Security considerations
- No secrets are read or printed; the gate only stats a path. The config file's auth tokens are
  already handled by the pin body and the conftest defaults.

## Rollback considerations
- Revert the decorator and imports to `skipif(True, ...)`: the pin returns to permanently-skipped,
  and no other row depends on it.

## Validation plan
- `uv run pytest tests/agent/test_context.py -q` → 19 passed, 0 skipped in this environment.
- Genuine-absence check: `LLMAGENT_CONFIG_DIR=$(mktemp -d) uv run pytest tests/agent/test_context.py -q`
  → 19 skipped (isolated-root provisioning aside, the gate must report the absence) — verify the exact
  mechanism in the implementing session and record the observed numbers.
- `uv run python tools/check_test_taxonomy.py; echo exit=$?` → exit 0, and the module appears in no
  `Unconditional-skip` report line (after procedure 01 lands).
- `uv run pytest tests/agent/test_context.py tests/tools/test_check_test_taxonomy.py -q` in the full
  `rules/toolchain.md` sequence.

## Completion criteria
- The module contains no hardcoded `skipif(True)` (the new checker rule reports zero unconditional
  markers for it).
- The pin runs and passes in the standard suite environment; the skip fires only when the named
  config file is absent.
- The pin's assertions and environment handling are byte-identical to before the change.

## Out of Scope
- The checker rule (procedure 01) and its pins (procedure 02).
- Any change to the pin body, the baseline file, or `scripts/agent/context.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261210-234218 | 20261210-234218 | Files: tests/agent/test_context.py. Deviation from Method step 1: `from pathlib import Path` was not added (ruff F401, unused); the gate uses the Path that resolve_config_dir() returns. Pin body byte-identical. Import block kept as one group to stay ruff-isort clean. |
| 2 | Add or update tests per Validation plan | Completed | 20261210-234218 | 20261210-234218 | N/A: no test change needed; the gate change is the test change. Standard run: 19 passed, 0 skipped. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-234218 | 20261210-234218 | End-of-batch full suite (-n logical, --cov=scripts): 4 failed / 19029 passed / 1 skipped; all 4 failures are the out-of-scope untracked tests/tools/test_legacy_memory_surface_inventory.py. diff-cover pass at 90%; the module appears in no Unconditional-skip line. Genuine-absence observation: conftest sets LLMAGENT_CONFIG_DIR to the isolated root's copied config/, so the gate cannot fire under conftest; with --noconftest and an empty LLMAGENT_CONFIG_DIR the run reports 18 passed / 1 skipped, not 19 skipped, because only TestRestrictToUnconditional (1 test) is gated. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | Documentation is procedures 04-06. |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/done/20261209-180645_test003_skip-marker-rule-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261210-204922_test003_skip-marker-rule-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-213047
- **Related target files**: `tests/agent/test_context.py`
  - Plan target-table row 3; the row's `Related Tests` cell is this same file, and
    `tools/check_plan_target_rows.py` does not classify it as a companion of another row, so this
    document carries no companion. Reformatted at close so `tools/close_procedures_batch.py` reads the
    path as the Traceability value.
