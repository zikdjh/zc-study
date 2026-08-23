"""Application use cases for learning profiles and profile conversations."""

from __future__ import annotations

from typing import Any

from app.infrastructure.persistence.repositories.learning_repository import LearningRepository

DIMENSION_RULES: dict[str, tuple[str, ...]] = {
    "goal": ("想", "希望", "目标", "计划", "准备", "打算", "掌握", "完成", "提升", "学习"),
    "foundation": ("从零", "刚开始", "基础", "不会", "不熟", "了解", "熟悉", "掌握", "经验", "用过"),
    "preference": ("喜欢", "偏好", "适合", "习惯", "项目驱动", "原理", "示例", "练习", "视频", "文档"),
    "rhythm": ("每天", "每周", "周末", "工作日", "晚上", "小时", "分钟", "个月", "期限", "节奏"),
    "challenge": ("困难", "难点", "困惑", "问题", "薄弱", "卡住", "不懂", "不清楚", "跟不上", "没时间"),
}


class LearningService:
    def __init__(self, repository: LearningRepository) -> None:
        self.repository = repository

    def list_categories(self) -> list[dict[str, Any]]:
        return [self.category_dict(category) for category in self.repository.list_categories()]

    def create_category(self, name: str, description: str | None = None) -> dict[str, Any]:
        return self.category_dict(self.repository.create_category(name.strip(), description))

    def rename_category(self, category_id: str, name: str) -> dict[str, Any] | None:
        category = self.repository.rename_category(category_id, name.strip())
        return self.category_dict(category) if category else None

    def delete_category(self, category_id: str) -> bool:
        return self.repository.delete_category(category_id)

    def list_profiles(self, query: str | None = None, category_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
        return [self.profile_dict(profile) for profile in self.repository.list_profiles(query, category_id, status)]

    def create_profile(self, name: str, summary: str | None, category_id: str | None) -> dict[str, Any]:
        return self.profile_dict(self.repository.create_profile(name.strip(), summary, category_id))

    def update_profile(self, profile_id: str, values: dict[str, Any]) -> dict[str, Any] | None:
        return self.profile_dict(self.repository.update_profile(profile_id, **values)) if self.repository.get_profile(profile_id) else None

    def delete_profile(self, profile_id: str) -> bool:
        return self.repository.delete_profile(profile_id)

    def conversation(self, profile_id: str) -> dict[str, Any] | None:
        result = self.repository.get_conversation(profile_id)
        if result is None:
            return None
        profile, conversation, messages = result
        return {"profile": self.profile_dict(profile), "conversation": self.conversation_dict(conversation), "messages": [self.message_dict(message) for message in messages]}

    def append_message(self, profile_id: str, content: str) -> dict[str, Any] | None:
        current = self.repository.get_conversation(profile_id)
        if current is None:
            return None
        profile, _, _ = current
        dimensions = {key: list(values) if isinstance(values, list) else [] for key, values in (profile.dimensions or {}).items()}
        for key, rules in DIMENSION_RULES.items():
            dimensions.setdefault(key, [])
            if any(token in content for token in rules):
                evidence = content[:160]
                if evidence not in dimensions[key]:
                    dimensions[key] = (dimensions[key] + [evidence])[-3:]
        detected = [key for key, values in dimensions.items() if values and values[-1] == content[:160]]
        if detected:
            labels = {"goal": "目标与动机", "foundation": "知识与经验", "preference": "学习方式", "rhythm": "时间与节奏", "challenge": "难点与障碍"}
            reply = f"我从这段话里捕捉到了关于“{'、'.join(labels[key] for key in detected)}”的信息，画像草稿已经随对话更新。我们可以继续自然聊下去，后续信息会持续补充。"
        else:
            reply = "我先把这段内容放进当前学习上下文。你可以继续聊目标、经历、正在做的事情或遇到的困难，我会逐渐理解，不需要按固定格式回答。"
        result = self.repository.append_exchange(profile_id, content.strip(), reply, dimensions)
        if result is None:
            return None
        saved_profile, conversation, messages = result
        return {"profile": self.profile_dict(saved_profile), "conversation": self.conversation_dict(conversation), "messages": [self.message_dict(message) for message in messages], "reply": reply}

    @staticmethod
    def category_dict(category: Any) -> dict[str, Any]:
        return {"id": category.id, "name": category.name, "description": category.description, "builtIn": category.built_in, "sortOrder": category.sort_order}

    @staticmethod
    def profile_dict(profile: Any) -> dict[str, Any]:
        return {"id": profile.id, "name": profile.name, "summary": profile.summary or "通过独立对话逐步形成画像", "categoryId": profile.category_id, "status": profile.status, "version": profile.version, "dimensions": profile.dimensions or {}, "stats": profile.stats or {}, "lastConversationAt": profile.last_conversation_at, "createdAt": profile.created_at, "updatedAt": profile.updated_at}

    @staticmethod
    def conversation_dict(conversation: Any) -> dict[str, Any]:
        return {"id": conversation.id, "profileId": conversation.profile_id, "kind": conversation.kind, "title": conversation.title, "status": conversation.status, "messageCount": conversation.message_count, "createdAt": conversation.created_at, "updatedAt": conversation.updated_at}

    @staticmethod
    def message_dict(message: Any) -> dict[str, Any]:
        return {"id": message.id, "sequence": message.sequence, "role": message.role, "content": message.content, "metadata": message.message_metadata or {}, "createdAt": message.created_at}
