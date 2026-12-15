"""Curio Sound. A local-first, dependency-free catalogue for both CLI and agent tools."""
from collections import Counter
import base64
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
import music
import packs

ROOT = music.ROOT
CAT = ROOT / "catalog"
SUMMARY = json.loads((CAT / "summary.json").read_text())
LABELS = SUMMARY["sources"]
CATEGORIES = SUMMARY["categories"]
WORDS = [line.split() for line in (CAT/"words.txt").read_text().splitlines() if line and not line.startswith("#")]
ACCESS = {"free":{"free"}, "credit":{"free","credit"}, "nc":{"free","credit","nc"},
          "all":{"free","credit","nc","review"}}


def read():
    with (CAT / "library.jsonl").open(encoding="utf-8") as file:
        return {r["id"]:r for r in map(json.loads,file)}


def tokens(s):
    return re.findall(r"[^\W_]+",unicodedata.normalize("NFC",s.lower().replace("ё","е")))


def synonyms(q):
    result = []
    for key in tokens(q):
        if key in {"для","на","из","и","под","с","со","в","по","a","for","of","the","звук","эффект","sound","sfx"}:
            continue
        alt = {key}
        for words in WORDS:
            if key in words or any(w[0] >= "а" and len(w)>=4 and key.startswith(w) for w in words):
                alt.update(words)
        result.append((key, alt))
    return result


def exists(row):
    return bool(row.get("path") and (ROOT/row["path"]).is_file())


def brief(r):
    result = {k:r.get(k) for k in ("id","title","artist","category","source","duration_ms","sync_ms",
              "sync_method","format","peak_dbfs","license","policy","bpm_estimate","path","bytes") if r.get(k) is not None}
    if r["source"] == "earshot":
        result["earshot_id"] = r["origins"][0]["original"]
    result["available"] = exists(r)
    if not result["available"]:
        result.pop("path",None)
    return result


def search(db, query="", category=None, source=None, policy="free", maximum=None,
           minimum=None, limit=8, catalog=False, release=False):
    if policy not in ACCESS or category not in (*CATEGORIES,None) or source not in (*LABELS,None):
        raise ValueError("Check policy, category or source with stats")
    if type(limit) is not int or not 1<=limit<=100:
        raise ValueError("limit must be 1..100")
    if not isinstance(query,str) or len(query)>500:
        raise ValueError("Expected a query up to 500 characters")
    if release and catalog:
        raise ValueError("Choose either --release or --catalog")
    terms = synonyms(query)
    matches = []
    policies = ACCESS[policy]
    def candidates():
        yield from db.values()
        if catalog and category in (None,"music") and source in (None,"fma","safari"):
            for r in music.streams(source, policies):
                if r["id"] not in db:
                    yield r
    for i,r in enumerate(candidates()):
        if r["policy"] not in policies or (source and source not in r.get("sources",[r["source"]])):
            continue
        if category and r["category"] != category:
            continue
        length = r.get("duration_ms")
        if maximum is not None and (length is None or length>maximum*1000):
            continue
        if minimum is not None and (length is None or length<minimum*1000):
            continue
        if not catalog and not r.get("path"):
            continue
        score = 0
        if query == r["id"]:
            score = 1000
        elif terms:
            name = set(tokens(r["title"]))
            tags = set(tokens(" ".join([*r.get("tags",[]),r["category"],CATEGORIES[r["category"]],
                                       r.get("artist",""),r["id"]])))
            for key,alt in terms:
                if key in name:
                    score += 12
                elif alt & name:
                    score += 9
                elif key in tags:
                    score += 6
                elif alt & tags:
                    score += 4
                else:
                    break
            else:
                if i < 15:
                    score += 1
                matches.append((-score,i,r))
            continue
        matches.append((-score,i,r))
    result = []
    for _,_,r in sorted(matches):
        info = brief(r)
        if release or (catalog and not info["available"] and r.get("path")):
            info["download"] = packs.location(r["id"])
        if release or catalog or info["available"]:
            result.append(info)
            if len(result) == limit:
                break
    return result


def lookup(db, key):
    if key in db:
        return db[key]
    if music.MUSIC_ID.fullmatch(key):
        return music.record(key)
    raise ValueError(f"Unknown sound ID {key}")


def info(db,key):
    r = dict(lookup(db,key))
    if r["source"] == "earshot":
        r["earshot_id"] = r["origins"][0]["original"]
    r["available"] = exists(r)
    if r.get("path") and key in packs.index():
        r["download"] = packs.location(key)
    if key.startswith("kit-"):
        r["guide"] = next(s for s in json.loads((CAT/"kit-sounds.json").read_text())["sounds"] if s["id"] == key[4:])
        r["analysis"] = json.loads((CAT/"kit-analysis.json").read_text())["sounds"][key[4:]]
    return r


