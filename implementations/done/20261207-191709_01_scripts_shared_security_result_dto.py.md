## Goal
Give the static execution prerequisites this Plan reports machine-readable codes inside the closed vocabulary every consumer already reads, so a readiness finding is comparable across `/health`, tool availability, and dispatch (REQ-006, AC-5).

## Scope
**Release unit**: closed vocabulary

Constant additions only: no existing constant, value, or order in `SECURITY_REASON_CODES` changes. The Plan names each code only by the state it names, so this document fixes the names; the pinned count test is the guard on the set.

Codes this Plan adds (one per state, in the naming style of `scripts/shared/security/result_dto.py:15-56`):

| State the code names | New constant | Can appear in `degraded_reasons` |
|---|---|---|
| Contract version policy | `contract_version_unsupported` (new) | yes |
| Required option and support set | `sandbox_option_unsupported` (new) | yes |
| Version policy | `sandbox_version_below_policy` (new) | yes |
| Read-only-root capability | `capability_unavailable` (new) | yes |
| CWD policy | `cwd_policy_mismatch` (new) | yes |
| Command-contract coverage | `contract_coverage_gap` (new) | yes |
| Execution identity | `identity_unavailable` (new) | yes |
| Resource limits | `limits_not_appliable` (new) | yes |
| Readiness scope | `readiness_scope_mismatch` (new) | yes |
| Startup static-prerequisite refusal | `static_prerequisite_denied` (new) | no: startup posture path, not a runtime degradation |

Size after the additions: 48 members (38 at the current revision, verified by Step 3a). `tests/shared/test_security_result_dto.py:80` is the pinned guard, updated by plan row 21.

## Assumptions
- This module is the single owner of the code values. `scripts/shared/mcp_health_contract.py` already references a shared constant rather than redefining one (`REASON_CONFIG_MISSING` at line 23), so the health vocabulary references these constants instead of duplicating them; plan rows 2 and 21 record that as the asserted relation.
- Nine of the ten codes enter `HEALTH_DEGRADED_REASON_CODES` through plan row 2; `static_prerequisite_denied` (new) stays outside it, because `REQ-007` keeps a bind refusal distinct from a runtime degradation.
- States already covered by the vocabulary are reused, not re-added: `config_missing`, `config_invalid`, `sandbox_backend_missing`, `sandbox_backend_unsupported`, `path_out_of_boundary`, `symlink_escape`, `allowed_dir_invalid`, `dependency_unreachable` (dedup and Audit Writer readiness).
- A per-call runtime denial emits through the carrier the frozen shellmcp002 Plan defines; this row adds no carrier and no outcome mapping.
- The version-policy code names a state whose policy value is `UNK-01` Needs-Confirmation, so this row defines the code only, not the version.

## Design decisions
- One definition per code: the constants are declared here and read by reference, so the two vocabularies cannot drift to different spellings of the same state (REQ-006).
- Adding to the closed set rather than allowing an ad hoc code: `__post_init__` refuses a code outside `SECURITY_REASON_CODES` (`scripts/shared/security/result_dto.py`), so a state with no member cannot be reported at all.

## Alternatives considered
- Define the prerequisite codes in the shell module: rejected, because `skills/DESIGN.md` Shared Vocabulary and `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md` make the closed set the single place a code may be emitted, and the plan rows name the vocabulary as the owner.
- Add the codes only to `HEALTH_DEGRADED_REASON_CODES`: rejected, because dispatch and tool availability emit the same codes through the same carrier, and the pinned equality test at `tests/shared/test_mcp_health_contract.py` would then hold a second definition of each value.
- Reuse `config_invalid` for every prerequisite failure: rejected, because AC-8 requires one code per state, and `config_invalid` already means an unusable configuration value, not a missing capability or an unproven contract.

## Implementation
### Target file
`scripts/shared/security/result_dto.py`
### Procedure
1. Declare one `REASON_<NAME>` constant per code in the table above, after `REASON_SERVER_KEY_MISMATCH` (`scripts/shared/security/result_dto.py`), following the existing lowercase snake-case value convention.
2. Add each new constant to `SECURITY_REASON_CODES` (`scripts/shared/security/result_dto.py`) so a mistyped name fails at import, as the existing entries do.
3. Leave the existing members, values, and order unchanged.

### Method
Constant extension only; no logic in this module changes, and `__post_init__` validation is unchanged.

