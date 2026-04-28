# Trading example

Turns a trading-strategy walkthrough video into a structured `StrategySpec` plus
a Pine Script v5 starter.

## What ships here

- **`schema.py`** — `StrategySpec` Pydantic model with industry-standard fields:
  timeframes, instruments, market regime, indicators required, entry / exit /
  invalidation rule lists, risk management, external factors, edge cases.
- **`prompts.py`** — vision and synthesis prompts, plus an `on_spec` hook that
  fires after synthesis to write `starter.pine`.
- **`pine_writer.py`** — deterministic Pine v5 emitter (no LLM call). Reads the
  spec, writes a syntactically valid `.pine` file with stub conditions, alert
  wiring, and visualisation markers.

## Run

```bash
tutorscribe run videos/strategy-walkthrough.mp4 \
    --schema examples/trading/schema.py
```

Outputs land in `outputs/strategy-walkthrough/`:

- `spec.yaml` — the strategy as structured YAML
- `spec.json` — same content as JSON
- `starter.pine` — paste-ready Pine v5 stub
- `frame_analyses.jsonl` — per-frame vision output
- `transcript.json` — Whisper output

## What the Pine emitter does

The emitter is intentionally conservative: it doesn't try to guess the actual
indicator math. It produces the *scaffolding* that's tedious to write by hand:

- Header comment block linking back to the source video and listing timeframe,
  instruments, and market regime.
- `indicator()` declaration named after `spec.name`.
- One `input.int` / `input.float` per indicator with numeric params detected in
  `indicators_required` (e.g. `EMA(20)` becomes `ema_len = input.int(20, ...)`).
- One `bool` stub per entry/exit/invalidation rule, with the rule description
  and conditions in comments above it.
- `alert()` calls already wired to each stub for instant TradingView webhook setup.
- `plotshape()` markers for visual backtesting (green triangles up for entries,
  orange triangles down for exits, red X for invalidation).

You fill in the actual condition logic. The boring half of the work is done.

## Customizing for your style

The Pine emitter is 150 lines of plain Python. Common forks people make:

- **Switch to `strategy()` mode** — change the `indicator()` line and add
  `strategy.entry()` / `strategy.exit()` calls inside each rule's `if` block.
- **Multi-timeframe overlay** — wrap rule conditions in `request.security()`
  using each rule's `timeframe` field.
- **Library output** — emit `library()` declaration and `export` each condition
  as a function so other scripts can import them.

All of these are 10–20 line edits to `pine_writer.py`.

## Notes on quality

The synthesis prompt is strict: it only includes rules the teacher *explicitly
states*. If you feed it a video that's heavy on intuition and light on rules
("you'll just feel when the trade is right"), the spec will be sparse — which
is the correct behaviour. Garbage in, empty out.

For best results, feed it videos where the teacher writes rules on a slide,
narrates them clearly while pointing at a chart, and ideally shows multiple
examples that confirm each rule.
