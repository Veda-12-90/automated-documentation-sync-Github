"""Configurable source/documentation change classification."""

from .classification import (
    ArtifactKind,
    ArtifactStatus,
    ClassifiedArtifact,
    ChangeGateResult,
)
from .registry import (
    AmbiguousArtifactAdapter,
    ArtifactAdapter,
    ConfigurableArtifactRegistry,
    UnsupportedArtifact,
)
from .gate import evaluate_change_gate

__all__ = [
    "ArtifactKind",
    "ArtifactStatus",
    "ArtifactAdapter",
    "AmbiguousArtifactAdapter",
    "ChangeGateResult",
    "ClassifiedArtifact",
    "ConfigurableArtifactRegistry",
    "UnsupportedArtifact",
    "evaluate_change_gate",
]
