"""The staged module set must carry the non-Python files its modules read.

REQ-005: data-file coverage survives the onefile retirement; the package-data
copy step replaces the removed scripts' `--include-data-files` pins.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

_REPO_ROOT = Path(__file__).resolve().parents[2]


def test_build_modules_copies_package_data_into_the_stage() -> None:
    """eventbus.db_conn and db_tools read schema.sql next to their own module."""
    text = (_REPO_ROOT / "deploy" / "build_modules.sh").read_text(encoding="utf-8")

    assert 'for pkg in "${PACKAGES[@]}"' in text
    assert "find \"${SOURCE_ROOT}/scripts/${pkg}\" -type f ! -name '*.py'" in text
    assert 'cp "${data}" "${STAGE_DIR}/${rel}"' in text
