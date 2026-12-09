from docsync.languages import DocumentationMapping, MappingConfig
from docsync.matching import MatchStatus, MatchingInput, SourceDocumentMatcher


def test_configured_mapping_override_is_first_and_explainable():
    matcher = SourceDocumentMatcher(
        MappingConfig(
            mappings=(
                DocumentationMapping(
                    source_pattern="src/api/**",
                    documentation_path="docs/api.md",
                ),
            )
        )
    )

    match = matcher.match_one(
        MatchingInput(
            source_path="src/api/client.py",
            documentation_paths=("README.md", "docs/api.md"),
        )
    )

    assert match.status == MatchStatus.MATCHED
    assert match.documentation_path == "docs/api.md"
    assert match.evidence[0].signal == "repository_mapping_override"


def test_matching_prefers_one_unique_file_name_match():
    matcher = SourceDocumentMatcher()

    match = matcher.match_one(
        MatchingInput(
            source_path="src/auth/login.py",
            documentation_paths=("docs/auth/login.md", "docs/other.md"),
        )
    )

    assert match.status == MatchStatus.MATCHED
    assert match.documentation_path == "docs/auth/login.md"
    assert any(item.signal == "matching_file_name" for item in match.evidence)


def test_matching_reports_ambiguous_multiple_candidates():
    matcher = SourceDocumentMatcher()

    match = matcher.match_one(
        MatchingInput(
            source_path="src/common.py",
            documentation_paths=("docs/common.md", "guides/common.md"),
        )
    )

    assert match.status == MatchStatus.AMBIGUOUS
    assert match.documentation_path is None


def test_matching_reports_no_match_without_inventing_uncertainty_rules():
    matcher = SourceDocumentMatcher()

    match = matcher.match_one(
        MatchingInput(
            source_path="src/payment.py",
            documentation_paths=("docs/readme.md",),
        )
    )

    assert match.status == MatchStatus.NO_MATCH
