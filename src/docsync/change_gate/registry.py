"""Configurable artifact adapter registry."""

from collections.abc import Callable
from dataclasses import dataclass

from .classification import ArtifactKind, ArtifactStatus, ClassifiedArtifact


@dataclass(frozen=True)
class UnsupportedArtifact(Exception):
    """Raised for a changed artifact with no configured adapter."""

    path: str

    def __str__(self) -> str:
        return f"No configured artifact adapter supports {self.path}."


@dataclass(frozen=True)
class AmbiguousArtifactAdapter(Exception):
    """Raised when an adapter cannot safely classify an artifact."""

    path: str

    def __str__(self) -> str:
        return f"The artifact at {self.path} is ambiguous."


ArtifactAdapter = Callable[[str], ArtifactKind | None]


class ConfigurableArtifactRegistry:
    """Registry with no built-in language or source inventory."""

    def __init__(self) -> None:
        self._adapters: tuple[ArtifactAdapter, ...] = ()

    def register(self, adapter: ArtifactAdapter) -> None:
        self._adapters = (*self._adapters, adapter)

    def classify(self, path: str) -> ClassifiedArtifact:
        matches: list[ArtifactKind] = []
        ambiguous = False
        for adapter in self._adapters:
            try:
                kind = adapter(path)
            except AmbiguousArtifactAdapter:
                ambiguous = True
                continue
            except UnsupportedArtifact:
                continue
            if kind is not None:
                matches.append(kind)

        unique = set(matches)
        if ambiguous:
            return ClassifiedArtifact(
                path=path,
                kind=ArtifactKind.UNKNOWN,
                status=ArtifactStatus.AMBIGUOUS,
                reason="A configured adapter could not safely classify this artifact.",
            )
        if not unique:
            return ClassifiedArtifact(
                path=path,
                kind=ArtifactKind.UNKNOWN,
                status=ArtifactStatus.UNSUPPORTED,
                reason="No configured adapter supports this artifact.",
            )
        if len(unique) > 1:
            return ClassifiedArtifact(
                path=path,
                kind=ArtifactKind.UNKNOWN,
                status=ArtifactStatus.AMBIGUOUS,
                reason="Configured adapters disagree on the artifact kind.",
            )
        return ClassifiedArtifact(
            path=path,
            kind=unique.pop(),
            status=ArtifactStatus.CLASSIFIED,
            reason="Configured adapter classified this artifact.",
        )
