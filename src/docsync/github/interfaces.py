"""Separate read, permission-check, and post-approval write interfaces."""

from typing import Protocol

from .models import (
    BranchResult,
    CommitResult,
    CommitRange,
    ChangedFile,
    PullRequestResult,
    RepositoryFile,
    RepositoryInfo,
)


class GitHubRepositoryReader(Protocol):
    """Read-only repository operations."""

    # DR-06 remains unresolved for force-push, deleted-ref, truncated-diff,
    # and exact GitHub App permission behavior. Implementations must surface
    # those conditions explicitly rather than assigning policy here.

    def get_repository(self, repository_full_name: str) -> RepositoryInfo:
        """Return repository metadata."""
        ...

    def get_file(
        self,
        repository_full_name: str,
        path: str,
        ref: str,
    ) -> RepositoryFile:
        """Return a repository file for an explicit ref."""
        ...

    def get_commit_range(
        self,
        repository_full_name: str,
        ref: str,
        before_sha: str,
        after_sha: str,
    ) -> CommitRange:
        """Return immutable commit-range metadata."""
        ...

    def get_changed_files(
        self,
        repository_full_name: str,
        ref: str,
        before_sha: str,
        after_sha: str,
    ) -> list[ChangedFile]:
        """Return normalized changed files, or an explicit unavailable-diff result."""
        ...


class GitHubMaintainerPermissionChecker(Protocol):
    """Maintainer authorization check."""

    def is_maintainer(
        self,
        repository_full_name: str,
        identity: str,
    ) -> bool:
        """Return whether identity is authorized for this repository."""
        ...


class GitHubPostApprovalWriter(Protocol):
    """Write operations that require prior approval in the application workflow."""

    def create_branch(
        self,
        repository_full_name: str,
        branch_name: str,
        source_ref: str,
    ) -> BranchResult:
        """Create a branch from an explicit source ref."""
        ...

    def create_commit(
        self,
        repository_full_name: str,
        branch_name: str,
        patch: str,
        message: str,
    ) -> CommitResult:
        """Create a commit on an existing branch."""
        ...

    def create_pull_request(
        self,
        repository_full_name: str,
        head: str,
        base: str,
        title: str,
        body: str,
    ) -> PullRequestResult:
        """Create a pull request."""
        ...
