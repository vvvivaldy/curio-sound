# Curio Sound

Find a recording, synthesize a new sound or mix cues against a timeline. Curio Sound includes a local browser player, the Earshot synthesizer, a command line and an MCP server for AI agents.

**10,993 recordings** · 10,252 effects and samples · 741 music tracks and loops · 8 source libraries

[Download the project](https://github.com/vvvivaldy/curio-sound/archive/refs/heads/main.zip) · [Audio packs](https://github.com/vvvivaldy/curio-sound/releases/tag/v1.0.1) · [AI agents](AGENTS.md) · [Listen to the demo](examples/curio-demo.wav) · [Licenses](THIRD_PARTY.md)

## Recommended first step — install the complete library

> [!IMPORTANT]
> Run `python3 curio.py install` before starting a project. It downloads the remaining 10,660 recordings, verifies every file and sets up Earshot without listening models. Running it again reuses verified recordings.

1. Install **CPython 3.12 with pip**. Allow about **7 GB of free space** during setup, including temporary files. The installed collection uses about 5.2 GB on the tested Mac.
2. Extract the [project ZIP](https://github.com/vvvivaldy/curio-sound/archive/refs/heads/main.zip). Open a terminal in the folder containing `curio.py` and run `python3 curio.py install`. On Windows use `py -3.12 curio.py install`.
3. Look for `"verified": 10993` and `"missing_required": 0`. Open `index.html` in a browser. Playback, search and synthesis work offline.

If you prefer Git, start here.

```sh
git clone https://github.com/vvvivaldy/curio-sound.git
cd curio-sound
python3 curio.py install
```

The starter checkout includes 333 recordings, including 12 music tracks. For all audio without Earshot dependencies, use `python3 curio.py install --audio-only` with Python 3.11 or later. Three release packs contain about 4.5 GB of audio. See [manual downloads, transfers and recovery](docs/MAINTENANCE.md).

## Find a sound

Try **soft click**, **footsteps on gravel** or **rain on a tin roof**. Filter by source, category, duration and license. Click a waveform to start there, or click the title to see the file path, license and sync point. Use the heart to save favorites in the current browser. Press `/` to search, Space to play or pause and the arrow keys to move between results.

The default filter shows 10,595 recordings that require no credit according to their sources. Select **Credit required** for the 398 attributed clips or **All local files** to browse the full collection.

```sh
python3 curio.py search "soft click" --max 0.3 -n 3
python3 curio.py search "piano" --category music --min 60 -n 4
python3 curio.py info kit-whoosh-fast-soft
python3 curio.py export kit-click-button-soft kit-whoosh-fast-soft --out exports/ui
python3 curio.py export esc-1-17367-a-10 --policy credit --out exports/rain
```

`export` checks the file hash and writes audio, `manifest.json` and `credits.txt` into a new or empty folder. Add `--inline` for a TypeScript data URI module per short clip up to 1 MiB, or `--wav` for 24-bit, 48 kHz WAV via FFmpeg.

If your browser restricts local files, run `python3 curio.py serve` and open [127.0.0.1:8765](http://127.0.0.1:8765/). The server listens only on this computer. Stop it with Ctrl+C.

## Download one recording

```sh
python3 curio.py search "footsteps on gravel" --release -n 3
python3 curio.py fetch ear-design-step-gravel
```

`--release` searches the published collection even before installation. Use `--policy credit` to include attributed recordings. A single `fetch` retrieves the chosen file and verifies its SHA-256. For music beyond the release, `--catalog` searches an additional index of 106,574 FMA tracks and 8,555 SoundSafari files. The catalogue includes reference-only records. Check the policy and availability before export.

## Design a new sound

### Earshot

The bundled [Earshot 1.0.0](docs/EARSHOT.md) renders 922 designs, 252 bank sounds and 99 cookbook recipes on the CPU. Combine layers, vary a seed or resynthesize a recording you supply. To install only Earshot, run `python3 tools/setup_earshot.py`.

```sh
python3 curio.py earshot status
python3 curio.py earshot take --id ear-design-step-gravel --events 4 --duration-ms 2000 --seed 19 --out exports/steps.wav
python3 curio.py earshot make --set film --format wav -o exports/film
```

[Listen to footsteps in the rain](examples/earshot/walk.wav) · [Edit the storm recipe](examples/earshot/roof.json) · [See the timeline](examples/earshot/walk.timeline.json)

### Browser synth

Select **Create sound** and enter **warm whoosh left to right 850 ms**. Compare three takes, download the WAV or save the JSON recipe. Choose **Open recipe** to reproduce a take. The [browser synth](docs/GENERATION.md) has 27 sound types and runs directly in the browser. The equivalent CLI and MCP commands require Node.js 18 or later.

```sh
python3 curio.py make "soft click 85 ms" --variants 3 --out exports/clicks
python3 curio.py make --set ui --theme warm --out exports/app
python3 curio.py make --recipe examples/generation/curio.recipe.json --out exports/intro.wav
```

## Mix a timeline

The [ten-second example](examples/product.json) places 11 cues, including a music bed. Python can calculate the plan. FFmpeg renders the final WAV.

```sh
python3 curio.py mix examples/product.json --plan
python3 curio.py mix examples/product.json --out exports/demo.wav
```

[Editing guide](docs/EDITING.md) · [Timing plan](examples/curio-demo.plan.json) · [Credits](examples/curio-demo.credits.txt)

## Connect an AI agent

Start with [AGENTS.md](AGENTS.md) or [llms.txt](llms.txt). The [agent guide](docs/AI.md) covers Astra, Codex, MCP and text-only clients. Use `python3 curio.py mcp` for local stdio access. Pass `release=true` to `curio_search` to discover uninstalled sounds. The **AI guide** button in the player prepares a prompt with the current sound or favorites.

[Pack manifest](catalog/release.json) · [Public JSONL file index](https://raw.githubusercontent.com/vvvivaldy/curio-sound/v1.0.1/catalog/downloads.jsonl) · [Small curated selection](catalog/picks.json)

## Verify and maintain

```sh
python3 curio.py stats
python3 curio.py check --full
python3 -m unittest discover -s tests
```

For the starter edition use `python3 curio.py check`. The large `offline/` folder and platform-specific `.earshot-runtime/` stay out of Git history. See [maintenance](docs/MAINTENANCE.md) for moving an installed collection.

## Licenses

Curio Sound's original software is available under the [MIT license](LICENSE). Audio, metadata and third-party components have their own terms. See [source details](docs/SOURCES.md), [third-party notices](THIRD_PARTY.md) and [ESC-10 credits](licenses/ESC-10-credits.txt).
