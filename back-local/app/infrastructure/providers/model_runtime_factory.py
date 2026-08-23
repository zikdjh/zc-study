"""Create AgentScope chat models from encrypted Local model configurations."""

from __future__ import annotations

from agentscope.credential import AnthropicCredential, GeminiCredential, OpenAICredential
from agentscope.model import (
    AnthropicChatModel,
    ChatModelBase,
    GeminiChatModel,
    OpenAIChatModel,
    OpenAIResponseModel,
)

from app.domain.entities.chat import ChatModelRuntimeInfo
from app.infrastructure.persistence.repositories.model_configuration_repository import (
    ModelConfigurationRepository,
)
from app.infrastructure.security import SecretCipher


class ChatModelConfigurationError(ValueError):
    """Raised when a configured model cannot be used for chat."""


class ModelRuntimeFactory:
    def __init__(
        self, repository: ModelConfigurationRepository, cipher: SecretCipher
    ) -> None:
        self._repository = repository
        self._cipher = cipher

    def get_info(self, configuration_id: str) -> ChatModelRuntimeInfo:
        model = self._get_model(configuration_id)
        return ChatModelRuntimeInfo(
            id=model.id,
            name=model.name,
            context_window=int(model.context_window or 128000),
            compression_context_window=int(model.compression_context_window or 96000),
        )

    def create(self, configuration_id: str) -> ChatModelBase:
        config = self._get_model(configuration_id)
        api_key = self._cipher.decrypt(config.api_key_cipher)
        context_size = int(config.context_window or 128000)

        if config.protocol == "OPENAI":
            credential = OpenAICredential(
                name=config.name,
                api_key=api_key,
                base_url=self._normalize_openai_base_url(config.base_url),
            )
            model_class = (
                OpenAIResponseModel
                if config.api_format == "RESPONSES"
                else OpenAIChatModel
            )
            return model_class(
                credential=credential,
                model=config.model_id,
                context_size=context_size,
                stream=True,
                max_retries=1,
                client_kwargs={"timeout": 60.0},
            )

        if config.protocol == "ANTHROPIC":
            credential = AnthropicCredential(
                name=config.name,
                api_key=api_key,
                base_url=self._normalize_anthropic_base_url(config.base_url),
            )
            return AnthropicChatModel(
                credential=credential,
                model=config.model_id,
                context_size=context_size,
                stream=True,
                max_retries=1,
                client_kwargs={"timeout": 60.0},
            )

        if config.protocol == "GEMINI":
            credential = GeminiCredential(name=config.name, api_key=api_key)
            return GeminiChatModel(
                credential=credential,
                model=config.model_id,
                context_size=context_size,
                stream=True,
                max_retries=1,
                client_kwargs={
                    "http_options": {"base_url": config.base_url.rstrip("/")}
                },
            )

        raise ChatModelConfigurationError(f"unsupported LLM protocol: {config.protocol}")

    def _get_model(self, configuration_id: str):
        model = self._repository.get(configuration_id)
        if model is None:
            raise ChatModelConfigurationError("模型配置不存在")
        if model.category != "LLM":
            raise ChatModelConfigurationError("只能选择大语言模型进行通用对话")
        if not model.enabled:
            raise ChatModelConfigurationError("模型配置已停用")
        if not model.api_key_cipher:
            raise ChatModelConfigurationError("模型尚未配置 API Key")
        if not model.protocol:
            raise ChatModelConfigurationError("模型尚未配置接口类型")
        return model

    @staticmethod
    def _normalize_openai_base_url(value: str) -> str:
        base_url = value.rstrip("/")
        for suffix in ("/chat/completions", "/responses"):
            if base_url.endswith(suffix):
                return base_url[: -len(suffix)]
        return base_url

    @staticmethod
    def _normalize_anthropic_base_url(value: str) -> str:
        base_url = value.rstrip("/")
        if base_url.endswith("/v1/messages"):
            return base_url[: -len("/v1/messages")]
        if base_url.endswith("/v1"):
            return base_url[: -len("/v1")]
        return base_url
