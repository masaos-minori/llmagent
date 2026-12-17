## Goal

Give `index_state.py` the whole `mtime:` state-key rule as one constant plus a construct/parse pair — `MCP_STATE_KEY_PREFIX` (new), `index_state_key_for_path` (new), `path_from_index_state_key` (new) — and rewrite `is_stale_index_key` (`:31-41`) to use the parse (Plan `REQ-002` rule lives only here, `REQ-003` byte-identical semantics).

## Scope
**Release unit**: two helpers + seven call sites + two tests

- Plan steps cited: 1 (helper definitions and rewrite). Call sites are procedures 03/04/05.

## Assumptions

- The module keeps its runtime purity: "owns only the read side ... and writes nothing" (`:9-10`) and "Dependency direction: index_state → none at runtime" (`:12`) — the helpers are pure string functions and add no mdq or runtime import (Plan REQ-004; verified `:12`).
- `MCP_STATE_KEY_PREFIX` (new) is a plain module constant (public name per plan Assumptions Q4); the string-prefix convention stays a convention (plan Assumptions Q3 / UNK-03 — no other `index_state` key writer exists in `scripts/`).
- `is_stale_index_key`'s docstring sentence at `:36` ("Keys that are not `mtime:` entries ...") stays as-is; the equivalence argument moves into the parse pair plus procedures 06/07's pinning tests.

## Design decisions

- `path_from_index_state_key` (new) returns `None` for non-prefixed keys and slices with `len(MCP_STATE_KEY_PREFIX)`, reproducing today's `[6:]` semantics including prefix-collision behavior (`mtime:<path>.bak`, `mtime:aXb.md` case sensitivity — locked at `test_index_delete.py:199-200,217,236`) without the duplicated prefix length (Plan REQ-003, Problem bullet 3).
- `is_stale_index_key` returns `False` when the parse returns `None`, keeping its predicate byte-equivalent (Plan In-Scope bullet 2).

## Alternatives considered

- Typed key family / keyed-record redesign — rejected per plan Assumptions Q3 / UNK-03: a data decision, out of scope; the constant makes any future redesign a one-line grep.
- Keeping `startswith("mtime:")` in `is_stale_index_key` while adding the helpers — rejected: REQ-002 forbids the literal outside the constant line, and the double parse is the drift the plan removes.

## Implementation
### Target file
`scripts/mcp_servers/mdq/index_state.py`

### Procedure
1. Insert the constant and the two helpers between `load_index_state` (ends `:28`) and `is_stale_index_key` (def `:31`), per the plan step 1 wording "before `is_stale_index_key`".
2. Rewrite `is_stale_index_key`'s body (`:38-41`) to call the parse and return `False` for `None`; keep the signature and the `:34-36` docstring.

### Method
```python
MCP_STATE_KEY_PREFIX: str = "mtime:"


def index_state_key_for_path(path: Path) -> str:
    """Build the canonical `index_state` key for one path (a key definition, not a write)."""
    return f"{MCP_STATE_KEY_PREFIX}{path}"


def path_from_index_state_key(key: str) -> str | None:
    """Return the path a canonical key encodes, or None when the key is not a file record."""
    if not key.startswith(MCP_STATE_KEY_PREFIX):
        return None
    return key[len(MCP_STATE_KEY_PREFIX):]
```

```python
def is_stale_index_key(
    path_str_key: str, current_md_files: set[str], dir_path: Path
) -> bool:
    """True when an index_state mtime key names a file under dir_path that is gone.

    Keys that are not `mtime:` entries are not file records and never match.
    """
    file_path = path_from_index_state_key(path_str_key)
    if file_path is None:
        return False
    return file_path not in current_md_files and dir_path in Path(file_path).parents
```

### Details

- `f"{MCP_STATE_KEY_PREFIX}{path}"` is byte-identical to today's `f"mtime:{path}"` (`index_decision.py:183`) and `f"mtime:{str(path)}"` (`index_decision.py:186`, `test_mdq_index_state_consistency.py:54`): f-string interpolation of a `Path` equals `str(path)` (Plan Problem bullet 1).
- After the rewrite the file contains no `f"mtime:` construction and no `[6:]` slice; the double-quoted `"mtime:"` string appears exactly once in `scripts/mcp_servers/mdq` (the constant line — Plan REQ-002).
- `Path` import (`:19`) is already present and stays used by `is_stale_index_key`.

## Compatibility considerations

- Emitted keys are byte-identical, so existing `index_state` rows stay addressable (Plan Persisted schema check); `is_stale_index_key`'s callers (`index_counters.py` flow into `indexer.py`) are untouched by this document.

## Security considerations

N/A: pure string helpers; no connection, auth, or filesystem access (Plan REQ-004 "writes nothing").

## Rollback considerations

N/A: revert the commit (single-commit release unit).

## Validation plan

- Behavior lock (before and after, identical results): the five-file run from procedure 01's Validation plan, plus the stale-flow consumers `uv run pytest tests/mcp_servers/mdq -k "incremental or refresh or stale or state" -q` (150 collected at execution HEAD).
- Grep gates (after step 2): `rg -n "f\"mtime:" scripts/mcp_servers/mdq/index_state.py` empty; `rg -n "\[6:" scripts/mcp_servers/mdq/index_state.py` empty; `rg -n "\"mtime:\"" scripts/mcp_servers/mdq` shows exactly one line (the constant) — AC-1.
- Typing/lint: `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` and `uv run ruff check scripts`.

## Completion criteria

- The trio exists and `is_stale_index_key` derives its parse from `path_from_index_state_key` (new); no `mtime:` construction or `[6:]` arithmetic remains in the module.
- Behavior-lock and stale-consumer runs pass with identical results before and after (the predicate equivalence is test-checked, not review-checked).
- Static gates clean.

## Out of Scope

- The test-side `mtime:` literals (witnesses, Plan Assumptions Q2 / UNK-02).
- Prefix-convention redesign or keyed-record migration (Plan Assumptions Q3 / UNK-03).
- Call-site rewiring (`index_delete.py`, `indexer.py`, `index_decision.py`) — procedures 03/04/05.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261217-232300 | 20261217-232400 | Plan step 1 for this file Files: scripts/mcp_servers/mdq/index_state.py |
| 2 | Run the behavior-lock and stale-consumer suites per Validation plan (no new tests in this document; pins are procedures 06/07) | Completed | 20261217-232400 | 20261217-232400 | no new tests in this document; five-file lock 29 passed, -k consumers 150 passed (identical to pre-change) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261217-232400 | 20261217-234538 | grep gates: index_state clean, remaining mtime literals belong to procedures 03-05; ruff clean, mypy Success 721 files, module-size gate covered by batch run batch gates: run_validation_gates.py --full all Pass |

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
- **Requirement ID**: `REQ-002` (state-key rule confined to index_state.py), `REQ-003` (byte-identical rules), `REQ-004` (contracts unchanged)
- **Source issue**: `issues/20261214-174014_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261217-090049_mcpsrvrev014_unify-mdq-identity-rules.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261217-225949
- **Related target files**: `scripts/mcp_servers/mdq/index_state.py`
