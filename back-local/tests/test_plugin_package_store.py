from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest

from app.infrastructure.plugins.package_store import PluginPackageStore


def _zip(entries: dict[str, bytes]) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)
    return stream.getvalue()


def _manifest() -> bytes:
    return json.dumps(
        {
            "id": "demo-plugin",
            "name": "Demo",
            "version": "1.0.0",
            "apiVersion": "local.plugin/v1",
            "entrypoint": "manifest-only",
            "tools": ["search_local_resources"],
            "skills": [{"id": "demo", "name": "Demo", "tools": ["search_local_resources"]}],
            "permissions": {"resourceRead": True},
        }
    ).encode()


def test_store_extracts_safe_zip_to_plugin_version_directory(tmp_path: Path) -> None:
    store = PluginPackageStore(tmp_path / "plugins", tmp_path / "staging")

    artifact, destination = store.install_zip(
        _zip({"plugin.json": _manifest(), "README.md": b"demo"}), "demo.zip"
    )

    assert destination == (tmp_path / "plugins" / "demo-plugin" / "1.0.0").resolve()
    assert (destination / "plugin.json").exists()
    assert len(artifact["checksum"]) == 64


def test_store_rejects_path_traversal(tmp_path: Path) -> None:
    store = PluginPackageStore(tmp_path / "plugins", tmp_path / "staging")

    with pytest.raises(ValueError, match="unsafe path"):
        store.install_zip(_zip({"../plugin.json": _manifest()}), "demo.zip")


def test_store_requires_exactly_one_manifest(tmp_path: Path) -> None:
    store = PluginPackageStore(tmp_path / "plugins", tmp_path / "staging")

    with pytest.raises(ValueError, match="exactly one plugin.json"):
        store.install_zip(_zip({"README.md": b"missing"}), "demo.zip")
