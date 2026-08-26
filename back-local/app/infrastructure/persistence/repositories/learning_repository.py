"""Persistence operations for the learning workspace."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.persistence.models.learning import (
    ConversationMessageModel,
    KnowledgeResourceModel,
    LearningConversationModel,
    LearningProfileModel,
    ProfileCategoryModel,
    ProfileResourceLinkModel,
)


def now() -> datetime:
    return datetime.now(UTC)


class LearningRepository:
    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def seed_defaults(self) -> None:
        with self._session_factory.begin() as session:
            defaults = [("项目实战", 10), ("基础提升", 20), ("研究探索", 30), ("自定义", 40)]
            existing_names = set(session.scalars(select(ProfileCategoryModel.name)).all())
            session.add_all(
                ProfileCategoryModel(name=name, built_in=True, sort_order=sort_order)
                for name, sort_order in defaults
                if name not in existing_names
            )
            session.flush()
            if session.scalar(select(LearningProfileModel.id).limit(1)) is None:
                category = session.scalar(
                    select(ProfileCategoryModel).where(ProfileCategoryModel.name == "项目实战")
                )
                profile = LearningProfileModel(
                    name="我的第一个学习画像",
                    summary="通过独立对话逐步形成画像",
                    category_id=category.id if category else None,
                    dimensions={},
                    stats={},
                )
                session.add(profile)
                session.flush()
                session.add(
                    LearningConversationModel(
                        profile_id=profile.id,
                        kind="PROFILE_BUILDING",
                        title="学习画像对话",
                    )
                )
            else:
                fallback = session.scalar(select(ProfileCategoryModel).where(ProfileCategoryModel.name == "自定义"))
                if fallback is not None:
                    for profile in session.scalars(
                        select(LearningProfileModel).where(LearningProfileModel.category_id.is_(None))
                    ):
                        profile.category_id = fallback.id

    def list_categories(self) -> list[ProfileCategoryModel]:
        with self._session_factory() as session:
            return list(
                session.scalars(
                    select(ProfileCategoryModel).order_by(ProfileCategoryModel.sort_order, ProfileCategoryModel.name)
                ).all()
            )

    def create_category(self, name: str, description: str | None = None) -> ProfileCategoryModel:
        with self._session_factory.begin() as session:
            category = ProfileCategoryModel(name=name, description=description)
            session.add(category)
            session.flush()
            session.refresh(category)
            return category

    def rename_category(self, category_id: str, name: str) -> ProfileCategoryModel | None:
        with self._session_factory.begin() as session:
            category = session.get(ProfileCategoryModel, category_id)
            if category is None or category.built_in:
                return None
            category.name = name
            session.flush()
            session.refresh(category)
            return category

    def delete_category(self, category_id: str) -> bool:
        with self._session_factory.begin() as session:
            category = session.get(ProfileCategoryModel, category_id)
            if category is None or category.built_in:
                return False
            if session.scalar(select(LearningProfileModel.id).where(LearningProfileModel.category_id == category_id).limit(1)):
                return False
            session.delete(category)
            return True

    def list_profiles(self, query: str | None = None, category_id: str | None = None, status: str | None = None) -> list[LearningProfileModel]:
        with self._session_factory() as session:
            statement = select(LearningProfileModel).order_by(LearningProfileModel.updated_at.desc())
            if query:
                pattern = f"%{query.strip()}%"
                statement = statement.where(or_(LearningProfileModel.name.like(pattern), LearningProfileModel.summary.like(pattern)))
            if category_id:
                statement = statement.where(LearningProfileModel.category_id == category_id)
            if status:
                statement = statement.where(LearningProfileModel.status == status)
            return list(session.scalars(statement).all())

    def get_profile(self, profile_id: str) -> LearningProfileModel | None:
        with self._session_factory() as session:
            return session.get(LearningProfileModel, profile_id)

    def create_profile(self, name: str, summary: str | None, category_id: str | None) -> LearningProfileModel:
        with self._session_factory.begin() as session:
            profile = LearningProfileModel(name=name, summary=summary, category_id=category_id, dimensions={}, stats={})
            session.add(profile)
            session.flush()
            session.add(LearningConversationModel(profile_id=profile.id, kind="PROFILE_BUILDING", title="学习画像对话"))
            session.flush()
            session.refresh(profile)
            return profile

    def update_profile(self, profile_id: str, **values: Any) -> LearningProfileModel | None:
        with self._session_factory.begin() as session:
            profile = session.get(LearningProfileModel, profile_id)
            if profile is None:
                return None
            for key, value in values.items():
                if value is not None:
                    setattr(profile, key, value)
            session.flush()
            session.refresh(profile)
            return profile

    def delete_profile(self, profile_id: str) -> bool:
        with self._session_factory.begin() as session:
            profile = session.get(LearningProfileModel, profile_id)
            if profile is None:
                return False
            session.delete(profile)
            return True

    def link_resource(
        self,
        profile_id: str,
        resource_id: str,
        relation: str = "RELATED",
    ) -> ProfileResourceLinkModel | None:
        with self._session_factory.begin() as session:
            if session.get(LearningProfileModel, profile_id) is None:
                return None
            if session.get(KnowledgeResourceModel, resource_id) is None:
                return None
            link = session.get(ProfileResourceLinkModel, (profile_id, resource_id))
            if link is None:
                link = ProfileResourceLinkModel(
                    profile_id=profile_id,
                    resource_id=resource_id,
                    relation=relation,
                    created_at=now(),
                )
                session.add(link)
            else:
                link.relation = relation
            session.flush()
            session.refresh(link)
            return link

    def unlink_resource(self, profile_id: str, resource_id: str) -> bool:
        with self._session_factory.begin() as session:
            link = session.get(ProfileResourceLinkModel, (profile_id, resource_id))
            if link is None:
                return False
            session.delete(link)
            return True

    def list_profile_resources(self, profile_id: str) -> list[KnowledgeResourceModel]:
        with self._session_factory() as session:
            statement = (
                select(KnowledgeResourceModel)
                .join(ProfileResourceLinkModel)
                .where(ProfileResourceLinkModel.profile_id == profile_id)
                .order_by(KnowledgeResourceModel.updated_at.desc())
            )
            return list(session.scalars(statement).all())

    def list_linked_resources(self) -> list[KnowledgeResourceModel]:
        with self._session_factory() as session:
            statement = (
                select(KnowledgeResourceModel)
                .join(ProfileResourceLinkModel)
                .where(KnowledgeResourceModel.status == "ACTIVE")
                .distinct()
                .order_by(KnowledgeResourceModel.updated_at.desc())
            )
            return list(session.scalars(statement).all())

    def is_resource_linked(self, resource_id: str) -> bool:
        with self._session_factory() as session:
            statement = (
                select(ProfileResourceLinkModel.resource_id)
                .where(ProfileResourceLinkModel.resource_id == resource_id)
                .limit(1)
            )
            return session.scalar(statement) is not None

    def get_or_create_conversation(self, profile_id: str) -> LearningConversationModel | None:
        with self._session_factory.begin() as session:
            if session.get(LearningProfileModel, profile_id) is None:
                return None
            conversation = session.scalar(
                select(LearningConversationModel)
                .where(LearningConversationModel.profile_id == profile_id)
                .order_by(LearningConversationModel.updated_at.desc())
                .limit(1)
            )
            if conversation is None:
                conversation = LearningConversationModel(profile_id=profile_id, kind="PROFILE_BUILDING", title="学习画像对话")
                session.add(conversation)
                session.flush()
            session.refresh(conversation)
            return conversation

    def get_conversation(self, profile_id: str) -> tuple[LearningProfileModel, LearningConversationModel, list[ConversationMessageModel]] | None:
        with self._session_factory() as session:
            profile = session.get(LearningProfileModel, profile_id)
            if profile is None:
                return None
            conversation = session.scalar(
                select(LearningConversationModel)
                .where(LearningConversationModel.profile_id == profile_id)
                .order_by(LearningConversationModel.updated_at.desc())
                .limit(1)
            )
            if conversation is None:
                return profile, LearningConversationModel(profile_id=profile_id, title="学习画像对话"), []
            messages = list(
                session.scalars(
                    select(ConversationMessageModel)
                    .where(ConversationMessageModel.conversation_id == conversation.id)
                    .order_by(ConversationMessageModel.sequence)
                ).all()
            )
            return profile, conversation, messages

    def append_exchange(self, profile_id: str, user_content: str, assistant_content: str, dimensions: dict[str, Any]) -> tuple[LearningProfileModel, LearningConversationModel, list[ConversationMessageModel]] | None:
        with self._session_factory.begin() as session:
            profile = session.get(LearningProfileModel, profile_id)
            if profile is None:
                return None
            conversation = session.scalar(
                select(LearningConversationModel)
                .where(LearningConversationModel.profile_id == profile_id)
                .order_by(LearningConversationModel.updated_at.desc())
                .limit(1)
            )
            if conversation is None:
                conversation = LearningConversationModel(profile_id=profile_id, kind="PROFILE_BUILDING", title="学习画像对话")
                session.add(conversation)
                session.flush()
            start = conversation.message_count + 1
            user_message = ConversationMessageModel(conversation_id=conversation.id, sequence=start, role="USER", content=user_content)
            assistant_message = ConversationMessageModel(conversation_id=conversation.id, sequence=start + 1, role="ASSISTANT", content=assistant_content)
            session.add_all([user_message, assistant_message])
            profile.dimensions = dimensions
            profile.version += 1
            profile.last_conversation_at = now()
            profile.stats = {**(profile.stats or {}), "messageCount": start + 1, "signalCount": sum(len(value) for value in dimensions.values() if isinstance(value, list))}
            conversation.message_count = start + 1
            conversation.updated_at = now()
            session.flush()
            session.refresh(profile)
            session.refresh(conversation)
            messages = list(
                session.scalars(
                    select(ConversationMessageModel)
                    .where(ConversationMessageModel.conversation_id == conversation.id)
                    .order_by(ConversationMessageModel.sequence)
                ).all()
            )
            return profile, conversation, messages
