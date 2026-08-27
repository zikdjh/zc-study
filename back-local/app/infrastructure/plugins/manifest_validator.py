"""Validation for the first, manifest-only plugin contract."""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain.entities.plugin import PluginPermission


class ManifestValidationError(ValueError):
    """Raised when a plugin manifest violates the Local contract."""


_ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._-]{1,119}$")
_VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")


class SkillManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=2, max_length=160)
    name: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=2000)
    inputSchema: dict[str, Any] = Field(default_factory=dict)
    outputSchema: dict[str, Any] = Field(default_factory=dict)
    tools: list[str] = Field(default_factory=list, max_length=32)
    confirmation: str = Field(default="never", pattern="^(never|beforeWrite|always)$")

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        if not _ID_PATTERN.fullmatch(value):
            raise ValueError("skill id must use lowercase letters, digits, '.', '_' or '-'")
        return value


class PluginManifestModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=5, max_length=40)
    apiVersion: str = Field(default="local.plugin/v1", min_length=1, max_length=64)
    entrypoint: str = Field(default="manifest-only", pattern="^manifest-only$")
    skills: list[SkillManifest] = Field(default_factory=list, max_length=64)
    tools: list[str] = Field(default_factory=list, max_length=128)
    permissions: dict[str, Any] = Field(default_factory=dict)
    configSchema: str | None = Field(default=None, max_length=240)

    @field_validator("id")
    @classmethod
    def validate_id(cls, value: str) -> str:
        if not _ID_PATTERN.fullmatch(value):
            raise ValueError("plugin id must use lowercase letters, digits, '.', '_' or '-'")
        return value

    @field_validator("version")
    @classmethod
    def validate_version(cls, value: str) -> str:
        if not _VERSION_PATTERN.fullmatch(value):
            raise ValueError("version must be semantic version format, e.g. 1.0.0")
        return value

    @field_validator("apiVersion")
    @classmethod
    def validate_api_version(cls, value: str) -> str:
        if value != "local.plugin/v1":
            raise ValueError("unsupported plugin apiVersion")
        return value

    @model_validator(mode="after")
    def validate_references(self) -> PluginManifestModel:
        if not self.skills:
            raise ValueError("manifest must declare at least one skill")
        skill_ids = [skill.id for skill in self.skills]
        if len(skill_ids) != len(set(skill_ids)):
            raise ValueError("skill ids must be unique")
        declared_tools = set(self.tools)
        for skill in self.skills:
            unknown = set(skill.tools) - declared_tools
            if unknown:
                raise ValueError(f"skill references undeclared tools: {sorted(unknown)}")
        unknown_permissions = set(self.permissions) - {permission.value for permission in PluginPermission}
        if unknown_permissions:
            raise ValueError(f"unknown permissions: {sorted(unknown_permissions)}")
        if bool(self.permissions.get(PluginPermission.PROCESS.value)):
            raise ValueError("process permission is not supported for manifest-only plugins")
        if bool(self.permissions.get(PluginPermission.MCP.value)):
            raise ValueError("mcp permission is not supported in the first plugin version")
        return self


class ManifestValidator:
    def validate(self, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            manifest = PluginManifestModel.model_validate(payload)
        except Exception as error:
            raise ManifestValidationError(str(error)) from error
        return manifest.model_dump(by_alias=True, exclude_none=True)
