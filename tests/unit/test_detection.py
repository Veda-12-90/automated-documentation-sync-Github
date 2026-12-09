from docsync.detection import DetectionStatus, DocumentationDetector
from docsync.matching.models import MatchEvidence, MatchStatus, SourceDocumentMatch


class ExplicitSignalProvider:
    def evaluate(self, source_path, documentation_path):
        if source_path == "src/current.py":
            return DetectionStatus.CURRENT, ("The explicit source signal marks the documentation as current.",)
        return DetectionStatus.OUTDATED, ("The explicit source signal marks the documentation as outdated.",)


def test_missing_documentation_finding():
    matches = (
        SourceDocumentMatch(
            source_path="src/new_module.py",
            status=MatchStatus.NO_MATCH,
        ),
    )

    findings = DocumentationDetector().detect(matches)

    assert findings[0].status == DetectionStatus.MISSING
    assert findings[0].documentation_path is None


def test_explicit_outdated_and_current_signals():
    detector = DocumentationDetector()
    matches = (
        SourceDocumentMatch(
            source_path="src/current.py",
            documentation_path="docs/current.md",
            status=MatchStatus.MATCHED,
        ),
        SourceDocumentMatch(
            source_path="src/old.py",
            documentation_path="docs/old.md",
            status=MatchStatus.MATCHED,
        ),
    )

    findings = detector.detect(matches, ExplicitSignalProvider())

    assert findings[0].status == DetectionStatus.CURRENT
    assert findings[1].status == DetectionStatus.OUTDATED


def test_missing_outdated_rule_is_ambiguous_not_guessed():
    match = SourceDocumentMatch(
        source_path="src/unknown.py",
        documentation_path="docs/unknown.md",
        status=MatchStatus.MATCHED,
    )

    finding = DocumentationDetector().detect((match,))[0]

    assert finding.status == DetectionStatus.AMBIGUOUS
    assert "No approved outdated-documentation rule" in finding.evidence[0]


def test_unsupported_match_is_explicit():
    match = SourceDocumentMatch(
        source_path="src/unknown.xyz",
        status=MatchStatus.UNSUPPORTED,
        evidence=(
            MatchEvidence(
                signal="language_adapter",
                detail="No configured language adapter.",
            ),
        ),
    )

    finding = DocumentationDetector().detect((match,))[0]

    assert finding.status == DetectionStatus.UNSUPPORTED
