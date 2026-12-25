## Goal
- `_atomic_write` never writes through a pre-existing entry, so a planted symlink cannot redirect a write outside `allowed_dirs`.

## Priority
Medium

## Scope
- **In-Scope**: Temp-file creation in `_atomic_write`, tests, doc.
- **Out-of-Scope**: `move_file`; preserving a target's mode; parent-directory swap races.
- **Dependencies**: N/A: none

## Background
`_resolve_safe` checks the target path; the temp path is never resolved or checked. `_atomic_write` is the single writer for `write_file` and `edit_file`.

## Problem
Reproduced on 20261225: with `<root>/.tmp_a.txt` a symlink to a file outside the root, `_atomic_write(<root>/a.txt, ...)` overwrote the outside file and left `<root>/a.txt` as a symlink. Such a link can arrive through a checked-out repository or a shell command. Two writes to the same file also share the temp name.

## Reason for Change
The write escapes `allowed_dirs`, the file-write server's main boundary.

## Implementation Intent
Create a randomly named temp file with `O_CREAT|O_EXCL` and write through its descriptor, then replace.

## Requirements
- `REQ-001`: The temp file is created exclusively under a random name.
- `REQ-002`: The resulting mode, size, exception mapping and atomic replace are unchanged.
- `REQ-003`: No temp file remains after success or failure.

## Implementation Target Files
**Freeze status**: Frozen
**Task path**: A
**Implementation route**: direct

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/mcp_servers/file/write_service.py` | Modify `_atomic_write` temp creation. | The predictable name follows a symlink. | REQ-001 / AC-1 | `write_service.py` `_atomic_write` uses `.tmp_{target.name}` (checked in Step 3) | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Verified |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify: add symlink, mode and cleanup tests. | No symlink test exists. | REQ-002 / AC-2 | `tests/mcp_servers/file/test_file_write_mcp_service.py` is the writer test module (checked in Step 3) | itself | Verified |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify the postcondition wording. | It names `.tmp_<name>`. | REQ-001 / AC-1 | `mcp_04_02_file-write-file-delete-shell.md` Postcondition verification bullet (checked in Step 3) | none | Verified |

### Direct route details
- `scripts/mcp_servers/file/write_service.py`: location: `WriteFileService._atomic_write`; method: open `.tmp_` plus 32 random hex digits with `os.O_WRONLY|O_CREAT|O_EXCL` and mode 0o666 (the umask applies), write via `os.fdopen`, unlink on any failure; validation: uv run pytest tests/mcp_servers/file -q
- `tests/mcp_servers/file/test_file_write_mcp_service.py`: location: new tests; method: planted symlink, mode equals a plainly created file, no leftover after a failed replace; validation: uv run pytest tests/mcp_servers/file -q
- `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`: location: Postcondition verification bullet; method: describe the random exclusive temp file; validation: uv run python tools/run_validation_gates.py --base HEAD

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/mcp_servers/file/common.py` | `_resolve_safe` checks the target only | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A planted `.tmp_<name>` symlink leaves the outside file unchanged.
- `AC-2` (`REQ-002`): The new file mode equals `0o666 & ~umask`.
- `AC-3` (`REQ-003`): No temp file remains after success or a failed replace.

## Tests
- Symlink regression, mode, and failed-replace tests (REQ-001, REQ-002, REQ-003).

## Documentation Impact
`docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (REQ-001).

## Assumptions
- `O_EXCL` refuses any existing entry, symlinks included (POSIX).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | None | N/A | N/A: none open | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/mcp_servers/file/write_service.py` | Modify | Low | N/A | N/A | None |
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Modify | Low | N/A | N/A | None |
| `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | Modify | Low | N/A | N/A | None |

## Design
- `os.open` with mode 0o666 instead of `mkstemp` (0600): the kernel applies the umask and default ACLs, so no `os.umask` call is needed.

## Implementation steps
1. **Phase 1: Tests and fix**
   - [ ] Add the failing tests to `tests/mcp_servers/file/test_file_write_mcp_service.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Update `scripts/mcp_servers/file/write_service.py` (REQ-001, REQ-002, REQ-003).
   - [ ] Update `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` (REQ-001).
   - [ ] Run the validation gates.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/mcp_servers/file/test_file_write_mcp_service.py` | Unit | `uv run pytest tests/mcp_servers/file -q` | Pass | N/A: baseline not run at plan time |

## Risks
- **Risk**: A crash leaves a randomly named temp file rather than a reusable one. → **Mitigation**: Same class of leftover as today; normal failures unlink it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Tests and fix | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261225-210914_atomtmp001_use-an-exclusive-random.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-212126
- **Evidence revision**: a24402ff86df8229bf0fcb6d113a9ca19a8f6256
- **Related target files**: `scripts/mcp_servers/file/write_service.py`, `tests/mcp_servers/file/test_file_write_mcp_service.py`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/mcp_servers/file/write_service.py` | 1 | AC-1 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/mcp_servers/file/test_file_write_mcp_service.py` | 1 | AC-2 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md` | 1 | AC-1 | N/A: documentation | Confirmed by repository evidence |
| REQ-003 | Required Changes | N/A: verification only, no file row | — | AC-3 | `tests/mcp_servers/file/test_file_write_mcp_service.py` | Confirmed by repository evidence |
