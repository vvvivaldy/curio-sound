# Earshot in Curio Sound

**Generate audio on your CPU without listening models.** Astra or another assistant translates your brief into parameters. The bundled [Earshot 1.0.0](../vendor/earshot/CURIO.md) synthesizes the signal. Start with any of 922 designs, 252 bank sounds or 99 recipes. Each of these 1,273 entries supports variations. You can also build a sound from your own layers.

[Listen to Under the Awning](../examples/earshot/walk.wav) · [Rain and thunder](../examples/earshot/roof.json) · [Footsteps](../examples/earshot/gravel.recipe.json) · [Timeline](../examples/earshot/walk.timeline.json)

## Generate two takes

**Recommended before starting** — run `python3 curio.py install` from the folder containing `curio.py` with CPython 3.12 and pip. For Earshot alone, run `python3 tools/setup_earshot.py`. See [installation and migration](MAINTENANCE.md).

Try this prompt with an agent that can run commands.

> Use Earshot in Curio Sound to create two takes of four footsteps on gravel over two seconds. Use seeds 19 and 35. Check the duration, step count and peak level. Save the WAV files, recipes and reports in a new project folder.

```sh
python3 curio.py earshot status
python3 curio.py earshot take --id ear-design-step-gravel --events 4 --duration-ms 2000 --seed 19 --out exports/walk/first.wav
python3 curio.py earshot take --repeat exports/walk/first.recipe.json --seed 35 --out exports/walk/second.wav
```

Check the status report first. Expect `mapped` to show 1,273 matches, `offline` to be enabled and `listening_packages` to be empty. Numba may spend extra time compiling on the first run. Once installed, the engine works offline.

## Choose a command

| Task | Arguments after `python3 curio.py` | Output |
| --- | --- | --- |
| Find a starting point | `search "footsteps on gravel" --source earshot --catalog -n 3` | Shortlist with `id` and `earshot_id` |
| Make a cue for an edit | `earshot take --id design/step/gravel --out exports/step.wav` | WAV, repeatable recipe and report with a `gen-…` ID |
| Start from a description | `earshot take "a warm soft success chime" --theme felt --out exports/ok.wav` | One take and a report explaining the selection |
| Generate variations | `earshot make --sound step/gravel --n 3 --seed 12 -o exports/step.wav --json` | Three numbered WAV files and metadata on stdout |
| Render a set | `earshot make --set film --format wav -o exports/film` | Audio folder and manifest |
| Build a layered effect | `earshot build "rain and thunder" --part "rain on a roof" --part "distant thunder" --rounds 0 -o exports/storm.wav` | WAV and editable recipe |
| Resynthesize a recording | `earshot fit examples/generation/pay.wav --fast --dir exports/fit` | WAV, Python recipe, JSON parameters, plot and metrics |
| Work in a browser | [Browser synth](GENERATION.md) | 27 sound types and Curio v1 recipes |

**Timing and output paths** — `earshot take` and [MCP](AI.md) accept durations in milliseconds. Native Earshot commands and layer timings use seconds. In native commands, `-o` usually names the audio file. `--out` may specify a report or, for `kit render`, the takes folder. Check `-h` and choose fresh paths. Native commands may overwrite previous results. `take` requires unused filenames.

## Refine the sound

1. Describe one action, its material and its character in English. Try `earshot sounds --search "footstep on gravel"`. Word order and vocabulary affect the match. Use an explicit ID once you find a good starting point.
2. Compare several seeds. Keep one seed fixed while changing a single control at a time. `--events 4` places four events in one take. `earshot make --n 4` produces four separate files.
3. Review `summary`, `not_in_sound`, `unknown`, `ignored` and `checks`. Some impacts have a natural decay and some recipes end early. Edit against the measured `duration_ms`. The `events_s` field lists event times in seconds. Earshot estimates `sync_ms` from the onset, the apex of a pass or the start of a loop. You can set your own sync point in the timeline.
4. Deliver the WAV, recipe, measured duration and any warnings. Measurements alone cannot establish that the cue fits the scene. If you could only measure the signal, say so.

| Input to `earshot take` | Controls |
| --- | --- |
| `--id design/…` or a description | `--theme`, `--pitch C5`, `--voice`, `--material`, `--events` and eight controls from −1 to 1, depending on the design |
| `--id bank/click/thock` or another bank sound | `--pitch`, `--weight` and, for passes, `--apex-ms`. Use `earshot sfx render` for more options |
| `--id recipe/avalanche` or another recipe | `--seed` and `--duration-ms`. Save the native recipe to edit its layers |

