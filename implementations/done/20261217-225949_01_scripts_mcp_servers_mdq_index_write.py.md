## Goal

Give `index_write.py` the package's single production doc_id derivation: add `doc_id_for_path` (new) beside `compute_source_content_hash()` and route this module's own derivation site (`:76`) through it (Plan `REQ-001` single-definition rule, `REQ-003` byte-identical emitted strings).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 1 (helper definition), 2 (rewire `:76`).

## Assumptions

- Anchors revalidated at HEAD `f78d452f5` after mcpsrvrev001/004/012/013 landed in the mdq package; the plan's Assumptions verification-corrections bullet records the drift (`hashlib` import `:20` -> `:18`, dependency line `:11` -> `:12`, `compute_source_content_hash` `:44-49` -> `:43-49`).
- Public (non-`_`) helper name per plan Assumptions Q4 / UNK-04: the helper crosses module lines, and the package avoids importing `_`-prefixed names across modules.
- Home stays `index_write.py` per plan Assumptions Q1 / UNK-01; a later move to `shared/mdq_schema.py` would be a pure file move the helper tests follow, not this row.
- REQ-001/AC-1 grep precision: the helper body necessarily spells `sha256(str(`, so the copy-removal grep is allowed exactly the definition line (recorded in the corrected plan text, same fix as UNK-05).

## Design decisions

- The helper mirrors the module's own `compute_source_content_hash()` precedent (`:43-49`, "the writer and the reader cannot drift apart" at `:46-47`): a hash *definition* shared by writer and reader, stated as such in its docstring (Plan `REQ-001`).
- The body reproduces today's exact expression `hashlib.sha256(str(path).encode()).hexdigest()` — no `resolve()`, `as_posix()`, or strip (Plan `REQ-003`, Implementation Intent bullet 4: `str(path)` stays the rule).

## Alternatives considered

- Home in `scripts/shared/mdq_schema.py` — rejected per plan Assumptions Q1 / UNK-01: `mdq_schema.py`'s docstring scopes it to "statement text and the identity value" (the DDL fingerprint) and the shared-is-leaf contract keeps mdq rules out of it.
- `_`-private helper — rejected per plan Assumptions Q4: all three helpers are imported across module boundaries.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_write.py`

### Procedure
1. (Plan step 1) Insert `doc_id_for_path` (new) at module level after `compute_source_content_hash` (return line `:49`), before `_estimate_token_count` (`:52`). No call site changes yet.
2. (Plan step 2) Replace `doc_id = hashlib.sha256(str(path).encode()).hexdigest()` at `:76` inside `write_document_chunks` with `doc_id = doc_id_for_path(path)`.

### Method
```python
def doc_id_for_path(path: Path) -> str:
    """Hash the path string as stored in `documents.doc_id` (REQ-001).

    Single definition of the doc_id rule (the sha256 of the stored path string):
    the writer, the postcondition reader, and the delete helper all derive from
    this function, so a rule change is a one-function edit. This is a hash
    definition, not a write.
    """
    return hashlib.sha256(str(path).encode()).hexdigest()
```

### Details

- Keep the `hashlib` import (`:18`): remaining uses at `:38`, `:49`, `:80`, `:107-108` are verified — this is the one mdq module where `hashlib` stays.
- Do not touch `normalized_path` (`:79`) or `path_mtime_fingerprint` (`:80`): separate values with separate roles (Plan Out-of-Scope).
- No import change in this file (the helper is module-internal); the `Dependency direction: index_write → models` line (`:12`) stays unchanged (Plan Implementation Intent bullet 3).
- No SQL text change: the INSERT statement block (`:85-96`) receives the same `doc_id` bind value from the call site.

## Compatibility considerations

- Emitted `doc_id` strings are byte-identical to today's values, so existing `documents`/`chunks` rows stay addressable (Plan REQ-003, Persisted schema check).
- `write_document_chunks` signature and transaction shape (never begins or commits, `:70-74` docstring) are unchanged (Plan REQ-004).

## Security considerations

N/A: pure string/hash helper; touches no connection, auth, or filesystem.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Behavior lock (before Phase 1, after Phase 1, after Phase 2 — identical results): `uv run pytest tests/mcp_servers/mdq/test_index_delete.py tests/mcp_servers/mdq/test_mdq_index_state_consistency.py tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py tests/mcp_servers/mdq/test_mdq_index_serialization.py tests/mcp_servers/mdq/test_mdq_foreign_keys.py` (Plan Tests run order).
- Copy-removal grep (after step 2): `rg -n "sha256\(str\(|sha256\(path_str" scripts/mcp_servers/mdq/index_write.py` shows exactly one match — the helper's own return line (AC-1 precision fix).
- Typing/lint: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (canonical CI invocation; covers the plan's `uv run mypy scripts` gate) and `uv run ruff check scripts`.
- Module-size gate: `uv run python tools/check_module_size.py` ALL OK (file grows by the helper only; current 5857 B).

## Completion criteria

- `doc_id_for_path` (new) exists with the exact-expression body and is the only doc_id derivation in the file; `:76` assigns from it.
- The five-file behavior-lock run passes with identical results before and after, and the characterization gate passes (helper pins run via procedures 06/07).
- Static gates clean: canonical mypy Success, ruff clean with no new suppression, module-size ALL OK.

## Out of Scope

- The 14-out-of-scope test-side `mtime:`/sha256 literal witnesses (Plan Out-of-Scope, Assumptions Q2) — including this file's own witnesses in `test_mdq_foreign_keys.py`.
- Canonicalizing paths or reconciling `doc_id` with `normalized_path` (`:79`) (Plan Out-of-Scope).
- `scripts/shared/mdq_schema.py` (shared-is-leaf contract, Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-231700 | 20261217-232100 | Plan steps 1-2 for this file Files: scripts/mcp_servers/mdq/index_write.py; 3b correction: helper docstring reworded to avoid the sha256(str( literal so the AC-1 grep shows exactly one match |
| 2 | Run the behavior-lock suite per Validation plan (no new tests in this document; helper pins are procedures 06/07) | Completed | 20261217-232100 | 20261217-232100 | no new tests in this document; five-file lock re-run 29 passed (identical to pre-change) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-232100 | 20261217-234538 | grep=1 (helper return line), ruff clean, mypy Success 721 files (docstring fix: skipped re-run, unaffected), size OK batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-001` (single production doc_id derivation), `REQ-003` (byte-identical rules), `REQ-004` (contracts unchanged)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `scripts/mcp_servers/mdq/index_write.py`
