#!/usr/bin/env python3
"""tools/_docs_size_exceptions.py — Per-file docs size ceilings above `MAX_SIZE`.

Split fallout (2026-11-29, adrr002 execution): `tools/check_docs_structure.py` grew past
its recorded `tools/` module-size baseline, so the `SIZE_EXCEPTIONS` table moved here
following the `tools/_adr_matrix_core.py` precedent. `check_docs_structure.py` imports the
name unchanged, and so do `tests/tools/test_check_docs_structure.py` and
`tests/tools/test_generate_reference_table.py`.

Keyed by doc basename. Each ceiling equals the file's accepted size, so any further growth
fails; a new ceiling is recorded with a dated comment naming the procedure that accepted it.
`MAX_SIZE` (the default limit) stays in `tools/check_docs_structure.py`.
"""

# Per-file ceilings above MAX_SIZE, keyed by basename. Each ceiling equals the file's
# accepted size, so any further growth fails.
# Emptied 2026-12-03: `MAX_SIZE` was raised to 65536, above every previously accepted
# ceiling (the largest was 59859).
# Emptied 2026-12-24: ADR-008's Approval Record was condensed below MAX_SIZE.
SIZE_EXCEPTIONS: dict[str, int] = {}
