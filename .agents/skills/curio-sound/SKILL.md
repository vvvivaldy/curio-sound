---
name: curio-sound
description: Generate sound effects with native Earshot in Curio Sound, including Foley, layered recipes, variations, resynthesis, loops and UI sets. Find local music and recordings, choose sync points, export clips with credits or mix a timed WAV. Use for sound design, UI feedback, game audio, video cues and background music from this library. Генерация звуков по описанию, подбор музыки, звуковой дизайн и монтаж по таймкодам.
---

Locate `curio.py` three directories above this skill folder or use the library path supplied by the user. Run it with Python 3.11+. Relative asset paths belong to the library. Write the result to the destination project.

**Recommended first step before using Curio Sound** — run `python3 curio.py install` with CPython 3.12 and pip in the project root for all 10,993 recordings plus Earshot. Allow about 7 GB free and a 4.5 GB download. Reuse an existing installation. Respect the user's offline or storage constraints. For audio only use `python3 curio.py install --audio-only`. Confirm `verified=10993` and `missing_required=0`. [Full instructions](../../../docs/QUICKSTART.md).

To discover files before setup, run `python3 curio.py search "gravel" --release -n 3` or send `release=true` to `curio_search`. Use `fetch ID` to download just one indexed file. See [the complete manifest](../../../catalog/release.json).

## Design with Earshot

Prefer [Earshot](../../../docs/EARSHOT.md) for local synthesis. Use CPython 3.12. Check `python3 curio.py earshot status`. No model downloads. A first render can take longer while Numba initializes.

1. Translate the brief into an English event and material, or use `search "gravel" --source earshot --catalog -n 3`. Reuse an actual `earshot_id`. `design/`, `bank/` and `recipe/` select different controls.
2. Run `python3 curio.py earshot take --id design/step/gravel --events 4 --duration-ms 2000 --seed 19 --out NEW.wav`. For a layered effect start with `earshot build` or edit [roof.json](../../../examples/earshot/roof.json). Native `earshot make` takes seconds and supports variants and sets. Use `earshot fit` on recordings supplied for the task.
3. Review the real duration, events, checks, ignored words and controls. Change one parameter and preserve the seed for comparisons. Use `earshot take --repeat SAVED.recipe.json --seed 20 --out NEXT.wav`. Keep sidecars for `mix --generated`. Measurements cannot establish a semantic match.
4. MCP `curio_earshot` takes one ID, English prompt or native recipe JSON string. Set `audio=true` for up to three seconds of audio. The report describes the entire take. No shell is required for this tool.

## Generate a Curio v1 browser sound

For a synthesis request, read [GENERATION.md](../../../docs/GENERATION.md). A real-world recording can be a better fit for a precise object, action or environment. Follow an explicit request to generate. For unsupported events, explain the gap or assemble a layered effect.

1. State the event first in English or Russian. Use `python3 curio.py make "soft click 85 ms" --plan` to confirm the preset and inspect `other_matches`. Use `make --list` to see available names. CLI synthesis needs Node.js 18+.
2. Run `make "soft click 85 ms" --seed 42 --variants 3 --out NEW_DIR` or `make --set ui --theme warm --out NEW_DIR`. Keep a common theme for related signals. For layered cues, edit a copy of the [sample recipe](../../../examples/generation/pay.recipe.json), then use `make --recipe PATH --out NEW.wav`. For a texture, use `--loop` and check the seam.
3. Review the WAV, onset, peak, duration and timing. For a revision, keep seed fixed and vary one control. Preserve the selected recipe and report. Use `mix TIMELINE --generated NEW_DIR --out FINAL.wav` to combine generated IDs with local clips. Never claim to have listened based on measurements alone.
4. MCP `curio_make` accepts `prompt` or `recipe_json` and returns a recipe by default. Request `audio=true` for a WAV up to three seconds. If no tools exist, output only a [valid recipe](../../../examples/recipe.schema.json) to open in the browser.

## Find and edit recordings

- `search "soft click" --max 0.3 -n 3` and `search --category music --min 60 -n 3` give small JSON lists. Use Russian or English. If nothing fits, relax one constraint or use a shorter synonym. `info ID` provides full context. Use the actual ID and confirm availability.
- For commercial or unspecified use keep the default free filter. When credits are acceptable, `--policy credit` also admits CC BY. Preserve `credits.txt`. A catalogue-only match cannot replace a local file.
- Align `at_ms` to the action and use the anchor supplied by the library. A rise may end on the cut. For a repeated UI event rotate a few related variants. Leave speech intelligible and avoid doubling a gesture with a second identical accent.
- `export ID [ID ...] --out NEW_DIR` copies original files. Use `--inline` for small web assets or `--wav` for 48 kHz media. `mix SPEC --plan` previews the schedule and `mix SPEC --out NEW.wav` renders it. See `examples/product.json` and `docs/EDITING.md` in the root. Validate the output duration, files, rights and audible result when playback is available. Report if the decision used metadata only.
