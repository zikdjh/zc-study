"""Learning domain entities."""

from .learning import (
    AssessmentReport,
    ConversationMessage,
    KnowledgeResource,
    LearningConversation,
    LearningPath,
    LearningPathNode,
    LearningProfile,
    ProfileCategory,
    ProfileResourceLink,
    ProfileSignal,
    ProfileSnapshot,
    TutorSession,
)
from .ocr import OcrMode, OcrRecognitionRequest, OcrRecognitionResult
from .theme import ThemeConfiguration
from .chat import ChatAgentEvent, ChatContentPart, ChatConversation, ChatMessage, ChatModelRuntimeInfo, ChatRun

__all__ = [
    "AssessmentReport",
    "ConversationMessage",
    "KnowledgeResource",
    "LearningConversation",
    "LearningPath",
    "LearningPathNode",
    "LearningProfile",
    "ProfileCategory",
    "ProfileResourceLink",
    "ProfileSignal",
    "ProfileSnapshot",
    "TutorSession",
    "ThemeConfiguration",
    "OcrMode",
    "OcrRecognitionRequest",
    "OcrRecognitionResult",
    "ChatAgentEvent",
    "ChatContentPart",
    "ChatConversation",
    "ChatMessage",
    "ChatModelRuntimeInfo",
    "ChatRun",
]
