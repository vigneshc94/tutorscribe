# Recipe example

Turn a cooking tutorial video into a structured recipe with ingredients, ordered
steps, and technique notes — plus a clean Markdown recipe card.

## Run

```bash
tutorscribe run videos/pasta-tutorial.mp4 \
    --schema examples/recipe/schema.py
```

Outputs in `outputs/pasta-tutorial/`:

- `spec.yaml` — full recipe spec
- `recipe.md` — printable Markdown recipe card
- `frame_analyses.jsonl` / `transcript.json` — debugging artefacts

## Behaviour

The synthesis prompt is strict about quantities — if the cook says "a generous
glug" the YAML keeps that as a string. If they don't mention a quantity at all,
the field stays null. No inferring "probably 2 tablespoons" from how it looks.

If you want quantities normalized to grams or ml, run a second-pass LLM call on
the YAML (out of scope for this example).
