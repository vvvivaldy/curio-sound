# Earshot in Curio Sound

Curio includes [Leonxlnx/earshot](https://github.com/Leonxlnx/earshot/tree/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97) version 1.0.0 at commit `7a7f7c5c70d4a763a1eca4b3666af7c77e313f97`. [MIT license](LICENSE), copyright 2026 Leon Lin. This matches the [revision used for the rendered catalogue](../../sources.lock.json).

The included files in `earshot/` and `LICENSE` match the upstream commit byte for byte. Four files from `earshot/models/`, including the weights downloader, and two files from `earshot/data/`, `sounds_atlas.npz` and `realness_model.json`, are omitted. Compact numerical descriptions of instruments and textures remain available for synthesis. Credits are included in the source folders and [license directory](../../licenses/).

The [Curio adapter](../../earshot_bridge.py) lives outside the upstream package. Run `python3 curio.py earshot` for help. The [setup script](../../tools/setup_earshot.py) installs [pinned packages](../../tools/earshot-requirements.txt) and their license notices into `.earshot-runtime/`. Review each package's terms before redistributing binaries.

When updating, keep the source lock, adapter engine version and catalogue in sync. Run `earshot status` through Curio, the project tests and the full checksum check. See the [Earshot guide](../../docs/EARSHOT.md).
