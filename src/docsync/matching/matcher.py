"""Deterministic, explainable matching with explicit mapping overrides."""

from dataclasses import dataclass
from pathlib import PurePosixPath

from docsync.languages.config import MappingConfig

from .models import MatchEvidence, MatchStatus, SourceDocumentMatch


@dataclass(frozen=True)
class MatchingInput:
    source_path: str
    documentation_paths: tuple[str, ...] = ()
    identifiers: tuple[str, ...] = ()


class SourceDocumentMatcher:
    """Apply configured mappings, then evidence-based path/link/identifier matching."""

    def __init__(self, mapping_config: MappingConfig | None = None) -> None:
        self.mapping_config = mapping_config or MappingConfig()

    def match(self, inputs: tuple[MatchingInput, ...]) -> tuple[SourceDocumentMatch, ...]:
        results: list[SourceDocumentMatch] = []
        for item in inputs:
            results.append(self.match_one(item))
        return tuple(results)

    def match_one(self, item: MatchingInput) -> SourceDocumentMatch:
        evidence: list[MatchEvidence] = []

        for mapping in self.mapping_config.mappings:
            if PurePosixPath(item.source_path).match(mapping.source_pattern):
                evidence.append(
                    MatchEvidence(
                        signal="repository_mapping_override",
                        detail=f"Source pattern '{mapping.source_pattern}' maps to '{mapping.documentation_path}'.",
                    )
                )
                return SourceDocumentMatch(
                    source_path=item.source_path,
                    documentation_path=mapping.documentation_path,
                    status=MatchStatus.MATCHED,
                    evidence=tuple(evidence),
                )

        source = PurePosixPath(item.source_path)
        source_stem = source.stem.lower()
        source_parent = source.parent
        exact_matches: list[str] = []

        for documentation_path in item.documentation_paths:
            candidate = PurePosixPath(documentation_path)
            candidate_stem = candidate.stem.lower()
            if candidate_stem == source_stem:
                exact_matches.append(documentation_path)
                evidence.append(
                    MatchEvidence(
                        signal="matching_file_name",
                        detail=f"Source stem '{source_stem}' matches documentation stem '{candidate_stem}'.",
                    )
                )
            elif candidate.parent == source_parent:
                evidence.append(
                    MatchEvidence(
                        signal="directory_proximity",
                        detail=f"Documentation '{documentation_path}' shares source directory '{source_parent.as_posix()}'.",
                    )
                )
                exact_matches.append(documentation_path)

            candidate_text = documentation_path.lower()
            for identifier in item.identifiers:
                if identifier and identifier.lower() in candidate_text:
                    evidence.append(
                        MatchEvidence(
                            signal="identifier_reference",
                            detail=f"Identifier '{identifier}' appears in documentation path '{documentation_path}'.",
                        )
                    )
                    exact_matches.append(documentation_path)

        unique_matches = tuple(dict.fromkeys(exact_matches))
        if len(unique_matches) == 1:
            return SourceDocumentMatch(
                source_path=item.source_path,
                documentation_path=unique_matches[0],
                status=MatchStatus.MATCHED,
                evidence=tuple(evidence),
            )
        if len(unique_matches) > 1:
            return SourceDocumentMatch(
                source_path=item.source_path,
                status=MatchStatus.AMBIGUOUS,
                evidence=tuple(evidence),
            )
        return SourceDocumentMatch(
            source_path=item.source_path,
            status=MatchStatus.NO_MATCH,
            evidence=tuple(evidence),
        )
