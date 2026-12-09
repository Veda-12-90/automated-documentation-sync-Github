"""Provider-neutral GitHub operation result models."""

from pydantic import BaseModel, ConfigDict, Field


GitHubModelConfig = ConfigDict(extra="forbid", frozen=True)


class RepositoryInfo(BaseModel):
    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    default_branch: str = Field(min_length=1)


class RepositoryFile(BaseModel):
    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    path: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    content: str


class BranchResult(BaseModel):
    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    branch_name: str = Field(min_length=1)
    source_ref: str = Field(min_length=1)


class CommitResult(BaseModel):
    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    branch_name: str = Field(min_length=1)
    commit_sha: str = Field(min_length=1)


class PullRequestResult(BaseModel):
    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    number: int = Field(gt=0)
    head: str = Field(min_length=1)
    base: str = Field(min_length=1)


class CommitRange(BaseModel):
    """Immutable commit range metadata for a repository/ref."""

    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    before_sha: str = Field(min_length=1)
    after_sha: str = Field(min_length=1)
    base_sha: str = Field(min_length=1)


class ChangedFile(BaseModel):
    """Normalized changed-file record."""

    model_config = GitHubModelConfig

    repository_full_name: str = Field(min_length=1)
    ref: str = Field(min_length=1)
    path: str = Field(min_length=1)
    status: str = Field(min_length=1)
    previous_path: str | None = None
    diff_available: bool = True
