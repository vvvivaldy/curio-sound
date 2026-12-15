"""Produce a local, deterministic take of every Earshot design, bank entry and recipe."""
import argparse
import json
from pathlib import Path
import re
import sys
import subprocess
import numpy as np
import soundfile as sf

COMMIT = "7a7f7c5c70d4a763a1eca4b3666af7c77e313f97"


def render(root, dest, seed=0, only=None):
    if subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() != COMMIT:
        raise ValueError(f"Expected Earshot commit {COMMIT}")
    if subprocess.check_output(["git", "-C", root, "status", "--porcelain", "--untracked-files=normal"]):
        raise ValueError("Use a clean Earshot checkout")
    sys.path.insert(0, str(root.resolve()))
    from earshot.sounds import registry
    from earshot.forge import bank
    from earshot import recipe

    todo = [("design", r["id"], r) for r in registry.rows()]
    todo += [("bank", r["id"], r) for r in bank.list_sounds()]
    todo += [("recipe", p.stem, json.loads(p.read_text()))
             for p in sorted((root / "earshot/data/recipes").glob("*.json"))]
    if only:
        todo = [r for r in todo if f"{r[0]}/{r[1]}" == only]
        if not todo:
            raise ValueError(f"Unknown design {only}")
    dest.mkdir(exist_ok=True, parents=True)
    records, errors = [], []
    for i, (kind, key, src) in enumerate(todo, 1):
        name = kind + "-" + re.sub(r"[^a-zA-Z0-9_-]+", "-", key)
        wav = dest / (name + ".flac")
        info = dest / (name + ".json")
        try:
            if not (wav.exists() and info.exists() and json.loads(info.read_text())["seed"] == seed):
                if kind == "design":
                    y, meta = registry.render(key, seed=seed, check=False)
                elif kind == "bank":
                    y, meta = bank.render(key, seed=seed, checks=False)
                else:
                    y, meta = recipe.render(src, seed=seed)
                if not len(y) or not np.isfinite(y).all() or not np.any(y):
                    raise ValueError("Empty signal")
                sf.write(wav, y, 48000, subtype="PCM_24")
                row = dict(kind=kind, id=key, seed=seed, file=wav.name, source=src,
                           loop=bool(meta.get("loop")), parts=meta.get("parts", []))
                info.write_text(json.dumps(row, ensure_ascii=False))
            row = json.loads(info.read_text())
            assert row["id"] == key
            records.append(row)
        except Exception as exc:
            errors.append((key, str(exc)))
            print("ERROR", key, exc, file=sys.stderr, flush=True)
        if i % 100 == 0:
            print(i, "of", len(todo), flush=True)
    print("Rendered", len(records), "errors", len(errors), flush=True)
    if errors:
        raise RuntimeError(errors[:4])
    if not only:
        (dest / "manifest.json").write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("checkout", type=Path)
    ap.add_argument("dest", type=Path)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--only", help="e.g. design/success/fifth, bank/click/double, recipe/avalanche")
    a = ap.parse_args()
    render(a.checkout, a.dest, a.seed, a.only)
