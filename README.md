<div align="center">

# tutorscribe

**Turn tutorial videos into structured specs you can actually use.**

A 45-minute video → a typed YAML spec + a starter file in your domain's syntax. One command.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Built with Claude](https://img.shields.io/badge/built%20with-Claude-d97757.svg)](https://www.anthropic.com/)

</div>

---

## What it does

```
   video.mp4
       │
       ▼
   ┌─────────────────────────────────────────┐
   │  1. ffmpeg + scene detection            │  →  audio.wav + key frames
   │  2. Whisper transcription (local)       │  →  transcript.json
   │  3. Claude vision per frame             │  →  frame_analyses.jsonl
   │  4. Claude synthesis → typed Pydantic   │  →  spec.yaml + starter.<ext>
   └─────────────────────────────────────────┘
       │
       ▼
   spec.yaml      starter.pine / recipe.md / replay.sh / ...
```

Most "video to text" tools stop at a transcript. A transcript of a 45-minute tutorial is still 45 minutes of reading — and it doesn't tell you *what was on screen when the teacher said the important sentence*.

Tutorscribe goes further:

- **Scene-aware framing** — PySceneDetect picks frames that actually changed (chart annotations, code edits, new slides), skipping the 1,500 redundant talking-head shots.
- **Frame-grounded synthesis** — Claude vision sees each frame *plus* the transcript window around it, so it understands what the speaker is saying about *this specific moment* on screen.
- **Typed output** — you define a Pydantic schema; the synthesis stage fills in your fields. No essays, no hand-cleaning.

---

## Why this exists (the trading story)

Watch any serious amount of strategy content on YouTube and the problem is obvious: rules are scattered across 30 minutes of monologue, demonstrated on three different chart examples, and you have to rewatch four times to write them down. Then translate to Pine Script. Then realize the teacher contradicted himself in minute 22.

Tutorscribe collapses that to:

```bash
tutorscribe run videos/strategy-walkthrough.mp4 --schema examples/trading/schema.py
```

…and you get back a structured `spec.yaml` and a Pine Script v5 starter you can paste straight into TradingView.

But the same pipeline works for any video where someone explains something visually. Three example domains ship in the repo: **trading**, **cooking recipes**, **code walkthroughs**. Adding a new domain is one Python file.

---

## Quickstart — see it work in 2 minutes

### 1. Install

```bash
# Prerequisites
brew install ffmpeg            # macOS
# or: sudo apt install ffmpeg  # Ubuntu/Debian

# Clone + install
git clone https://github.com/<your-username>/tutorscribe.git
cd tutorscribe
python3 -m venv .venv && source .venv/bin/activate
pip install -e .

# API key
cp .env.example .env
# Open .env and paste your ANTHROPIC_API_KEY (get one at console.anthropic.com)
```

### 2. Drop a video into `videos/`

Anything with narration + on-screen demonstration. To test with a public YouTube video:

```bash
pip install yt-dlp
yt-dlp -f "best[height<=720]" "https://www.youtube.com/watch?v=YOUR_ID" -o videos/test.mp4
```

### 3. Run

```bash
tutorscribe run videos/test.mp4 --schema examples/trading/schema.py
```

That's it. Outputs land in `outputs/test/`.

---

## What the output looks like

### Trading example — input → output

You feed it a strategy walkthrough video. It writes:

**`outputs/test/spec.yaml`** (excerpt):

```yaml
name: Example Pullback Strategy
summary: >-
  Trade pullbacks into the higher-timeframe trend on a lower timeframe,
  with a fixed-R stop below the swing.
timeframes: ["1H", "5m"]
instruments: ["SPY", "QQQ"]
market_regime: trending
indicators_required:
  - "EMA(20)"
  - "EMA(50)"
  - "ATR(14)"
  - VWAP

entry:
  - description: 1H trend must be up
    conditions:
      - "EMA(20) > EMA(50) on 1H"
      - "price above EMA(20) on 1H"
    timeframe: "1H"
  - description: 5m pullback to EMA(20) and bullish reaction
    conditions:
      - "price touches EMA(20) on 5m"
      - "5m candle closes above its open within 3 bars of touch"
    timeframe: "5m"

exit:
  - description: Take profit at 2R
    conditions:
      - "price reaches entry + 2 * (entry - stop)"

invalidation:
  - description: Stop below the pullback swing low
    conditions:
      - "5m close below the swing low that preceded the entry signal"

risk_management:
  - "Risk 0.5% of account per trade"
  - "No more than 2 concurrent positions"
external_factors:
  - "Avoid new entries within 30m of major scheduled news"
example_frame_ids: [42, 89, 127, 201]
```

