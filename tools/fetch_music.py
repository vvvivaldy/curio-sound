"""Download only the ordered list of CC0 files. Re-running verifies and reuses good files."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys
import time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import music


def get(r):
    if r["policy"] != "free" or r["license"] != "CC0-1.0":
        raise ValueError(f"Outside the CC0 set: {r['id']}")
    for attempt in range(3):
        try:
            return music.fetch(r)
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2**(attempt+1))


def run(ids, limit):
    rows = list(music.streams(ids=set(ids), policies={"free"}))
    assert len(rows) == len(ids) and 0 < sum(t["bytes"] for t in rows) <= limit*1000000
    print(len(rows), sum(t["bytes"] for t in rows), "bytes", flush=True)
    failed = []
    # Keep both hosts lightly loaded and avoid opening hundreds of concurrent connections.
    with ThreadPoolExecutor(max_workers=4) as pool:
        running = {pool.submit(get, r):r["id"] for r in rows}
        for n, task in enumerate(as_completed(running), 1):
            try:
                task.result()
            except Exception as e:
                failed.append(running[task])
                print("ERROR", running[task], str(e)[:200], flush=True)
            if n%25 == 0:
                print(n, "of", len(rows), flush=True)
    print("Verified", len(rows)-len(failed), "failed", failed)
    return bool(failed)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("ids", type=Path, default=music.ROOT / "catalog/playlist.json", nargs="?")
    ap.add_argument("--limit-mb", type=int, default=3000)
    args = ap.parse_args()
    sys.exit(run(json.loads(args.ids.read_text()), args.limit_mb))
