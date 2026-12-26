"""
tests/mcp_servers/test_catalog_capability_agreement.py
Catalog-and-server capability agreement: every `[server.*]` entry of
`config/tool_catalog.toml` names a capability that the owning server module publishes, or is
recorded in an explicit legacy-body exemption map (REQ-003, REQ-005, AC-4).

The evidence is the source text parsed with the standard-library `ast` module, never executed:
a publisher must carry a `make_health_response` call with its capability kwarg and the catalog
name as a string constant; an exempted server must carry neither the kwarg nor the name, so its
body stays legacy and the Agent reads its `ready` flag through the contract's legacy rule.
Classification is exhaustive: a new or renamed catalog entry fails until it is put into one of
the two maps with a reason.

Source issue: issues/20261220-094043_mcpready001_shell-readiness-capability-proof.md.
"""

from __future__ import annotations

import ast
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.contract

REPO_ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = REPO_ROOT / "config" / "tool_catalog.toml"

# The catalog keys whose server publishes its catalog capability on the `/health` body.
# Value: (health-handler module, the `make_health_response` kwarg that carries the block).
PUBLISHERS: dict[str, tuple[str, str]] = {
    "shell": ("scripts/mcp_servers/shell/shell_server.py", "declared_capabilities"),
    "mdq": ("scripts/mcp_servers/mdq/health_check.py", "capabilities"),
    "github": ("scripts/mcp_servers/github/github_server.py", "capabilities"),
}

# The catalog keys whose handler writes a legacy body (no capability block), so the Agent's
# proof falls back to the body's `ready` flag (the contract's legacy rule). Each reason is the
# recorded justification for the exemption; publishing is the Issue's Out-of-Scope.
EXEMPTIONS: dict[str, tuple[str, str]] = {
    "file_read": (
        "scripts/mcp_servers/file/common.py",
        "the shared file-server handler writes no capability block; readiness is the ready flag",
    ),
    "file_write": (
        "scripts/mcp_servers/file/common.py",
        "the shared file-server handler writes no capability block; readiness is the ready flag",
    ),
    "file_delete": (
        "scripts/mcp_servers/file/common.py",
        "the shared file-server handler writes no capability block; readiness is the ready flag",
    ),
    "rag_pipeline": (
        "scripts/mcp_servers/rag_pipeline/rag_pipeline_server.py",
        "the handler writes a legacy body; readiness is the ready flag from its probes",
    ),
    "cicd": (
        "scripts/mcp_servers/cicd/cicd_server.py",
        "the handler writes a legacy body; readiness is the ready flag from its probes",
    ),
    "git": (
        "scripts/mcp_servers/git/git_server.py",
        "the handler writes a legacy body; readiness is the ready flag from its probes",
    ),
    "web_search": (
        "scripts/mcp_servers/web_search/web_search_server.py",
        "the handler writes a legacy body; readiness is the ready flag from its probes",
    ),
}

# The kwargs that put a capability block (or its prerequisite source) on the body.
_CAPABILITY_KWARGS = frozenset(
    {"capabilities", "declared_capabilities", "prerequisites"}
)


def _server_entries() -> dict[str, dict[str, object]]:
    with CATALOG_PATH.open("rb") as handle:
        catalog = tomllib.load(handle)
    return dict(catalog["server"])


def _parse(module_path: str) -> ast.Module:
    """Parse one repository-relative module without executing it."""
    source = (REPO_ROOT / module_path).read_text(encoding="utf-8")
    return ast.parse(source, filename=module_path)


def _health_calls(tree: ast.Module) -> list[ast.Call]:
    """Every `make_health_response` call node in the module."""
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "make_health_response"
    ]


def _string_constants(tree: ast.Module) -> set[str]:
    return {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }


class TestCatalogClassification:
    def test_every_catalog_key_is_classified_exactly_once(self) -> None:
        """A new or renamed `[server.*]` entry fails until classified as publisher or exempted."""
        keys = set(_server_entries())
        classified = set(PUBLISHERS) | set(EXEMPTIONS)

        assert keys == classified
        assert set(PUBLISHERS) & set(EXEMPTIONS) == set()

    def test_each_entrys_required_capability_is_in_its_capabilities_list(self) -> None:
        """The catalog cannot name a required capability it does not itself list."""
        for key, entry in _server_entries().items():
            capabilities = entry["capabilities"]
            required = entry["required_capability"]
            assert isinstance(capabilities, list)
            assert isinstance(required, str)
            assert required in capabilities, key


class TestPublishers:
    @pytest.mark.parametrize("key", sorted(PUBLISHERS))
    def test_publisher_passes_its_capability_kwarg_and_names_the_capability(
        self, key: str
    ) -> None:
        """The pairing evidence: the kwarg on the call and the name as a string constant."""
        module_path, kwarg = PUBLISHERS[key]
        entry = _server_entries()[key]
        required = str(entry["required_capability"])
        tree = _parse(module_path)

        calls = _health_calls(tree)
        assert calls, f"{key}: {module_path} writes no make_health_response call"
        kwargs = {kw.arg for call in calls for kw in call.keywords}
        assert kwarg in kwargs, (
            f"{key}: {module_path} calls make_health_response without {kwarg}="
        )
        assert required in _string_constants(tree), (
            f"{key}: {module_path} does not carry the catalog capability {required!r} "
            "as a string constant"
        )

    def test_shell_passes_its_module_constant_not_an_inline_literal(self) -> None:
        """Renaming tripwire (AC-4): deleting the `SHELL_CAPABILITY` use fails this case."""
        tree = _parse(PUBLISHERS["shell"][0])
        call = _health_calls(tree)[0]
        declared = next(kw for kw in call.keywords if kw.arg == "declared_capabilities")
        # The shipped argument is `(SHELL_CAPABILITY,)`: a tuple whose single element is a
        # Name node, not a literal, so the constant and the handler stay one pairing.
        assert isinstance(declared.value, ast.Tuple)
        element = declared.value.elts[0]
        assert isinstance(element, ast.Name)
        assert element.id == "SHELL_CAPABILITY"
        constants = {
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name) and target.id == "SHELL_CAPABILITY"
                for target in node.targets
            )
        }
        assert constants, (
            "shell_server.py no longer assigns SHELL_CAPABILITY at module level"
        )
        value = next(iter(constants)).value
        assert isinstance(value, ast.Constant)
        assert value.value == "shell.execution"


class TestExemptions:
    @pytest.mark.parametrize("key", sorted(EXEMPTIONS))
    def test_exempted_handler_carries_no_capability_block_or_capability_name(
        self, key: str
    ) -> None:
        """The exemption stays legacy: no capability kwarg on the body and no name constant."""
        module_path, reason = EXEMPTIONS[key]
        assert reason, f"{key}: the exemption map must record a reason"
        entry = _server_entries()[key]
        required = str(entry["required_capability"])
        tree = _parse(module_path)

        calls = _health_calls(tree)
        assert calls, f"{key}: {module_path} writes no make_health_response call"
        for call in calls:
            kwargs = {kw.arg for kw in call.keywords if kw.arg is not None}
            overlap = kwargs & _CAPABILITY_KWARGS
            assert overlap == set(), (
                f"{key}: {module_path} passes {sorted(overlap)} on make_health_response, "
                "so its body is no longer the legacy body the exemption records"
            )
        assert required not in _string_constants(tree), (
            f"{key}: {module_path} carries the catalog capability {required!r} as a "
            "string constant while the exemption map records a legacy body"
        )
