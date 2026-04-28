"""Vision + synthesis prompts for cooking videos.

Optionally writes a Markdown recipe card alongside `spec.yaml` via the on_spec hook.
"""
from __future__ import annotations

from pathlib import Path

from schema import RecipeSpec  # type: ignore[import-not-found]


VISION_PROMPT = """You analyze frames from cooking tutorial videos.

For each frame, return ONLY a JSON object:

{
  "content_type": "demo" | "slide" | "talking_head" | "diagram" | "other",
  "teacher_explanation": "what the cook is saying around this moment",
  "visible_elements": [list — ingredients shown, equipment in use, plated result],
  "extracted_facts": [list — explicit quantities, durations, temperatures, technique callouts],
  "notes": "anything else notable",
  "extra": {
    "stage": null | "prep" | "cook" | "plate",
    "ingredient_in_focus": null | string
  }
}

Rules:
- Only include facts the cook explicitly says (quantities, times, temperatures).
- Don't invent ingredients from visual identification alone.
- Return valid JSON only.
"""


SYNTHESIS_PROMPT = """You synthesize a recipe spec from a cooking tutorial video.

Inputs: full transcript, per-frame analyses, and the RecipeSpec target schema.

Your job:
- Fill in `name`, `summary`, `servings`, `total_time_minutes`, `cuisine`,
  `equipment_needed`, `ingredients`, `steps`, `technique_notes`.
- `steps` must be ordered (order=1, 2, 3...) and each step should reference a
  frame_id from the per-frame analyses where useful.
- Quantities go in `ingredient.quantity`; technique callouts go in
  `step.technique` or `technique_notes`.

Hard rules:
- Only include items the cook EXPLICITLY mentions. Don't invent quantities.
- If a quantity isn't stated, set it to null rather than guessing.
- Output valid JSON only.
"""


def on_spec(spec: RecipeSpec, output_dir: Path) -> None:
    """Write a Markdown recipe card alongside spec.yaml."""
    md_path = output_dir / "recipe.md"
    lines = [f"# {spec.name}", "", spec.summary, ""]
    if spec.servings:
        lines.append(f"**Servings:** {spec.servings}")
    if spec.total_time_minutes:
        lines.append(f"**Total time:** {int(spec.total_time_minutes)} min")
    if spec.cuisine:
        lines.append(f"**Cuisine:** {spec.cuisine}")
    lines.append("")
    if spec.equipment_needed:
        lines.append("## Equipment")
        lines.extend(f"- {e}" for e in spec.equipment_needed)
        lines.append("")
    lines.append("## Ingredients")
    for ing in spec.ingredients:
        qty = f"{ing.quantity} " if ing.quantity else ""
        note = f" ({ing.notes})" if ing.notes else ""
        lines.append(f"- {qty}{ing.name}{note}")
    lines.append("")
    lines.append("## Steps")
    for s in spec.steps:
        prefix = f"{s.order}."
        suffix = f" _(frame {s.frame_id})_" if s.frame_id is not None else ""
        lines.append(f"{prefix} {s.instruction}{suffix}")
    if spec.technique_notes:
        lines.append("")
        lines.append("## Technique notes")
        lines.extend(f"- {t}" for t in spec.technique_notes)
    md_path.write_text("\n".join(lines) + "\n")
