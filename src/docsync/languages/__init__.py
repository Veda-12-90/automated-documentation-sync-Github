"""Configurable language and documentation artifact interfaces."""

from .adapters import (
    AmbiguousArtifact,
    ArtifactAdapter,
    ArtifactClassification,
    ArtifactStatus,
    UnsupportedArtifact,
)
from .config import DocumentationMapping, MappingConfig

__all__ = [
    "AmbiguousArtifact",
    "ArtifactAdapter",
    "ArtifactClassification",
    "ArtifactStatus",
    "DocumentationMapping",
    "MappingConfig",
    "UnsupportedArtifact",
]
