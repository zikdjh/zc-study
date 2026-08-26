"""Domain repository ports for the Local backend."""

from .chat_agent import ChatAgentPort
from .chat_repository import ChatRepositoryPort
from .local_file_storage import LocalFileStoragePort, StoredLocalFile
from .ocr_recognition import OcrRecognitionPort
from .remote_resource_fetcher import RemoteResourceFetcherPort, RemoteResourceStream
from .theme_repository import ThemeRepository
from .web_search import WebSearchPort

__all__ = [
    "ChatAgentPort",
    "ChatRepositoryPort",
    "LocalFileStoragePort",
    "OcrRecognitionPort",
    "RemoteResourceFetcherPort",
    "RemoteResourceStream",
    "StoredLocalFile",
    "ThemeRepository",
    "WebSearchPort",
]
