"""Filesystem-backed storage for explicitly imported local resources."""

from __future__ import annotations

import hashlib
import mimetypes
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from app.domain.ports.local_file_storage import StoredLocalFile

CHUNK_SIZE = 1024 * 1024
SAFE_NAME_PATTERN = re.compile(r"[^A-Za-z0-9._()\-\u4e00-\u9fff]+")


class LocalFileStorage:
    def __init__(self, root: str | Path = "data/resources") -> None:
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def save(
        self,
        *,
        resource_id: str,
        file_name: str,
        content_type: str | None,
        source: BinaryIO,
    ) -> StoredLocalFile:
        safe_name = self._safe_file_name(file_name)
        relative_path = PurePosixPath(resource_id, safe_name)
        target = self.resolve(str(relative_path))
        target.parent.mkdir(parents=True, exist_ok=False)

        digest = hashlib.sha256()
        size_bytes = 0
        header = b""
        try:
            with target.open("xb") as output:
                while chunk := source.read(CHUNK_SIZE):
                    if not header:
                        header = chunk[:512]
                    output.write(chunk)
                    digest.update(chunk)
                    size_bytes += len(chunk)
        except Exception:
            shutil.rmtree(target.parent, ignore_errors=True)
            raise

        mime_type = self._detect_mime(safe_name, content_type, header)
        return StoredLocalFile(
            relative_path=str(relative_path),
            original_name=Path(file_name).name or safe_name,
            mime_type=mime_type,
            size_bytes=size_bytes,
            sha256=digest.hexdigest(),
        )

    def resolve(self, relative_path: str) -> Path:
        normalized = str(PurePosixPath(relative_path.replace("\\", "/")))
        if not normalized or normalized == "." or ".." in PurePosixPath(normalized).parts:
            raise ValueError("无效的本地资源路径")
        target = (self.root / Path(normalized)).resolve()
        if not target.is_relative_to(self.root):
            raise ValueError("本地资源路径越界")
        return target

    def delete(self, relative_path: str) -> None:
        target = self.resolve(relative_path)
        if target.is_file():
            target.unlink()
        parent = target.parent
        if parent != self.root and parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()

    def cleanup_orphans(self, referenced_paths: set[str]) -> int:
        referenced = {self.resolve(path) for path in referenced_paths}
        removed = 0
        for file_path in self.root.rglob("*"):
            if file_path.is_file() and file_path.resolve() not in referenced:
                file_path.unlink()
                removed += 1
        for directory in sorted(
            (path for path in self.root.rglob("*") if path.is_dir()),
            key=lambda path: len(path.parts),
            reverse=True,
        ):
            if not any(directory.iterdir()):
                directory.rmdir()
        return removed

    @staticmethod
    def _safe_file_name(value: str) -> str:
        original = Path(value).name.strip()
        if not original or original in {".", ".."}:
            original = "resource.bin"
        stem = SAFE_NAME_PATTERN.sub("_", Path(original).stem).strip("._") or "resource"
        suffix = SAFE_NAME_PATTERN.sub("", Path(original).suffix.lower())[:24]
        return f"{stem[:160]}{suffix}"

    @staticmethod
    def _detect_mime(file_name: str, content_type: str | None, header: bytes) -> str:
        signatures = (
            (b"\x89PNG\r\n\x1a\n", "image/png"),
            (b"\xff\xd8\xff", "image/jpeg"),
            (b"GIF8", "image/gif"),
            (b"%PDF", "application/pdf"),
        )
        for signature, mime_type in signatures:
            if header.startswith(signature):
                return mime_type
        if header.startswith(b"RIFF") and header[8:12] == b"WEBP":
            return "image/webp"
        if len(header) >= 12 and header[4:8] == b"ftyp":
            return "video/mp4"
        provided = (content_type or "").split(";", 1)[0].strip().lower()
        if provided and provided != "application/octet-stream":
            return provided
        return mimetypes.guess_type(file_name)[0] or "application/octet-stream"
