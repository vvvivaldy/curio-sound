"""Build reproducible offline packs and a byte-addressable, public audio index."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import library

VERSION = "v1.0.0"
REPO = "vvvivaldy/curio-sound"
BASE = f"https://github.com/{REPO}/releases/download/{VERSION}/"
RAW = f"https://raw.githubusercontent.com/{REPO}/{VERSION}/"


def create(out):
    out.mkdir(parents=True, exist_ok=True)
    records = sorted((r for r in library.read().values() if r.get("path")), key=lambda r:r["id"])
    if len(records) != 10993 or any(r["policy"] not in ("free","credit") or
                                    r["policy"]=="credit" and not r.get("credit") for r in records):
        raise ValueError("Check catalogue size, rights and attribution")
    groups = {"sfx":[], "music-1":[], "music-2":[]}
    sizes = [0,0]
    files = {}
    for r in records:
        name = r["path"]
        if (ROOT/name).is_symlink() or not (ROOT/name).resolve().is_relative_to(ROOT):
            raise ValueError(name)
        if r["bundled"]:
            library.verify(r)
            files[r["id"]] = {"pack":"git","url":RAW+name}
        elif name.startswith("offline/music/"):
            idx = sizes.index(min(sizes))
            sizes[idx] += r["bytes"]
            groups[f"music-{idx+1}"].append(r)
        elif name.startswith("offline/sounds/"):
            groups["sfx"].append(r)
        else:
            raise ValueError(name)
    packs = {}
    notices = ["THIRD_PARTY.md","sources.lock.json","docs/SOURCES.md","LICENSE"]
    notices += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/"licenses").rglob("*")
                      if p.is_file() and p.name != ".DS_Store")
    for key,rows in groups.items():
        dest = out / f"curio-{key}.zip"
        with zipfile.ZipFile(dest,"x",compression=zipfile.ZIP_STORED) as z:
            for n in notices:
                z.writestr(zipfile.ZipInfo("offline/notices/"+key+"/"+n), (ROOT/n).read_bytes())
            for row in rows:
                name = row["path"]
                data = (ROOT/name).read_bytes()
                if len(data)!=row["bytes"] or hashlib.sha256(data).hexdigest()!=row["sha256"]:
                    raise ValueError("Bad audio: "+name)
                info = zipfile.ZipInfo(name)
                z.writestr(info, data)
                start = info.header_offset+30+len(name.encode("utf8"))
                files[row["id"]] = dict(pack=key,url=BASE+dest.name,offset=start)
        with dest.open("rb") as f:
            digest = hashlib.file_digest(f,"sha256").hexdigest()
        size = dest.stat().st_size
        assert size < 2**31
        packs[key] = dict(file=dest.name,url=BASE+dest.name,bytes=size,sha256=digest,count=len(rows))
        print(key,len(rows),size,flush=True)
    index = ROOT/"catalog/downloads.jsonl"
    with index.open("w",encoding="utf-8",newline="\n") as f:
        for r in records:
            entry = {k:r[k] for k in ("id","title","artist","category","source","license","policy","duration_ms",
                                        "path","bytes","sha256","credit") if r.get(k) is not None}
            f.write(json.dumps({**entry,**files[r["id"]]},ensure_ascii=False,separators=(",",":"))+"\n")
    meta = dict(version=VERSION,repository=REPO,total=len(records),starter=len(records)-sum(len(x) for x in groups.values()),
                index=RAW+"catalog/downloads.jsonl",index_sha256=hashlib.sha256(index.read_bytes()).hexdigest(),
                packs=packs)
    (ROOT/"catalog/release.json").write_text(json.dumps(meta,indent=2)+"\n",encoding="utf-8",newline="\n")
    (out/"SHA256SUMS.txt").write_text("".join(p["sha256"]+"  "+p["file"]+"\n" for p in packs.values()))


if __name__ == "__main__":
    create(Path(sys.argv[1]))
