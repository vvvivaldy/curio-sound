# Curio Sound

**Recommended before starting** — get the full collection and the native Earshot synthesizer. Use CPython 3.12 with pip. For a first install, allow about 7 GB of free space including temporary ZIP files. Run these commands in a terminal.

```sh
git clone https://github.com/vvvivaldy/curio-sound.git
cd curio-sound
python3 curio.py install
```

On Windows use `py -3.12` instead of `python3`. You can also download the [project ZIP](https://github.com/vvvivaldy/curio-sound/archive/refs/heads/main.zip), extract it, open that folder in a terminal and run the last command. No GitHub login is needed. The installer skips verified files. Use `--audio-only` to skip Earshot dependencies.

## Use it

Open `index.html` locally. Search in English or Russian. Click the play button to audition a cue. Browse by category or source, save favorites and copy real IDs. The browser synth works immediately. A plain Git clone contains 333 recordings including 12 music tracks. The full install has 10,993 recordings including 741 music tracks.

```sh
python3 curio.py check --full
python3 curio.py search "soft click" --max 0.3 -n 3
python3 curio.py earshot take --id design/step/gravel --events 4 --duration-ms 2000 --out exports/steps.wav
python3 curio.py export kit-whoosh-fast-soft --out exports/whoosh
```

For timeline rendering install FFmpeg separately. To use the browser synth through the CLI install Node.js 18+. Both are optional. No listening models are required.

## Public downloads for AI agents

- [GitHub release](https://github.com/vvvivaldy/curio-sound/releases/tag/v1.0.0) with all three packs, [pack manifest](../catalog/release.json) and [file index](https://raw.githubusercontent.com/vvvivaldy/curio-sound/v1.0.0/catalog/downloads.jsonl). Each JSON line contains an ID, title, source, path, license, policy, byte count, SHA-256 and URL. The URL is a direct file for `pack=git`. For ZIP members request bytes `offset` through `offset + bytes - 1` inclusive. Verify the SHA-256 before use.
- [Agent workflow](../AGENTS.md). Local clients can start `python3 curio.py mcp` over stdio. The MCP server does not download files.
- [Credits and third-party licenses](../THIRD_PARTY.md). Use `--policy credit` to include attribution-required recordings, and keep their credits when exporting. The MIT license covers original software.