Design controls include `--bright`, `--hard`, `--ring`, `--size`, `--space`, `--width`, `--energy` and `--motion`. To keep a family of cues consistent, choose a theme from `soft`, `glass`, `wood`, `felt`, `tine`, `metal`, `electric`, `digital` or `retro`. Native `make` also accepts `--mono`, `--no-loop`, `--lufs` and `--dur` up to 120 seconds. Use WAV or FLAC for seamless loops and audition the join.

## Layer and mix

```sh
python3 curio.py earshot recipe --list
python3 curio.py earshot recipe --example
python3 curio.py earshot recipe --check examples/earshot/roof.json
python3 curio.py earshot take --recipe examples/earshot/roof.json --seed 41 --out exports/roof.wav
python3 curio.py mix examples/earshot/walk.timeline.json --generated examples/earshot --out exports/walk.wav
```

- **Native Earshot recipes** contain `name` and `layers`. [roof.json](../examples/earshot/roof.json) combines rain on a roof with delayed, filtered thunder. Start with two to four layers. Use `sound` for a design ID without the `design/` prefix, `recipe` for a cookbook entry or `source` for `noise` or `sine`. Layer pitch is in semitones.
- **Motion and rhythm** use `at`, `gain`, `pan`, `level`, `bend`, `events`, `scatter`, `pass`, `spin` and `follow`. For example, `"pan":[-0.8,0.8]` moves a layer from left to right. Run `recipe --example` for valid fields and ranges. Curio adds `--no-listen` to native `build`. Review the proposed layers manually.
- **Curio repeat recipes for Earshot** include `"engine":"earshot-1.0.0"`. Replay them with `earshot take --repeat`. Custom recipes retain their source JSON. The browser editor accepts only [Curio v1](../examples/recipe.schema.json).
- **Mixing** uses the generated IDs from `take` reports. Keep each WAV, recipe and report together. `mix --generated` repeats synthesis and verifies the WAV against its SHA-256. If you change a sound, update the ID in a copy of the timeline. Sample values can vary across computers.

## Sets, the bank and Forge

```sh
python3 curio.py earshot make --set ui --theme glass --format wav -o exports/ui
python3 curio.py earshot pack exports/ui -o exports/ui-sprite.wav
python3 curio.py earshot sfx render click/thock --seed 7 -o exports/thock.wav
python3 curio.py earshot sfx check exports/thock.wav
python3 curio.py earshot kit init --preset calm -o exports/kit.json
python3 curio.py earshot kit render exports/kit.json --out exports/kit
python3 curio.py earshot kit check exports/kit.json --out exports/kit
python3 curio.py earshot kit audition exports/kit.json --out exports/kit -o exports/audition.wav
python3 curio.py earshot forge --list
python3 curio.py earshot forge --render click --params examples/earshot/click.params.json --seeds 8 9 --dir exports/forge
```

The `ui`, `game`, `arcade` and `film` sets contain 17, 22, 16 and 17 roles respectively. Define your own set with `make --spec`. Use `pack` to combine cues into one file with a timing map. A `kit` can generate several takes per role, record sync points and assemble a track for human review. Forge can list recipes, render explicit parameters and check reproducibility with `--check`. Model-based search is disabled.

## Resynthesize a recording

Choose a short, clean input for `fit` and retain its credits and license. This example uses the included payment cue. Available `--kind` values are `auto`, `modal`, `spectral`, `sines`, `gesture` and `hybrid`. To blend two compatible recordings, try `fit --morph A.wav B.wav --amount 0.5`.

```sh
python3 curio.py earshot fit examples/generation/pay.wav --kind gesture --fast --dir exports/fit
python3 curio.py earshot vary exports/fit/pay_fit.json --list
python3 curio.py earshot vary exports/fit/pay_fit.json --set length=1.12 --seed 36 -o exports/longer.wav
```

`vary` reads numeric parameters from JSON and lists the controls available for that particular sound. Repeat `--set` to adjust several values. Save the parameters printed to stdout to reproduce the result. You can do this without executing the generated Python file.

## Listening models

[Upstream Earshot](https://github.com/Leonxlnx/earshot#install) uses CLAP and AST to analyze audio and compare it with descriptions or examples. They require about 2.2 GB of disk space plus dependencies. Curio omits the loaders and disables `--listen`, `fit --report`, `--clap`, `--describe` and model-guided search. Some of these flags may still appear in upstream help.

Synthesis, resynthesis, level checks and defect warnings all run locally. MCP clients can call [`curio_earshot`](AI.md). Batch commands require a terminal. A chat assistant without tools can write a recipe but cannot render it.
