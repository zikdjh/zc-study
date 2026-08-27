"""Zvec adapter for the 1024-dimensional resource collection.

The import is intentionally lazy: Local can still start and serve SQLite-backed
features when the optional native Zvec wheel is not installed.
"""

from __future__ import annotations

from collections.abc import Sequence
from importlib.util import find_spec
from pathlib import Path
from typing import Any


class ZvecLearningResourceIndex:
    DIMENSION = 1024
    VECTOR_FIELD = "embedding"

    def __init__(self, path: str | Path = "data/vectors/learning/resource") -> None:
        self.path = Path(path)
        self._collection: Any | None = None

    def is_available(self) -> bool:
        return find_spec("zvec") is not None

    def upsert(
        self,
        *,
        resource_id: str,
        vector: Sequence[float],
        fields: dict[str, Any],
    ) -> None:
        self._validate_vector(vector)
        collection = self._open()
        import zvec  # type: ignore[import-not-found]

        collection.upsert(
            zvec.Doc(
                id=resource_id,
                vectors={self.VECTOR_FIELD: [float(value) for value in vector]},
                fields=self._scalar_fields(fields),
            )
        )
        collection.flush()

    def delete(self, resource_id: str) -> None:
        self._open().delete([resource_id])

    def query(self, vector: Sequence[float], *, top_k: int = 10) -> list[dict[str, Any]]:
        self._validate_vector(vector)
        import zvec  # type: ignore[import-not-found]

        query_type = getattr(zvec, "Query", getattr(zvec, "VectorQuery", None))
        if query_type is None:
            raise RuntimeError("当前 Zvec SDK 不支持向量查询 API")
        results = self._open().query(
            queries=query_type(field_name=self.VECTOR_FIELD, vector=list(vector)),
            topk=max(1, min(top_k, 100)),
            include_vector=False,
        )
        return [self._result_dict(item) for item in results]

    def close(self) -> None:
        if self._collection is not None:
            self._collection.close()
            self._collection = None

    def _open(self) -> Any:
        if self._collection is not None:
            return self._collection
        try:
            import zvec  # type: ignore[import-not-found]
        except ImportError as error:
            raise RuntimeError(
                "Zvec 未安装，无法使用学习资源语义索引；请在 back-local 环境安装 zvec"
            ) from error
        self.path.parent.mkdir(parents=True, exist_ok=True)
        schema = zvec.CollectionSchema(
            name="learning_resource",
            fields=[
                zvec.FieldSchema(name="title", data_type=zvec.DataType.STRING, nullable=True),
                zvec.FieldSchema(name="summary", data_type=zvec.DataType.STRING, nullable=True),
                zvec.FieldSchema(name="resource_type", data_type=zvec.DataType.STRING, nullable=True),
                zvec.FieldSchema(name="storage_mode", data_type=zvec.DataType.STRING, nullable=True),
                zvec.FieldSchema(name="source_url", data_type=zvec.DataType.STRING, nullable=True),
            ],
            vectors=[
                zvec.VectorSchema(
                    name=self.VECTOR_FIELD,
                    data_type=zvec.DataType.VECTOR_FP32,
                    dimension=self.DIMENSION,
                    index_param=zvec.HnswIndexParam(metric_type=zvec.MetricType.COSINE),
                )
            ],
        )
        try:
            self._collection = zvec.open(str(self.path))
        except (OSError, RuntimeError, ValueError):
            self._collection = zvec.create_and_open(str(self.path), schema=schema)
        return self._collection

    @classmethod
    def _validate_vector(cls, vector: Sequence[float]) -> None:
        if len(vector) != cls.DIMENSION:
            raise ValueError(f"资源向量必须是 {cls.DIMENSION} 维")

    @staticmethod
    def _scalar_fields(fields: dict[str, Any]) -> dict[str, str | None]:
        return {
            key: str(fields[key]) if fields.get(key) is not None else None
            for key in ("title", "summary", "resource_type", "storage_mode", "source_url")
        }

    @staticmethod
    def _result_dict(result: Any) -> dict[str, Any]:
        if isinstance(result, dict):
            return dict(result)
        values: dict[str, Any] = {}
        for name in ("id", "score", "title", "summary", "resource_type", "storage_mode", "source_url"):
            value = getattr(result, name, None)
            if value is not None:
                values[name] = value
        return values
