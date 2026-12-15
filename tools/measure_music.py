"""Measure real decoded music, keep separate editorial and machine-estimated fields."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import subprocess
import numpy as np
import soundfile as sf
from analyze import measure, sha
from sources import ROOT
sys.path.insert(0, str(ROOT))
import music


def tempo(path):
    # A beat candidate, not a beat grid. Use the middle 45 s, spectral flux and normalized lag strength.
    with sf.SoundFile(path) as a:
        rate = a.samplerate
        a.seek(max(0,(a.frames - 45*rate)//2))
        signal = a.read(45*rate, dtype="float32", always_2d=True).mean(axis=1)
    if len(signal) < rate * 12:
        return None
    hop = round(rate / 100)
    frames = np.lib.stride_tricks.sliding_window_view(signal, 2 * hop)[::hop]
    mag = abs(np.fft.rfft(frames*np.hanning(2*hop), axis=1))
    flux = np.clip(np.diff(np.log1p(5*mag), axis=0),0,None).sum(axis=1)
    flux -= flux.mean()
    c = np.correlate(flux, flux, "full")[len(flux)-1:]
    if c[0] <= 0:
        return None
    c /= c[0]
    n = max(range(32,87), key=lambda k: (c[k]+c[k*2]*.45+c[k*3]*.25)*(1-abs(k-50)*.005))
    return round(60*rate/hop/n) if c[n] > .18 else None


def analyze(track):
    p = ROOT / track["path"]
    cache = dest / (track["id"]+".json")
    if not p.is_file() or cache.is_file():
        return
    music.verify(track, p.read_bytes())
    data = measure((p, dest, sha(p)))
    result = subprocess.check_output(["ffprobe","-v","error","-show_entries",
              "format_tags=artist,genre,title,copyright","-of","json",str(p)])
    tags = json.loads(result).get("format",{}).get("tags",{})
    data["embedded"] = {k.lower():str(v).strip() for k,v in tags.items() if v}
    data["bpm_estimate"] = tempo(p)
    cache.write_text(json.dumps(data, ensure_ascii=False))
    return track["id"]


if __name__ == "__main__":
    dest = Path(sys.argv[1]) / "tracks"
    dest.mkdir(exist_ok=True, parents=True)
    ids = set(json.loads((ROOT / "catalog/playlist.json").read_text()))
    tracks = list(music.streams(ids=ids, policies={"free"}))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for i,k in enumerate(pool.map(analyze, tracks),1):
            if k and i%25==0:
                print(i,k,flush=True)
    print("Measured",sum((dest/(i+".json")).is_file() for i in ids),"of", len(ids),flush=True)
