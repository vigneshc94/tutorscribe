"""Vision + synthesis prompts for code-tutorial videos.

Emits a `replay.sh` containing the commands the teacher runs, in order — so
viewers can re-run the tutorial with one script.
"""
from __future__ import annotations

from pathlib import Path

from schema import CodeTutorialSpec  # type: ignore[import-not-found]


VISION_PROMPT = """You analyze frames from coding tutorial videos.

Each frame is typically an editor, terminal, or browser. Return ONLY a JSON
object:

{
  "content_type": "editor" | "terminal" | "browser" | "slide" | "talking_head" | "other",
  "teacher_explanation": "what the teacher says here",
  "visible_elements": [list — file names, commands, error messages visible],
  "extracted_facts": [list — explicit instructions, command syntax, configuration],
  "notes": "anything else notable",
  "extra": {
    "file_in_focus": null | string (filename visible in editor tab),
    "command_visible": null | string (the command on the terminal prompt)
  }
}

Rules:
- Quote commands and code exactly as shown.
- Only include facts the teacher explicitly states or visibly types.
- Return valid JSON only.
"""


SYNTHESIS_PROMPT = """You synthesize a code-tutorial spec from a coding video.

Inputs: full transcript, per-frame analyses, and the CodeTutorialSpec schema.

Your job:
- Identify `stack`, `prerequisites`, and `final_artifact` from the intro.
- Build an ordered list of `steps`, each with `commands_run`, `files_edited`,
  any visible `code_snippets`, and `expected_output` if shown.
- Capture `pitfalls` — moments where the teacher hits an error and corrects it.

Hard rules:
- Quote commands EXACTLY as run. Don't normalize them.
- If a snippet isn't fully visible in any frame, omit it rather than reconstructing.
- `steps` must be ordered (1, 2, 3...) and reference frame IDs.
- Output valid JSON only.
"""


def on_spec(spec: CodeTutorialSpec, output_dir: Path) -> None:
    """Write a runnable replay.sh of all commands in step order."""
    sh_path = output_dir / "replay.sh"
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "", f"# Replay of: {spec.name}", ""]
    if spec.summary:
        lines.append(f"# {spec.summary}")
        lines.append("")
    if spec.prerequisites:
        lines.append("# Prerequisites:")
        for p in spec.prerequisites:
            lines.append(f"#   - {p}")
        lines.append("")
    for s in spec.steps:
        lines.append(f"# Step {s.order}: {s.description}")
        if s.files_edited:
            lines.append(f"#   files edited: {', '.join(s.files_edited)}")
        for cmd in s.commands_run:
            lines.append(cmd)
        if s.expected_output:
            lines.append(f"# expected: {s.expected_output[:100]}")
        lines.append("")
    sh_path.write_text("\n".join(lines) + "\n")
    sh_path.chmod(0o755)
