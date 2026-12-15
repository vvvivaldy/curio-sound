"""Read the compact catalogue. No remote I/O until fetch() is explicitly requested."""
import bz2
import gzip
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import ssl
import tempfile
from urllib.parse import quote
import urllib.request
import zlib

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / "sources.lock.json").read_text())
STARTERS = ("saf-471aa89d8527b9c2", "saf-b2c5caa483badf6f", "saf-45db45664399689d",
            "saf-ccd33792a1fec3ea", "saf-c933d85c18aa30dc", "saf-3d732096935726af",
            "saf-83a9f751b79f3bad", "saf-9173c0a8db750bfd",
            "fma-065651", "fma-088931", "fma-140389", "fma-140406")
MUSIC_ID = re.compile(r"(?:saf-[0-9a-f]{16}|fma-\d{6})")


def streams(source=None, policies=None, ids=None):
    flags = ROOT / "catalog/exceptions.json"
    excluded = json.loads(flags.read_text()) if flags.exists() else {"decode":[], "license":{}}
    prefixes = None if not ids else tuple(('{"id":"' + k + '"').encode() for k in ids)
    access = tuple(('"policy":"' + k + '"').encode() for k in policies) if policies else None
    with gzip.open(ROOT / "catalog/music.jsonl.gz", "rb") as f:
        for line in f:
            if prefixes and not line.startswith(prefixes):
                continue
            if source and not line.startswith(b'{"id":"fma-' if source == "fma" else b'{"id":"saf-'):
                continue
            if access and not any(a in line for a in access):
                continue
            r = json.loads(line)
            if r["id"] in excluded["decode"]:
                r.update(policy="review", warning="Decoder errors in this release")
            if r["id"] in excluded["license"]:
                r.update(policy="review", warning="Conflicting file metadata", embedded_license=excluded["license"][r["id"]])
            if policies and r["policy"] not in policies:
                continue
            r["category"] = "music"
            r["tags"] = r.get("genres", []) + [r.get("artist", ""), r.get("album",""), r.get("pack","")]
            base = "sounds/music" if r["id"] in STARTERS else "offline/music"
            r["path"] = f'{base}/{r["id"]}.{r["format"]}'
            if r["source"] == "fma":
                r["credit"] = " · ".join([r["title"], r["artist"], r["page"], r["license"], r["license_url"]])
            yield r


def record(key):
    if not MUSIC_ID.fullmatch(key):
        raise ValueError(f"Unknown track ID {key}")
    r = next(streams(ids={key}), None)
    if not r:
        raise ValueError(f"Unknown track ID {key}")
    return r


def verify(r, data):
    if len(data) != r["bytes"]:
        raise ValueError("Unexpected track length")
    if r["source"] == "fma":
        if hashlib.sha1(data).hexdigest() != r["sha1"] or zlib.crc32(data) != r["crc"]:
            raise ValueError("FMA checksum failed")
    else:
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != r["blob"]:
            raise ValueError("SoundSafari git blob mismatch")


def read(url, length, offset=None):
    headers = {"User-Agent": "CurioSound/1", "Accept-Encoding": "identity"}
    if offset is not None:
        headers["Range"] = f"bytes={offset}-{offset+length-1}"
    context = ssl.create_default_context()
    if not context.get_ca_certs() and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations("/etc/ssl/cert.pem")
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=80, context=context) as response:
        if offset is not None:
            expected = f'bytes {offset}-{offset+length-1}/{LOCK["fma"]["size"]}'
            if response.status != 206 or response.headers.get("Content-Range") != expected:
                raise ValueError("Server did not honor the range. Full archive download refused.")
        data = response.read(length + 1)
        if len(data) != length:
            raise ValueError("Truncated or oversized response")
        return data


def download(r):
    if r["source"] == "safari":
        lock = LOCK["safari"]
        url = f'https://raw.githubusercontent.com/{lock["repo"]}/{lock["commit"]}/{quote(r["original"])}'
        data = read(url, r["bytes"])
    else:
        raw = read(LOCK["fma"]["url"], r["length"], r["offset"])
        n, extra = struct.unpack_from("<HH", raw, 26)
        if raw[:4] != b"PK\x03\x04" or raw[30:30+n] != r["original"].encode() or raw[8:10] != b"\x0c\x00":
            raise ValueError("FMA archive member changed")
        decoder = bz2.BZ2Decompressor()
        data = decoder.decompress(raw[30+n+extra:], max_length=r["bytes"] + 1)
        if not decoder.eof:
            raise ValueError("Invalid archive member")
    verify(r, data)
    return data


def check_notice(r, path):
    """Stop when an additional FMA file's tags contradict the catalogue."""
    if r["source"] != "fma" or r["id"] in STARTERS:
        return
    if r["id"] in json.loads((ROOT / "catalog/playlist.json").read_text()):
        return
    probe = subprocess.run(["ffprobe","-v","error","-show_entries","format_tags=copyright:format=duration",
                            "-of","json",str(path)],capture_output=True,check=True)
    fmt=json.loads(probe.stdout)["format"]
    notice=next((v for k,v in fmt.get("tags",{}).items() if k.lower()=="copyright"),"").lower()
    if r["policy"]=="free" and notice and not notice.startswith(("cc0","public domain")):
        raise ValueError(f"License mismatch. Review the original recording. {notice}")
    if r["policy"] in ("credit","nc") and notice and r["license_url"].split("://")[-1] not in notice:
        raise ValueError(f"License mismatch. Review the original recording. {notice}")
    if abs(float(fmt["duration"])*1000-r["duration_ms"])>5000:
        raise ValueError("Unexpected duration. Verify the FMA track identity.")


def fetch(r):
    if r["policy"] == "review":
        raise ValueError("This entry is reference-only")
    target = ROOT / r["path"]
    if target.exists():
        verify(r, target.read_bytes())
        return target
    data = download(r)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, suffix=".tmp", delete=False) as f:
        f.write(data)
    temp=Path(f.name)
    try:
        check_notice(r,temp)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    return target
