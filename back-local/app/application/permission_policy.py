"""Permission evaluation for manifest-only Skills before a chat run starts."""

from __future__ import annotations

from typing import Any, ClassVar

from app.application.plugin_service import PluginService


class PermissionPolicy:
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

    def evaluate(self, skill_refs: list[str]) -> list[dict[str, Any]]:
        """Validate enabled Skill refs and return their effective permissions."""
        if not skill_refs:
            return []
        requested = set(skill_refs)
        evaluations: list[dict[str, Any]] = []
        seen: set[str] = set()
        for plugin in self._plugins.list_plugins():
            if plugin["status"] != "ENABLED":
                continue
            plugin_id = str(plugin["id"])
            permissions = plugin.get("permissions", {})
            for skill in plugin.get("skills", []):
                ref = f"{plugin_id}:{skill.get('id', '')}"
                if ref not in requested or not skill.get("enabled", True):
                    continue
                seen.add(ref)
                tools = [str(tool) for tool in skill.get("tools", [])]
                required = sorted(
                    {
                        permission
                        for tool in tools
                        if (permission := self.TOOL_PERMISSIONS.get(tool)) is not None
                    }
                )
                missing = [
                    permission
                    for permission in required
                    if not self._enabled(permissions.get(permission))
                ]
                if missing:
                    raise ValueError(
                        f"Skill 未获得工具权限: {ref} -> {', '.join(missing)}"
                    )
                evaluations.append(
                    {
                        "pluginId": plugin_id,
                        "skillId": str(skill.get("id", "")),
                        "ref": ref,
                        "tools": tools,
                        "permissions": required,
                        "confirmation": skill.get("confirmation", "never"),
                        "confirmationRequired": skill.get("confirmation", "never") != "never"
                        or any(self._enabled(permissions.get(name)) for name in ("network", "resourceWrite", "localFileWrite", "modelCall")),
                    }
                )
        missing_refs = requested - seen
        if missing_refs:
            raise ValueError(f"Skill 未启用或不存在: {sorted(missing_refs)}")
        return evaluations

    @staticmethod
    def _enabled(value: object) -> bool:
        if isinstance(value, list):
            return bool(value)
        return bool(value)
