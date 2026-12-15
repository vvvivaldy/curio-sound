---
name: curio-sound
description: Find local Curio Sound effects and music, choose sync points, export clips with credits or mix a timed WAV. Use for sound design, UI feedback, game audio, video cues and background music from this library. Подбор звуков, музыкальной подложки и монтаж по таймкодам.
---

Locate `curio.py` three directories above this skill folder or use the library path supplied by the user. Run it with Python 3.11+. Relative asset paths belong to the library. Write the result to the destination project.

- `search "soft click" --max 0.3 -n 3` and `search --category music --min 60 -n 3` give small JSON lists. Use Russian or English. If nothing fits, relax one constraint or use a shorter synonym. `info ID` provides full context. Use the actual ID and confirm availability.
- For commercial or unspecified use keep the default free filter. When credits are acceptable, `--policy credit` also admits CC BY. Preserve `credits.txt`. A catalogue-only match cannot replace a local file.
- Align `at_ms` to the action and use the anchor supplied by the library. A rise may end on the cut. For a repeated UI event rotate a few related variants. Leave speech intelligible and avoid doubling a gesture with a second identical accent.
- `export ID [ID ...] --out NEW_DIR` copies original files. Use `--inline` for small web assets or `--wav` for 48 kHz media. `mix SPEC --plan` previews the schedule and `mix SPEC --out NEW.wav` renders it. See `examples/product.json` and `docs/EDITING.md` in the root. Validate the output duration, files, rights and audible result when playback is available. Report if the decision used metadata only.
