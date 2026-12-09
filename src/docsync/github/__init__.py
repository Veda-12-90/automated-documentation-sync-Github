"""GitHub client interfaces and test implementations."""

from .auth import GitHubAccessToken, GitHubTokenProvider
from .client import (
    GitHubApiFailure,
    GitHubPermissionDenied,
    GitHubRateLimitExceeded,
    GitHubTokenExpired,
)
from .interfaces import (
    GitHubMaintainerPermissionChecker,
    GitHubPostApprovalWriter,
    GitHubRepositoryReader,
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
from .mock import MockGitHubClient, MockGitHubTokenProvider

__all__ = [
    "BranchResult",
    "ChangedFile",
    "CommitResult",
    "CommitRange",
    "GitHubAccessToken",
    "GitHubApiFailure",
    "GitHubMaintainerPermissionChecker",
    "GitHubPermissionDenied",
    "GitHubPostApprovalWriter",
    "GitHubRateLimitExceeded",
    "GitHubRepositoryReader",
    "GitHubTokenExpired",
    "GitHubTokenProvider",
    "MockGitHubClient",
    "MockGitHubTokenProvider",
    "PullRequestResult",
    "RepositoryFile",
    "RepositoryInfo",
]
