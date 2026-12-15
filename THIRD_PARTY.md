# Curio Sound distribution notices

The [MIT license](LICENSE) covers Curio Sound's original software. Third-party software, recordings and datasets retain their respective terms. Keep this document, the [source revision list](sources.lock.json), [license texts and credits](licenses/) and the relevant item metadata with copies of the collection.

| Audio source | In Git | Extra in release | Terms and provenance |
| --- | ---: | ---: | --- |
| [Wyzowl SFX Kit](https://github.com/wyzowl/sfx-kit) | 320 | 0 | CC0 1.0, including the accompanying kit metadata |
| [Earshot](https://github.com/Leonxlnx/earshot#licence) | 1 | 1,272 | Rendered by Curio Sound. You may use these renders for any purpose, including commercial projects, without credit. The [vendored code](vendor/earshot/CURIO.md) retains [Leon Lin's MIT notice](vendor/earshot/LICENSE). |
| [SoundSafari](https://github.com/SoundSafari/CC0-1.0-Music) | 8 | 259 | CC0 1.0 selection from FreePD |
| [Free Music Archive](https://github.com/mdeff/fma) | 4 | 433 | Tracks identified as CC0 1.0 by FMA, with title, artist and source in the catalogue |
| [Free SFX Library](https://github.com/Robj1925/free-sfx-library) | 0 | 7,543 | CC0 1.0 or Unlicense per pack. See [notices](licenses/FREE-SFX.md) and [original licenses](licenses/free/). |
| [GFXER](https://github.com/GFXER/sfx-library) | 0 | 60 | Only the `cc0_` subset |
| [soundcn](https://github.com/kapishdima/soundcn) | 0 | 695 | Kenney audio under CC0 1.0, with [source notices](licenses/) |
| [ESC-10](https://github.com/karolpiczak/ESC-50/blob/master/LICENSE) | 0 | 398 | Karol J. Piczak, ESC-50 / ESC-10 (2015). [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). [Individual creators, links and changes](licenses/ESC-10-credits.txt) must accompany reuse. |
| **Total** | **333** | **10,660** | **10,993 audio files** |

Audio terms follow each source's declarations. See [CC0 1.0](licenses/CC0-1.0.txt) and [The Unlicense](https://unlicense.org/). Original synthetic WAV examples in `examples/` may also be used and redistributed without credit. Your own input recordings retain their existing rights. Some WAV files were losslessly converted to FLAC, mislabeled files were decoded to WAV and duplicate files were consolidated. Check `python3 curio.py info ID` for item-specific details.

**FMA metadata.** Michaël Defferrard, Kirell Benzi, Pierre Vandergheynst and Xavier Bresson. [FMA: A Dataset for Music Analysis](https://github.com/mdeff/fma), ISMIR 2017. Metadata under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Curio selected and combined fields, mapped genres and licenses, and added file paths, hashes and measurements. The FMA software license is [MIT](licenses/FMA-code.txt). Catalogue-only references do not grant rights to the underlying recordings.

[Detailed source notes in Russian](docs/SOURCES.md) · [Per-record catalogue](catalog/library.jsonl)
