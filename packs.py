"""Static public release index and explicit downloads. No network access on import or search."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import ssl
import subprocess
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
CAT = ROOT / "catalog"
RELEASE = json.loads((CAT/"release.json").read_text(encoding="utf-8"))
PACKS = RELEASE["packs"]
CHUNK = 1024 * 1024


@lru_cache(maxsize=1)
def index():
    data = (CAT/"downloads.jsonl").read_bytes()
    if hashlib.sha256(data).hexdigest() != RELEASE["index_sha256"]:
        raise ValueError("Invalid public download index")
    rows = {r["id"]:r for r in map(json.loads,data.splitlines())}
    if len(rows) != RELEASE["total"]:
        raise ValueError("Incomplete download index")
    return rows


def location(key):
    r = index().get(key)
    if not r:
        return None
    d = {k:r[k] for k in ("pack","url","bytes","sha256")}
    if r["pack"] != "git":
        d["range"] = f'bytes={r["offset"]}-{r["offset"]+r["bytes"]-1}'
    return d


def request(url, byte_range=None):
    if not url.startswith(("https://github.com/vvvivaldy/curio-sound/releases/download/",
                           "https://raw.githubusercontent.com/vvvivaldy/curio-sound/")):
        raise ValueError("Unexpected release URL")
    context = ssl.create_default_context()
    if not context.get_ca_certs() and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations("/etc/ssl/cert.pem")
    headers = {"User-Agent":"CurioSound/1", "Accept-Encoding":"identity"}
    if byte_range:
        headers["Range"] = byte_range
    return urllib.request.urlopen(urllib.request.Request(url,headers=headers), context=context,timeout=120)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def target(r):
    path = ROOT/r["path"]
    if not r["path"].startswith(("sounds/","offline/")) or path.is_symlink() or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f'Unsafe output path for {r["id"]}')
    return path


def present(r):
    path = target(r)
    if not path.exists():
        return False
    if path.stat().st_size != r["bytes"] or digest(path) != r["sha256"]:
        raise ValueError(f"Existing file differs, move it aside and retry: {path}")
    return True


def save(r,data):
    if len(data)!=r["bytes"] or hashlib.sha256(data).hexdigest()!=r["sha256"]:
        raise ValueError("Recording checksum failed: "+r["id"])
    path = target(r)
    path.parent.mkdir(exist_ok=True,parents=True)
    with path.open("xb") as file:
        try:
            file.write(data)
            file.flush()
        except BaseException:
            file.close()
            path.unlink(missing_ok=True)
            raise
    return path


def fetch(key):
    r = index()[key]
    if present(r):
        return target(r)
    loc = location(key)
    with request(loc["url"],loc.get("range")) as stream:
        if "range" in loc:
            expected = loc["range"].replace("=", " ")+"/"+str(PACKS[r["pack"]]["bytes"])
            if stream.status != 206 or stream.headers.get("Content-Range") != expected:
                raise ValueError("Byte ranges unavailable. Use python3 curio.py install --audio-only.")
        return save(r, stream.read(r["bytes"]+1))


def download(pack,cache):
    path = cache / (pack["file"]+".part")
    if path.is_symlink():
        raise ValueError("Invalid partial archive")
    size = path.stat().st_size if path.exists() else 0
    if size == pack["bytes"]:
        return path
    if size > pack["bytes"]:
        raise ValueError(f"Unexpected partial archive size: {path}")
    print(f'Fetching {pack["file"]} ({pack["bytes"]-size:,} bytes remaining)', file=sys.stderr,flush=True)
    with request(pack["url"], f"bytes={size}-" if size else None) as stream:
        if stream.status == 206:
            expected = f'bytes {size}-{pack["bytes"]-1}/{pack["bytes"]}'
            if stream.headers.get("Content-Range") != expected:
                raise ValueError("Server returned an unexpected range")
        elif stream.status == 200:
            size = 0
        else:
            raise ValueError("Unexpected download status")
        with path.open("ab" if size else "wb") as file:
            while chunk := stream.read(CHUNK):
                if size+len(chunk) > pack["bytes"]:
                    raise ValueError("Oversized download")
                file.write(chunk)
                size += len(chunk)
    if size != pack["bytes"]:
        raise ValueError(f"Interrupted download of {pack['file']}. Run install again to resume.")
    return path


def install(db, audio_only=False, from_dir=None):
    import library
    if not audio_only and (sys.implementation.name != "cpython" or sys.version_info[:2] != (3,12)):
        raise ValueError("Use CPython 3.12 for Earshot or install --audio-only with Python 3.11+.")
    groups = {key:[] for key in PACKS}
    for r in index().values():
        ref = db[r["id"]]
        if any(ref[k] != r[k] for k in ("path","bytes","sha256","policy","license")) or r["policy"] not in ("free","credit"):
            raise ValueError("Release and catalogue disagree: "+r["id"])
        if present(r):
            continue
        if r["pack"] == "git":
            if from_dir:
                raise ValueError("Restore the starter checkout first: "+r["path"])
            fetch(r["id"])
        else:
            groups[r["pack"]].append(r)
    cache = ROOT/"offline"
    if cache.is_symlink():
        raise ValueError("Expected a local offline directory")
    cache.mkdir(exist_ok=True)
    for key,rows in groups.items():
        if not rows:
            continue
        pack = PACKS[key]
        path = from_dir/pack["file"] if from_dir else download(pack,cache)
        if path.stat().st_size != pack["bytes"] or digest(path)!=pack["sha256"]:
            if not from_dir:
                path.unlink(missing_ok=True)
            raise ValueError(f"Archive verification failed: {path}. Retry install.")
        print(f'Installing {len(rows)} files from {pack["file"]}',file=sys.stderr,flush=True)
        with zipfile.ZipFile(path) as archive:
            for r in rows:
                info = archive.getinfo(r["path"])
                if info.file_size != r["bytes"] or info.compress_type != zipfile.ZIP_STORED:
                    raise ValueError("Unexpected ZIP member: "+r["id"])
                save(r,archive.read(info))
        if not from_dir:
            path.unlink()
    report = library.check(db,full=True)
    ready = cache/"ready.js"
    content = b"window.offlineReady=true;\n"
    if ready.is_symlink() or (ready.exists() and ready.read_bytes().strip() != content.strip()):
        raise ValueError("Unexpected player marker. Check offline/ready.js.")
    if not ready.exists():
        with ready.open("xb") as file:
            file.write(content)
    if not audio_only:
        subprocess.run([sys.executable,str(ROOT/"tools/setup_earshot.py")],stdout=sys.stderr,check=True)
    return dict(report,release=RELEASE["version"],earshot_checked=not audio_only)
