## Goal
- Make `scripts/shared/mcp_dedup_config.py` state the inject-only configuration contract without requirement-style identifiers and without the stale module-size-gate value, and keep the module's own default constants — including the one whose facade entry this Plan removes — authoritative in this module.

## Scope
**Release unit**: N/A: not part of a release unit

- The identifier sweep and the two docstring corrections (`REQ-007`, `REQ-008`), and the statement of which defaults this module owns (`REQ-002`, `REQ-003`).

## Assumptions
- The sweep is comment-and-docstring only: its dry-run for this file reports 10 removed content lines, all `REQ-` tokens in comments and docstrings, and no change to a default value, a validation range or a raised message.
- The config-layer value rules stay owned by their own modules per `rules/coding.md`; this row changes text in this file only, and the shared003 handoff about the `tool_concurrency_limits` value rule is not this row's work.
- The module's fail-closed validation behavior — `ConfigMissingError` and `ConfigParseError` with `dedup.`-prefixed messages — is unchanged, so the existing pins keep passing without edit.

## Design decisions
- `DEFAULT_PENDING_TIMEOUT_MINUTES` is kept and its role is stated as a module-owned default, not as a facade name: this module's own defaults table and its dataclass field default both use it, and the facade row removes only the facade's entry (`REQ-002`, `REQ-003`).
- The closing sentence of the module docstring, which says the public names are re-exported by the facade, becomes the consumer-based rule stated in the facade and schema rows: the facade re-exports a name from this module only where a consumer imports it. Left as it is, the sentence would claim a re-export this Plan removes, which is the same class of stale claim `REQ-007` targets.
- The gate sentence names the size-gate tool's current default rather than the historical value, matching the wording the other two family rows use so one fact has one shape across the family.
- The sweep runs rather than a hand edit, because the repository tool is the declared mechanism for provenance tokens and its protected-header rule guarantees the module's leading contract line is not rewritten (`UNK-01`).

## Alternatives considered
- Leave the re-export sentence untouched: rejected because the facade row removes `DEFAULT_PENDING_TIMEOUT_MINUTES` from the facade listing, which would make this docstring claim something false about a consumer-observable surface.
- Remove the default constant because the facade no longer lists it: rejected because this module's defaults table and its dataclass default use it, which is the recorded reason it is not a no-consumer name (`REQ-003`).
- Hand-remove the `REQ-` tokens: rejected for the same reason as the other family rows — the sweep is the single authority and its output is reviewable with `--dry-run` before applying.

## Implementation
### Target file
`scripts/shared/mcp_dedup_config.py`

### Procedure
- Apply `uv run python tools/sweep_history_comments.py scripts/shared/mcp_dedup_config.py` after reviewing its `--dry-run` output; the 10 changed lines are the `REQ-` tokens in the module docstring, the comments above the defaults and the legal-hold block, and the docstrings of the public functions.
- Replace the stale gate value in the module docstring with the size-gate tool's current default.
- Replace the closing re-export sentence with the consumer-based rule and one clause naming this module as the owner of the defaults its own validation uses.
- Leave `DEFAULT_DB_PATH`, `DEFAULT_RETENTION_DAYS`, `DEFAULT_PENDING_TIMEOUT_MINUTES`, `DEFAULT_LEASE_SECONDS`, `DEFAULT_MAX_ATTEMPTS`, the defaults table, the validation ranges, the legal-hold state list and every raised message byte-for-byte unchanged.

### Method
- Sweep-driven text removal plus two docstring sentence rewrites. No executable line changes.

### Details
- The kept names and why (`AC-03`): each default is referenced by this module's defaults table or by its dataclass field default, and `load_dedup_section` and `DedupStoreConfig` have consumers through the facade; none is a no-consumer name.
- The `dedup.`-prefixed error messages and the fail-closed shape — an absent required key, a non-integer value, an out-of-range value and a malformed legal-hold list all raise the typed config errors — stay exactly as the existing pins assert, so the sweep's docstring edits must not change a single raised message.
- The sweep leaves a `REQ-` token inside the raised message string in `scripts/shared/mcp_dedup_ledger.py` untouched because it edits comments and docstrings only; the same rule applies here, where no `REQ-` token appears inside any message.

## Compatibility considerations
- `scripts/agent/execution_snapshot.py`, `scripts/shared/mcp_dedup.py` and `scripts/shared/mcp_dedup_metrics.py` import from this module; none of them imports a name this row changes, because the row changes no export.
- `tests/shared/test_mcp_dedup_config.py` and the config pins in `tests/shared/test_mcp_dedup.py` must keep passing unchanged.
- The fingerprint that the store compares is computed from the loaded section, not from this module's source text, so a docstring edit cannot disturb the identity gate.

## Security considerations
- The fail-closed validation contract is a safety property of this module and is untouched; removing provenance tokens does not soften a refusal or widen a range.
- No secret value is introduced into any docstring; the docstrings keep naming keys and ranges, not configured values.

## Rollback considerations
- Reverting this file to its pre-change content restores both the sweep output and the two docstring sentences; no behavior or data migration is involved.

## Validation plan
- `uv run pytest tests/shared/test_mcp_dedup_config.py` — passes; the defaults table and the fail-closed value validation are unchanged (`AC-06`).
- `uv run pytest tests/shared/test_mcp_dedup.py` — passes; the config pins in that file are unchanged.
- `uv run python tools/check_docstrings.py` after touching `scripts/` — no new finding.
- `uv run ruff format && uv run ruff check && uv run mypy && uv run lint-imports` — clean.
- `uv run python tools/check_module_size.py` — no finding for this file.
- Coverage: this file stays at or above its recorded 0.9773 baseline; a text-only change adds no uncovered line.

## Completion criteria
- AC-03: every name this module owns that the facade keeps stays exported and unchanged, and the default the facade stops listing stays in use here.
- AC-06: the docstring states the tool's current gate value and no longer claims a re-export this Plan removes.
- AC-07: no behavior change — the refusals, ranges and defaults behave exactly as before.

## Out of Scope
- The facade listing and its import block (`scripts/shared/mcp_dedup.py`, its own row).
- The value-type rule for `tool_concurrency_limits` in the agent config layer, which is the other Plan's handoff.
- The `mcpdl` identifier prefix the sweep tool does not cover (`UNK-01`).
- Any change to `scripts/shared/config_errors.py` or the config loaders in `scripts/agent/`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261211-035508 | 20261211-035508 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261211-035508 | 20261211-035508 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261211-035508 | 20261211-035508 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261211-035508 | 20261211-035508 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`, `REQ-007`, `REQ-008`
- **Source issue**: `issues/done/20261204-102137_shared004_dedup-safety-api-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261210-165341_shared004_dedup-safety-api-removal.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-012253
- **Related target files**: `scripts/shared/mcp_dedup_config.py`