### Details
- New codes are short state names, so `assert_non_secret` (`scripts/shared/security/result_dto.py`) cannot reject them and no code can carry a path or a username (AC-5).
- `static_prerequisite_denied` (new) is the code the startup gate reports; the health path never reads it, which is what keeps `REQ-007` decidable from the response alone.
- Module size stays under the `rules/tool-gates.md` `check_module_size.py` bound; the additions are constant lines only.
- New symbols cited here must be marked by `uv run python tools/mark_procedure_new_symbols.py` before `tools/detect_stale_references.py` runs against this document.

### Companion test files
N/A: the pinned vocabulary-size test is plan row 21 and carries its own document; this row writes no test.

## Compatibility considerations
- Consumers read the set as a comparison only: `scripts/shared/mcp_health_contract.py` (plan row 2), `scripts/mcp_servers/health_response.py` (row 8), `scripts/mcp_servers/dispatch.py` (row 13), and the shell module (row 5). None of them hardcodes a code list other than the pinned tests.
- The pinned guards this Plan changes are `tests/shared/test_security_result_dto.py:80` and `tests/shared/test_mcp_health_contract.py:113`; both are plan rows (21, 20) and are updated by their own documents.
- `tests/shared/test_security_result_dto.py` keeps its baseline classification (`tools/test_taxonomy_baseline.txt`); this row adds no taxonomy marker, so `baseline-entry-classified` does not fire.

## Security considerations
- The closed set is the fail-closed mechanism: an unlisted code cannot be emitted, so a state is either named in the vocabulary or reported through an existing code.
- Codes carry no value, path, or username, which is the rule AC-5 states for every emitted field.

## Rollback considerations
N/A: revert the commit; the added constants have no consumer until plan rows 2 and 5 read them.

## Validation plan
- `uv run ruff check scripts/shared/security/result_dto.py`, `uv run mypy scripts/shared/security/result_dto.py`.
- `uv run pytest tests/shared/test_security_result_dto.py -q` (plan Validation plan).
- `uv run python tools/check_module_size.py`, `uv run bandit -r scripts/`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for this document.

## Completion criteria
- The set holds 40 members and every code in the table is a member.
- A constructed `SecurityCheckResult` with one of the new codes is accepted, and an unlisted code is still refused at `__post_init__` (AC-5).
- No existing constant or value changed, and the pinned count test reflects the table.

## Out of Scope
- Which state each code is emitted for (plan rows 2, 5, 6, 7, 13).
- The health-vocabulary membership decision (plan row 2) and the pinned-test updates (plan rows 20, 21).
- The version policy value (`UNK-01`) and the enforcement mechanism (`UNK-04`, `UNK-06`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261209-211406 | — | Names fixed by this document; the plan names codes only by state. Files: scripts/shared/security/result_dto.py. Step 3b correction: current pinned size is 38, so the additions bring the set to 48; stale line citations switched to symbol-only form; structure and stale checks clean. Constants added (10 codes) and added to SECURITY_REASON_CODES; 38 -> 48. |
| 2 | Add or update tests per Validation plan | Completed | — | — | Pinned count is plan row 21; this row writes no test. N/A: no test change needed; the pinned count is plan row 21. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261210-102917 | 20261210-102917 | Part of the closed-vocabulary unit, so validation runs with plan row 21. ; allowed red state (closed vocabulary unit): pinned count fails until procedure 21. Targeted run: 39 passed, 1 failed (assert 48 == 38). Validators: ruff format/check pass, mypy pass, bandit 0 Medium/0 High (2 pre-existing Low), check_module_size pass, run_validation_gates pass. End-of-batch full suite 2026-12-10: 18979 passed, 14 skipped, 4 failed; the 4 failures are the pre-existing stale-enumeration assertions in tests/tools/test_legacy_memory_surface_inventory.py, confirmed failing at the revision before this batch, so out of scope. diff-cover 93% over 225 changed lines, threshold 90 pass; scripts/shared/mcp_health_contract.py reports 14 uncovered guard branches, listed as a finding. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — | Enumeration is plan row 31. N/A: no documentation row matched this procedure's scope; the vocabulary enumeration is plan row 31. |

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
- **Source issue**: `issues/20261202-145119_shellmcp005_shell-firejail-health-readiness.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261207-111157_shellmcp005_shell-firejail-isolation-and-readiness.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261207-191709
- **Related target files**: `scripts/shared/security/result_dto.py`
