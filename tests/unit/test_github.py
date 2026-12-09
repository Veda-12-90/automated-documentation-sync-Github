from datetime import UTC, datetime, timedelta

import pytest

from docsync.github import (
    GitHubApiFailure,
    GitHubPermissionDenied,
    GitHubRateLimitExceeded,
    GitHubTokenExpired,
    MockGitHubClient,
    MockGitHubTokenProvider,
)
from docsync.github.mock import MockGitHubClient


def test_mock_repository_read_operations_succeed():
    client = MockGitHubClient()

    repository = client.get_repository("owner/repository")
    file = client.get_file("owner/repository", "README.md", "main")

    assert repository.repository_full_name == "owner/repository"
    assert repository.default_branch == "main"
    assert file.path == "README.md"
    assert file.ref == "main"


def test_mock_permission_check_succeeds_and_denies():
    assert MockGitHubClient(maintainer=True).is_maintainer(
        "owner/repository",
        "maintainer",
    )
    assert not MockGitHubClient(maintainer=False).is_maintainer(
        "owner/repository",
        "contributor",
    )

    with pytest.raises(GitHubPermissionDenied):
        MockGitHubClient(behavior="permission_denied").is_maintainer(
            "owner/repository",
            "contributor",
        )


def test_mock_post_approval_write_operations_succeed():
    client = MockGitHubClient()

    branch = client.create_branch(
        "owner/repository",
        "docs/update",
        "main",
    )
    commit = client.create_commit(
        "owner/repository",
        "docs/update",
        "--- a/README.md\n+++ b/README.md\n",
        "Update documentation",
    )
    pull_request = client.create_pull_request(
        "owner/repository",
        "docs/update",
        "main",
        "Update documentation",
        "Automated documentation update",
    )

    assert branch.branch_name == "docs/update"
    assert commit.commit_sha
    assert pull_request.number == 1


@pytest.mark.parametrize(
    ("behavior", "expected_error"),
    [
        ("permission_denied", GitHubPermissionDenied),
        ("token_expired", GitHubTokenExpired),
        ("rate_limited", GitHubRateLimitExceeded),
        ("api_failure", GitHubApiFailure),
    ],
)
def test_mock_client_classifies_failures(behavior, expected_error):
    client = MockGitHubClient(behavior=behavior)

    with pytest.raises(expected_error):
        client.get_repository("owner/repository")


@pytest.mark.parametrize(
    ("behavior", "expected_error"),
    [
        ("permission_denied", GitHubPermissionDenied),
        ("token_expired", GitHubTokenExpired),
        ("rate_limited", GitHubRateLimitExceeded),
        ("api_failure", GitHubApiFailure),
    ],
)
def test_mock_token_provider_classifies_failures(behavior, expected_error):
    provider = MockGitHubTokenProvider(behavior=behavior)

    with pytest.raises(expected_error):
        provider.get_installation_token("installation-1")


def test_mock_token_is_secret_and_redacted():
    provider = MockGitHubTokenProvider()

    token = provider.get_installation_token("installation-1")
    rendered = repr(token)
    redacted = token.model_dump(mode="python")

    assert "mock-token-not-a-real-credential" not in rendered
    assert str(redacted["value"]) == "**********"
    assert token.value.get_secret_value() == "mock-token-not-a-real-credential"
    assert token.expires_at > datetime.now(UTC)


def test_mock_expired_token_result_is_rejected():
    provider = MockGitHubTokenProvider(expired_before_request=True)

    token = provider.get_installation_token("installation-1")

    assert token.expires_at < datetime.now(UTC)


def test_mock_commit_range_preserves_immutable_metadata():
    client = MockGitHubClient()

    commit_range = client.get_commit_range(
        "owner/repository",
        "refs/heads/feature",
        "1111111111111111111111111111111111111111",
        "2222222222222222222222222222222222222222",
    )

    assert commit_range.repository_full_name == "owner/repository"
    assert commit_range.ref == "refs/heads/feature"
    assert commit_range.before_sha == "1111111111111111111111111111111111111111"
    assert commit_range.after_sha == "2222222222222222222222222222222222222222"
    assert commit_range.base_sha == commit_range.before_sha


def test_mock_changed_files_are_normalized():
    from docsync.github.models import ChangedFile

    changed_files = [
        ChangedFile(
            repository_full_name="owner/repository",
            ref="refs/heads/feature",
            path="src/app.py",
            status="modified",
        )
    ]
    client = MockGitHubClient(changed_files=changed_files)

    normalized = client.get_changed_files(
        "owner/repository",
        "refs/heads/feature",
        "111111",
        "222222",
    )

    assert normalized == changed_files


def test_mock_unavailable_diff_is_explicit():
    client = MockGitHubClient(diff_available=False)

    changed_files = client.get_changed_files(
        "owner/repository",
        "refs/heads/feature",
        "111111",
        "222222",
    )

    assert len(changed_files) == 1
    assert changed_files[0].status == "diff_unavailable"
    assert not changed_files[0].diff_available


@pytest.mark.parametrize(
    "behavior",
    ["permission_denied", "token_expired", "rate_limited", "api_failure", "missing_commit"],
)
def test_commit_fetch_failures_are_explicit(behavior):
    client = MockGitHubClient(behavior=behavior)

    with pytest.raises((GitHubPermissionDenied, GitHubTokenExpired, GitHubRateLimitExceeded, GitHubApiFailure)):
        client.get_commit_range(
            "owner/repository",
            "refs/heads/main",
            "111111",
            "222222",
        )
