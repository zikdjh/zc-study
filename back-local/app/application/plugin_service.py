"""Application use cases for validating and registering manifest-only plugins."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.infrastructure.persistence.models.plugin import PluginPackageModel
from app.infrastructure.persistence.repositories.plugin_repository import PluginRepository
from app.infrastructure.plugins.manifest_validator import ManifestValidator
from app.infrastructure.plugins.package_store import PluginPackageStore


class PluginService:
    def __init__(
        self,
        repository: PluginRepository,
        validator: ManifestValidator,
        package_store: PluginPackageStore | None = None,
    ) -> None:
        self.repository = repository
        self.validator = validator
        self.package_store = package_store or PluginPackageStore()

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

    def install_zip(self, payload: bytes, filename: str) -> dict[str, Any]:
        artifact, destination = self.package_store.install_zip(payload, filename)
        try:
            manifest = json.loads((destination / "plugin.json").read_text(encoding="utf-8"))
            validated = self.validator.validate(manifest)
            result = self.install_manifest(validated)
            self.repository.update_artifact(
                validated["id"],
                checksum=artifact["checksum"],
                install_path=artifact["installPath"],
            )
            return {
                **result,
                "checksum": artifact["checksum"],
                "installPath": artifact["installPath"],
            }
        except Exception:
            import shutil

            shutil.rmtree(destination, ignore_errors=True)
            raise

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

    def create_skill_runs(
        self,
        evaluations: list[dict[str, Any]],
        chat_run_id: str | None = None,
    ) -> list[dict[str, Any]]:
        runs = [
            self.repository.create_skill_run(
                str(item["pluginId"]),
                str(item["skillId"]),
                [str(value) for value in item.get("permissions", [])],
                chat_run_id,
            )
            for item in evaluations
        ]
        return [
            {
                **self._skill_run_dict(run),
                "tools": list(evaluation.get("tools", [])),
                "confirmationRequired": bool(evaluation.get("confirmationRequired")),
            }
            for run, evaluation in zip(runs, evaluations, strict=True)
        ]

    def start_skill_runs(self, run_ids: list[str]) -> None:
        started_at = datetime.now(UTC)
        for run_id in run_ids:
            self.repository.update_skill_run(
                run_id,
                {"status": "RUNNING", "started_at": started_at},
            )

    def set_skill_runs_status(self, run_ids: list[str], status: str) -> None:
        for run_id in run_ids:
            self.repository.update_skill_run(run_id, {"status": status})

    def finish_skill_runs(
        self,
        run_ids: list[str],
        *,
        status: str,
        tool_calls: list[dict[str, Any]],
        error_message: str | None = None,
    ) -> None:
        finished_at = datetime.now(UTC)
        for run_id in run_ids:
            self.repository.update_skill_run(
                run_id,
                {
                    "status": status,
                    "tool_calls": tool_calls,
                    "error_message": error_message,
                    "finished_at": finished_at,
                },
            )

    def finish_skill_run(
        self,
        run_id: str,
        *,
        status: str,
        tool_calls: list[dict[str, Any]],
        error_message: str | None = None,
    ) -> None:
        self.repository.update_skill_run(
            run_id,
            {
                "status": status,
                "tool_calls": tool_calls,
                "error_message": error_message,
                "finished_at": datetime.now(UTC),
            },
        )

    def list_skill_runs(self, limit: int = 100) -> list[dict[str, Any]]:
        return [
            self._skill_run_dict(run)
            for run in self.repository.list_skill_runs(max(1, min(limit, 200)))
        ]

    def get_skill_run(self, run_id: str) -> dict[str, Any] | None:
        run = self.repository.get_skill_run(run_id)
        return self._skill_run_dict(run) if run else None

    def get_config_schema(self, plugin_id: str) -> dict[str, Any] | None:
        plugin = self.repository.get(plugin_id)
        if plugin is None:
            return None
        schema_name = (plugin.manifest or {}).get("configSchema")
        if not schema_name or not plugin.install_path:
            return {}
        relative = Path(str(schema_name))
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError("plugin config schema path is unsafe")
        package_root = Path(plugin.install_path).resolve()
        schema_path = (package_root / relative).resolve()
        if package_root not in schema_path.parents:
            raise ValueError("plugin config schema path is unsafe")
        if not schema_path.is_file():
            raise ValueError("plugin config schema file not found")
        if schema_path.stat().st_size > 256 * 1024:
            raise ValueError("plugin config schema exceeds 256 KB")
        try:
            payload = json.loads(schema_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("plugin config schema is not valid JSON") from error
        if not isinstance(payload, dict):
            raise TypeError("plugin config schema must be a JSON object")
        return payload

    def list_skill_runs_for_chat_run(
        self,
        chat_run_id: str,
        evaluations: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        evaluation_by_ref = {
            f"{item['pluginId']}:{item['skillId']}": item for item in evaluations
        }
        result: list[dict[str, Any]] = []
        for run in self.repository.list_skill_runs_for_chat_run(chat_run_id):
            item = self._skill_run_dict(run)
            evaluation = evaluation_by_ref.get(f"{run.plugin_id}:{run.skill_id}", {})
            item["tools"] = list(evaluation.get("tools", []))
            item["confirmationRequired"] = bool(evaluation.get("confirmationRequired"))
            result.append(item)
        return result

    @staticmethod
    def _to_dict(model: PluginPackageModel) -> dict[str, Any]:
        manifest = model.manifest or {}
        return {"id": model.id, "name": model.name, "version": model.version, "apiVersion": model.api_version, "entrypoint": model.entrypoint, "status": model.status, "skills": manifest.get("skills", []), "tools": manifest.get("tools", []), "permissions": manifest.get("permissions", {}), "configSchema": manifest.get("configSchema"), "checksum": model.checksum, "installPath": model.install_path, "errorMessage": model.error_message, "createdAt": model.created_at, "updatedAt": model.updated_at}

    @staticmethod
    def _skill_run_dict(run: Any) -> dict[str, Any]:
        return {
            "id": run.id,
            "chatRunId": run.chat_run_id,
            "pluginId": run.plugin_id,
            "skillId": run.skill_id,
            "status": run.status,
            "requestedPermissions": run.requested_permissions,
            "toolCalls": run.tool_calls,
            "errorMessage": run.error_message,
            "startedAt": run.started_at,
            "finishedAt": run.finished_at,
            "createdAt": run.created_at,
        }
