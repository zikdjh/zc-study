"""FastAPI entry point for the Local backend."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agents import AgentScopeChatAgent
from app.agents.skill_resolver import SkillResolver
from app.api.chat_routes import router as chat_router
from app.api.learning_routes import router as learning_router
from app.api.model_configuration_routes import router as model_configuration_router
from app.api.ocr_routes import router as ocr_router
from app.api.plugin_routes import router as plugin_router
from app.api.resource_routes import router as resource_router
from app.api.response import ApiResponse
from app.api.skill_run_routes import router as skill_run_router
from app.api.system_settings_routes import router as system_settings_router
from app.api.theme_routes import router as theme_router
from app.application.chat_events import ChatEventBroker
from app.application.chat_run_service import ChatRunService
from app.application.learning_resource_index_service import LearningResourceIndexService
from app.application.learning_service import LearningService
from app.application.model_configuration_service import ModelConfigurationService
from app.application.ocr_tool_service import OcrToolService
from app.application.permission_policy import PermissionPolicy
from app.application.plugin_service import PluginService
from app.application.resource_index_service import ResourceIndexService
from app.application.resource_service import ResourceService
from app.application.resource_tool_service import ResourceToolService
from app.application.system_settings_service import SystemSettingsService
from app.application.theme_service import ThemeService
from app.application.web_search_service import WebSearchService
from app.infrastructure.cache import DiskCacheAdapter
from app.infrastructure.persistence.database import (
    create_session_factory,
    create_sqlite_engine,
    run_migrations,
)
from app.infrastructure.persistence.repositories.chat_repository import ChatRepository
from app.infrastructure.persistence.repositories.learning_repository import LearningRepository
from app.infrastructure.persistence.repositories.model_configuration_repository import (
    ModelConfigurationRepository,
)
from app.infrastructure.persistence.repositories.plugin_repository import PluginRepository
from app.infrastructure.persistence.repositories.resource_index_job_repository import (
    ResourceIndexJobRepository,
)
from app.infrastructure.persistence.repositories.resource_repository import ResourceRepository
from app.infrastructure.persistence.repositories.system_setting_repository import (
    SystemSettingRepository,
)
from app.infrastructure.persistence.repositories.theme_repository import SqliteThemeRepository
from app.infrastructure.plugins.manifest_validator import ManifestValidator
from app.infrastructure.plugins.package_store import PluginPackageStore
from app.infrastructure.providers import (
    ModelRuntimeFactory,
    SiliconFlowEmbeddingAdapter,
    SiliconFlowOcrAdapter,
    SiliconFlowRerankerAdapter,
)
from app.infrastructure.providers.remote_resource_fetcher import SafeRemoteResourceFetcher
from app.infrastructure.security import SecretCipher
from app.infrastructure.storage import LocalFileStorage
from app.infrastructure.vector import ZvecLearningResourceIndex

engine = create_sqlite_engine()
run_migrations()
theme_service = ThemeService(SqliteThemeRepository(create_session_factory(engine)))
learning_repository = LearningRepository(create_session_factory(engine))
learning_repository.seed_defaults()
learning_service = LearningService(learning_repository)
model_configuration_repository = ModelConfigurationRepository(create_session_factory(engine))
secret_cipher = SecretCipher()
model_configuration_service = ModelConfigurationService(model_configuration_repository, secret_cipher)
system_settings_service = SystemSettingsService(
    SystemSettingRepository(create_session_factory(engine)),
    secret_cipher,
)
web_search_service = WebSearchService(system_settings_service)
ocr_tool_service = OcrToolService(
    model_configuration_repository,
    secret_cipher,
    SiliconFlowOcrAdapter(),
    system_settings_service,
)
resource_index_service = ResourceIndexService(
    system_settings_service,
    SiliconFlowEmbeddingAdapter(),
    SiliconFlowRerankerAdapter(),
    ZvecLearningResourceIndex(),
    ResourceIndexJobRepository(create_session_factory(engine)),
    DiskCacheAdapter(),
)
resource_service = ResourceService(
    ResourceRepository(create_session_factory(engine)),
    LocalFileStorage(),
    SafeRemoteResourceFetcher(),
)
resource_service.cleanup_orphans()
learning_resource_index_service = LearningResourceIndexService(
    learning_repository,
    resource_service,
    resource_index_service,
)
resource_tool_service = ResourceToolService(resource_service, ocr_tool_service)
plugin_service = PluginService(
    PluginRepository(create_session_factory(engine)),
    ManifestValidator(),
    PluginPackageStore(),
)
plugin_service.ensure_builtin_skills()
chat_repository = ChatRepository(create_session_factory(engine))
chat_event_broker = ChatEventBroker()
chat_agent = AgentScopeChatAgent(
    ModelRuntimeFactory(model_configuration_repository, secret_cipher),
    web_search_service,
    resource_tool_service,
    SkillResolver(plugin_service),
)
chat_run_service = ChatRunService(
    chat_repository,
    chat_agent,
    chat_event_broker,
    PermissionPolicy(plugin_service),
    plugin_service,
)

app = FastAPI(title="Agent Lab Local API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3001", "http://localhost:3001"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(theme_router, prefix="/api")
app.include_router(learning_router, prefix="/api")
app.include_router(model_configuration_router, prefix="/api")
app.include_router(system_settings_router, prefix="/api")
app.include_router(ocr_router, prefix="/api")
app.include_router(plugin_router, prefix="/api")
app.include_router(skill_run_router, prefix="/api")
app.include_router(chat_router, prefix="/api")
app.include_router(resource_router, prefix="/api")


@app.get("/api/health", response_model=ApiResponse[dict[str, str]])
def health() -> ApiResponse[dict[str, str]]:
    return ApiResponse.success({"status": "ok", "version": "0.1.0"})
