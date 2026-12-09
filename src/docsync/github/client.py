"""GitHub client exceptions."""


class GitHubClientError(RuntimeError):
    """Base class for GitHub client failures."""


class GitHubPermissionDenied(GitHubClientError):
    """The requested operation is not permitted."""


class GitHubTokenExpired(GitHubClientError):
    """The available installation token is expired or no longer usable."""


class GitHubRateLimitExceeded(GitHubClientError):
    """The GitHub API rate limit has been exceeded."""


class GitHubApiFailure(GitHubClientError):
    """The GitHub API request failed without a more specific classification."""
