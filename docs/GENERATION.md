# Create sounds in the browser or CLI

The browser synth provides 27 sound types and editable Curio v1 recipes. For Foley, larger sets, resynthesis and native Earshot recipes, see [Earshot](EARSHOT.md). Neither engine needs a listening model.

## Create and compare takes

Open [index.html](../index.html) locally, choose **Create sound** and enter **warm whoosh left to right 850 ms**. Click **Generate 3 takes**, compare them and download a WAV. Choose **Save JSON recipe** to preserve the settings. **Open recipe** renders a saved Curio v1 recipe again.

Synthesis runs on the device. It needs no account, network or microphone. If you send a brief or an audio file to an external AI service, the service's own data practices apply.

For an AI assistant with access to the project, ask for a sound, a duration, a tone and a few variants. Have the assistant keep the selected seed, WAV, recipe and measurements. Without tools, give the assistant the [recipe schema](../examples/recipe.schema.json) and an example. Request just the JSON object and load it in the browser.

## Editable examples

| Cue | What to try | Files |
| --- | --- | --- |
| Curio intro, 2.04 s | Five layers meet around the reveal at 530 ms. Move the whoosh or mute the final sparkle. | [WAV](../examples/generation/curio.wav) · [Recipe](../examples/generation/curio.recipe.json) |
| Payment, 820 ms | A click, a confirmation and a quiet ring. Lower the brightness or choose the warm theme. | [WAV](../examples/generation/pay.wav) · [Recipe](../examples/generation/pay.recipe.json) |
| Counter, 910 ms | Six ticks spaced 90 ms apart. Adjust `count` and `gap_ms` to match the numbers. | [WAV](../examples/generation/count.wav) · [Recipe](../examples/generation/count.recipe.json) |
| Coast, 5.2 s | Surf on the left, wind on the right and light rain. Lower the rain layer's `gain_db`. Looping is enabled. | [WAV](../examples/generation/coast.wav) · [Recipe](../examples/generation/coast.recipe.json) |

## Command line

Use Python 3.11+ and Node.js 18+. The browser and CLI share [the same renderer](../web/synth.js). The synth needs no additional npm or pip packages.

```sh
python3 curio.py make --list
python3 curio.py make "soft click 85 ms" --plan
python3 curio.py make "soft click 85 ms" --seed 42 --variants 3 --out exports/clicks
python3 curio.py make "warm whoosh left to right 0.85 s" --seed 20 --out exports/slide.wav
python3 curio.py make --set ui --theme warm --seed 19 --out exports/app
python3 curio.py make --preset rain --duration-ms 5200 --loop --out exports/rain.wav
python3 curio.py make --recipe examples/generation/pay.recipe.json --out exports/payment.wav
```

- `--plan` returns the settings before rendering. To load the result in the browser, save `jobs[0].recipe` as JSON. Files named `*.recipe.json` already contain that object.
- `--variants` creates 1–8 takes with consecutive seeds. Keep the seed fixed when comparing a change in pitch or brightness. Regenerating the same browser prompt advances to the next three seeds.
- `--set ui` creates six interface cues. Other sets include `game`, `motion` and `beats`. Choose one theme for a consistent family of sounds.
- Use a new WAV path for a single sound or an empty directory for several. Each result includes a stereo 48 kHz, 24-bit WAV, a recipe and a `*.report.json` file. The total output per request is limited to 60 seconds.

## Describe one event

Name the action first. Then give the tone, direction and length. Try **soft click 80 ms**, **glass chime**, **deep impact** or **looping rain 3 s**. The parser chooses the first recognized event. Check `other_matches` for additional matches. Unrecognized modifiers may have no effect. Use `--preset` for an explicit choice.

| Family | Preset IDs |
| --- | --- |
| Interface | `click`, `toggle`, `typing`, `notify`, `success`, `error`, `pop` |
| Games and branding | `coin`, `jump`, `magic`, `bell`, `logo` |
| Motion | `whoosh`, `riser`, `bass`, `impact`, `glitch` |
| Foley and percussion | `shutter`, `knock`, `drop`, `kick`, `snare`, `hat` |
| Loopable backgrounds | `rain`, `wind`, `surf`, `drone` |

## Build a layered sound

This recipe moves a sound across the stereo field and accents the stop. Times start at the beginning of the WAV.

```json
{
  "version": 1,
  "theme": "warm",
  "duration_ms": 650,
  "sync_ms": 410,
  "peak_dbfs": -8,
  "seed": 42,
  "layers": [
    {"preset": "whoosh", "duration_ms": 480, "pan": [-0.8, 0.3], "gain_db": -6},
    {"preset": "pop", "at_ms": 408, "duration_ms": 200, "pitch": -3}
  ]
}
```

Set `version` to 1, `duration_ms` to an integer from 20 to 12,000 and `layers` to an array of 1–12 entries. Themes are `clean`, `warm`, `glass`, `wood`, `arcade` and `cinema`. Choose a sample peak between −48 and −1 dBFS and a seed from 0 to 2,147,483,647.

Each layer needs a `preset`. Place it with `at_ms` and set the duration of one repetition with `duration_ms`. Use `pitch` from −24 to +12 semitones, `brightness` from −1 to 1, `gain_db` from −48 to +12 and `reverse` for backward playback. A single `pan` value fixes the position. Two values move it from the first position to the second, between −1 and 1.

Use `count` for up to 32 repetitions and `gap_ms` for the distance between starts, at least 10 ms for multiple repetitions. Each layer and all its repeats must fit the file. The combined duration of all layers and repeats is limited to 48 seconds.

For a background of at least 400 ms, set `loop` to `true`. Each layer must be a loopable background spanning the entire file with a fixed pan. Listen across the seam after import into the destination editor.

## Mix and verify

```sh
python3 curio.py mix examples/generation/intro.timeline.json --generated examples/generation --plan
python3 curio.py mix examples/generation/intro.timeline.json --generated examples/generation --out exports/intro-mix.wav
```

Use the `gen-` IDs from the reports in your [timeline](../examples/timeline.schema.json). Keep each WAV next to its recipe and report. The mixer rerenders requested sounds and verifies their hashes. Use a new ID after editing a recipe. The browser synth and Earshot have different recipe formats.

Check the final duration, sample peak, sync point, silence, abrupt endings and loop seam. Set `sync_ms` in the recipe or event when the action needs an explicit anchor. Only describe a sound as heard after listening to the audio.

## Design references

Curio adapts techniques for prompt writing, sound families, variants, layering and quality checks from the [Earshot skill](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/skills/earshot/SKILL.md) and [synthesis guide](https://github.com/Leonxlnx/earshot/blob/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97/docs/MAKE.md). Curio v1 uses oscillators, filtered noise, envelopes and reflections. For the original Earshot engine see [native synthesis](EARSHOT.md).
