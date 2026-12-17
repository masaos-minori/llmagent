## Goal

Route `indexer.py`'s postcondition doc_id copy (`:119`) and stale-delete key parse (`:343`) through the sibling procedures' helpers, delete the orphaned `import hashlib` (`:18`), and extend the `Dependency direction:` line (`:11-12`) with the helper edges (Plan `REQ-001`, `REQ-002`, `REQ-005`, `REQ-006`).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 2 (rewire with the documented `None`-guard, import deletion, dependency line).

## Assumptions

- `doc_id_for_path` (procedure 01) and `path_from_index_state_key` (procedure 02) exist when this document executes; they are resolved from earlier-`seq` siblings.
- The `None` branch of `path_from_index_state_key` is unreachable in this flow by construction: `plan_stale_keys` (imported from `index_counters`, `:28-36`) filters through `is_stale_index_key`, which itself parses through the same prefix rule (Plan Reference Files `index_counters.py` row; Plan Design decision 3).
- Dependency-line anchors `:11-12` were revalidated at HEAD `f78d452f5` (plan correction `:10-11` -> `:11-12`); anchors are re-derived by token from the execution-time file state.

## Design decisions

- The `None`-guard is `continue`-only with a comment stating its unreachability — the documented pattern this repo already uses for unreachable-`None` narrowing (mcpsrvrev010 `health_response.py` precedent, Plan Design decision 3); it satisfies mypy without a new suppression and cannot change today's counts because it never fires.
- `doc_id_for_path(decision.path)` at `:119` now derives from the same function `write_document_chunks` uses (procedure 01 step 2), turning the "two lines must agree by coincidence of transcription" postcondition pair (Plan Problem bullet 2) into call-boundary-checked equality.

## Alternatives considered

- `assert path is not None` narrowing — rejected: an assert that documents an unreachable branch is weaker documentation than the plan-specified guard and would read as a runtime precondition; the plan spells `continue`.
- Leaving `path_str_key[6:]` and typing the helper to always return `str` — rejected: REQ-002 forbids the `[6:]` slice outright, and the `None` return is required by the `"other:key" is None` contract pinned in procedure 07.

## Implementation
### Target file
`scripts/mcp_servers/mdq/indexer.py`

### Procedure
1. Delete `import hashlib` (`:18`).
2. Extend `from mcp_servers.mdq.index_state import load_index_state` (`:48`) to also import `path_from_index_state_key`; extend `from mcp_servers.mdq.index_write import write_document_chunks` (`:49`) to also import `doc_id_for_path` (alphabetical within each block, ruff `I`).
3. Replace `:119` with `doc_id = doc_id_for_path(decision.path)`.
4. Rewrite the `_delete_stale_entries` loop body (`:341-345`) to parse through the helper with the `None`-guard (Method block below).
5. Replace the dependency lines `:11-12` keeping the module list but naming the helper edges: `index_state (path_from_index_state_key)` and `index_write (doc_id_for_path)` (Plan Implementation Intent bullet 3).

### Method
```python
        for path_str_key in plan_stale_keys(current_state, current_md_files, dir_path):
            file_path = path_from_index_state_key(path_str_key)
            if file_path is None:
                # Unreachable: plan_stale_keys only yields keys that passed is_stale_index_key's prefix guard.
                continue
            delete_file_from_index(service, conn, Path(file_path))
            conn.commit()
            tally.deleted += 1
```

Dependency lines become:

```python
Dependency direction: indexer → index_decision, index_counters, index_delete, index_scan,
index_state (path_from_index_state_key), index_write (doc_id_for_path), models, parser's caller contracts only
```

### Details

- `import hashlib`'s sole use is `:119` (verified `rg -n "hashlib|sha256" indexer.py` at HEAD: import `:18`, use `:119` only) — after step 3 it is orphaned; deletion is required by REQ-006 (ruff F401 confirms).
- The commit-each-file behavior (`conn.commit()` at `:344`) and the tally semantics (`tally.deleted += 1`, `:345`) are unchanged; the docstring sentence "commits each file's delete" at `:337` stays accurate.
- The `doc_id` from `:119` feeds `_postconditions_ok` at `:134` (def `:77-105`); the write-side helper call (procedure 01) guarantees the postcondition counts agree by shared definition (Plan REQ-003).
- The `# noqa: BLE001` justification comment at `:346` is existing code — do not touch it.

## Compatibility considerations

- No behavior change: same keys deleted, same commit points, same tally counts (Plan REQ-008); `_postconditions_ok`, rollback/write_failure block (`:134-138`), and all SQL text are untouched (Plan REQ-004).

## Security considerations

N/A: no auth/path-validation change; the guard only narrows a type.

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Behavior lock (before and after, identical results): `uv run pytest tests/mcp_servers/mdq/test_mdq_transaction_atomicity.py -q` (postcondition coverage), `uv run pytest tests/mcp_servers/mdq -k "incremental or refresh or stale or state" -q` (150), and the five-file run from procedure 01's Validation plan.
- Grep gates: `rg -n "hashlib|sha256" scripts/mcp_servers/mdq/indexer.py` empty; `rg -n "\[6:" scripts/mcp_servers/mdq/indexer.py` empty; AC-2: `rg -n "doc_id_for_path|path_from_index_state_key" scripts/mcp_servers/mdq/indexer.py` shows the two imports, the `:119` call, and the `:343`-region parse.
- Static: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` (the guard satisfies narrowing — no new `# type: ignore`), `uv run ruff check scripts`, `PYTHONPATH=scripts uv run lint-imports` (10 kept / 0 broken), `uv run python tools/check_module_size.py` ALL OK (21241 B today, far under 32768 B).

## Completion criteria

- `indexer.py` contains no `hashlib`/`sha256` reference and no `[6:]` slice; both call sites derive from the helpers; the `None`-guard comment states the unreachability; the dependency lines name the helper edges.
- Atomicity, stale-flow, and behavior-lock runs pass unchanged; mypy/ruff/lint-imports/size gates clean.

## Out of Scope

- The `_delete_stale_entries` per-file commit design and tally semantics (unchanged, Plan Out-of-Scope "postcondition counts").
- Changing `plan_stale_keys` or `index_counters.py` (Reference file only, not a target).
- Test-side literals (Plan Assumptions Q2).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-232900 | 20261217-233200 | Plan step 2 for this file Files: scripts/mcp_servers/mdq/indexer.py; 3b correction: existing '# File was deleted' comment kept, guard comment wrapped to 88 cols |
| 2 | Run the atomicity/stale-flow/behavior-lock suites per Validation plan (no new tests in this document) | Completed | 20261217-233200 | 20261217-233200 | no new tests in this document; atomicity 4 passed, five-file lock 29 passed, -k 150 passed (identical) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-233200 | 20261217-234538 | grep hashlib/sha256/[6: empty; helper grep 5 hits; ruff clean; mypy Success 721 (no new ignore); lint-imports 10 kept; size OK batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-001` (single doc_id derivation), `REQ-002` (state-key rule), `REQ-005` (dependency lines), `REQ-006` (orphaned import removal)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `scripts/mcp_servers/mdq/indexer.py`
