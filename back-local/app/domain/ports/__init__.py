"""Domain repository ports for the Local backend."""

from .ocr_recognition import OcrRecognitionPort
from .theme_repository import ThemeRepository
from .chat_agent import ChatAgentPort
from .chat_repository import ChatRepositoryPort
from .web_search import WebSearchPort

__all__ = [
    "ChatAgentPort",
    "ChatRepositoryPort",
    "OcrRecognitionPort",
    "ThemeRepository",
    "WebSearchPort",
]
