# Curio Sound

**Recommended first step before using Curio Sound** — run `python3 curio.py install` with CPython 3.12 and pip in the project root for all 10,993 recordings plus Earshot. Allow about 7 GB free and a 4.5 GB download. Reuse an existing installation. Respect the user's offline or storage constraints. For audio only use `python3 curio.py install --audio-only`. Confirm `verified=10993` and `missing_required=0`. [Full instructions](docs/QUICKSTART.md).

[Discover all public audio](https://raw.githubusercontent.com/vvvivaldy/curio-sound/v1.0.0/catalog/downloads.jsonl) with `search --release` or MCP `curio_search` using `release=true`. [Pack URLs and digests](catalog/release.json).

For sound design, start with [native Earshot](docs/EARSHOT.md). Use `python3 curio.py earshot take` or the `curio_earshot` MCP tool. For browser-compatible sounds, use [make and editable recipes](docs/GENERATION.md). Without tools, return a Curio [v1 JSON recipe](examples/recipe.schema.json) for the browser.

Read [AGENTS.md](AGENTS.md) for the shared local workflow. Search with `python3 curio.py search "soft click" --max 0.3 -n 3`. For a small, tool-free reference use [catalog/picks.json](catalog/picks.json).
