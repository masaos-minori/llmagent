"""tests/rag/test_removed_rag_names.py

Guard tests for Plan piprev004 (drop-unused-rag-vocabulary, REQ-008): the names retired
by the Plan must not be reintroduced into the module that lost them. Each function
imports its module and asserts `not hasattr` per removed name, so a failure names the
module (the convention of `tests/agent/test_rag_get_cfg.py`'s `hasattr` guards).

Removed names by REQ:
- REQ-002 (`rag.models_result`): `ExpandedQuerySet`, `RagSearchRequest`, `RagSearchResult`,
  `PipelineExecutionResult`, `SearchDocsResult`
- REQ-003 (`rag.models_data`): `EmbeddingResponse`, `ChunkRecord`
- REQ-005 (`rag.types`, the module piprev013 deleted): `RagQuery`
- REQ-006 (`rag.enums`): `HitKind`, `SearchBackend`, `MqeStatus`
- REQ-007 (`rag.exceptions`): `EmbeddingSchemaError`, `SearchQueryError`, `UnknownMetadataError`

Dead-name sweep (Plan ragrev004): `rag.llm_prompts._REFINER_MAX_TOKENS` (constant and
`__all__` entry) and the unused `rag.stage.__all__` entries `SearchDiagnostics` and
`StageStatus`. The `rag.stage` guard reads `__all__`, not `hasattr`: the module still
imports both names for its own annotations.

Module-removal guards (Plan piprev013): `rag.maintenance`, `rag.mcp`, `rag.models_config`,
`rag.types`.
"""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.contract


def test_dead_result_dtos_not_reintroduced() -> None:
    """REQ-002: the five consumer-less result DTOs must not return to rag.models_result."""
    from rag import models_result

    for name in (
        "ExpandedQuerySet",
        "RagSearchRequest",
        "RagSearchResult",
        "PipelineExecutionResult",
        "SearchDocsResult",
    ):
        assert not hasattr(models_result, name), (
            f"{name} was re-introduced in rag.models_result"
        )


def test_dead_data_dtos_not_reintroduced() -> None:
    """REQ-003: the two consumer-less data DTOs must not return to rag.models_data."""
    from rag import models_data

    for name in ("EmbeddingResponse", "ChunkRecord"):
        assert not hasattr(models_data, name), (
            f"{name} was re-introduced in rag.models_data"
        )


def test_dead_pipeline_type_not_reintroduced() -> None:
    """REQ-005: the consumer-less pipeline type must not return; piprev013 deleted its module."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("rag.types")

    from rag import stage

    assert not hasattr(stage, "RagQuery"), "RagQuery was re-introduced in rag.stage"


def test_dead_enums_not_reintroduced() -> None:
    """REQ-006: the three consumer-less enums must not return to rag.enums."""
    from rag import enums

    for name in ("HitKind", "SearchBackend", "MqeStatus"):
        assert not hasattr(enums, name), f"{name} was re-introduced in rag.enums"


def test_dead_exception_classes_not_reintroduced() -> None:
    """REQ-007: the three never-raised exception classes must not return to rag.exceptions."""
    from rag import exceptions

    for name in ("EmbeddingSchemaError", "SearchQueryError", "UnknownMetadataError"):
        assert not hasattr(exceptions, name), (
            f"{name} was re-introduced in rag.exceptions"
        )


def test_pipeline_stage_name_renamed() -> None:
    """piprev010 REQ-006: the stage enum keeps exactly one member, REFINER."""
    from rag import enums

    assert not hasattr(enums, "PipelineStageName"), (
        "PipelineStageName was re-introduced in rag.enums"
    )
    assert set(enums.RefinerStageName.__members__) == {"REFINER"}, (
        "a deleted stage-name member was re-introduced in rag.enums"
    )
    assert enums.RefinerStageName.REFINER == "refiner", (
        "the rename changed the stored stage-name value"
    )


def test_rag_maintenance_module_removed() -> None:
    """piprev013 REQ-003: the statement-less `rag.maintenance` module must not return."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("rag.maintenance")


def test_rag_mcp_package_removed() -> None:
    """piprev013 REQ-003: the one-file `rag.mcp` package must not return."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("rag.mcp")


def test_rag_models_config_module_removed() -> None:
    """piprev013 REQ-004: the moved config module must not return as a wrapper."""
    import importlib

    with pytest.raises(ModuleNotFoundError):
        importlib.import_module("rag.models_config")


def test_retired_refiner_max_tokens_not_reintroduced() -> None:
    """The refiner token budget is the config key `refiner_max_tokens`, not a module constant."""
    from rag import llm_prompts

    assert not hasattr(llm_prompts, "_REFINER_MAX_TOKENS"), (
        "_REFINER_MAX_TOKENS was re-introduced in rag.llm_prompts"
    )
    assert "_REFINER_MAX_TOKENS" not in llm_prompts.__all__


def test_stage_all_excludes_unused_reexports() -> None:
    """rag.stage keeps both names bound for its own use, so the guard reads __all__."""
    from rag import stage

    for name in ("SearchDiagnostics", "StageStatus"):
        assert name not in stage.__all__, f"{name} was re-exported from rag.stage"
