"""Lossless WAV compression with a sample-for-sample check before accepting the output."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import hashlib
import numpy as np
import soundfile as sf


def compress(file, dest):
    spec = sf.info(file)
    if spec.subtype not in ("PCM_16","PCM_24") or spec.channels > 8:
        return False
    data, rate = sf.read(file, dtype="int32", always_2d=True)
    sf.write(dest, data, rate, format="FLAC", subtype=spec.subtype, compression_level=0.8)
    decoded, newrate = sf.read(dest, dtype="int32", always_2d=True)
    if rate != newrate or not np.array_equal(data, decoded):
        raise ValueError(f"PCM mismatch at {file}")
    return True


def pack(cache):
    folder = cache / "flac"
    folder.mkdir(exist_ok=True, parents=True)

    def convert(r):
        orig = Path(r["input"])
        meta = json.loads((cache / "metrics" / (r["digest"]+".json")).read_text())
        if (orig.suffix.lower() != ".wav" or meta["converted"] or meta["bytes"] < 30000
                or r["policy"] not in ("free","credit") or r["pack"] == "sfx-kit"):
            return None
        dst = folder / (r["digest"] + ".flac")
        if not compress(orig, dst) or dst.stat().st_size >= meta["bytes"] * .98:
            return None
        return (r["digest"], [hashlib.sha256(dst.read_bytes()).hexdigest(), dst.stat().st_size],
                meta["bytes"]-dst.stat().st_size)

    records = [r for s in ("free","esc") for r in json.loads((cache / (s+".json")).read_text())]
    with ThreadPoolExecutor(max_workers=3) as pool:
        result = [r for r in pool.map(convert, records) if r]
    (cache / "flac.json").write_text(json.dumps({r[0]:r[1] for r in result}))
    print(len(result), "files verified,", sum(r[2] for r in result), "bytes saved")


if __name__ == "__main__":
    pack(Path(sys.argv[1]))
