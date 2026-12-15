"""Restore missing offline audio using pinned upstream checkouts and verified, lossless encodings."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from sources import ROOT, LOCK, check, mp3
sys.path.insert(0,str(ROOT))
import library
import music


def get_source(directory,key,download=False):
    repo=directory/key
    if not repo.exists() and download:
        ref=LOCK[key]
        subprocess.run(["git","init","-q",str(repo)],check=True)
        subprocess.run(["git","-C",str(repo),"fetch","--depth=1",
                        "https://github.com/"+ref["repo"]+".git",ref["commit"]],check=True)
        subprocess.run(["git","-C",str(repo),"checkout","--detach","-q",ref["commit"]],check=True)
    if not repo.is_dir():
        raise ValueError(f"{repo} missing. Provide a pinned checkout or use --get-sources.")
    return check(directory,key)


def restore_one(r,src,out):
    origin=r["origins"][0]
    source=src/origin["original"]
    if origin["source"]=="earshot":
        from render_earshot import render
        import re
        folder=src.parent.parent/"rendered"
        name=re.sub(r"[^a-zA-Z0-9_-]+","-",origin["original"])+".flac"
        source=folder/name
        if not source.exists():
            render(src,folder,only=origin["original"],seed=origin["seed"])
    content=mp3(source) if source.suffix==".ts" else source.read_bytes()
    if hashlib.sha256(content).hexdigest()!=r.get("original_sha256",r["sha256"]):
        raise ValueError(f"Original SHA mismatch for {r['id']}. Preserve your existing offline folder.")
    out.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/out.name
        if r.get("changes","").startswith("WAV to FLAC"):
            from pack import compress
            compress(source,dst)
        elif r.get("changes"):
            from analyze import measure
            measure((source,Path(tmp),r["original_sha256"]))
            dst=Path(tmp)/(r["original_sha256"]+".wav")
        else:
            dst.write_bytes(content)
        if hashlib.sha256(dst.read_bytes()).hexdigest()!=r["sha256"]:
            raise ValueError(f"Encoded hash changed for {r['id']}. Check pinned dependencies.")
        if out.exists():
            raise FileExistsError(out)
        dst.replace(out)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path,help="Scratch space outside the library")
    parser.add_argument("ids",nargs="*",help="Restrict restoration to these local IDs")
    parser.add_argument("--get-sources",action="store_true",help="Fetch missing source checkouts and music over HTTPS")
    opts=parser.parse_args()
    db=library.read()
    paths=[r for r in db.values() if r.get("path")]
    if opts.ids:
        paths=[db[k] for k in opts.ids]
    missing=[r for r in paths if not library.exists(r)]
    if not missing:
        print("Already present",len(paths))
    repos={}
    for i,r in enumerate(missing):
        if not r.get("path") or r["policy"] not in ("free","credit"):
            raise ValueError(f"{r['id']} outside the offline manifest")
        if r["source"] in ("fma","safari"):
            if not opts.get_sources:
                raise ValueError("Missing selected music. Use --get-sources for on-demand retrieval.")
            music.fetch(r)
            library.verify(r)
        else:
            key=r["source"]
            if key not in repos:
                repos[key]=get_source(opts.cache.resolve()/"upstream",key,opts.get_sources)
                if key=="earshot" and not opts.ids:
                    from render_earshot import render
                    render(repos[key],opts.cache.resolve()/"rendered")
            restore_one(r,repos[key],ROOT/r["path"])
        if (i+1)%100==0:print("Restored",i+1,"/",len(missing),flush=True)
    if not opts.ids:
        print(library.check(db,full=True))
        (ROOT/"offline/ready.js").write_text("window.offlineReady=true;\n")


if __name__=="__main__":
    main()
