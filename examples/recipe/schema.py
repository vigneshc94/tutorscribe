"""Recipe spec — turn a cooking video into a structured recipe card."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from tutorscribe.schema import Spec


class Ingredient(BaseModel):
    name: str
    quantity: Optional[str] = Field(default=None, description="e.g. '2 cups', '300g'")
    notes: Optional[str] = Field(default=None, description="e.g. 'finely chopped'")


class Step(BaseModel):
    order: int
    instruction: str
    technique: Optional[str] = Field(
        default=None,
        description="Cooking technique used (e.g. 'sauté', 'braise', 'fold').",
    )
    duration_minutes: Optional[float] = None
    frame_id: Optional[int] = None


class RecipeSpec(Spec):
    servings: Optional[int] = None
    total_time_minutes: Optional[float] = None
    cuisine: Optional[str] = None
    equipment_needed: list[str] = Field(default_factory=list)
    ingredients: list[Ingredient] = Field(default_factory=list)
    steps: list[Step] = Field(default_factory=list)
    technique_notes: list[str] = Field(
        default_factory=list,
        description="Tips, warnings, or technique callouts the teacher emphasizes.",
    )
