"""Domain repository ports for the Local backend."""

from .cache import CachePort
from .chat_agent import ChatAgentPort
from .chat_repository import ChatRepositoryPort
from .embedding import EmbeddingPort
from .local_file_storage import LocalFileStoragePort, StoredLocalFile
from .ocr_recognition import OcrRecognitionPort
from .remote_resource_fetcher import RemoteResourceFetcherPort, RemoteResourceStream
from .reranker import RerankerPort
from .resource_index_jobs import ResourceIndexJobPort
from .theme_repository import ThemeRepository
from .vector_index import VectorIndexPort
from .web_search import WebSearchPort

__all__ = [
    "CachePort",
    "ChatAgentPort",
    "ChatRepositoryPort",
    "EmbeddingPort",
    "LocalFileStoragePort",
    "OcrRecognitionPort",
    "RemoteResourceFetcherPort",
    "RemoteResourceStream",
    "RerankerPort",
    "ResourceIndexJobPort",
    "StoredLocalFile",
    "ThemeRepository",
    "VectorIndexPort",
    "WebSearchPort",
]
