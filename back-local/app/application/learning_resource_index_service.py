"""Learning-only resource linking and semantic retrieval."""

from __future__ import annotations

from typing import Any

from app.application.resource_index_service import ResourceIndexService
from app.application.resource_service import ResourceService
from app.infrastructure.persistence.repositories.learning_repository import LearningRepository


class LearningResourceIndexService:
    def __init__(
        self,
        learning: LearningRepository,
        resources: ResourceService,
        index: ResourceIndexService,
    ) -> None:
        self.learning = learning
        self.resources = resources
        self.index = index

    def list_resources(self, profile_id: str) -> list[dict[str, Any]]:
        if self.learning.get_profile(profile_id) is None:
            raise LookupError("学习画像不存在")
        return [
            self.resources.to_dict(resource)
            for resource in self.learning.list_profile_resources(profile_id)
        ]

    def link(self, profile_id: str, resource_id: str, relation: str = "RELATED") -> dict[str, Any]:
        normalized_relation = relation.strip().upper() or "RELATED"
        link = self.learning.link_resource(profile_id, resource_id, normalized_relation)
        if link is None:
            raise LookupError("学习画像或资源不存在")
        self.index.enqueue(resource_id, "UPSERT")
        return {
            "profileId": link.profile_id,
            "resourceId": link.resource_id,
            "relation": link.relation,
            "createdAt": link.created_at,
        }

    def unlink(self, profile_id: str, resource_id: str) -> bool:
        removed = self.learning.unlink_resource(profile_id, resource_id)
        if removed and not self.learning.is_resource_linked(resource_id):
            self.index.enqueue(resource_id, "DELETE")
        return removed

    def search(self, profile_id: str, query: str, limit: int = 8) -> dict[str, Any]:
        keyword = query.strip()
        if not keyword:
            raise ValueError("学习资源检索关键词不能为空")
        resources = self.list_resources(profile_id)
        active = [resource for resource in resources if resource.get("status") == "ACTIVE"]
        semantic = self.index.search(keyword, active, max(1, min(limit, 20)))
        if semantic is not None:
            return {"query": keyword, "mode": "semantic", "resources": semantic}
        lowered = keyword.casefold()
        matched = [
            resource
            for resource in active
            if lowered in self._searchable_text(resource).casefold()
        ][: max(1, min(limit, 20))]
        return {"query": keyword, "mode": "keyword", "resources": matched}

    def rebuild(self) -> dict[str, Any]:
        resources = self.learning.list_linked_resources()
        for resource in resources:
            self.index.enqueue(resource.id, "UPSERT")
        return {"queued": len(resources), "status": self.index.status()}

    def process(self, limit: int = 50) -> dict[str, Any]:
        return self.index.process_pending(self._load_linked_resource, limit)

    def status(self) -> dict[str, Any]:
        return {"scope": "learning", **self.index.status()}

    def _load_linked_resource(self, resource_id: str) -> dict[str, Any] | None:
        if not self.learning.is_resource_linked(resource_id):
            return None
        return self.resources.get_resource(resource_id)

    @staticmethod
    def _searchable_text(resource: dict[str, Any]) -> str:
        values = [
            resource.get("title"),
            resource.get("summary"),
            resource.get("content"),
            resource.get("sourceSite"),
            " ".join(resource.get("tags") or []),
        ]
        return "\n".join(str(value) for value in values if value)
