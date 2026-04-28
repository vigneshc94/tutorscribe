"""Stage 1 — extract audio and key frames from a video.

Local, free. Uses ffmpeg for audio extraction and PySceneDetect for content-aware
key frame selection. Outputs are checkpointed: re-running this stage skips work
if both `audio.wav` and at least one frame already exist.
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

from rich.console import Console
from scenedetect import ContentDetector, SceneManager, open_video

from .schema import FrameMeta

console = Console()


def extract_audio(video_path: Path, out_path: Path) -> Path:
    """Extract mono 16kHz WAV via ffmpeg — the format Whisper prefers."""
    if out_path.exists() and out_path.stat().st_size > 0:
        console.log(f"[dim]Audio cached: {out_path}[/dim]")
        return out_path

    console.log(f"Extracting audio → {out_path}")
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-sample_fmt",
        "s16",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    return out_path


def detect_scenes(video_path: Path, threshold: float = 27.0) -> list[float]:
    """Return list of (start_seconds) for each detected scene."""
    video = open_video(str(video_path))
    sm = SceneManager()
    sm.add_detector(ContentDetector(threshold=threshold))
    sm.detect_scenes(video=video, show_progress=False)
    scenes = sm.get_scene_list()
    return [s[0].get_seconds() for s in scenes]


def extract_frame_at(video_path: Path, ts: float, out_path: Path) -> None:
    """Extract a single JPEG frame at the given timestamp via ffmpeg."""
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{ts:.3f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-q:v",
        "3",
        str(out_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def run(
    video_path: Path,
    work_dir: Path,
    scene_threshold: float = 27.0,
    max_frames: int = 400,
) -> tuple[Path, list[FrameMeta]]:
    """Extract audio + key frames. Returns (audio_path, frame_metas)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(exist_ok=True)
    audio_path = work_dir / "audio.wav"
    meta_path = work_dir / "frames.json"

    extract_audio(video_path, audio_path)

    if meta_path.exists():
        existing = [FrameMeta(**m) for m in json.loads(meta_path.read_text())]
        if existing and all(Path(m.image_path).exists() for m in existing):
            console.log(f"[dim]Frames cached: {len(existing)} frames[/dim]")
            return audio_path, existing

    console.log(f"Detecting scenes (threshold={scene_threshold})…")
    timestamps = detect_scenes(video_path, scene_threshold)
    if not timestamps:
        # No scene cuts detected — sample one frame every 30s as a fallback.
        # (Probably a static talking-head video.)
        from contextlib import suppress

        with suppress(Exception):
            video = open_video(str(video_path))
            duration = video.duration.get_seconds()
            step = 30.0
            timestamps = [t for t in _frange(0.0, duration, step)]

    if len(timestamps) > max_frames:
        console.log(
            f"[yellow]Detected {len(timestamps)} scenes; capping to MAX_FRAMES={max_frames}[/yellow]"
        )
        # Evenly subsample to cap frames.
        step = len(timestamps) / max_frames
        timestamps = [timestamps[int(i * step)] for i in range(max_frames)]

    metas: list[FrameMeta] = []
    for i, ts in enumerate(timestamps):
        img_path = frames_dir / f"frame_{i:04d}_{int(ts):06d}.jpg"
        if not img_path.exists():
            extract_frame_at(video_path, ts, img_path)
        metas.append(FrameMeta(frame_id=i, timestamp_seconds=ts, image_path=str(img_path)))

    meta_path.write_text(json.dumps([m.model_dump() for m in metas], indent=2))
    console.log(f"[green]Extracted {len(metas)} key frames[/green]")
    return audio_path, metas


def _frange(start: float, stop: float, step: float):
    x = start
    while x < stop:
        yield x
        x += step
