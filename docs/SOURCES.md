# Sources, rights and credits

Use `python3 curio.py info ID` to see a recording's license, credit line, source paths and any changes. [Source revisions](../sources.lock.json) pin the inputs. [Third-party notices](../THIRD_PARTY.md) distinguish starter files from the additional release packs. The [MIT license](../LICENSE) covers Curio Sound's original software. Each recording retains its own terms.

## Full audio collection

Counts below use the primary source of each file. A sound can appear under multiple source filters when the same bytes occur in two libraries.

| Source | Files | Selection and attribution |
| --- | ---: | --- |
| [Free SFX Library](https://github.com/Robj1925/free-sfx-library/tree/813cc8a0956de622a273504a2d173e1462894e3b) | 7,543 | All 7,863 source entries are represented. Of these, 320 also appear in SFX Kit. See [pack credits](../licenses/FREE-SFX.md) and [original notices](../licenses/free/). |
| [GFXER](https://github.com/GFXER/sfx-library/tree/84cc18ba249fbface6e6a4328978ac98935ce9c8) | 60 | Only files marked `cc0_` from 1,666 indexed entries. Usage notes informed the [editing guide](EDITING.md). Other packs have different redistribution terms. |
| [Wyzowl SFX Kit](https://github.com/wyzowl/sfx-kit/tree/92780e7ab0cdfb557497a988089c47f46e8c7412) | 320 | CC0 sounds with [authored timing and usage](../catalog/kit-sounds.json) and [measurements](../catalog/kit-analysis.json). Use Curio's `path` for local files. |
| [soundcn](https://github.com/kapishdima/soundcn/tree/7cbfbb3f56e8548b81fb26410bdcea657447d087) | 695 | Selected 1,399 Kenney CC0 entries from 806 Ogg files and 813 MP3 modules. Of 1,389 distinct files, 694 overlap with Free SFX. The 220 Blizzard entries are references only. The [MIT notice](../licenses/soundcn-MIT.txt) applies to code. |
| [Earshot](https://github.com/Leonxlnx/earshot/tree/7a7f7c5c70d4a763a1eca4b3666af7c77e313f97#licence) | 1,273 | Rendered with seed 0 at 48 kHz, 24-bit FLAC. Includes 922 designs, 252 bank sounds and 99 recipes. `LicenseRef-Earshot-Output` records the author's permission for use without credit. See the [integration notes](../vendor/earshot/CURIO.md), [MIT notice](../licenses/Earshot-MIT.txt) and instrument credits in `licenses/earshot-*.md`. |
| [ESC-10](https://github.com/karolpiczak/ESC-50/blob/33c8ce9eb2cf0b1c2f8bcf322eb349b6be34dbb6/LICENSE) | 398 | Karol J. Piczak, ESC-50, 2015. Included the ESC-10 subset under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) except two Sampling+ files. Other ESC-50 data has noncommercial or individual restrictions. |
| [SoundSafari](https://github.com/SoundSafari/CC0-1.0-Music/tree/655388f987eacf6d08d73080fcc3e727f267bfde) | 267 | The tree lists 9,290 paths and 8,555 distinct audio files. Only the FreePD section identified as CC0 is included. |
| [Free Music Archive](https://github.com/mdeff/fma/tree/607364e7d8263f890d23c838802f29637600611f#acknowledgments-and-licenses) | 437 | Selected MP3s with per-track CC0 metadata and no detected conflicting tags from an index of 106,574 tracks. Credits include artists, titles and original links. |
| **Total** | **10,993** | **10,595** require no credit according to their sources. **398** require attribution. |

## Using the recordings

- Default `free` searches include CC0, Unlicense and Earshot renders. Keep provenance when sharing files.
- Add `--policy credit` to search and export to include attribution-required files. In the player, **Credit required** shows just these files. Copy the relevant lines from `credits.txt` into your credits and describe your changes.
- [ESC-10 credits](../licenses/ESC-10-credits.txt) list individual creators and sources. The matching process resolved one typo in `5-141683-Ad` by its Freesound number in the [original license](../licenses/ESC-50.txt).
- `nc` calls for noncommercial use and attribution checks. `review` prevents automatic downloads or exports. `search --catalog --policy all` includes references to recordings outside this distribution. Check redistribution rights before repackaging.
- For `earshot fit`, `vary` and `--morph` preserve the rights and credit lines of every input recording. These outputs do not automatically enter the free pool.
- The [browser synth](GENERATION.md) generates WAVs without samples. `LicenseRef-Curio-Synth` identifies these outputs. The example WAVs are separate from the catalogue counts. Keep each recording's credits when mixing.

## FMA metadata

Michaël Defferrard, Kirell Benzi, Pierre Vandergheynst and Xavier Bresson. *FMA: A Dataset for Music Analysis*. ISMIR 2017. [Dataset](https://github.com/mdeff/fma) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Curio selected and joined track, genre and license fields, added paths and hashes, measured durations and peaks, computed waveforms and estimated tempo where possible. Retain the citation and change summary when sharing the derived catalogue. The [FMA code license](../licenses/FMA-code.txt) is separate from the music licenses.

## Counting and verification

The first six sources yielded 14,741 records and 13,700 distinct SHA-256 hashes. The local selection contains 10,289 of these. Another 1,542 are marked `nc` and 1,869 require review. The 704 music selections bring the total to 10,993. Different encodings of a performance can have different hashes.

Converting 3,455 WAV files to FLAC saved 1,111,066,398 bytes. PCM samples and sample rates matched. Two AIFF and two Ogg files with WAV extensions were decoded to WAV. `original_sha256` records the input hash after a conversion, while `sha256` identifies the distributed file.

[Music exceptions](../catalog/exceptions.json) document eight decode failures and 55 conflicts in licensing metadata. All 704 selected music tracks passed source hash and full decoding checks. These are technical checks. Review the intended use and audition the material before delivery.