**`outputs/test/starter.pine`** (excerpt — paste-ready Pine v5):

```pine
//@version=5
// Example Pullback Strategy
// Source: videos/test.mp4
// Timeframes: 1H, 5m

indicator("Example Pullback Strategy", overlay=true)

// ----- INPUTS (auto-derived from indicators_required) -----
ema_len = input.int(20, title="EMA length", minval=1)
atr_len = input.int(14, title="ATR length", minval=1)

// ----- ENTRY RULES -----
// 1H trend must be up
//   - EMA(20) > EMA(50) on 1H
//   - price above EMA(20) on 1H
entry_0_1h_trend_must_be_up = false  // TODO: implement the conditions above
if entry_0_1h_trend_must_be_up
    alert("ENTRY: 1H trend must be up", alert.freq_once_per_bar_close)

// ----- VISUALISATION -----
plotshape(entry_0_1h_trend_must_be_up, title="ENTRY 0", style=shape.triangleup,
          location=location.belowbar, color=color.new(color.green, 0))
```

You're not staring at a blank `//@version=5` file at midnight. You have a syntactically valid skeleton with rule names, alert plumbing, and references back to the source video — ready for you to fill in the actual indicator math.

### Recipe example

Feed in a 12-minute pasta video, get back:

**`outputs/test/spec.yaml`**:
```yaml
name: Cacio e Pepe
servings: 2
total_time_minutes: 15
ingredients:
  - { name: spaghetti, quantity: "200g" }
  - { name: pecorino romano, quantity: "100g", notes: "finely grated" }
  - { name: black pepper, quantity: "2 tsp", notes: "freshly cracked, toasted" }
steps:
  - { order: 1, instruction: "Toast pepper in dry pan 30s", frame_id: 12 }
  - { order: 2, instruction: "Boil pasta in lightly salted water", frame_id: 24 }
  - { order: 3, instruction: "Reserve 1 cup pasta water before draining", frame_id: 47 }
```

**`outputs/test/recipe.md`** — clean printable card with ingredients + numbered steps.

### Code-tutorial example

Feed in a FastAPI walkthrough, get back:

**`outputs/test/spec.yaml`** with ordered steps including `commands_run`, `files_edited`, `code_snippets`, `expected_output`, plus `pitfalls` capturing every error the teacher hit and corrected.

**`outputs/test/replay.sh`** — a runnable script reproducing the tutorial command-by-command.

---

## How it stands out

| | Generic Whisper wrappers | YouTube summarizers | **tutorscribe** |
|---|:---:|:---:|:---:|
| Transcribes audio | ✅ | ✅ | ✅ |
| Reads on-screen content | ❌ | partial | ✅ |
| Extracts to typed schema | ❌ | ❌ | ✅ |
| Domain-specific starter file | ❌ | ❌ | ✅ |
| Per-frame caching (cheap re-runs) | ❌ | ❌ | ✅ |
| Bring-your-own schema | ❌ | ❌ | ✅ |
| Runs locally, you own the data | partial | ❌ | ✅ |

The Pine Script emitter is deterministic Python — no LLM call, no hidden costs. Fork it for any TradingView dialect (strategy mode, library, multi-timeframe).

---

## Cost

Tutorscribe runs Whisper and ffmpeg locally (free); the only paid stages are the Claude vision and synthesis calls.

| Setting | ~Cost per hour of video | Trade-off |
|---|---|---|
| Sonnet vision + Sonnet synthesis | $5 – $10 | Best fidelity |
| Haiku vision + Sonnet synthesis | $0.50 – $1.50 | ~80% as good for most domains |
| Haiku vision + Haiku synthesis | $0.20 – $0.50 | Use for batch runs you'll review by hand |

Run `--stage frames` first to see how many frames a video produces before committing to vision cost:

- Sonnet: roughly `frames × $0.02` (400 frames ≈ $8)
- Haiku: roughly `frames × $0.002` (400 frames ≈ $0.80)
- Synthesis: ~$0.30 per video, regardless of length

---

## Run a single stage

The pipeline checkpoints between every stage, so you can re-run only what you need:

```bash
tutorscribe run video.mp4 --schema examples/trading/schema.py --stage frames        # local, free
tutorscribe run video.mp4 --schema examples/trading/schema.py --stage transcribe    # local, free
tutorscribe run video.mp4 --schema examples/trading/schema.py --stage analyze       # paid (vision)
tutorscribe run video.mp4 --schema examples/trading/schema.py --stage synthesize    # paid (~$0.30)
```

