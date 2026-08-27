"""Resolve enabled manifest-only Skills into an application tool allow-list."""

from __future__ import annotations

from typing import ClassVar

from app.application.plugin_service import PluginService


class SkillResolver:
    TOOL_PERMISSIONS: ClassVar[dict[str, str]] = {
        "search_local_resources": "resourceRead",
        "get_resource_metadata": "resourceRead",
        "read_resource": "resourceRead",
        "recognize_resource_text": "resourceRead",
        "web_search": "network",
        "delegate_web_search": "network",
    }

    def __init__(self, plugins: PluginService) -> None:
        self._plugins = plugins

    def resolve_tool_names(self, skill_refs: list[str]) -> set[str]:
        """Return tool IDs for refs formatted as ``plugin-id:skill-id``."""
        if not skill_refs:
            return set()
        requested = set(skill_refs)
        resolved: set[str] = set()
        for plugin in self._plugins.list_plugins():
            if plugin["status"] != "ENABLED":
                continue
            plugin_id = str(plugin["id"])
            for skill in plugin.get("skills", []):
                ref = f"{plugin_id}:{skill.get('id', '')}"
                if ref in requested and skill.get("enabled", True):
                    for raw_tool in skill.get("tools", []):
                        tool = str(raw_tool)
                        required_permission = self.TOOL_PERMISSIONS.get(tool)
                        if required_permission and not self._permission_enabled(
                            plugin.get("permissions", {}), required_permission
                        ):
                            raise ValueError(
                                f"Skill 未获得工具 {tool} 所需权限: {required_permission}"
                            )
                        resolved.add(tool)
        missing = requested - {
            f"{plugin['id']}:{skill.get('id', '')}"
            for plugin in self._plugins.list_plugins()
            if plugin["status"] == "ENABLED"
            for skill in plugin.get("skills", [])
            if skill.get("enabled", True)
        }
        if missing:
            raise ValueError(f"Skill 未启用或不存在: {sorted(missing)}")
        return resolved

    @staticmethod
    def _permission_enabled(permissions: dict[str, object], name: str) -> bool:
        value = permissions.get(name)
        if isinstance(value, list):
            return bool(value)
        return bool(value)
