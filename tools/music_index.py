"""Build the on-demand music catalogue from the pinned tree, FMA metadata and ZIP directory."""
import argparse
import bz2
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
from sources import ROOT, LOCK, AUDIO


def safari(cache):
    tree = json.loads((cache / "safari-tree.json").read_text())
    assert tree["sha"] == LOCK["safari"]["commit"] and not tree["truncated"]
    by_blob = {}
    for it in tree["tree"]:
        path = Path(it["path"])
        if it["type"] != "blob" or path.suffix.lower() not in AUDIO:
            continue
        key = it["sha"]
        if key in by_blob:
            by_blob[key].setdefault("aliases", []).append(it["path"])
            continue
        pack = path.parts[0]
        title = re.sub(r"\(chosic.com\)$", "", path.stem.replace("_", " ")).strip()
        by_blob[key] = dict(id="saf-" + key[:16], source="safari", pack=pack, title=title, original=it["path"],
                            format=path.suffix.lower()[1:], bytes=it["size"], blob=key, duration_ms=None,
                            license="CC0-1.0" if pack == "freepd.com" else "LicenseRef-Safari-Check",
                            policy="free" if pack == "freepd.com" else "review")
    yield from by_blob.values()


def files(z, name):
    return csv.reader(io.TextIOWrapper(z.open("fma_metadata/" + name + ".csv"), encoding="utf-8", newline=""))


def rights(url):
    if url == "https://creativecommons.org/publicdomain/zero/1.0/":
        return "CC0-1.0", "free"
    m = re.fullmatch(r"https://creativecommons.org/licenses/(by(?:-nc)?(?:-sa|-nd)?)/(\d\.\d)/(?:([a-z-]+)/)?", url)
    if not m:
        return "LicenseRef-FMA-Check", "review"
    name, version, port = m.groups()
    label = "CC-" + name.upper() + "-" + version + ("-" + port.upper() if port else "")
    return label, {"by":"credit", "by-nc":"nc"}.get(name, "review")


def fma(cache):
    cfg = LOCK["fma"]
    for part in ("start", "end"):
        assert hashlib.sha256((cache / f"fma-{part}.bin").read_bytes()).hexdigest() == cfg[part + "_sha256"]
    tail = cache / "fma-end.bin"
    base = cfg["size"] - tail.stat().st_size
    with zipfile.ZipFile(tail) as z:
        info = z.infolist()
        assert info[1].filename == "fma_full/checksums"
        table = {int(Path(k.filename).stem): k for k in info[2:]}
        offsets = {a.filename:b.header_offset-a.header_offset for a,b in zip(info,info[1:])}
        offsets[info[-1].filename] = z.start_dir - info[-1].header_offset
    sums = bz2.decompress((cache / "fma-start.bin").read_bytes()[346:]).decode()
    hashes = {int(Path(p).stem):h for h,p in (s.split() for s in sums.splitlines())}
    assert set(hashes) == set(table)
    meta = cache / "fma_metadata.zip"
    with meta.open("rb") as f:
        assert hashlib.file_digest(f, "sha1").hexdigest() == cfg["metadata_sha1"]
    csv.field_size_limit(5000000)
    with zipfile.ZipFile(meta) as z:
        genre = {r[0]:r[3] for r in files(z, "genres")}
        raw = files(z, "raw_tracks")
        head = next(raw)
        assert head[12] == "license_url" and head[38] == "track_url"
        urls = {int(r[0]): (r[12].replace("http://","https://"), r[38]) for r in raw if r[0].isdigit()}
        tracks = files(z, "tracks")
        next(tracks)
        assert next(tracks)[52] == "title"
        next(tracks)
        for t in tracks:
            i = int(t[0])
            k = table[i]
            assert k.compress_type == zipfile.ZIP_BZIP2 and not k.flag_bits
            url, page = urls[i]
            license, policy = rights(url)
            genres = list(dict.fromkeys(x for x in [t[40]] + [genre[g] for g in re.findall(r"\d+",t[41])] if x))
            yield dict(id=f"fma-{i:06}", source="fma", title=t[52] or f"Track {i}", artist=t[26], album=t[11],
                       genres=genres, format="mp3", duration_ms=int(t[38])*1000, license=license, policy=policy,
                       license_url=url, license_title=t[46], page=page, original=k.filename, sha1=hashes[i],
                       bytes=k.file_size, offset=base + k.header_offset, length=offsets[k.filename], crc=k.CRC)


def build(cache):
    all_rows = [*safari(cache), *fma(cache)]
    assert len({r["id"] for r in all_rows}) == len(all_rows)
    print(Counter((r["source"],r["policy"]) for r in all_rows))
    with (ROOT / "catalog/music.jsonl.gz").open("wb") as file, gzip.GzipFile(
            filename="", mode="wb", fileobj=file, mtime=0, compresslevel=5) as data:
        for r in all_rows:
            data.write((json.dumps(r, ensure_ascii=False, separators=(",",":")) + "\n").encode())



if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cache", type=Path)
    build(ap.parse_args().cache)
