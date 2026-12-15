"""Decode, validate, and measure. Cache by SHA-256, never by title or file length."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import io
import json
import math
import subprocess
import numpy as np
import soundfile as sf
from sources import entries


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure(args):
    p, dest, key = args
    f = dest / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    bad_container = p.suffix.lower() == ".wav" and p.open("rb").read(4) == b"OggS"
    try:
        if bad_container or sf.info(p).duration > 2400:
            raise ValueError("Check header with FFmpeg")
        y, sr = sf.read(p, dtype="float32", always_2d=True)
        if not len(y):
            raise ValueError("Empty")
    except (RuntimeError, ValueError):
        data = subprocess.check_output([
            "ffmpeg", "-v", "error", "-nostdin", "-i", str(p), "-map", "0:a:0", "-f", "wav",
            "-c:a", "pcm_f32le", "pipe:1"], timeout=90)
        y, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=True)
    if not len(y) or not np.isfinite(y).all():
        raise ValueError(f"No valid samples in {p}")
    if bad_container or p.suffix.lower() == ".aiff":
        audio = dest / (key + ".wav")
        sf.write(audio, y, sr, subtype="PCM_24")
    else:
        audio = p
    n, ch = y.shape
    amp = np.abs(y).max(axis=1)
    peak = float(amp.max())
    start = int(np.argmax(amp > max(peak * 0.045, 1e-6)))
    steps = 80
    block = math.ceil(n / steps)
    levels = np.pad(amp, (0, steps * block - n)).reshape(steps, block).max(axis=1)
    bars = (np.sqrt(levels / max(peak, 1e-9)) * 60).round().astype(int)
    chars = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    data = dict(duration_ms=max(1, round(1000*n/sr)), hz=sr, channels=ch,
                peak_dbfs=round(20*math.log10(peak), 2) if peak else None,
                peak_ms=round(1000*int(amp.argmax())/sr), onset_ms=round(1000*start/sr),
                waveform="".join(chars[x] for x in bars), bytes=audio.stat().st_size,
                sha256=sha(audio) if p != audio else key,
                format=audio.suffix.lower()[1:], converted=p != audio)
    f.write_text(json.dumps(data))
    return data


def prepare(cache, keys):
    dest = cache / "metrics"
    dest.mkdir(exist_ok=True, parents=True)
    for k in keys:
        rows = list(entries(cache / "upstream", cache, k))
        print(k, len(rows), flush=True)
        unique = {}
        for r in rows:
            path = Path(r["input"])
            digest = sha(path)
            if r.get("expected") and digest != r["expected"]:
                raise ValueError(f"Hash mismatch {path}")
            r["digest"] = digest
            unique[digest] = path
        with ThreadPoolExecutor(max_workers=4) as pool:
            result = list(pool.map(measure, [(p, dest, d) for d,p in unique.items()]))
        print(len(result), "decoded,", sum(x["converted"] for x in result), "converted,",
              sum(x["peak_dbfs"] is None for x in result), "silent", flush=True)
        (cache / (k + ".json")).write_text(json.dumps(rows, ensure_ascii=False))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cache", type=Path)
    ap.add_argument("sources", nargs="*", default=["kit", "free", "gfxer", "soundcn", "esc", "earshot"])
    a = ap.parse_args()
    prepare(a.cache.resolve(), a.sources)
