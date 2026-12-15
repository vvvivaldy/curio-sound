"""Prepare the twelve offline music examples. Downloads only the listed IDs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import music


def get(r):
    if r["policy"] != "free":
        raise ValueError(r["id"])
    path = music.fetch(r)
    print(r["id"], r["title"], path.stat().st_size, flush=True)


if __name__ == "__main__":
    tracks = list(music.streams(ids=set(music.STARTERS)))
    assert len(tracks) == len(music.STARTERS)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(get, tracks))
