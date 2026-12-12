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
# Added 2026-12-08 by procedure 20261208-075108_30 (plan auditops003): the amendment of the
# four `audit.sqlite` cells of ADR-008's Recovery Policy Matrix takes the file to 66597 bytes,
# which no wording compression can bring under MAX_SIZE. Approved by the repository owner on
# 2026-12-08, per the owner-approved per-file exceptions rule of governance_04.
# Corrected 2026-12-11 by procedure 20261210-230250_02 (plan ci004): the recorded 66597 was
# already 1535 bytes below the file's size when it was written (the file measured 68132 at
# e31ce577a and still measures 68132), so the ceiling matched no historical size. Approved by
# the repository owner on 2026-12-11, per the owner-approved per-file exceptions rule of
# governance_04.
# Raised 2026-12-12 by procedure 20261212-202104_01/03 (plan adrdev001): the owner-approved
# rewrite of the SHARED-005 and SHARED-006 Known Deviations bullets takes the file to 68254
# bytes; the minimum wording carrying the approved statements measures 122 bytes above the
# previous 68132 ceiling, so compression cannot hold it. Approved by the repository owner on
# 2026-12-12, per the owner-approved per-file exceptions rule of governance_04.
SIZE_EXCEPTIONS: dict[str, int] = {
    "adr_02_05_008_db-seven-sqlite-store-separation.md": 68254,
}
