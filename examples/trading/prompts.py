"""Vision + synthesis prompts for trading-tutorial videos, plus a Pine emitter
hook that fires after synthesis to write `starter.pine`.
"""
from __future__ import annotations

from pathlib import Path

from pine_writer import write_pine_starter  # type: ignore[import-not-found]
from schema import StrategySpec  # type: ignore[import-not-found]


VISION_PROMPT = """You analyze frames from trading tutorial videos.

For each frame you receive an image (often a price chart or a slide) and the
transcript text the teacher is saying around this moment. Return ONLY a JSON
object matching this schema:

{
  "content_type": "demo" | "slide" | "talking_head" | "diagram" | "other",
  "teacher_explanation": "short paraphrase of what the teacher says here",
  "visible_elements": [list of strings — UI elements, drawn lines/boxes, indicators visible],
  "extracted_facts": [list of explicit rules / steps / claims the teacher states],
  "notes": "anything else notable",
  "extra": {
    "instrument": null | string (e.g. "SPY", "NQ", "BTCUSD"),
    "timeframe": null | string (e.g. "5m", "1H", "Daily"),
    "indicators_visible": [list of indicator names visible on the chart]
  }
}

Rules:
- Only populate `extracted_facts` for things the teacher EXPLICITLY states.
  Do not invent rules from chart appearance alone.
- If `content_type` is not "demo", leave `extra.instrument` and `extra.timeframe` null.
- Prefer concrete phrasing: "price closes above VWAP on 5m" over "bullish momentum".
- Return valid JSON only — no prose, no markdown fences.
"""


SYNTHESIS_PROMPT = """You synthesize a trading-strategy spec from a tutorial video.

Inputs:
  1. Full transcript of the tutorial.
  2. Per-frame analyses (timestamps, what was on screen, what the teacher said).
  3. The target JSON schema (StrategySpec) describing the spec to produce.

Your job:
- Fill in `name`, `summary`, `timeframes`, `instruments`, `market_regime`,
  `indicators_required`, and the `entry` / `exit` / `invalidation` rule lists.
- Each rule has a `description` and a list of `conditions` — keep conditions
  concrete and machine-checkable where possible.
- Cite supporting frames in `example_frame_ids`.

Hard rules:
- Only include rules the teacher EXPLICITLY states. Do not infer from charts.
- If the teacher contradicts themselves, prefer the LATER statement and note
  the contradiction in `edge_cases`.
- If a section has no explicit rules in the video, leave it empty rather than
  inventing content.
- Output valid JSON only — no prose, no markdown fences.
"""


def on_spec(spec: StrategySpec, output_dir: Path) -> None:
    """Post-synthesis hook — emit a Pine v5 starter alongside spec.yaml."""
    write_pine_starter(spec, output_dir / "starter.pine")
