"""Read the six fixed upstream formats without executing their install scripts."""
import base64
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "sources.lock.json").read_text())
AUDIO = {".ogg", ".flac", ".mp3", ".wav", ".m4a", ".aiff"}


def check(root, source):
    path = root / source
    head = subprocess.check_output(["git", "-C", path, "rev-parse", "HEAD"], text=True).strip()
    if head != LOCK[source]["commit"]:
        raise ValueError(f"{path} expected {LOCK[source]['commit']}, got {head}")
    if subprocess.check_output(["git", "-C", path, "status", "--porcelain"]):
        raise ValueError(f"Use a clean checkout for {path}")
    return path


def files(path):
    return sorted(p for p in path.rglob("*") if p.suffix.lower() in AUDIO and p.is_file())


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def mp3(module):
    match = re.search(rb"data:audio/(?:mpeg|mp3);base64,([A-Za-z0-9+/=]+)", module.read_bytes())
    if not match:
        raise ValueError(f"No embedded sound in {module}")
    return base64.b64decode(match[1], validate=True)


def entries(up, cache, source):
    root = check(up, source)

    def item(file, pack, label=None, license="CC0-1.0", policy="free", **more):
        return dict(source=source, pack=pack, title=label or file.stem, license=license,
                    policy=policy, original=str(file.relative_to(root).as_posix()), input=str(file), **more)

    if source == "kit":
        for v in json.loads((root / "sounds.json").read_text())["sounds"]:
            yield item(root / v["file"], v["category"], v["id"], tags=v["tags"], kit=v["id"],
                       sync=v["sync"], uses=v["use_for"], avoid=v["avoid_for"], fit=v.get("fits_seconds"),
                       rate=v["adapt"].get("rate"), description=v["description"])
    if source == "free":
        manifest = rows(root / "CATALOG.csv")
        assert len(files(root / "sounds")) == len(manifest)
        for v in manifest:
            pack = v["source"]
            license = {"plopsnd": "Unlicense", "sound-cc0": "CC0-1.0 OR Unlicense"}.get(pack, "CC0-1.0")
            yield item(root / v["path"], pack, license=license, group=v["category"],
                       expected=v["sha256"], aliases=v["duplicates_removed"])
    if source == "gfxer":
        folder = root / "skills/sfx-library"
        table = (folder / "references/CATALOG.md").read_text()
        uses = {}
        for role, body in re.findall(r"^## (\S+) \(\d+\)\n([\s\S]*?)(?=^## |\Z)", table, re.M):
            for line in body.splitlines():
                if chr(96) in line:
                    uses[role, line.split(chr(96))[1]] = int(line.split("|")[-2].strip() or 0)
        for p in files(folder / "sounds"):
            cc0 = p.name.startswith("cc0_")
            yield item(p, p.parent.name, re.sub(r"^([^_]+__|cc0_|haz_|lumoir_|mi_)", "", p.stem),
                       "CC0-1.0" if cc0 else "LicenseRef-GFXER-" + re.sub(r"[^a-zA-Z0-9-]", "", p.stem.split("_")[0]),
                       "free" if cc0 else "review", uses_count=uses.get((p.parent.name, p.name), 0))
    if source == "soundcn":
        licensed = {True: ("CC0-1.0", "free"), False: ("LicenseRef-Blizzard", "review")}
        for p in files(root / "assets"):
            group = p.relative_to(root / "assets").parts[0]
            assert group == "wow" or group.startswith("kenney_")
            yield item(p, group, p.stem, *licensed[group != "wow"])
        for v in json.loads((root / "registry.json").read_text())["items"]:
            if v["type"] != "registry:block":
                continue
            meta = v["meta"]
            cc0 = meta["license"] == "CC0" and "Kenney" in v["author"]
            assert cc0 or "Blizzard" in v["author"]
            module = root / v["files"][0]["path"]
            data = mp3(module)
            extracted = cache / "embedded" / (hashlib.sha256(data).hexdigest() + ".mp3")
            extracted.parent.mkdir(exist_ok=True, parents=True)
            if not extracted.exists():
                extracted.write_bytes(data)
            row = item(module, "registry", v["name"], *licensed[cc0], group=v["categories"][0],
                       tags=v["categories"] + meta.get("tags", []) + meta.get("keywords", []), description=v["description"])
            row["input"] = str(extracted)
            yield row
    if source == "esc":
        license_text = (root / "LICENSE").read_text()
        credits = dict(re.findall(r"^- \[([\w-]+)\.ogg\]: (.*)$", license_text, re.M))
        credits["5-141683-A"] = credits.pop("5-141683-Ad")  # Single typo in upstream LICENSE, same Freesound ID.
        for r in rows(root / "meta/esc50.csv"):
            clip = r["filename"]
            credit = credits[clip.rsplit("-", 1)[0]]
            short = r["esc10"] == "True"
            license = "CC-BY-3.0" if short else "CC-BY-NC-3.0"
            policy = "credit" if short else "nc"
            if "CC-Sampling+" in credit or (short and "CC-BY-NC" in credit):
                policy = "review"
            yield item(root / "audio" / clip, "esc10" if short else "esc50", r["category"], license, policy,
                       esc=dict(fold=int(r["fold"]), take=r["take"], target=int(r["target"]),
                                freesound_id=r["src_file"], original_credit=credit),
                       credit=f"{clip} · Karol J. Piczak, ESC-50 / {'ESC-10' if short else 'ESC-50'} "
                              f"https://github.com/karolpiczak/ESC-50 · {license} "
                              f"https://creativecommons.org/licenses/{'by' if short else 'by-nc'}/3.0/ · {credit}")
    if source == "earshot":
        for r in json.loads((cache / "rendered/manifest.json").read_text()):
            v = r["source"]
            description = v.get("says") or v.get("notes") or ""
            if isinstance(description, list):
                description = description[0]
            tags = [str(x) for k in ("tags", "uses", "things", "kinds", "domains") for x in v.get(k, [])]
            yield dict(source=source, pack=r["kind"], title=r["id"], license="LicenseRef-Earshot-Output",
                       policy="free", original=r["kind"] + "/" + r["id"], seed=r["seed"], loop=r["loop"],
                       group=v.get("kind") or v.get("category") or r["kind"], tags=tags, description=description,
                       input=str(cache / "rendered" / r["file"]))
