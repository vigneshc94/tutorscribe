# Code-tutorial example

Turn a coding walkthrough video into an ordered, replayable list of steps —
including a `replay.sh` you can actually run.

## Run

```bash
tutorscribe run videos/fastapi-101.mp4 \
    --schema examples/code-tutorial/schema.py
```

Outputs in `outputs/fastapi-101/`:

- `spec.yaml` — full tutorial spec with steps, commands, files edited
- `replay.sh` — chronological shell script of every command the teacher ran
- `frame_analyses.jsonl` / `transcript.json` — debugging artefacts

## Behaviour

The vision prompt is tuned to read terminals and editors. Commands are
quoted exactly — no normalization, no reformatting. If the teacher typos
a command and corrects it, both versions land in the spec (with a `pitfalls`
note flagging the error).

`replay.sh` is the practical output: a one-script reproduction of the tutorial.
Read it before running blindly — `set -euo pipefail` will trip on any step where
the LLM misread a command.
