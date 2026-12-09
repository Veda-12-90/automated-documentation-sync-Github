"""Fail-closed patch scope validation."""

from enum import Enum
from fnmatch import fnmatch
import re
from typing import Protocol

from pydantic import BaseModel, ConfigDict


class PatchScopeStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    UNSUPPORTED = "unsupported"


class PatchScopeResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: PatchScopeStatus
    message: str


class CommentSpanAdapter(Protocol):
    def allows_comment_only_patch(self, path: str, patch: str) -> bool | None:
        """Return True/False or None when the span cannot be established."""
        ...


class PatchScopeValidator:
    """Reject source patches unless a supported comment/docstring adapter confirms scope."""

    DOCUMENTATION_SUFFIXES = (
        ".md",
        ".markdown",
        ".rst",
        ".adoc",
        ".yaml",
        ".yml",
        ".json",
        ".toml",
    )

    def __init__(
        self,
        *,
        comment_adapters: dict[str, CommentSpanAdapter] | None = None,
    ) -> None:
        self.comment_adapters = comment_adapters or {}

    def validate(self, patch: str) -> PatchScopeResult:
        if not patch or "--- " not in patch or "+++ " not in patch:
            return PatchScopeResult(
                status=PatchScopeStatus.FAILED,
                message="Patch is missing a unified diff with source/target headers.",
            )

        changed_paths = re.findall(r"^\+\+\+ b/(.+)$", patch, flags=re.MULTILINE)
        if not changed_paths:
            return PatchScopeResult(
                status=PatchScopeStatus.FAILED,
                message="Patch does not identify any changed target path.",
            )

        for path in changed_paths:
            if path.lower().endswith(self.DOCUMENTATION_SUFFIXES):
                continue

            adapter = self.comment_adapters.get(path)
            if adapter is None:
                for configured_path, candidate in self.comment_adapters.items():
                    if fnmatch(path, configured_path) or configured_path == "*":
                        adapter = candidate
                        break
            if adapter is None:
                return PatchScopeResult(
                    status=PatchScopeStatus.UNSUPPORTED,
                    message=f"No comment/docstring adapter is configured for '{path}'.",
                )
            result = adapter.allows_comment_only_patch(path, patch)
            if result is not True:
                return PatchScopeResult(
                    status=PatchScopeStatus.FAILED,
                    message=f"The patch for '{path}' is not established as comment/docstring-only.",
                )

        return PatchScopeResult(
            status=PatchScopeStatus.PASSED,
            message="Patch changes are limited to supported documentation artifacts.",
        )
