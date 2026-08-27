"""Application use cases for validating and registering manifest-only plugins."""

from __future__ import annotations

from typing import Any

from app.infrastructure.persistence.models.plugin import PluginPackageModel
from app.infrastructure.persistence.repositories.plugin_repository import PluginRepository
from app.infrastructure.plugins.manifest_validator import ManifestValidator


class PluginService:
    def __init__(self, repository: PluginRepository, validator: ManifestValidator) -> None:
        self.repository = repository
        self.validator = validator

    def validate(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self.validator.validate(payload)

    def list_plugins(self) -> list[dict[str, Any]]:
        return [self._to_dict(model) for model in self.repository.list_all()]

    def ensure_builtin_skills(self) -> None:
        """Register the safe read-only Skill shipped with the Local app."""
        if self.repository.get("local-resource-tools") is not None:
            return
        self.repository.save_manifest(
            {
                "id": "local-resource-tools",
                "name": "本地资源工具",
                "version": "1.0.0",
                "apiVersion": "local.plugin/v1",
                "entrypoint": "manifest-only",
                "tools": [
                    "search_local_resources",
                    "get_resource_metadata",
                    "read_resource",
                    "recognize_resource_text",
                ],
                "skills": [
                    {
                        "id": "resource-reader",
                        "name": "资源读取助手",
                        "description": "按需查找并读取已保存的本地资源。",
                        "tools": [
                            "search_local_resources",
                            "get_resource_metadata",
                            "read_resource",
                            "recognize_resource_text",
                        ],
                        "confirmation": "never",
                    }
                ],
                "permissions": {"resourceRead": True},
            },
            status="ENABLED",
        )

    def install_manifest(self, payload: dict[str, Any]) -> dict[str, Any]:
        manifest = self.validator.validate(payload)
        existing = self.repository.get(manifest["id"])
        if existing is not None and existing.version == manifest["version"]:
            raise ValueError("plugin with the same id and version is already installed")
        return self._to_dict(self.repository.save_manifest(manifest, status="DISABLED"))

    def set_status(self, plugin_id: str, enabled: bool) -> dict[str, Any] | None:
        model = self.repository.set_status(plugin_id, "ENABLED" if enabled else "DISABLED")
        return self._to_dict(model) if model else None

    def list_skills(self, plugin_id: str) -> list[dict[str, Any]] | None:
        if self.repository.get(plugin_id) is None:
            return None
        return [
            {
                "id": skill.skill_id,
                "name": skill.name,
                "description": skill.description,
                "inputSchema": skill.input_schema,
                "outputSchema": skill.output_schema,
                "tools": skill.tools,
                "confirmation": skill.confirmation,
                "enabled": skill.enabled,
            }
            for skill in self.repository.list_skills(plugin_id)
        ]

    def delete(self, plugin_id: str) -> bool:
        return self.repository.delete(plugin_id)

    @staticmethod
    def _to_dict(model: PluginPackageModel) -> dict[str, Any]:
        manifest = model.manifest or {}
        return {"id": model.id, "name": model.name, "version": model.version, "apiVersion": model.api_version, "entrypoint": model.entrypoint, "status": model.status, "skills": manifest.get("skills", []), "tools": manifest.get("tools", []), "permissions": manifest.get("permissions", {}), "configSchema": manifest.get("configSchema"), "errorMessage": model.error_message, "createdAt": model.created_at, "updatedAt": model.updated_at}
