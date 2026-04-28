"""tutorscribe — turn tutorial videos into structured specs."""
from __future__ import annotations

__version__ = "0.1.0"

from .schema import FrameAnalysis, FrameMeta, Spec

__all__ = ["FrameAnalysis", "FrameMeta", "Spec", "__version__"]
