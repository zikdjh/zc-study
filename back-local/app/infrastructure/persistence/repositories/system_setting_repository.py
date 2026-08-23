"""SQLite repository for encrypted runtime settings."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.models.system_setting import SystemSettingModel


class SystemSettingRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def get(self, setting_id: str) -> SystemSettingModel | None:
        with self._session_factory() as session:
            return session.get(SystemSettingModel, setting_id)

    def save(self, setting_id: str, value_cipher: str | None) -> SystemSettingModel:
        with self._session_factory.begin() as session:
            setting = session.get(SystemSettingModel, setting_id)
            if setting is None:
                setting = SystemSettingModel(id=setting_id)
                session.add(setting)
            setting.value_cipher = value_cipher
            session.flush()
            session.refresh(setting)
            return setting
