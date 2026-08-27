from __future__ import annotations

import asyncio
from typing import Any

from app.agents.toolkit_factory import ToolkitFactory


class StubResolver:
    def __init__(self, names: set[str]) -> None:
        self.names = names
        self.received: list[str] = []

    def resolve_tool_names(self, skill_refs: list[str]) -> set[str]:
        self.received = skill_refs
        return self.names


def _tool_names(toolkit: Any) -> set[str]:
    schemas = asyncio.run(toolkit.get_tool_schemas())
    return {schema["function"]["name"] for schema in schemas}


def test_default_toolkit_keeps_search_delegation_controlled() -> None:
    factory = ToolkitFactory(object(), object(), object())

    toolkit = factory.create("model-1", web_search_enabled=True)

    assert _tool_names(toolkit) == {
        "search_local_resources",
        "get_resource_metadata",
        "read_resource",
        "recognize_resource_text",
        "delegate_web_search",
    }


def test_skill_allow_list_can_select_direct_web_search() -> None:
    resolver = StubResolver({"web_search"})
    factory = ToolkitFactory(object(), object(), object(), resolver)  # type: ignore[arg-type]

    toolkit = factory.create(
        "model-1",
        web_search_enabled=True,
        skill_ids=["builtin:web-search"],
    )

    assert _tool_names(toolkit) == {"web_search"}
    assert resolver.received == ["builtin:web-search"]


def test_skill_cannot_select_network_tool_when_search_is_disabled() -> None:
    resolver = StubResolver({"web_search"})
    factory = ToolkitFactory(object(), object(), object(), resolver)  # type: ignore[arg-type]

    try:
        factory.create("model-1", skill_ids=["builtin:web-search"])
    except ValueError as error:
        assert "未注册工具" in str(error)
    else:
        raise AssertionError("expected disabled network tool to be rejected")
