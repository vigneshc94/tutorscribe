"""Stage 2 — transcribe audio with Whisper (local, free).

Outputs `transcript.json` containing segments with `[start, end, text]`. Provides
a helper `transcript_window(transcript, ts, window=15)` that returns the text
spoken in a window around a given timestamp — used by the vision stage.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import whisper
from rich.console import Console

console = Console()


def run(audio_path: Path, work_dir: Path, model_name: str = "base") -> dict[str, Any]:
    """Transcribe audio with Whisper. Cached to `transcript.json`."""
    out_path = work_dir / "transcript.json"
    if out_path.exists():
        console.log(f"[dim]Transcript cached: {out_path}[/dim]")
        return json.loads(out_path.read_text())

    console.log(f"Loading Whisper model: {model_name}")
    model = whisper.load_model(model_name)
    console.log("Transcribing…")
    result = model.transcribe(str(audio_path), verbose=False)

    # Slim down — keep only what later stages need.
    out = {
        "text": result.get("text", ""),
        "language": result.get("language"),
        "segments": [
            {
                "id": s["id"],
                "start": s["start"],
                "end": s["end"],
                "text": s["text"].strip(),
            }
            for s in result.get("segments", [])
        ],
    }
    out_path.write_text(json.dumps(out, indent=2))
    console.log(f"[green]Transcribed {len(out['segments'])} segments[/green]")
    return out


def transcript_window(transcript: dict[str, Any], ts: float, window: float = 15.0) -> str:
    """Return joined text of segments overlapping [ts - window, ts + window]."""
    lo = ts - window
    hi = ts + window
    chunks: list[str] = []
    for seg in transcript.get("segments", []):
        if seg["end"] < lo:
            continue
        if seg["start"] > hi:
            break
        chunks.append(seg["text"])
    return " ".join(chunks).strip()
