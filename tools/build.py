"""Assemble the offline pack from verified sources and build bounded catalogues for agents and browsers."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import sys
import unicodedata
from sources import ROOT, LOCK
from analyze import sha

sys.path.insert(0,str(ROOT))
import music

CATEGORIES = dict(ui="Interface", transition="Transitions", hit="Impacts", tech="Technology", logo="Logo stings",
                  foley="Foley", nature="Nature", ambient="Ambience", animal="Animals",
                  voice="People and voices", transport="Transport", game="Games", instrument="Instruments",
                  music="Music", film="Film", other="Other")
LABELS = dict(kit="SFX Kit", free="Free SFX", gfxer="GFXER", soundcn="soundcn",
              earshot="Earshot", esc="ESC-50", fma="FMA", safari="SoundSafari")
PICKS = ["kit-whoosh-fast-soft","kit-click-button-soft","ear-design-rain-leaves","kit-pop-small-in",
         "kit-notification-success-soft","kit-impact-medium-soft","kit-keyboard-typing-steady-medium",
         "kit-sting-warm-short","kit-riser-1s-soft","kit-digital-glitch-subtle","kit-props-page-turn",
         "kit-shimmer-short-soft","kit-mechanical-shutter-light","kit-move-zoom-in","kit-data-countup-short"]
RULES = [
 ("instrument","music box|shaker|tambourine"),
 ("transition","whoosh|swoosh|swipe|swish|zip|reverse|riser|faller|swell|transition|rewind|zoom|spin|move|windup"),
 ("logo","sting|stinger|jingle|logo|intro|outro|shimmer|sparkle|fanfare|reveal"),
 ("tech","glitch|digital|data|scan|radio|robot|modem|static|electronic|computer|tech"),
 ("ui","click|tap|toggle|switch|button|ui|interface|pop|notification|message|success|error|alert|keyboard|typing|select|beep|hover|confirm|menu|rollover|cursor|unlock|phone|focus|tick"),
 ("film","shutter|flash|film|tape|camera|vinyl|cinema|projector"),
 ("nature","rain|river|sea|ocean|wave|wind|water|thunder|thunderstorm|storm|fire|forest|brook|hail|snow|nature|waterfall|lake|stream|drip|splash|beach"),
 ("animal","animal|whale|cat|dog|bird|birds|frog|horse|crow|pig|rooster|chicken|cow|insects|sheep|bark|meow|creature|crickets|chirping|wolf|lion|growl|hen"),
 ("transport","car|airport|bus|train|engine|truck|motor|traffic|siren|airplane|helicopter|bike|van|horn|jet"),
 ("ambient","ambience|ambient|crowd|room|office|street|city|drone|bed|cafe|atmosphere|market"),
 ("voice","vocal|sneeze|sneezing|breath|voice|voiceover|announcer|speech|human|laugh|laughing|clap|clapping|applause|crying|baby|cough|breath|breathing|sneezing|snoring|scream|whistle|chant|shout|man|woman"),
 ("instrument","drum|drums|guitar|piano|cello|loop|snare|kick|hat|bass|cymbal|rimshot|tom|chord|pad|pluck|marimba|synth|note|instrument|kalimba|violin|flute|percussion|strings|brass|tone"),
 ("hit","impact|hit|thud|stamp|boom|crash|cinematic|punch|slam|sub|drop|thump|explosion|smash|knock|bang|clash"),
 ("foley","step|footstep|footsteps|glass|foley|clock|lock|card|book|door|page|paper|scissors|dice|fabric|draw|marker|metal|plastic|wood|bottle|kitchen|key|chair|tool|pen|pencil|rustle|break|machine|cloth|alarm|box|boots|bag|latch|mechanical|coins|can|money|bell|timer|time|props|writing"),
 ("game","game|arcade|coin|8bit|8 bit|magic|power|spell|pickup|rpg|powerup|bonus|jump|retro|sci fi|laser|gun|shoot|sword|bullet|monster|weird|casino|blaster|pixel|8bit|chip|cardinal|collect|damage"),
]
REG = [(key,re.compile(r"\b(?:"+expr+r")(?:s|es|\d*)\b")) for key,expr in RULES]
KIT = dict(zip("interface notifications keyboard pops tones phone data digital logo-stings shimmers celebration booms-and-bass cinematic-hits impacts mechanical foley writing-and-drawing everyday-props money time".split(),
               "ui ui ui ui ui ui tech tech logo logo logo hit hit hit foley foley foley foley foley foley".split()))


def clean(s):
    s = re.sub(r"([a-z])([A-Z])",r"\1 \2",s)
    return re.sub(r"[\W_]+"," ",s).strip()


def slug(s):
    return re.sub("[^a-z0-9]+","-",unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().lower()).strip("-")


def category(r):
    if r.get("kit"):
        return KIT.get(r["pack"], "transition")
    if "/music/" in r["original"].lower() or "/music-beds/" in r["original"].lower():
        return "music"
    group=r.get("group","").lower()
    if group=="music" or r["title"].startswith("music/"):
        return "music"
    if group.startswith("kenney-interface"):
        return "ui"
    if group in ("vocal","voice","male","female","vsay","kenney-voiceoverfighter","kenney-voiceoverpack"):
        return "voice"
    if group in ("puzzle","scifi","players","retro","world","farm"):
        return "game"
    if group in ("mechanic","vehicle","trailer","solos"):
        return dict(mechanic="foley",vehicle="transport",trailer="film",solos="instrument")[group]
    if "rubik" in group or "smol mechanism" in group or "retail therapy" in group:
        return "foley"
    for v in (r["title"],group,r["pack"]," ".join(r.get("tags",[])),r["original"]):
        q = clean(v).lower()
        for key,reg in REG:
            if reg.search(q):
                return key
    return "other"


def serial(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",",":"), allow_nan=False)


def install_sfx(cache):
    compressed = json.loads((cache / "flac.json").read_text())
    unique = {}
    for key in ("kit","free","gfxer","soundcn","esc","earshot"):
        for r in json.loads((cache/(key+".json")).read_text()):
            unique.setdefault(r["digest"],[]).append(r)
    for digest, entries in unique.items():
        assert len({i["policy"] for i in entries}) == 1
        r = entries[0]
        meta = json.loads((cache/"metrics"/(digest+".json")).read_text())
        data = Path(r["input"])
        changes = None
        if meta.pop("converted"):
            data = cache/"metrics"/(digest+".wav")
            changes = "decoded to 24-bit WAV"
        if digest in compressed:
            data = cache/"flac"/(digest+".flac")
            meta["sha256"],meta["bytes"] = compressed[digest]
            meta["format"] = "flac"
            changes = "WAV to FLAC, identical PCM"
        group = category(r)
        k = r["source"]
        title = clean(r["title"]).title()[:125] or data.stem[:35]
        if k == "kit":
            ident = "kit-"+r["kit"]
        elif k == "earshot":
            ident = "ear-"+r["pack"]+"-"+slug(r["title"])
        elif k == "esc":
            ident = "esc-"+Path(r["original"]).stem.lower()
        else:
            ident = "sfx-"+digest[:14]
        ready = r["policy"] in ("free","credit")
        starter = k == "kit" or ident in PICKS
        rel = ("sounds/" if starter else "offline/sounds/") + group + "/" + ident + "." + meta["format"]
        if ready:
            dest = ROOT / rel
            dest.parent.mkdir(exist_ok=True, parents=True)
            if not dest.exists():
                shutil.copyfile(data,dest)
            if sha(dest) != meta["sha256"]:
                raise ValueError(f"Mismatch {dest}")
        origins = [{f:v[f] for f in ("source","original","pack","license","seed","aliases") if v.get(f) or f in ("seed",) and f in v}
                   for v in entries]
        tags = list(dict.fromkeys(t.lower() for v in entries for t in (v.get("tags",[]) + [v.get("group",""),v["pack"]]) if t))
        core = {name:r[name] for name in ("description","uses","avoid","fit","rate","esc","credit","loop","uses_count") if r.get(name)}
        if r.get("sync"):
            sync = round(r["sync"]["at"] * 1000)
            method = "author:" + r["sync"]["meets"]
        elif group in ("music","ambient","nature") or r.get("loop"):
            sync,method = 0,"start"
        elif group=="transition" and meta["duration_ms"]<5000:
            sync,method = meta["peak_ms"],"estimated-peak"
        else:
            sync,method = meta["onset_ms"],"estimated-onset"
        if changes:
            core.update(changes=changes, original_sha256=digest)
        yield dict(id=ident, title=title, category=group, source=k, sources=sorted({v["source"] for v in entries}),
                   tags=tags, license=r["license"], policy=r["policy"], origins=origins, sync_ms=sync,
                   sync_method=method, path=rel if ready else None, bundled=starter, **meta, **core)


def tracks(cache):
    playlist = set(json.loads((ROOT/"catalog/playlist.json").read_text()))
    for r in music.streams(ids=playlist, policies={"free"}):
        m = json.loads((cache/"tracks"/(r["id"]+".json")).read_text())
        tags = m.pop("embedded")
        m.pop("converted")
        if tags.get("artist") and not r.get("artist"):
            r["artist"] = tags["artist"]
        if tags.get("genre") and not r.get("genres"):
            r["genres"] = [tags["genre"]]
        r["tags"] = [t for t in dict.fromkeys(r.get("genres",[]) + r["tags"] + [r.get("artist")]) if t]
        r.update(m, sync_ms=0, sync_method="start", sources=[r["source"]], bundled=r["id"] in music.STARTERS)
        yield r


def assemble(cache, partial=False):
    items = list(install_sfx(cache))
    print("SFX", len(items), Counter(r["policy"] for r in items), flush=True)
    if not partial:
        items.extend(tracks(cache))
    if len(set(r["id"] for r in items)) != len(items):
        raise ValueError(Counter(r["id"] for r in items).most_common(10))
    top = PICKS + list(music.STARTERS)
    rank = {key:i for i,key in enumerate(top)}
    items.sort(key=lambda t:(rank.get(t["id"],9999),not t["bundled"],t["title"].lower(),t["id"]))
    out = ROOT/"catalog"
    with (out/"library.jsonl").open("w") as f:
        for i in items:
            f.write(serial(i)+"\n")
    for filename in ("sounds","analysis"):
        shutil.copyfile(cache/"upstream/kit"/(filename+".json"), out/("kit-"+filename+".json"))
    ui = []
    for r in items:
        if not r["path"]:
            continue
        ui.append([r[x] for x in ("id","title","category","source","sources","tags","duration_ms","format",
                   "waveform","path","policy","license","sync_ms","sync_method","peak_dbfs","hz",
                   "channels","bundled")] + [r.get(k) for k in ("artist","bpm_estimate","credit","description")])
    metrics = dict(total=len(items), included=len(ui), bundled=sum(x["bundled"] for x in items),
                   by_source=dict(Counter(r["source"] for r in items if r["path"])),
                   policy=dict(Counter(r["policy"] for r in items)), sizes=sum(x["bytes"] for x in items if x["path"]),
                   categories=CATEGORIES, sources=LABELS)
    print(metrics,flush=True)
    (out/"summary.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2)+"\n")
    if not partial:
        (ROOT/"offline/ready.js").write_text("window.offlineReady=true;\n")
    words = [l.split() for l in (out/"words.txt").read_text().splitlines() if l and not l.startswith("#")]
    (ROOT/"web/data.js").write_text("window.CURIO="+serial(dict(meta=metrics,rows=ui,words=words))+";\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cache", type=Path)
    ap.add_argument("--sfx-only", action="store_true")
    args = ap.parse_args()
    assemble(args.cache,args.sfx_only)
