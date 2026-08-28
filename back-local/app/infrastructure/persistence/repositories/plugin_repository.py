"""SQLite repository for plugin manifests and Skill metadata."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.domain.entities.plugin import SkillRun
from app.infrastructure.persistence.models.plugin import (
    PluginPackageModel,
    PluginPermissionModel,
    PluginSkillModel,
    SkillRunModel,
)


class PluginRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def list_all(self) -> list[PluginPackageModel]:
        with self._session_factory() as session:
            return list(session.scalars(select(PluginPackageModel).order_by(PluginPackageModel.name)).all())

    def get(self, plugin_id: str) -> PluginPackageModel | None:
        with self._session_factory() as session:
            return session.get(PluginPackageModel, plugin_id)

    def list_skills(self, plugin_id: str) -> list[PluginSkillModel]:
        with self._session_factory() as session:
            statement = select(PluginSkillModel).where(PluginSkillModel.plugin_id == plugin_id).order_by(PluginSkillModel.name)
            return list(session.scalars(statement).all())

    def save_manifest(self, manifest: dict[str, Any], status: str = "DISABLED") -> PluginPackageModel:
        plugin_id = str(manifest["id"])
        with self._session_factory.begin() as session:
            model = session.get(PluginPackageModel, plugin_id)
            if model is None:
                model = PluginPackageModel(id=plugin_id)
                session.add(model)
            model.name = str(manifest["name"])
            model.version = str(manifest["version"])
            model.api_version = str(manifest["apiVersion"])
            model.entrypoint = str(manifest["entrypoint"])
            model.status = status
            model.manifest = manifest
            session.execute(delete(PluginSkillModel).where(PluginSkillModel.plugin_id == plugin_id))
            session.execute(delete(PluginPermissionModel).where(PluginPermissionModel.plugin_id == plugin_id))
            for skill in manifest["skills"]:
                session.add(PluginSkillModel(plugin_id=plugin_id, skill_id=skill["id"], name=skill["name"], description=skill.get("description", ""), input_schema=skill.get("inputSchema", {}), output_schema=skill.get("outputSchema", {}), tools=skill.get("tools", []), confirmation=skill.get("confirmation", "never")))
            for permission, value in manifest.get("permissions", {}).items():
                session.add(PluginPermissionModel(plugin_id=plugin_id, permission=permission, granted=bool(value) if isinstance(value, bool) else False))
            session.flush()
            session.refresh(model)
            return model

    def update_artifact(
        self, plugin_id: str, *, checksum: str, install_path: str
    ) -> PluginPackageModel | None:
        with self._session_factory.begin() as session:
            model = session.get(PluginPackageModel, plugin_id)
            if model is None:
                return None
            model.checksum = checksum
            model.install_path = install_path
            session.flush()
            session.refresh(model)
            return model

    def set_status(self, plugin_id: str, status: str) -> PluginPackageModel | None:
        with self._session_factory.begin() as session:
            model = session.get(PluginPackageModel, plugin_id)
            if model is None:
                return None
            model.status = status
            session.flush()
            session.refresh(model)
            return model

    def delete(self, plugin_id: str) -> bool:
        with self._session_factory.begin() as session:
            model = session.get(PluginPackageModel, plugin_id)
            if model is None:
                return False
            session.delete(model)
            return True

    def create_skill_run(
        self,
        plugin_id: str,
        skill_id: str,
        requested_permissions: list[str],
        chat_run_id: str | None = None,
    ) -> SkillRun:
        with self._session_factory.begin() as session:
            model = SkillRunModel(
                plugin_id=plugin_id,
                skill_id=skill_id,
                chat_run_id=chat_run_id,
                status="QUEUED",
                requested_permissions=requested_permissions,
            )
            session.add(model)
            session.flush()
            return self._skill_run(model)

    def update_skill_run(self, run_id: str, values: dict[str, Any]) -> SkillRun | None:
        with self._session_factory.begin() as session:
            model = session.get(SkillRunModel, run_id)
            if model is None:
                return None
            for key, value in values.items():
                setattr(model, key, value)
            session.flush()
            return self._skill_run(model)

    def list_skill_runs(self, limit: int = 100) -> list[SkillRun]:
        with self._session_factory() as session:
            statement = select(SkillRunModel).order_by(SkillRunModel.created_at.desc()).limit(limit)
            return [self._skill_run(model) for model in session.scalars(statement).all()]

    def get_skill_run(self, run_id: str) -> SkillRun | None:
        with self._session_factory() as session:
            model = session.get(SkillRunModel, run_id)
            return self._skill_run(model) if model else None

    def list_skill_runs_for_chat_run(self, chat_run_id: str) -> list[SkillRun]:
        with self._session_factory() as session:
            statement = (
                select(SkillRunModel)
                .where(SkillRunModel.chat_run_id == chat_run_id)
                .order_by(SkillRunModel.created_at)
            )
            return [self._skill_run(model) for model in session.scalars(statement).all()]

    @staticmethod
    def _skill_run(model: SkillRunModel) -> SkillRun:
        return SkillRun(
            id=model.id,
            chat_run_id=model.chat_run_id,
            plugin_id=model.plugin_id,
            skill_id=model.skill_id,
            status=model.status,
            requested_permissions=list(model.requested_permissions or []),
            tool_calls=list(model.tool_calls or []),
            error_message=model.error_message,
            started_at=model.started_at,
            finished_at=model.finished_at,
            created_at=model.created_at,
        )
