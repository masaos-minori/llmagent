## Goal

Make `make_health_response()` publish a handler-declared capability name on the prerequisites path, carrying the state and reason the same `derive_readiness()` call produced, so a prerequisites-path server can prove the capability its catalog entry names (REQ-001: the producer publishes declared names without a second state computation).

## Scope
**Release unit**: producer-fix

- In scope: the prerequisites branch of `scripts/mcp_servers/health_response.py` (`scripts/mcp_servers/health_response.py:149-171`) and its docstring.
- Out of scope: the shell handler (plan row 2), the Agent poll reason (row 3), the catalog agreement test (row 7), the no-prerequisites branch semantics, the readiness vocabulary, and the prerequisite vocabulary.

## Assumptions

- Plan Decision D2: the producer publishes the declared name with its own derivation's state, because the shell handler must compute no second state (Issue AI Implementation Instruction).
- `parse_health_body()` (`scripts/shared/mcp_health_contract.py:470`) validates states and reason codes but imposes no vocabulary on capability names, so the guard on a declared name is a type/collision check at the producer (resolves the Plan's UNK-04).

## Design decisions

- New keyword `declared_capabilities` (new) (`Sequence[str] | None = None`), read only when `prerequisites is not None`. It takes names, not states: the handler declares, the producer derives.
- A declared entry carries the derivation aggregate: `CapabilityState(derivation.state, derivation.codes[0] if derivation.state != CAPABILITY_STATE_OK else None)`, appended after the sorted prerequisite entries; prerequisite entries and counts keep their current rendering (REQ-001).
- Producer validation: each declared name must be a non-empty `str`; a declared name equal to a prerequisite key raises `ValueError` naming the field (the aggregate entry must not overwrite a prerequisite entry); passing declared names without `prerequisites` raises `ValueError`, because that branch already has `capabilities`.

## Alternatives considered

- Reusing the `capabilities` parameter for names on this path: rejected — one parameter carrying either a name-to-state map or a name list blurs the contract the function docstring records.
- The handler building a `CapabilityState` map the way mdq does (`capabilities=capabilities` at `scripts/mcp_servers/mdq/health_check.py:148`): rejected — that computes a second state in the handler, which the Issue forbids, and duplicates the derivation shell already runs.
- Passing the declared name as `derive_readiness()`'s `required_capability` keyword: rejected — the derivation records statuses for prerequisite results only; the publish value comes from `state` and `codes`, so the keyword adds nothing here.

## Implementation
### Target file
`scripts/mcp_servers/health_response.py`
### Procedure
Add the `declared_capabilities` (new) keyword with the validation above; in the prerequisites branch merge the aggregate entries into `reported` after the sorted prerequisite comprehension; extend the Args and Raises docstring entries in the existing style (each entry states who supplies it and which decision owns it).
### Method
Edit the existing branches in place. Keep the single `derive_readiness(prerequisites, counts)` call as the only state source; the block still passes through `parse_health_body()` so an out-of-vocabulary state or code fails at the producer (existing behavior, unchanged).
### Details
- The merge point is the comprehension that builds `reported` in `scripts/mcp_servers/health_response.py` (lines 156-163): build the prerequisite mapping as today, then add each declared name from the same `derivation`.
- `derivation.codes` is name-ordered and empty for a ready derivation, so `codes[0]` is deterministic and None only for `ok`.
- Module size 11770 B against the 32768 B ceiling (headroom 20998 B): no `tools/check_module_size.py` baseline row moves.

### Companion test files
- `tests/mcp_servers/test_health_response.py`
  - Procedure: add prerequisites-path cases: all prerequisites proven → declared name published `ok` with no reason code; one failed prerequisite → declared name `unavailable` with that prerequisite's reason code and the name still present; one warning → `degraded`; prerequisite entries and `counts` byte-identical to the same input without the parameter; a name colliding with a prerequisite raises; names passed without `prerequisites` raise; an out-of-vocabulary state on a declared entry still fails through `parse_health_body()`.
  - Validation: `uv run pytest tests/mcp_servers/test_health_response.py` — new and existing cases green.

## Compatibility considerations

- The added entry is a key in a block every Agent reader already parses through the contract (`scripts/agent/services/mcp_health.py`, `scripts/agent/services/mcp_status.py`, the startup poll), so it is a pure addition for them; with plan row 2 landed it turns the shell proof from "required name absent in a non-legacy body" to "name present with the derivation's state" — the AC-1 behavior the Plan intends.
- Every existing call site (mdq, github, shell before row 2, the seven legacy servers) is unaffected: the parameter defaults to None. Landing this row alone changes no shipped body.

## Security considerations

- A declared name is a handler constant, never request or user input. The body keeps carrying only vocabulary states, reason codes, and numbers (existing AC-5 rule): no path, username, or secret can enter through the new entry.

## Rollback considerations

- Revert the commit: the producer and its docstring return to the two-branch shape, bodies are unchanged from today's, and the startup refusal reappears exactly as before. No config or data migration is involved.

## Validation plan

| Strategy | Command | Expected outcome |
|---|---|---|
| Unit | `uv run pytest tests/mcp_servers/test_health_response.py` | New declared-name cases pass; every existing case unchanged |
| Shape regression | `uv run pytest tests/mcp_servers/shell/` | Green while row 2 has not landed (no shell body change); moves with row 2 in that row's cycle |
| Gates | `uv run python tools/run_validation_gates.py` | No gate failure; module-size headroom holds |

## Completion criteria

- A prerequisites-path body built with a declared name carries that name in the capability block with the derivation's state and first reason code, while every prerequisite entry, the counts, and the reason-code list are identical to the same input without the parameter.
- The companion unit cases pass and the fast gates report no failure.

## Out of Scope

- The `shell.execution` constant and the shell handler call change (plan row 2), the timeout reason (row 3), the catalog agreement test (row 7), and the two documentation rows.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-20 | 2026-12-20 | Files: `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py` |
| 2 | Add or update tests per Validation plan | Completed | 2026-12-20 | 2026-12-20 | `TestDeclaredCapabilities` (8 cases) added; targeted run 44 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-20 | 2026-12-20 | Release unit `producer-fix`: unit full suite Pass (rc=0) and diff-cover Pass after row 6. Targeted `tests/mcp_servers/test_health_response.py` + `tests/mcp_servers/shell/` green (409); mypy Success; fast gates Pass. Incidental repair on the same run: three pre-existing red pinned-count tests (`tests/tools/test_check_adr_structure.py` x2, `tests/tools/test_check_docs_structure.py` x1) bumped 17->18 / 19->20 to match `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` added by commit c3ed60da0; unrelated to this plan, recorded in the Final Report |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | 2026-12-20 | No docs row belongs to this document |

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
- **Requirement ID**: REQ-001 (publish declared capability names on the prerequisites path)
- **Source issue**: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md (archived under issues/done/ 2026-12-20)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261220-101846_mcpready001_shell-readiness-capability-proof.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261220-102751
- **Related target files**: `scripts/mcp_servers/health_response.py`, `tests/mcp_servers/test_health_response.py`
