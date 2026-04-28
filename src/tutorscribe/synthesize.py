"""Stage 4 — synthesize transcript + per-frame analyses into a typed Spec.

The domain-specific synthesis prompt is what shapes the output. Pass it in via
the `system_prompt` argument; the framework just handles the I/O, the LLM call,
and Pydantic validation against the user-supplied schema class.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Type

import yaml
from anthropic import Anthropic
from rich.console import Console

from .schema import FrameAnalysis, Spec

console = Console()


GENERIC_SYNTHESIS_SYSTEM_PROMPT = """You synthesize structured specs from tutorial videos.

You will receive:
  1. The full transcript of a tutorial.
  2. A list of per-frame vision analyses (timestamps + what was on screen + what
     the teacher said around each frame).
  3. A JSON schema describing the spec to produce.

Return ONE JSON object that matches the schema exactly. Rules:
- Only include facts the teacher EXPLICITLY states. Do not invent details from
  visual content alone.
- Cite supporting frames in `example_frame_ids` where possible.
- Be concise: the spec should be readable in 60 seconds.
- Output valid JSON only — no prose, no markdown fences.
"""


def run(
    transcript: dict[str, Any],
    analyses: list[FrameAnalysis],
    work_dir: Path,
    spec_class: Type[Spec],
    model: str = "claude-sonnet-4-6",
    system_prompt: str | None = None,
    source_video: str = "",
) -> Spec:
    """Run synthesis. Writes `spec.yaml` to work_dir; returns the Spec instance."""
    out_yaml = work_dir / "spec.yaml"
    out_json = work_dir / "spec.json"

    schema = spec_class.model_json_schema()
    transcript_text = transcript.get("text", "")
    analyses_summary = [
        {
            "frame_id": a.frame_id,
            "ts": round(a.timestamp_seconds, 1),
            "type": a.content_type,
            "explains": a.teacher_explanation,
            "visible": a.visible_elements,
            "facts": a.extracted_facts,
            "extra": a.extra,
        }
        for a in analyses
    ]

    user_msg = (
        f"## Target schema\n```json\n{json.dumps(schema, indent=2)}\n```\n\n"
        f"## Full transcript\n\"\"\"\n{transcript_text}\n\"\"\"\n\n"
        f"## Per-frame analyses ({len(analyses_summary)} frames)\n"
        f"```json\n{json.dumps(analyses_summary, indent=2)}\n```\n\n"
        f"Produce the JSON object now."
    )

    sp = system_prompt or GENERIC_SYNTHESIS_SYSTEM_PROMPT
    client = Anthropic()
    console.log(f"Synthesizing spec ({len(analyses)} frames, {len(transcript_text)} chars)…")
    resp = client.messages.create(
        model=model,
        max_tokens=8000,
        system=sp,
        messages=[{"role": "user", "content": user_msg}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"Synthesis returned no JSON object: {text[:300]}")
    raw = json.loads(text[start : end + 1])

    if "source_video" not in raw or not raw["source_video"]:
        raw["source_video"] = source_video

    spec = spec_class(**raw)
    out_json.write_text(spec.model_dump_json(indent=2))
    out_yaml.write_text(yaml.safe_dump(spec.model_dump(), sort_keys=False, allow_unicode=True))
    console.log(f"[green]Wrote {out_yaml}[/green]")
    return spec
