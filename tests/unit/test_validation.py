import pytest

from docsync.validation import (
    LinkCheckValidator,
    MarkdownValidator,
    PatchScopeValidator,
    SandboxPolicy,
    ValidationStatus,
)


def test_markdown_validator_valid_invalid_and_unavailable():
    assert MarkdownValidator("pass").validate("# Test").status == ValidationStatus.PASSED
    assert MarkdownValidator("fail").validate("broken").status == ValidationStatus.FAILED
    assert MarkdownValidator("unavailable").validate("# Test").status == ValidationStatus.SKIPPED


def test_link_validator_valid_invalid_and_unavailable():
    assert LinkCheckValidator("pass").validate("[x](x)").status == ValidationStatus.PASSED
    assert LinkCheckValidator("fail").validate("[x](missing)").status == ValidationStatus.FAILED
    assert LinkCheckValidator("unavailable").validate("[x](x)").status == ValidationStatus.SKIPPED


def test_patch_scope_accepts_documentation_file():
    patch = "--- a/README.md\n+++ b/README.md\n@@\n-old\n+new\n"

    result = PatchScopeValidator().validate(patch)

    assert result.status.value == "passed"


def test_patch_scope_rejects_source_change_without_adapter():
    patch = "--- a/src/app.py\n+++ b/src/app.py\n@@\n-raise RuntimeError()\n+return True\n"

    result = PatchScopeValidator().validate(patch)

    assert result.status.value == "unsupported"


class CommentOnlyAdapter:
    def __init__(self, allowed):
        self.allowed = allowed

    def allows_comment_only_patch(self, path: str, patch: str):
        del path
        del patch
        return self.allowed


@pytest.mark.parametrize(
    "allowed, expected",
    [
        (True, "passed"),
        (False, "failed"),
        (None, "failed"),
    ],
)
def test_patch_scope_comment_adapter_results(allowed, expected):
    adapter = CommentOnlyAdapter(allowed)
    patch = "--- a/src/app.py\n+++ b/src/app.py\n@@\n-# old\n+# new\n"

    result = PatchScopeValidator(comment_adapters={"*.py": adapter}).validate(patch)

    assert result.status.value == expected


def test_patch_scope_rejects_malformed_patch():
    result = PatchScopeValidator().validate("not a patch")

    assert result.status.value == "failed"


def test_sandbox_policy_denies_network_and_credentials():
    policy = SandboxPolicy()

    assert not policy.network_enabled
    assert not policy.expose_application_credentials
    assert not policy.expose_private_runtime_credentials

    with pytest.raises(ValueError):
        SandboxPolicy(network_enabled=True)
    with pytest.raises(ValueError):
        SandboxPolicy(expose_application_credentials=True)
