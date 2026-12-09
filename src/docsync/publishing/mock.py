"""Mock publishing support."""

from docsync.github.mock import MockGitHubClient

from .publisher import DocumentationPublisher


class MockCurrentCommitProvider:
    def __init__(self, commit_sha: str) -> None:
        self.commit_sha = commit_sha

    def get_current_commit_sha(
        self,
        repository_full_name: str,
        ref: str,
    ) -> str:
        del repository_full_name
        del ref
        return self.commit_sha


class MockDocumentationPublisher(DocumentationPublisher):
    def __init__(self, current_commit_sha: str) -> None:
        super().__init__(
            writer=MockGitHubClient(),
            current_commit_provider=MockCurrentCommitProvider(current_commit_sha),
        )
