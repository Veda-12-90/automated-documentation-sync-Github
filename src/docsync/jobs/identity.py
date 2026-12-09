"""Deterministic job identities."""

import hashlib


def deterministic_analysis_job_id(
    repository_full_name: str,
    ref: str,
    commit_sha: str,
) -> str:
    """Create a stable identity for one repository/ref/commit analysis."""

    identity = "\n".join((repository_full_name, ref, commit_sha))
    digest = hashlib.sha256(identity.encode("utf-8")).hexdigest()
    return f"analysis-{digest}"
