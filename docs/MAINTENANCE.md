# Install, move or rebuild Curio Sound

## Recommended first step — install from GitHub Releases

Run `python3 curio.py install` from the folder containing `curio.py`. Use CPython 3.12 with pip. On Windows run `py -3.12 curio.py install`. Allow about 7 GB free for a new installation.

The installer verifies the 333 starter files, downloads the remaining 10,660 recordings, prepares the player and installs Earshot dependencies. It downloads one archive at a time and removes its temporary copy after extraction. Run the same command after an interruption. If an existing recording differs from its expected hash, save a backup and move it aside before retrying.

For manual installation, start with the [project ZIP](https://github.com/vvvivaldy/curio-sound/archive/refs/tags/v1.0.1.zip). Extract the project and download these three audio archives into a separate directory.

| Archive | Files | Size |
| --- | ---: | ---: |
| [curio-sfx.zip](https://github.com/vvvivaldy/curio-sound/releases/download/v1.0.1/curio-sfx.zip) | 9,968 | 1.58 GB |
| [curio-music-1.zip](https://github.com/vvvivaldy/curio-sound/releases/download/v1.0.1/curio-music-1.zip) | 353 | 1.46 GB |
| [curio-music-2.zip](https://github.com/vvvivaldy/curio-sound/releases/download/v1.0.1/curio-music-2.zip) | 339 | 1.46 GB |

Run `python3 curio.py install --from-dir /path/to/archives`. The installer checks [archive SHA-256 values](../catalog/release.json) and extracts only indexed audio. It preserves manually downloaded ZIPs, so allow additional space. Add `--audio-only` to use local packs without network access. Credits and license notices are in the repository. Reload the player when verification completes.

## Move a complete installation

Copy the whole `curio-sound` directory. Keep `offline/music/`, `offline/sounds/` and `offline/ready.js` together. Include `.git/` for history, `.agents/` for the project skill and `.earshot-runtime/` when moving to a compatible system. Browser favorites stay in browser storage. Save their IDs with **AI guide** before moving.

```sh
python3 curio.py stats
python3 curio.py check --full
python3 curio.py earshot status
```

Expect 10,993 verified files, zero missing files and 4,603,805,083 bytes of audio, excluding filesystem overhead, code and caches. A starter checkout supports search, playback, export and the example timeline. Use `python3 curio.py check` for a starter checkout.

## Earshot portability

The [original package](../vendor/earshot/CURIO.md) is in `vendor/earshot/`. The tested runtime is CPython 3.12 on Apple Silicon. On a new platform run `python3 tools/setup_earshot.py`. It installs [pinned binary packages](../tools/earshot-requirements.txt) in a platform-specific folder. This requires network access and available wheels for your system. Numba builds a local cache on first use.

Check `mapped=1273`, `offline=true`, `listening=false` and an empty `listening_packages` list. Replay an example with `python3 curio.py earshot take --repeat examples/earshot/gravel.recipe.json --out exports/check.wav`. Hashes can vary with CPU architecture or numerical libraries. If they differ, render new takes and replace their IDs in a copy of the timeline.

## Retrieve individual files

```sh
python3 curio.py search "gravel" --release -n 3
python3 curio.py fetch ear-design-step-gravel
python3 curio.py search --catalog --source fma --category music --min 120 -n 10
python3 curio.py info fma-140389
```

`fetch` verifies existing files and skips valid copies. Beyond the published selection, FMA requires HTTP byte ranges and `ffprobe` for additional tag checks. `python3 tools/fetch_music.py` restores the [selected playlist](../catalog/playlist.json). Its 704 tracks, including the 12 starter tracks, total 2,958,861,728 bytes. Use [the public index](../catalog/downloads.jsonl) for individual release files.

## Rebuild from upstream sources

This optional procedure requires Git, Python 3.12, FFmpeg and ffprobe. Use a separate working copy. A previous build needed more than 11 GB of temporary storage beyond the final library. Back up the catalogue first.

```sh
python3.12 -m venv ../curio-tools
../curio-tools/bin/python -m pip install --only-binary=:all: -r tools/requirements.txt
../curio-tools/bin/python tools/restore.py ../curio-cache --get-sources
python3 curio.py check --full
```

`--get-sources` allows downloads of missing pinned checkouts and selected music. Omitting it uses the cache. To restore one effect, insert its ID after the cache path. Rendering uses upstream code. Existing files are skipped. A hash mismatch stops restoration. A verified copy of `offline/` or the release packs is the most reliable way to reproduce the exact files.

## Maintainer workflow

Use an absolute cache path for `CACHE` below. The tools read [sources.lock.json](../sources.lock.json). Keep separate copies of the previous catalogue and audio.

1. Place clean checkouts of `free`, `kit`, `gfxer`, `soundcn`, `esc` and `earshot` at their pinned revisions in `CACHE/upstream/`. Run `python tools/render_earshot.py CACHE/upstream/earshot CACHE/rendered`.
2. Run `python tools/analyze.py CACHE` and `python tools/pack.py CACHE` to measure the audio and verify PCM after lossless conversion.
3. Save the [SoundSafari tree](https://api.github.com/repos/SoundSafari/CC0-1.0-Music/git/trees/655388f987eacf6d08d73080fcc3e727f267bfde?recursive=1) as `safari-tree.json` in the cache. Add [fma_metadata.zip](https://os.unil.cloud.switch.ch/fma/fma_metadata.zip) and two ranges of [fma_full.zip](https://os.unil.cloud.switch.ch/fma/fma_full.zip). Save the first 2,576,625 bytes as `fma-start.bin` and the last 16,000,000 bytes as `fma-end.bin`. Require HTTP 206. The full archive is about 944 GB. Run `python tools/music_index.py CACHE` to check the pinned hashes.
4. Retain `catalog/playlist.json` and `catalog/exceptions.json` for exact selection. `tools/select_music.py` produces a preliminary list with a decimal MB budget. Check licenses, attribution and complete decoding before accepting a new track.
5. Run `python tools/fetch_music.py`, `python tools/measure_music.py CACHE`, `python tools/build.py CACHE` and `python tools/picks.py`. Check credits, demo IDs and source notices. Inspect unexpected files before removing anything.
6. For a new release, update `VERSION` and the expected count in `tools/release_audio.py`. Run `python tools/release_audio.py /new/output/directory` against a verified complete library. It writes the ZIPs, checksum list, public download index and release manifest. Check that the release links use the same tag.
7. Run `python curio.py check --full` and `python -m unittest discover -s tests`. Verify search, playback, seeking and synthesis in the browser. Confirm each upload digest and test retrieval from each published pack.
