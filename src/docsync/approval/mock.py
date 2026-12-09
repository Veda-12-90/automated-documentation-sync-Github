"""Deterministic maintainer authorizer test double."""

from .authorization import (
    AuthorizationDecision,
    AuthorizationResult,
)


class MockMaintainerAuthorizer:
    def __init__(self, *, authorized_ids: tuple[str, ...] = ()) -> None:
        self.authorized_ids = frozenset(authorized_ids)

    def authorize(
        self,
        repository_full_name: str,
        reviewer_identity: str,
    ) -> AuthorizationResult:
        decision = (
            AuthorizationDecision.AUTHORIZED
            if reviewer_identity in self.authorized_ids
            else AuthorizationDecision.UNAUTHORIZED
        )
        return AuthorizationResult(
            decision=decision,
            reviewer_identity=reviewer_identity,
            repository_full_name=repository_full_name,
        )
