## Goal

Create the contract test that compares the LLM endpoints of the two shipped config files after environment indirection, so a solo host migration of either file fails in CI (REQ-002: the resolved-value agreement check).

## Scope
**Release unit**: config-and-agreement

- In scope: one new test file and its cases.
- Out of scope: changing any config file (this Plan's seq-01 document owns the config row), the rag-suite wiring case (seq-03), production probes.

## Assumptions

- Both shipped files store a top-level `llm_url` base URL without the chat-completions path (`config/rag_pipeline_mcp_server.toml:7`, `config/agent.toml:84`), so base-URL string equality after `resolve_env_ref` is the comparison shape (Plan Decision D2).
- `resolve_env_ref` raises a named `ValueError` for an unset referenced variable (`scripts/shared/config_utils.py:36-40`); the test asserts that behavior instead of avoiding it.

## Design decisions

- The comparison applies `resolve_env_ref` (`scripts/shared/config_utils.py:24-41`) to each file's `llm_url` before comparing, so a future `${ENV:...}` value on either side stays comparable.
- Drift behavior is proven from fixture copies, never by editing the shipped files inside a test; the shared assertion helper embeds both file paths and both resolved values in its failure message, so a CI failure names the drifted file (AC-2).

## Alternatives considered

- Pinning the literal `192.168.11.228` string in the test: rejected — it pins the host a second time and a paired future migration would keep the test red for the wrong reason.
- Environment indirection in the shipped configs: rejected per Plan Decision D1 (Issue Constraint).

## Implementation
### Target file
`tests/mcp_servers/test_llm_endpoint_agreement.py` (new)
### Procedure
Follow the shipped-config read pattern of `tests/mcp_servers/test_shipped_dedup_config.py` (`_CONFIG_DIR` at line 19, the `tomllib.load` loop at line 39): a module-level config directory, `tomllib` reads of `rag_pipeline_mcp_server.toml` and `agent.toml`, and each file's top-level `llm_url` passed through `resolve_env_ref` before comparison.
### Method
Cases to write, all plain pytest:
- `test_shipped_llm_urls_agree` (new): the resolved values of the two shipped files are equal; the assertion routes through the helper so the failure message names both shipped file paths.
- `test_environment_indirection_values_agree` (new): `tmp_path` fixture copies — one file carries a literal, the other `"${ENV:RAGCFG001_TEST_LLM}"` — `monkeypatch.setenv` the variable to the same value, and the helper's comparison passes.
- `test_unset_environment_variable_raises` (new): an indirection to an unset variable raises `ValueError` naming the variable, matching `scripts/shared/config_utils.py:36-40`.
- `test_drift_failure_names_both_files` (new): two fixture copies with different literals — assert the raised `AssertionError` names both fixture file paths and both values, locking the message shape AC-2 depends on.
- Helper `_assert_llm_urls_agree` (new): takes the two resolved values and the two paths, and asserts equality with a message embedding all four.
### Details
- Import `resolve_env_ref` from `shared.config_utils` directly (the pattern `tests/shared/test_config_utils.py` already uses); no other `scripts/` import and no network access.
- No fixture factory beyond `tmp_path` and `monkeypatch`; the shipped-file reads happen at test time, not at module import, so a broken shipped file fails its own case rather than collecting the whole module.

## Compatibility considerations

- New file only; no existing test module is touched and no `scripts/` module gains an import, so the `.importlinter` contracts are untouched (Plan Design).

## Security considerations

- Reads only the two shipped config files and writes only under `tmp_path`; the credential keys in the configs are outside the compared key set and never surface in messages.

## Rollback considerations

- N/A: revert the commit (a single new file).

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Contract as shipped | `uv run pytest tests/mcp_servers/test_llm_endpoint_agreement.py` | All cases pass |
| Drift tripwire (AC-2) | the Plan's perturbation runs against each config file alone | Each solo change fails `test_shipped_llm_urls_agree` (new) with that file named in the message |
| Full suite | `uv run pytest` | Green (known parallel-flaky triad isolated before classifying) |

## Completion criteria

- The test is green for the shipped pair, the indirection and unset-variable cases are deterministic, and the perturbation runs show a solo change to either config file failing with the drifted file named (AC-2).

## Out of Scope

- The config value itself (seq-01 document), the rag-suite wiring case (seq-03), and any change to `scripts/shared/config_utils.py` behavior.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | New file `tests/mcp_servers/test_llm_endpoint_agreement.py` (4 cases + `_assert_llm_urls_agree` helper), `pytest.mark.contract` |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | As-shipped run green (4 passed); both solo perturbations (seq-01 file alone, then `config/agent.toml` alone) failed `test_shipped_llm_urls_agree` naming the drifted file and both values (AC-2), each reverted; unit full suite rc=0 (20331 passed); fast gates Pass |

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
- **Requirement ID**: REQ-002 (CI-visible agreement between the two configs' LLM endpoints)
- **Source issue**: issues/20261220-094200_ragcfg001_rag-pipeline-llm-host.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-105735_ragcfg001_rag-pipeline-llm-host.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-111109
- **Related target files**: `tests/mcp_servers/test_llm_endpoint_agreement.py`
