"""Domain contracts for Local plugins and manifest-only skills."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class PluginPermission(StrEnum):
    RESOURCE_READ = "resourceRead"
    RESOURCE_WRITE = "resourceWrite"
    LOCAL_FILE_READ = "localFileRead"
    LOCAL_FILE_WRITE = "localFileWrite"
    NETWORK = "network"
    MODEL_CALL = "modelCall"
    PROCESS = "process"
    MCP = "mcp"


@dataclass(slots=True)
class SkillDefinition:
    id: str
    name: str
    description: str = ""
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    tools: list[str] = field(default_factory=list)
    confirmation: str = "never"
    enabled: bool = True


@dataclass(slots=True)
class PluginManifest:
    id: str
    name: str
    version: str
    api_version: str
    entrypoint: str
    skills: list[SkillDefinition] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    permissions: dict[str, Any] = field(default_factory=dict)
    config_schema: str | None = None


@dataclass(slots=True)
class PluginPackage:
    id: str
    name: str
    version: str
    api_version: str
    entrypoint: str
    status: str = "DISABLED"
    manifest: dict[str, Any] = field(default_factory=dict)
    checksum: str | None = None
    install_path: str | None = None
    error_message: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


@dataclass(slots=True, frozen=True)
class SkillRun:
    id: str
    chat_run_id: str | None
    plugin_id: str
    skill_id: str
    status: str
    requested_permissions: list[str] = field(default_factory=list)
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    error_message: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime | None = None
