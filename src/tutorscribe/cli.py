"""Command-line entry point: `tutorscribe run <video> --schema <path>`."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Callable, Optional, Type

import click
from dotenv import load_dotenv

from .pipeline import VALID_STAGES, Config, run_pipeline
from .schema import Spec


def _load_module_from_path(path: Path):
    # Put the example directory on sys.path so sibling modules
    # (schema.py, prompts.py, pine_writer.py) can import each other.
    parent = str(path.parent.resolve())
    if parent not in sys.path:
        sys.path.insert(0, parent)
    spec_loader = importlib.util.spec_from_file_location(path.stem, path)
    if spec_loader is None or spec_loader.loader is None:
        raise click.ClickException(f"Cannot load module from {path}")
    module = importlib.util.module_from_spec(spec_loader)
    sys.modules[path.stem] = module
    spec_loader.loader.exec_module(module)
    return module


def _resolve_spec_class(schema_module) -> Type[Spec]:
    """Find the first Spec subclass exported by a schema module."""
    candidates = [
        v
        for v in vars(schema_module).values()
        if isinstance(v, type) and issubclass(v, Spec) and v is not Spec
    ]
    if not candidates:
        raise click.ClickException(
            "Schema module must define at least one Spec subclass. "
            "Got nothing — see `examples/trading/schema.py` for a working example."
        )
    return candidates[0]


def _load_prompts(schema_path: Path) -> tuple[Optional[str], Optional[str], Optional[Callable]]:
    """If a `prompts.py` lives next to the schema, load (vision, synthesis, on_spec)."""
    prompts_file = schema_path.parent / "prompts.py"
    if not prompts_file.exists():
        return None, None, None
    mod = _load_module_from_path(prompts_file)
    return (
        getattr(mod, "VISION_PROMPT", None),
        getattr(mod, "SYNTHESIS_PROMPT", None),
        getattr(mod, "on_spec", None),
    )


def _config_from_env() -> Config:
    return Config(
        vision_model=os.environ.get("CLAUDE_VISION_MODEL", "claude-sonnet-4-6"),
        synthesis_model=os.environ.get("CLAUDE_SYNTHESIS_MODEL", "claude-sonnet-4-6"),
        whisper_model=os.environ.get("WHISPER_MODEL", "base"),
        scene_threshold=float(os.environ.get("SCENE_THRESHOLD", "27")),
        max_frames=int(os.environ.get("MAX_FRAMES", "400")),
        transcript_window_seconds=float(os.environ.get("TRANSCRIPT_WINDOW_SECONDS", "15")),
    )


@click.group()
def cli() -> None:
    """tutorscribe — turn tutorial videos into structured specs."""


@cli.command()
@click.argument("video", type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option(
    "--schema",
    "schema_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Path to a Python file defining a Spec subclass (and optional sibling prompts.py).",
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Where to write outputs. Defaults to outputs/<video-stem>/",
)
@click.option(
    "--stage",
    type=click.Choice(VALID_STAGES),
    default="all",
    help="Run only one stage. Useful for debugging.",
)
def run(video: Path, schema_path: Path, output_dir: Optional[Path], stage: str) -> None:
    """Run the full pipeline (or one stage) on a video."""
    load_dotenv()
    if not os.environ.get("ANTHROPIC_API_KEY") and stage in ("analyze", "synthesize", "all"):
        raise click.ClickException("ANTHROPIC_API_KEY not set. Copy .env.example to .env and edit it.")

    schema_module = _load_module_from_path(schema_path)
    spec_class = _resolve_spec_class(schema_module)
    vision_prompt, synthesis_prompt, on_spec = _load_prompts(schema_path)

    out = output_dir or Path("outputs") / video.stem
    config = _config_from_env()

    run_pipeline(
        video_path=video,
        output_dir=out,
        spec_class=spec_class,
        config=config,
        vision_system_prompt=vision_prompt,
        synthesis_system_prompt=synthesis_prompt,
        stage=stage,
        on_spec=on_spec,
    )


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