Per-frame vision results are cached in `frame_analyses.jsonl`, so a single failed frame retries on the next run without re-paying for the others.

---

## Tuning

Edit `.env`:

| Variable | Default | What it does |
|---|---|---|
| `CLAUDE_VISION_MODEL` | `claude-sonnet-4-6` | Switch to `claude-haiku-4-5-20251001` for ~10× cheaper runs |
| `CLAUDE_SYNTHESIS_MODEL` | `claude-sonnet-4-6` | Sonnet recommended; one call per video, cost is negligible |
| `WHISPER_MODEL` | `base` | Bump to `small` or `medium` for accented speech / noisy audio |
| `SCENE_THRESHOLD` | `27` | Lower (~20) for visually dense videos, higher (~35) for talking-head heavy |
| `MAX_FRAMES` | `400` | Hard cap to bound vision cost. 400 covers most hour-long tutorials |
| `TRANSCRIPT_WINDOW_SECONDS` | `15` | Seconds of transcript context sent alongside each frame |

---

## Bring your own schema

Adding a new domain is a single Python file. Drop a Pydantic model that subclasses `Spec`:

```python
# examples/workout/schema.py
from typing import Optional
from pydantic import BaseModel, Field
from tutorscribe.schema import Spec

class Exercise(BaseModel):
    name: str
    sets: Optional[int] = None
    reps: Optional[str] = None  # "12" or "to failure"
    form_cues: list[str] = Field(default_factory=list)

class WorkoutSpec(Spec):
    duration_minutes: Optional[int] = None
    equipment: list[str] = Field(default_factory=list)
    exercises: list[Exercise] = Field(default_factory=list)
    rest_protocol: str = ""
```

Optionally drop a sibling `prompts.py` defining `VISION_PROMPT`, `SYNTHESIS_PROMPT`, and an `on_spec(spec, output_dir)` hook to emit a domain-specific starter file. See [`examples/trading/`](examples/trading/) for the full pattern.

Run:

```bash
tutorscribe run videos/leg-day.mp4 --schema examples/workout/schema.py
```

---

## Project structure

```
tutorscribe/
├── src/tutorscribe/
│   ├── schema.py           generic Spec base + frame models
│   ├── frames.py           ffmpeg + PySceneDetect (stage 1)
│   ├── transcribe.py       Whisper local (stage 2)
│   ├── vision.py           Claude per-frame, cached jsonl (stage 3)
│   ├── synthesize.py       Claude → typed YAML (stage 4)
│   ├── pipeline.py         orchestrator + --stage gate
│   └── cli.py              `tutorscribe run …`
├── examples/
│   ├── trading/            StrategySpec + Pine v5 emitter
│   ├── recipe/             RecipeSpec + recipe.md emitter
│   └── code-tutorial/      CodeTutorialSpec + replay.sh emitter
├── videos/                 (drop your .mp4 files here)
├── outputs/                (per-video results land here)
└── README.md / LICENSE / pyproject.toml / .env.example
```

---

## Limitations

The synthesis stage extracts what the teacher *explicitly states*. If the video is "watch me trade and figure out what I'm doing" with no narration, the spec will be sparse — vision-only inference would be guessing.

Highly edited content (jump cuts every 2 seconds, music overlays, dramatic zoom-ins) confuses the scene detector. Lower `SCENE_THRESHOLD` and accept a higher frame count, or pre-process with ffmpeg.

The vision model handles common chart styles well (TradingView, ThinkOrSwim, MetaTrader). Custom-styled charts with unusual color schemes occasionally get misclassified — validate against `frame_analyses.jsonl` before trusting the spec.

---

## What this isn't

- **Not a transcription service.** If you only want a transcript, use Whisper directly.
- **Not a backtest engine.** It produces specs, not signals. The Pine output is a starter, not a finished strategy.
- **Not a YouTube downloader.** Tutorscribe processes videos already on disk. Use `yt-dlp` separately if YouTube is your input source.

---

## Contributing

The most useful contributions right now are new `examples/<domain>/` directories — a schema + prompt pair someone else can fork for their own use case. Workout / fitness, language lessons, lectures, music theory, soldering, woodworking — all good fits. PRs welcome.

---

## License

MIT — see [LICENSE](LICENSE).

If tutorscribe saves you a weekend of rewatching videos, a star on the repo means a lot.