def verify(r):
    path = ROOT/r["path"]
    if path.stat().st_size != r["bytes"]:
        raise ValueError("File size mismatch: "+r["id"])
    if "sha256" in r:
        if hashlib.sha256(path.read_bytes()).hexdigest() != r["sha256"]:
            raise ValueError("Checksum mismatch: "+r["id"])
    else:
        music.verify(r,path.read_bytes())
    return path


def allow(r,policy):
    if policy=="all" or r["policy"] not in ACCESS[policy] or r["policy"]=="review":
        raise ValueError(f'{r["id"]} requires {r["policy"]} ({r["license"]})')


def require(db,key,policy):
    r=lookup(db,key)
    allow(r,policy)
    if not exists(r):
        raise ValueError(f"{key} is not available locally. Check info, then fetch music or restore the offline pack.")
    verify(r)
    return r


def credits(rows,changes):
    lines=[]
    for r in rows:
        line = f'{r["id"]} · {r["title"]} · {r["license"]}'
        if r.get("credit"):
            line += "\n"+r["credit"]
        else:
            line += " · https://github.com/" + music.LOCK[r["source"]]["repo"]
        if r.get("changes"):
            line += "\n"+r["changes"]
        lines.append(line)
    return "Curio Sound\n"+changes+"\n\n"+"\n\n".join(dict.fromkeys(lines))+"\n"


def export(db,keys,out,policy,wav=False,inline=False):
    rows = [require(db,k,policy) for k in dict.fromkeys(keys)]
    out = Path(out)
    if out.exists() and any(out.iterdir()):
        raise ValueError("Choose a new or empty folder for export. Existing files are preserved.")
    if inline and any(r["bytes"]>1048576 for r in rows):
        raise ValueError("Inline export supports up to 1 MiB per clip. Export larger files as originals.")
    if wav and not shutil.which("ffmpeg"):
        raise ValueError("WAV conversion requires FFmpeg")
    out.mkdir(exist_ok=True,parents=True)
    records=[]
    for r in rows:
        src=ROOT/r["path"]
        dst=out/(r["id"]+(".wav" if wav else src.suffix))
        if inline:
            dst=dst.with_suffix(".ts")
            mime={"mp3":"mpeg","m4a":"mp4"}.get(r["format"],r["format"])
            payload=base64.b64encode(src.read_bytes()).decode("ascii")
            dst.write_text(f'export const id = "{r["id"]}";\nexport default "data:audio/{mime};base64,{payload}";\n')
        elif wav:
            subprocess.run(["ffmpeg","-v","error","-nostdin","-n","-i",str(src),"-vn","-ar","48000",
                            "-c:a","pcm_s24le",str(dst)],check=True)
        else:
            shutil.copyfile(src,dst)
        item=brief(r)
        item.update(path=dst.name,bytes=dst.stat().st_size,format=dst.suffix[1:],
                    sha256=hashlib.sha256(dst.read_bytes()).hexdigest())
        records.append(item)
    (out/"credits.txt").write_text(credits(rows,"Converted to WAV, 48 kHz, 24-bit." if wav else "Embedded as a data URI." if inline else "Copied from the library."), encoding="utf-8")
    (out/"manifest.json").write_text(json.dumps(records,ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
    return {"directory":str(out.resolve()),"files":[i["path"] for i in records],"credits":"credits.txt"}


def stats(db):
    offline=[r for r in db.values() if exists(r)]
    return dict(local=len(offline),bytes=sum(r["bytes"] for r in offline),
                policies=dict(Counter(r["policy"] for r in offline)),
                sources={k:dict(name=v,count=sum(k in r["sources"] for r in offline)) for k,v in LABELS.items()},
                categories={k:dict(name=v,count=sum(k==r["category"] for r in offline)) for k,v in CATEGORIES.items()},
                index_only=len(db)-len(offline),music_index={"safari":8555,"fma":106574})


def check(db,full=False):
    count=0
    missing=[]
    for r in db.values():
        if not r.get("path"):
            continue
        if not exists(r):
            if full or r["bundled"]:
                missing.append(r["id"])
            continue
        verify(r)
        if not 0<=r["sync_ms"]<=r["duration_ms"] or len(r["waveform"])!=80:
            raise ValueError("Invalid metadata for "+r["id"])
        count+=1
    if missing:
        raise ValueError(f"{len(missing)} missing files, starting with {missing[:4]}")
    return {"verified":count,"algorithm":"SHA-256","missing_required":0}
