"""tests/db/test_db_public_api.py

The db package loads no submodule by itself:
- importing one submodule does not load unrelated ones
- `from db import <submodule>` keeps working
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

_SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _run_in_fresh_interpreter(code: str) -> None:
    subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        env={**os.environ, "PYTHONPATH": str(_SCRIPTS_DIR)},
    )


def test_importing_a_submodule_does_not_load_unrelated_ones() -> None:
    _run_in_fresh_interpreter(
        "import sys, db.helper\nassert 'db.recovery' not in sys.modules"
    )


def test_submodules_are_importable_from_the_package() -> None:
    _run_in_fresh_interpreter("from db import create_schema")
