"""Outdated and missing documentation detection boundaries."""

from .models import DetectionFinding, DetectionStatus
from .detector import DocumentationDetector, OutdatedSignalProvider

__all__ = [
    "DetectionFinding",
    "DetectionStatus",
    "DocumentationDetector",
    "OutdatedSignalProvider",
]
