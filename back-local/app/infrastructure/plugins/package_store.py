"""Safe staging and storage for manifest-only Local plugin packages."""

from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


class PluginPackageStore:
    MAX_ARCHIVE_BYTES = 20 * 1024 * 1024
    MAX_UNPACKED_BYTES = 50 * 1024 * 1024
    MAX_FILE_BYTES = 5 * 1024 * 1024
    MAX_FILES = 200

    def __init__(
        self,
        root: str | Path = "data/plugins",
        staging: str | Path = "data/plugin-staging",
    ) -> None:
        self.root = Path(root).resolve()
        self.staging = Path(staging).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.staging.mkdir(parents=True, exist_ok=True)

    def install_zip(self, payload: bytes, filename: str) -> tuple[dict[str, str], Path]:
        if not payload:
            raise ValueError("plugin package is empty")
        if len(payload) > self.MAX_ARCHIVE_BYTES:
            raise ValueError("plugin package exceeds 20 MB")
        if not filename.lower().endswith(".zip"):
            raise ValueError("only .zip manifest-only packages are supported")

        checksum = hashlib.sha256(payload).hexdigest()
        temp_dir = Path(tempfile.mkdtemp(prefix="plugin-", dir=self.staging))
        try:
            archive_path = temp_dir / "package.zip"
            archive_path.write_bytes(payload)
            self._extract(archive_path, temp_dir / "unpacked")
            manifest_path = self._find_manifest(temp_dir / "unpacked")
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if not isinstance(manifest, dict):
                raise TypeError("plugin.json must contain a JSON object")
            plugin_id = str(manifest.get("id", ""))
            version = str(manifest.get("version", ""))
            if not plugin_id or not version:
                raise ValueError("plugin.json must include id and version")
            destination = (self.root / plugin_id / version).resolve()
            if self.root not in destination.parents:
                raise ValueError("invalid plugin destination")
            if destination.exists():
                raise ValueError("plugin with the same id and version is already installed")
            package_root = manifest_path.parent
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(package_root), str(destination))
            return {"checksum": checksum, "installPath": str(destination)}, destination
        except (
            OSError,
            TypeError,
            zipfile.BadZipFile,
            UnicodeDecodeError,
            ValueError,
            json.JSONDecodeError,
        ) as error:
            raise ValueError(str(error)) from error
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    def _extract(self, archive_path: Path, destination: Path) -> None:
        destination.mkdir(parents=True, exist_ok=True)
        unpacked_size = 0
        with zipfile.ZipFile(archive_path) as archive:
            members = archive.infolist()
            if len(members) > self.MAX_FILES:
                raise ValueError("plugin package contains too many files")
            for member in members:
                path = PurePosixPath(member.filename)
                if path.is_absolute() or ".." in path.parts:
                    raise ValueError("plugin package contains an unsafe path")
                if not path.parts:
                    continue
                if member.file_size > self.MAX_FILE_BYTES:
                    raise ValueError("plugin package contains an oversized file")
                unpacked_size += member.file_size
                if unpacked_size > self.MAX_UNPACKED_BYTES:
                    raise ValueError("plugin package expands beyond 50 MB")
                target = (destination / Path(*path.parts)).resolve()
                if destination not in target.parents and target != destination:
                    raise ValueError("plugin package contains an unsafe path")
                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with archive.open(member) as source, target.open("wb") as output:
                        shutil.copyfileobj(source, output, length=1024 * 1024)

    @staticmethod
    def _find_manifest(root: Path) -> Path:
        candidates = [path for path in root.rglob("plugin.json") if path.is_file()]
        if len(candidates) != 1:
            raise ValueError("plugin package must contain exactly one plugin.json")
        return candidates[0]
