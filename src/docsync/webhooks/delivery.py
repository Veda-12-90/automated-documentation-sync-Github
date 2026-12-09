"""Delivery deduplication interfaces."""

from typing import Protocol


class DuplicateDeliveryStore(Protocol):
    """Records delivery IDs atomically enough to suppress duplicate processing."""

    def record_if_new(self, delivery_id: str) -> bool:
        """Return True when the delivery ID is new, otherwise False."""
        ...


class InMemoryDuplicateDeliveryStore:
    """Deterministic test implementation of delivery deduplication."""

    def __init__(self) -> None:
        self._delivery_ids: set[str] = set()

    def record_if_new(self, delivery_id: str) -> bool:
        if not delivery_id:
            raise ValueError("A delivery ID is required.")
        if delivery_id in self._delivery_ids:
            return False
        self._delivery_ids.add(delivery_id)
        return True
