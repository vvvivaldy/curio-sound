"""Choose a breadth-first mix by artist, genre and length from the pinned CC0 entries."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import music


def select(budget):
    rows = list(music.streams(policies={"free"}))
    assert all(r["license"] == "CC0-1.0" for r in rows)
    out = {r["id"]:r for r in rows if r["id"] in music.STARTERS}
    def add(pool, max_bytes, aim):
        album_count = Counter()
        genre_count = Counter()
        artist_count = Counter()
        def weight(t):
            artist = t.get("artist")
            genre = (t.get("genres") or [""])[0]
            duration = (t["duration_ms"] or 0) / 1000
            return (artist_count[artist]*1.3 + album_count[t.get("album")]*0.6
                    + genre_count[genre]*.14 + t["bytes"]/1800000
                    + (abs(aim-duration)/aim if aim else 0), t["id"])
        while pool:
            w = min(pool, key=weight)
            pool.remove(w)
            if w["id"] in out or w["bytes"] > max_bytes:
                continue
            out[w["id"]] = w
            max_bytes -= w["bytes"]
            artist_count[w.get("artist")] += 1
            album_count[w.get("album")] += 1
            genre_count[(w.get("genres") or [""])[0]] += 1
        return max_bytes
    total = int(budget*1e6) - sum(r["bytes"] for r in out.values())
    rem = add([r for r in rows if r["source"]=="safari" and r["bytes"]>450000], int(total*.40), 0)
    rem += add([r for r in rows if r["source"]=="fma" and 15000<=r["duration_ms"]<60000], int(total*.065), 30)
    add([r for r in rows if r["source"]=="fma" and 60000<=r["duration_ms"]<420000], int(total*.535)+rem, 160)
    print("Selected", len(out), sum(r["bytes"] for r in out.values()),
          Counter(r["source"] for r in out.values()), "long FMA", sum((r["duration_ms"] or 0) >= 60000 for r in out.values()))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("budget_mb", type=int)
    ap.add_argument("ids", type=Path)
    a = ap.parse_args()
    a.ids.write_text(json.dumps(list(select(a.budget_mb)), indent=1) + "\n")
