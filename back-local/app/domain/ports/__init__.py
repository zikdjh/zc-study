"""Domain repository ports for the Local backend."""

from .chat_agent import ChatAgentPort
from .chat_repository import ChatRepositoryPort
from .embedding import EmbeddingPort
from .local_file_storage import LocalFileStoragePort, StoredLocalFile
from .ocr_recognition import OcrRecognitionPort
from .remote_resource_fetcher import RemoteResourceFetcherPort, RemoteResourceStream
from .resource_index_jobs import ResourceIndexJobPort
from .reranker import RerankerPort
from .theme_repository import ThemeRepository
from .vector_index import VectorIndexPort
from .web_search import WebSearchPort

__all__ = [
    "ChatAgentPort",
    "ChatRepositoryPort",
    "EmbeddingPort",
    "LocalFileStoragePort",
    "OcrRecognitionPort",
    "RemoteResourceFetcherPort",
    "RemoteResourceStream",
    "ResourceIndexJobPort",
    "RerankerPort",
    "StoredLocalFile",
    "ThemeRepository",
    "VectorIndexPort",
    "WebSearchPort",
]
