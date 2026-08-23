"""Encrypt Local API keys with an application-local AES-256-GCM key."""

from __future__ import annotations

import base64
import os
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class SecretCipher:
    prefix = "AESGCM:"
    associated_data = b"agent-lab-local:model-config:v1"

    def __init__(self, key_path: str | Path = "data/secrets/model-config.key") -> None:
        self.key_path = Path(key_path)
        self._key = self._load_or_create_key()

    def _load_or_create_key(self) -> bytes:
        if self.key_path.exists():
            key = self.key_path.read_bytes()
            if len(key) != 32:
                raise RuntimeError("invalid Local model configuration key")
            return key
        self.key_path.parent.mkdir(parents=True, exist_ok=True)
        key = AESGCM.generate_key(bit_length=256)
        descriptor = os.open(self.key_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as target:
            target.write(key)
        return key

    def encrypt(self, value: str) -> str:
        nonce = os.urandom(12)
        encrypted = AESGCM(self._key).encrypt(
            nonce, value.encode("utf-8"), self.associated_data
        )
        return self.prefix + base64.b64encode(nonce + encrypted).decode("ascii")

    def decrypt(self, value: str) -> str:
        if not value.startswith(self.prefix):
            raise ValueError("unsupported encrypted secret format")
        payload = base64.b64decode(value[len(self.prefix) :])
        plain = AESGCM(self._key).decrypt(payload[:12], payload[12:], self.associated_data)
        return plain.decode("utf-8")

    @staticmethod
    def mask(value: str | None) -> str | None:
        return f"********{value[-4:]}" if value else None
