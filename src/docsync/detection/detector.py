"""Detection boundary for explicit source/documentation comparison signals."""

from typing import Protocol

from docsync.matching.models import MatchStatus, SourceDocumentMatch

from .models import DetectionFinding, DetectionStatus


class OutdatedSignalProvider(Protocol):
    """Supplies explicit, approved outdated/current signals."""

    def evaluate(
        self,
        source_path: str,
        documentation_path: str | None,
    ) -> tuple[DetectionStatus, tuple[str, ...]]:
        ...


class DocumentationDetector:
    """Detect findings without defining D04 rules inside the detector."""

    def detect(
        self,
        matches: tuple[SourceDocumentMatch, ...],
        signal_provider: OutdatedSignalProvider | None = None,
    ) -> tuple[DetectionFinding, ...]:
        findings: list[DetectionFinding] = []
        for match in matches:
            if match.status == MatchStatus.NO_MATCH:
                findings.append(
                    DetectionFinding(
                        source_path=match.source_path,
                        status=DetectionStatus.MISSING,
                        evidence=("No related documentation match was found.",),
                    )
                )
            elif match.status == MatchStatus.UNSUPPORTED:
                findings.append(
                    DetectionFinding(
                        source_path=match.source_path,
                        status=DetectionStatus.UNSUPPORTED,
                        evidence=("The source or documentation artifact has no configured adapter.",),
                    )
                )
            elif match.status == MatchStatus.AMBIGUOUS:
                findings.append(
                    DetectionFinding(
                        source_path=match.source_path,
                        status=DetectionStatus.AMBIGUOUS,
                        evidence=tuple(item.detail for item in match.evidence),
                    )
                )
            elif signal_provider is None:
                findings.append(
                    DetectionFinding(
                        source_path=match.source_path,
                        documentation_path=match.documentation_path,
                        status=DetectionStatus.AMBIGUOUS,
                        evidence=("No approved outdated-documentation rule was provided.",),
                    )
                )
            else:
                status, evidence = signal_provider.evaluate(
                    match.source_path,
                    match.documentation_path,
                )
                findings.append(
                    DetectionFinding(
                        source_path=match.source_path,
                        documentation_path=match.documentation_path,
                        status=status,
                        evidence=evidence,
                    )
                )
        return tuple(findings)
