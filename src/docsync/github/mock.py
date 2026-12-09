"""Credential-free mocked GitHub client and token provider."""

from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import SecretStr

from .auth import GitHubAccessToken
from .client import (
    GitHubApiFailure,
    GitHubPermissionDenied,
    GitHubRateLimitExceeded,
    GitHubTokenExpired,
)
from .models import (
    BranchResult,
    CommitResult,
    CommitRange,
    ChangedFile,
    PullRequestResult,
    RepositoryFile,
    RepositoryInfo,
)


MockBehavior = Literal[
    "success",
    "permission_denied",
    "token_expired",
    "rate_limited",
    "api_failure",
    "missing_commit",
    "diff_unavailable",
]


class MockGitHubTokenProvider:
    """Test token provider with no real credential configuration."""

    def __init__(
        self,
        *,
        behavior: MockBehavior = "success",
        expired_before_request: bool = False,
    ) -> None:
        self.behavior = behavior
        self.expired_before_request = expired_before_request

    def get_installation_token(self, installation_id: str) -> GitHubAccessToken:
        if not installation_id:
            raise GitHubPermissionDenied("An installation identifier is required.")
        if self.behavior == "permission_denied":
            raise GitHubPermissionDenied("The mock installation is not permitted.")
        if self.behavior == "token_expired":
            raise GitHubTokenExpired("The mock installation token has expired.")
        if self.behavior == "rate_limited":
            raise GitHubRateLimitExceeded("The mock API rate limit has been exceeded.")
        if self.behavior == "api_failure":
            raise GitHubApiFailure("The mock API request failed.")

        expires_at = datetime.now(UTC) - timedelta(minutes=1)
        if not self.expired_before_request:
            expires_at = datetime.now(UTC) + timedelta(hours=1)

        return GitHubAccessToken(
            value=SecretStr("mock-token-not-a-real-credential"),
            expires_at=expires_at,
        )


class MockGitHubClient:
    """Credential-free mock implementing read, permission, and write boundaries."""

    def __init__(
        self,
        *,
        behavior: MockBehavior = "success",
        maintainer: bool = True,
        changed_files: list[ChangedFile] | None = None,
        diff_available: bool = True,
    ) -> None:
        self.behavior = behavior
        self.maintainer = maintainer
        self.changed_files = changed_files
        self.diff_available = diff_available

    def get_repository(self, repository_full_name: str) -> RepositoryInfo:
        self._raise_for_failure()
        return RepositoryInfo(
            repository_full_name=repository_full_name,
            default_branch="main",
        )

    def get_file(
        self,
        repository_full_name: str,
        path: str,
        ref: str,
    ) -> RepositoryFile:
        self._raise_for_failure()
        return RepositoryFile(
            repository_full_name=repository_full_name,
            path=path,
            ref=ref,
            content="# Mock repository content",
        )

    def get_commit_range(
        self,
        repository_full_name: str,
        ref: str,
        before_sha: str,
        after_sha: str,
    ) -> CommitRange:
        self._raise_for_failure()
        return CommitRange(
            repository_full_name=repository_full_name,
            ref=ref,
            before_sha=before_sha,
            after_sha=after_sha,
            base_sha=before_sha,
        )

    def get_changed_files(
        self,
        repository_full_name: str,
        ref: str,
        before_sha: str,
        after_sha: str,
    ) -> list[ChangedFile]:
        del before_sha
        del after_sha
        self._raise_for_failure()
        if not self.diff_available:
            return [
                ChangedFile(
                    repository_full_name=repository_full_name,
                    ref=ref,
                    path="<unavailable>",
                    status="diff_unavailable",
                    diff_available=False,
                )
            ]
        if self.changed_files is not None:
            return self.changed_files
        return [
            ChangedFile(
                repository_full_name=repository_full_name,
                ref=ref,
                path="README.md",
                status="modified",
            )
        ]

    def is_maintainer(
        self,
        repository_full_name: str,
        identity: str,
    ) -> bool:
        del repository_full_name
        del identity
        if self.behavior == "permission_denied":
            raise GitHubPermissionDenied("Mock maintainer permission was denied.")
        self._raise_for_failure()
        return self.maintainer

    def create_branch(
        self,
        repository_full_name: str,
        branch_name: str,
        source_ref: str,
    ) -> BranchResult:
        self._raise_for_failure()
        return BranchResult(
            repository_full_name=repository_full_name,
            branch_name=branch_name,
            source_ref=source_ref,
        )

    def create_commit(
        self,
        repository_full_name: str,
        branch_name: str,
        patch: str,
        message: str,
    ) -> CommitResult:
        del patch
        del message
        self._raise_for_failure()
        return CommitResult(
            repository_full_name=repository_full_name,
            branch_name=branch_name,
            commit_sha="0000000000000000000000000000000000000000",
        )

    def create_pull_request(
        self,
        repository_full_name: str,
        head: str,
        base: str,
        title: str,
        body: str,
    ) -> PullRequestResult:
        del title
        del body
        self._raise_for_failure()
        return PullRequestResult(
            repository_full_name=repository_full_name,
            number=1,
            head=head,
            base=base,
        )

    def _raise_for_failure(self) -> None:
        if self.behavior == "permission_denied":
            raise GitHubPermissionDenied("Mock GitHub permission was denied.")
        if self.behavior == "token_expired":
            raise GitHubTokenExpired("The mock GitHub token has expired.")
        if self.behavior == "rate_limited":
            raise GitHubRateLimitExceeded("The mock GitHub API rate limit was exceeded.")
        if self.behavior == "api_failure":
            raise GitHubApiFailure("The mock GitHub API request failed.")
        if self.behavior == "missing_commit":
            raise GitHubApiFailure("The mock commit or comparison could not be found.")
