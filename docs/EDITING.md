# Editing a scene with sound

Mark the moments the viewer should notice. Play the picture with the music and dialogue first. A musical accent may already cover the movement. Leave pauses around important words.

## Pick sounds by event

| Event | First choice | Placement |
| --- | --- | --- |
| Button press or toggle | `kit-click-button-soft` | Align with the press. Rotate a few related takes for repeated input. |
| Title change | `kit-appear-flip-quick` | Hit the text change. For captions, accent one key word. |
| Card slides into place | `kit-whoosh-fast-soft` and `kit-impact-medium-soft` | Align the pass with maximum speed and the impact with the stop. One cue may be enough. |
| Counter update | `kit-data-countup-short` and `kit-data-number-land` | Mark the start and final number. |
| Successful upload | `kit-notification-success-soft` | Wait until the interface confirms success. |
| Logo reveal | `kit-riser-1s-soft` and `kit-sting-warm-short` | Bring the rise and chord together on the reveal. Preserve the chord's tail. |
| Steps on gravel | `ear-design-step-gravel` | Place the attack on contact. Use [Earshot](EARSHOT.md) to create a sequence. |
| Gap in dialogue | `ear-design-room-tone-quiet` | Try room tone from the original recording first. |

Adapted from [SFX Kit](https://github.com/wyzowl/sfx-kit) and [GFXER](https://github.com/GFXER/sfx-library/tree/84cc18ba249fbface6e6a4328978ac98935ce9c8/skills/sfx-library). Inspect each ID with `python3 curio.py info ID`.

## Align the action

Set `at_ms` to the intended event time measured from the beginning of the project. For zero-based frame `n` use `1000 × n / fps`. Keep fractional rates such as 30000/1001 exact. The mixer aligns the sound's internal sync point once.

```text
start = at_ms − sync_ms / rate
start_ms = max(0, start)
trim_ms = max(0, −start) × rate
```

The author marked `kit-whoosh-fast-soft` at 99 ms. Its waveform peak occurs at 95 ms. Use the author mark. For a card crossing the center at 600 ms, the sound begins at 501 ms. If the crossing is at 30 ms, trim 69 ms from the source at normal speed.

- `author:*` is an authored anchor. `estimated-peak` and `estimated-onset` come from the waveform. `start` means the beginning of the file. Set `sync_ms` in the event to choose your own anchor.
- `rate` changes pitch and duration together. Start with the suggested range on the sound's card. For this whoosh try 0.85–1.2. Keep vocal music at its intended speed.
- `length_ms` is the duration after speed adjustment. Each fade is limited to half the played length. Leave room for natural decay.

## A 1.5-second example

Save this as `card.json`. Preview it with `python3 curio.py mix card.json --plan`. Render with `python3 curio.py mix card.json --out exports/card.wav`.

```json
{
  "duration_ms": 1500,
  "events": [
    {"id": "kit-whoosh-fast-soft", "at_ms": 600, "peak_dbfs": -25},
    {"id": "kit-impact-medium-soft", "at_ms": 820, "peak_dbfs": -21},
    {"id": "kit-click-button-soft", "at_ms": 1200, "peak_dbfs": -27}
  ]
}
```

The [longer example](../examples/product.json) adds music. Compare the [WAV](../examples/curio-demo.wav), [plan](../examples/curio-demo.plan.json) and [credits](../examples/curio-demo.credits.txt).

## Level and delivery

`peak_dbfs` sets the target sample peak of a source before mixing. Defaults are −24 dBFS for effects and −28 dBFS for music. Establish intelligible dialogue first and bring cues up until they support the action. Sample peaks alone do not measure perceived loudness.

FFmpeg renders a separate 24-bit, 48 kHz stereo WAV. Add it under the narration in the editor. Check the first and last frame, clipped tails, doubled attacks, mono playback, small speakers and speech clarity. For attribution-required clips, include `--policy credit` and keep the exported credits.

## Embed a short sound in an app

```sh
python3 curio.py export kit-click-button-soft --inline --out exports/web
```

The TypeScript module contains an audio data URI. Each input must be at most 1 MiB. Trigger playback after a user gesture, respect mute preferences and avoid stacking a new sound on every pointer movement.
