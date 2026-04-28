"""Generic data models. Domain examples subclass `Spec` with their own fields."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


class FrameMeta(BaseModel):
    """Metadata for a single extracted key frame."""

    frame_id: int
    timestamp_seconds: float
    image_path: str
    transcript_context: str = Field(
        default="",
        description="Transcript text in a window around this frame.",
    )


class FrameAnalysis(BaseModel):
    """Domain-agnostic vision analysis for one key frame.

    Captures *what is on the screen* and *what the teacher says about it*. Domain
    examples can extend this if they need extra fields (e.g. trading subclasses
    may add `instrument`, recipe subclasses may add `ingredient_visible`).
    """

    frame_id: int
    timestamp_seconds: float
    image_path: str

    content_type: str = Field(
        description="Coarse classification, e.g. 'demo', 'slide', 'talking_head', 'other'.",
    )
    teacher_explanation: str = Field(
        default="",
        description="Short paraphrase of what the teacher says around this moment.",
    )
    visible_elements: list[str] = Field(
        default_factory=list,
        description="Things visible on screen (UI elements, drawn annotations, indicators).",
    )
    extracted_facts: list[str] = Field(
        default_factory=list,
        description="Explicit facts/rules/steps the teacher states at this moment.",
    )
    notes: str = ""
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Optional domain-specific fields the schema may want to keep.",
    )


class Spec(BaseModel):
    """Base class for any domain spec. Subclass this with your own fields.

    The framework guarantees that `name`, `summary`, and `source_video` are
    always populated. Everything else is up to your schema.
    """

    name: str = Field(description="Concise human-readable name for the spec.")
    summary: str = Field(description="One-paragraph overview.")
    source_video: str = Field(default="", description="Path or URL of the source video.")
    duration_seconds: Optional[float] = None
    example_frame_ids: list[int] = Field(
        default_factory=list,
        description="Frame IDs that best illustrate the content of this spec.",
    )
    extra: dict[str, Any] = Field(
        default_factory=dict,
        description="Domain-specific bag for fields the synthesis stage emits.",
    )
