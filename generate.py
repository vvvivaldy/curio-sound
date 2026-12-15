"""Local deterministic SFX. Use one DSP implementation in the browser, CLI and MCP."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import wave
import earshot_bridge as ear

ROOT = Path(__file__).resolve().parent
ENGINE = "curio-synth-v1"
LIMIT = 32768


def read_json(path):
    if path.stat().st_size > LIMIT:
        raise ValueError(f"{path.name} exceeds {LIMIT} bytes")
    return json.loads(path.read_text(encoding="utf-8"))


def run(request):
    node = shutil.which("node")
    if not node:
        raise ValueError("Generation via CLI/MCP needs Node.js 18+. Open index.html to generate without Node.")
    msg = json.dumps(request, ensure_ascii=False, allow_nan=False).encode()
    if len(msg) > 2 * LIMIT:
        raise ValueError("Generation request too large")
    result = subprocess.run([node, str(ROOT/"tools/synthesize.cjs")], input=msg, capture_output=True, timeout=40)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf8", errors="replace").strip()[:500])
    raw, _, contents = result.stdout.partition(b"\n")
    header = json.loads(raw)
    offset = 0
    for job in header.get("jobs", []):
        if request.get("plan"):
            continue
        length = job["bytes"]
        wav = contents[offset:offset+length]
        offset += length
        recipe = job["recipe"]
        if len(wav) != length or length != recipe["duration_ms"] * 288 + 44:
            raise ValueError("Truncated WAV")
        with wave.open(io.BytesIO(wav), "rb") as track:
            if (track.getnchannels(), track.getframerate(), track.getsampwidth(), track.getnframes()) != (
                    2, 48000, 3, recipe["duration_ms"] * 48):
                raise ValueError("Invalid generated WAV format")
        digest = hashlib.sha256(wav).hexdigest()
        job.update(id="gen-"+digest[:16], sha256=digest, engine=ENGINE)
    if offset != len(contents):
        raise ValueError("Unexpected payload length")
    return header, contents


def arguments(subs):
    p = subs.add_parser("make", help="Synthesize local WAVs from a brief, preset, set or recipe")
    p.add_argument("prompt", nargs="?", default="", help="Brief in Russian or English")
    select = p.add_mutually_exclusive_group()
    select.add_argument("--list", action="store_true", help="List presets, keywords, themes and sets")
    select.add_argument("--preset")
    select.add_argument("--set", choices=["ui", "game", "motion", "beats"])
    select.add_argument("--recipe", type=Path, help="Local Curio recipe JSON")
    p.add_argument("--seed", type=int)
    p.add_argument("--variants", type=int, default=1, help="1..8 per sound, consecutive seeds")
    p.add_argument("--theme")
    p.add_argument("--duration-ms", type=int)
    p.add_argument("--pitch", type=float, help="Semitones, -24..12")
    p.add_argument("--peak-dbfs", type=float, help="Sample peak, -48..-1 dBFS")
    p.add_argument("--loop", action="store_true", default=None, help="Crossfaded rain, wind, surf or drone")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--plan", action="store_true", help="Return resolved recipe(s) without writing")
    mode.add_argument("--out", type=Path, help="New .wav file, or empty directory for a set")


def make(prompt="", out=None, plan=False, recipe=None, variants=1, **opts):
    if opts.pop("list", False):
        return run({"list": True})[0]
    group = opts.pop("set", None)
    if (group or recipe is not None) and prompt:
        raise ValueError("Supply the brief, --set or --recipe separately")
    request = dict(prompt=prompt, set=group, plan=plan, variants=variants,
                   options={k: v for k, v in opts.items() if v is not None})
    if recipe is not None:
        request["recipe"] = read_json(recipe)
    if not plan:
        if out is None:
            raise ValueError("Choose --plan or --out PATH")
        single = out.suffix.lower() == ".wav"
        if single and (group or variants != 1):
            raise ValueError("Choose a directory for multiple files")
        if not single and out.exists() and (not out.is_dir() or any(out.iterdir())):
            raise ValueError("Choose an empty directory")
    result, audio = run(request)
    if plan:
        return result
    return save(result, audio, out, single)


def save(result, audio, out, single):
    offset = 0
    files, saved = [], []
    for job in result["jobs"]:
        spec = job["recipe"]
        presets = [job["selected"]] if "selected" in job else [s["preset"] for s in spec["layers"]]
        name = presets[0].replace("/", "-") if len(presets) == 1 else "layers"
        wav = out if single else out / f"{name}-{spec['seed']}.wav"
        sidecar = wav.with_suffix(".recipe.json")
        report = wav.with_suffix(".report.json")
        info = {k: v for k,v in job.items() if k != "recipe"}
        info.update(path=wav.name, recipe_path=sidecar.name)
        files.append((wav, audio[offset:offset+job["bytes"]]))
        for dst, value in [(sidecar, spec), (report, info)]:
            files.append((dst, (json.dumps(value, ensure_ascii=False, indent=2)+"\n").encode()))
        offset += job["bytes"]
        saved.append(dict(id=job["id"], wav=str(wav.resolve()), recipe=str(sidecar.resolve()),
                          report=str(report.resolve()), seed=spec["seed"], presets=presets,
                          other_matches=job["other_matches"], **job["report"]))
        if job["engine"] == ear.ENGINE:
            saved[-1].update({k:job[k] for k in ("engine","summary","unknown","not_in_sound","ignored","checks","events_s")})
    if any(p.exists() or p.is_symlink() for p,_ in files):
        raise ValueError("Choose a fresh WAV and unused .recipe.json and .report.json names")
    for p,data in files:
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as file:
            file.write(data)
    return {"generated": saved}


def load_for_mix(db, folder, requested):
    """Mount only requested, verified synthetic WAVs for this process. No changes to the library."""
    if not folder.is_dir():
        raise ValueError("--generated expects a folder with CLI outputs")
    result = dict(db)
    for path in folder.glob("*.report.json"):
        if path.is_symlink():
            continue
        row = read_json(path)
        if not isinstance(row, dict) or row.get("engine") not in (ENGINE, ear.ENGINE) or row.get("id") not in requested:
            continue
        # Derive paths from the sibling filename, never from untrusted JSON.
        stem = path.name[:-len(".report.json")]
        wav = folder / (stem + ".wav")
        recipe = folder / (stem + ".recipe.json")
        native = row["engine"] == ear.ENGINE
        if wav.is_symlink() or recipe.is_symlink() or wav.stat().st_size > (ear.MAX_WAV if native else 12000*288+44):
            raise ValueError("Invalid local generation files")
        if native:
            check, data = ear.render(read_json(recipe))
        else:
            header, data = run({"recipe":read_json(recipe)})
            check = header["jobs"][0]
        if check["id"] != row["id"] or check["sha256"] != row["sha256"] or wav.read_bytes() != data:
            raise ValueError(f"Generated file or recipe changed: {stem}. Regenerate the take before mixing.")
        spec, report = check["recipe"], check["report"]
        result[row["id"]] = dict(id=row["id"], title=stem, path=str(wav.resolve()), sha256=check["sha256"],
                                  bytes=len(data), policy="free", license="LicenseRef-Earshot-Output" if native else "LicenseRef-Curio-Synth",
                                  source="synth", category="synth", format="wav",
                                  credit=f"Curio Sound · procedural synthesis · {check['engine']} · seed {spec['seed']}", **report)
    return result
