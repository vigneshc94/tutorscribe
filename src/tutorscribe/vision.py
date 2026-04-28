"""Stage 3 — frame-by-frame vision analysis via Claude.

For each key frame, sends:
  - the frame image (auto-downscaled for token efficiency)
  - the transcript text in a window around the frame's timestamp
  - a domain-supplied vision prompt that describes the schema to fill

Per-frame results are appended to `frame_analyses.jsonl` so re-runs are cheap
and a single failed frame doesn't waste prior work.
"""
from __future__ import annotations

import base64
import json
from io import BytesIO
from pathlib import Path
from typing import Any

from anthropic import Anthropic
from PIL import Image
from rich.console import Console
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from tenacity import retry, stop_after_attempt, wait_exponential

from .schema import FrameAnalysis, FrameMeta
from .transcribe import transcript_window

console = Console()


GENERIC_VISION_SYSTEM_PROMPT = """You analyze frames from instructional / tutorial videos.

For each frame you receive an image and a transcript window of what the teacher
says around this moment. Return ONLY a JSON object matching this schema:

{
  "content_type": "demo" | "slide" | "talking_head" | "diagram" | "other",
  "teacher_explanation": "short paraphrase of what the teacher says here",
  "visible_elements": [list of strings describing what's on the screen],
  "extracted_facts": [list of explicit rules, steps, or claims the teacher states],
  "notes": "anything else notable",
  "extra": { ... domain-specific fields if your prompt asks for them ... }
}

Rules:
- Only populate `extracted_facts` for things the teacher EXPLICITLY states.
  Do not invent rules from visual content alone.
- Keep strings concise and specific.
- Return valid JSON only — no prose, no markdown fences.
"""


def _encode_image(image_path: Path, max_dim: int = 1568) -> tuple[str, str]:
    """Return (base64_data, media_type). Downscales if larger than max_dim."""
    with Image.open(image_path) as im:
        im = im.convert("RGB")
        if max(im.size) > max_dim:
            im.thumbnail((max_dim, max_dim), Image.LANCZOS)
        buf = BytesIO()
        im.save(buf, format="JPEG", quality=85)
        data = base64.standard_b64encode(buf.getvalue()).decode()
    return data, "image/jpeg"


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30), reraise=True)
def _call_vision(
    client: Anthropic,
    model: str,
    system_prompt: str,
    frame: FrameMeta,
    transcript_text: str,
) -> dict[str, Any]:
    b64, media_type = _encode_image(Path(frame.image_path))
    mins = int(frame.timestamp_seconds // 60)
    secs = int(frame.timestamp_seconds % 60)
    user_content: list[dict[str, Any]] = [
        {
            "type": "image",
            "source": {"type": "base64", "media_type": media_type, "data": b64},
        },
        {
            "type": "text",
            "text": (
                f"Frame timestamp: {frame.timestamp_seconds:.1f}s ({mins}m{secs:02d}s)\n\n"
                f"Transcript around this frame:\n"
                f'"""\n{transcript_text or "(no speech in this window)"}\n"""\n\n'
                "Return the JSON object per the schema."
            ),
        },
    ]
    resp = client.messages.create(
        model=model,
        max_tokens=1500,
        system=system_prompt,
        messages=[{"role": "user", "content": user_content}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()
    return _extract_json(text)


def _extract_json(text: str) -> dict[str, Any]:
    if text.startswith("```"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON object found in vision response: {text[:200]}")
    return json.loads(text[start : end + 1])


def run(
    frames: list[FrameMeta],
    transcript: dict[str, Any],
    work_dir: Path,
    model: str = "claude-sonnet-4-6",
    system_prompt: str | None = None,
    transcript_window_seconds: float = 15.0,
) -> list[FrameAnalysis]:
    """Run vision analysis on every frame, with per-frame caching."""
    analyses_path = work_dir / "frame_analyses.jsonl"
    cache: dict[int, FrameAnalysis] = {}

    if analyses_path.exists():
        for line in analyses_path.read_text().splitlines():
            if not line.strip():
                continue
            obj = json.loads(line)
            cache[obj["frame_id"]] = FrameAnalysis(**obj)
        console.log(f"[dim]Loaded {len(cache)} cached frame analyses[/dim]")

    todo = [f for f in frames if f.frame_id not in cache]
    console.log(f"Analyzing {len(todo)} frames (already cached: {len(cache)})")

    if todo:
        client = Anthropic()
        sp = system_prompt or GENERIC_VISION_SYSTEM_PROMPT
        with analyses_path.open("a") as out, Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("{task.completed}/{task.total}"),
            console=console,
        ) as progress:
            task = progress.add_task("Vision analysis", total=len(todo))
            for frame in todo:
                ctx = transcript_window(transcript, frame.timestamp_seconds, transcript_window_seconds)
                try:
                    raw = _call_vision(client, model, sp, frame, ctx)
                    analysis = FrameAnalysis(
                        frame_id=frame.frame_id,
                        timestamp_seconds=frame.timestamp_seconds,
                        image_path=frame.image_path,
                        content_type=raw.get("content_type", "other"),
                        teacher_explanation=raw.get("teacher_explanation", ""),
                        visible_elements=raw.get("visible_elements", []),
                        extracted_facts=raw.get("extracted_facts", []),
                        notes=raw.get("notes", ""),
                        extra=raw.get("extra", {}),
                    )
                except Exception as e:  # noqa: BLE001
                    console.log(f"[red]Frame {frame.frame_id} failed: {e}[/red]")
                    analysis = FrameAnalysis(
                        frame_id=frame.frame_id,
                        timestamp_seconds=frame.timestamp_seconds,
                        image_path=frame.image_path,
                        content_type="other",
                        notes=f"Analysis failed: {e}",
                    )
                out.write(analysis.model_dump_json() + "\n")
                out.flush()
                cache[frame.frame_id] = analysis
                progress.advance(task)

    return [cache[f.frame_id] for f in frames if f.frame_id in cache]
