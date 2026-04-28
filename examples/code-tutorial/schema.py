"""Code-tutorial spec — turn a coding walkthrough into a replayable step list."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from tutorscribe.schema import Spec


class CodeStep(BaseModel):
    order: int
    description: str
    commands_run: list[str] = Field(default_factory=list)
    files_edited: list[str] = Field(
        default_factory=list,
        description="Paths or filenames the teacher edits in this step.",
    )
    code_snippets: list[str] = Field(
        default_factory=list,
        description="Snippets shown on screen — only those readable from the video.",
    )
    expected_output: Optional[str] = None
    frame_id: Optional[int] = None


class CodeTutorialSpec(Spec):
    stack: list[str] = Field(
        default_factory=list,
        description="Languages / frameworks / tools used (e.g. 'Python', 'FastAPI', 'Docker').",
    )
    prerequisites: list[str] = Field(
        default_factory=list,
        description="Things the viewer needs installed or set up beforehand.",
    )
    steps: list[CodeStep] = Field(default_factory=list)
    pitfalls: list[str] = Field(
        default_factory=list,
        description="Errors / dead ends the teacher hits and explains how to avoid.",
    )
    final_artifact: Optional[str] = Field(
        default=None,
        description="What the viewer ends up with (e.g. 'a deployed REST API').",
    )
