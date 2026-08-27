"""Plugin package infrastructure adapters."""

from .manifest_validator import ManifestValidationError, ManifestValidator

__all__ = ["ManifestValidationError", "ManifestValidator"]
