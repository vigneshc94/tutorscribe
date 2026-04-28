"""Pipeline orchestrator. Runs the four stages in order, with per-stage caching."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional, Type

from rich.console import Console

from . import frames as frames_stage
from . import synthesize as synthesize_stage
from . import transcribe as transcribe_stage
from . import vision as vision_stage
from .schema import Spec

console = Console()


@dataclass
class Config:
    vision_model: str = "claude-sonnet-4-6"
    synthesis_model: str = "claude-sonnet-4-6"
    whisper_model: str = "base"
    scene_threshold: float = 27.0
    max_frames: int = 400
    transcript_window_seconds: float = 15.0


VALID_STAGES = ("frames", "transcribe", "analyze", "synthesize", "all")


def run_pipeline(
    video_path: Path,
    output_dir: Path,
    spec_class: Type[Spec],
    config: Config,
    *,
    vision_system_prompt: Optional[str] = None,
    synthesis_system_prompt: Optional[str] = None,
    stage: str = "all",
    on_spec: Optional[Callable[[Spec, Path], None]] = None,
) -> Optional[Spec]:
    """Run the pipeline. Returns the final Spec instance when synthesis runs.

    `on_spec` is an optional callback invoked after synthesis with the (spec,
    output_dir) — domain examples use it to emit starter files (e.g. Pine Script).
    """
    if stage not in VALID_STAGES:
        raise ValueError(f"stage must be one of {VALID_STAGES}, got {stage!r}")

    output_dir.mkdir(parents=True, exist_ok=True)

    # ----- Stage 1: frames -----
    audio_path, frame_metas = frames_stage.run(
        video_path,
        output_dir,
        scene_threshold=config.scene_threshold,
        max_frames=config.max_frames,
    )
    if stage == "frames":
        return None

    # ----- Stage 2: transcribe -----
    transcript = transcribe_stage.run(audio_path, output_dir, model_name=config.whisper_model)
    if stage == "transcribe":
        return None

    # ----- Stage 3: vision -----
    analyses = vision_stage.run(
        frame_metas,
        transcript,
        output_dir,
        model=config.vision_model,
        system_prompt=vision_system_prompt,
        transcript_window_seconds=config.transcript_window_seconds,
    )
    if stage == "analyze":
        return None

    # ----- Stage 4: synthesize -----
    spec = synthesize_stage.run(
        transcript,
        analyses,
        output_dir,
        spec_class=spec_class,
        model=config.synthesis_model,
        system_prompt=synthesis_system_prompt,
        source_video=str(video_path),
    )

    if on_spec is not None:
        on_spec(spec, output_dir)

    return spec
