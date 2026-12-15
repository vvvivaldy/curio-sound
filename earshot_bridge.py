"""Launch pinned Earshot in a Python process with only the project's local wheels."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor" / "earshot"
HOME = ROOT / ".earshot-runtime"
RUNTIME = HOME / f"cp{sys.version_info.major}{sys.version_info.minor}-{sys.platform}-{platform.machine()}"
COMMIT = "7a7f7c5c70d4a763a1eca4b3666af7c77e313f97"
ENGINE = "earshot-1.0.0"
COMMANDS = ("sounds", "make", "recipe", "build", "sfx", "kit", "pack", "fit", "forge", "--version")
AXES = ("bright", "hard", "ring", "size", "space", "width", "energy", "motion")
HELP = """Curio Sound · Earshot 1.0.0 · offline CPU synthesis
python3 curio.py earshot <command> [options]
  status                 Check installation, counts and themes
  sounds / recipe        Find designs and inspect layered recipes
  make / build           Render a sound, a set or combined layers
  sfx / kit / pack       Render or audit bank sounds, film kits and sprites
  fit / vary / forge     Resynthesize a recording, vary a fit or render explicit parameters
  take                   Save a verified Curio take by ID, prompt or JSON recipe
Use <command> -h for native flags. Listening flags are disabled. See docs/EARSHOT.md."""


def command(*args):
    return [sys.executable, "-I", "-B", "-S", str(Path(__file__).resolve()), *args]


def bootstrap():
    if not (RUNTIME / "numpy").is_dir():
        raise ValueError(f"Missing runtime {RUNTIME.name}. Run python3 tools/setup_earshot.py with CPython 3.12.")
    sys.path[:0] = [str(VENDOR), str(RUNTIME)]
    cache = HOME / "cache"
    os.environ.update(EARSHOT_OFFLINE="1", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_TELEMETRY="1", EARSHOT_HOME=str(cache),
                      NUMBA_CACHE_DIR=str(cache/"numba"), MPLCONFIGDIR=str(cache/"mpl"),
                      OPENBLAS_NUM_THREADS="2", OMP_NUM_THREADS="2", MPLBACKEND="Agg", XDG_CACHE_HOME=str(cache))
    os.environ.pop("EARSHOT_BANK", None)


def status():
    import earshot
    from earshot.sounds import registry, sets, theme
    from earshot.forge import bank
    from earshot import recipe, config
    native = {"design/"+x["id"] for x in registry.rows()}
    native.update("bank/"+x["id"] for x in bank.list_sounds())
    native.update("recipe/"+x for x in recipe.cookbook())
    sys.path.append(str(ROOT))
    import library
    mapped = [x["origins"][0]["original"] for x in library.read().values() if x["source"] == "earshot"]
    if native != set(mapped) or len(mapped) != len(native):
        raise ValueError(f"Catalogue mismatch: {sorted(native.symmetric_difference(mapped))[:8]}")
    return dict(version=earshot.__version__, commit=COMMIT, runtime=RUNTIME.name,
                offline=bool(config.offline()), listening=False,
                listening_packages=[k for k in ("torch", "transformers", "huggingface_hub", "earshot.models")
                                    if importlib.util.find_spec(k)],
                mapped=len(mapped), designs=len(registry.rows()), bank=len(bank.list_sounds()),
                recipes=len(recipe.cookbook()), themes=list(theme.THEMES),
                sets={k:len(v["sounds"]) for k,v in sets.SETS.items()})


def vary(argv):
    """Expose the fitted DSP controls directly from JSON without loading user Python code."""
    import argparse
    from earshot.forge.fit import auto
    import numpy as np
    import soundfile as sf
    parser = argparse.ArgumentParser(prog="curio.py earshot vary",
                                     description="Inspect or vary a local Earshot fit JSON using offline DSP")
    parser.add_argument("fit", type=Path, help="JSON produced by earshot fit")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--set", dest="settings", action="append", default=[], metavar="CONTROL=VALUE")
    parser.add_argument("--take", action="store_true", default=None, help="Let ringing tails decay naturally")
    parser.add_argument("--no-bed", action="store_false", dest="bed", default=None, help="Drop the fitted noise bed")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="List knobs for this particular fit")
    group.add_argument("-o", "--output", type=Path, help="Fresh WAV path")
    args = parser.parse_args(argv)
    raw = args.fit.read_bytes()
    model = json.loads(raw)
    controls = {key:dict(minimum=span[0], maximum=span[1], default=default, meaning=meaning)
                for key,(span,default,meaning) in auto.knobs_of(model).items()}
    if args.list:
        print(json.dumps(controls, indent=2))
        return 0
    knobs = {}
    for item in args.settings:
        key, _, value = item.partition("=")
        if key not in controls or not controls[key]["minimum"] <= float(value) <= controls[key]["maximum"]:
            raise ValueError(f"Unknown control or out of range: {item}. Check vary FIT.json --list.")
        knobs[key] = float(value)
    out = args.output
    if out.suffix.lower() != ".wav":
        raise ValueError("Choose a fresh .wav path")
    data = auto.render(model, seed=args.seed, take=args.take, bed=args.bed, **knobs)
    peak = float(np.max(np.abs(data)))
    if not np.isfinite(peak) or not 0 < peak <= 1:
        raise ValueError("Invalid signal or peak. Reduce gain.")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("xb+") as f:
        sf.write(f, data, 48000, format="WAV", subtype="PCM_24")
    print(json.dumps(dict(output=str(out), source=model.get("source"), fit_sha256=hashlib.sha256(raw).hexdigest(),
                          controls=knobs, seed=args.seed, take=args.take, bed=args.bed,
                          duration_ms=round(len(data)/48,3), peak_dbfs=round(float(20*np.log10(peak)),3)),indent=2))
    return 0


def native(args):
    if not args or args[0] in ("-h", "--help"):
        print(HELP)
        return 0
    if args[0] == "vary":
        bootstrap()
        return vary(args[1:])
    if args[0] == "status":
        bootstrap()
        print(json.dumps(status(), indent=2))
        return 0
    cmd = args[0]
    if cmd not in COMMANDS:
        raise ValueError(HELP)
    flags = {s.partition("=")[0] for s in args[1:] if s.startswith("--")}
    blocked = ["--listen"] if cmd == "make" else []
    if cmd == "fit":
        blocked += ["--clap", "--describe", "--report", "--forge"]
    if any(f != "--" and b.startswith(f) for b in blocked for f in flags):
        raise ValueError("Listening and model-dependent scoring are disabled in Curio Sound.")
    if cmd == "forge" and not flags.intersection({"--render", "--list", "--check", "--help"}) and "-h" not in args:
        raise ValueError("Offline forge supports --list, --render and --check.")
    if cmd == "build" and "--no-listen" not in args:
        args.insert(1, "--no-listen")
    bootstrap()
    if "-h" in args or "--help" in args:
        print("Curio runs offline. Model-based scoring, listening and automatic Forge search are disabled.")
    from earshot.cli import main
    return main(args)


# Shared input specification. Neither MCP nor a saved take can supply a file path or a command.
TEXT = {"type":"string"}
FIELDS = {
    "id":dict(TEXT, description="Curio ear-... ID, design/..., bank/... or recipe/..."),
    "prompt":dict(TEXT, description="One English sound description, no variant count"),
    "recipe_json":dict(TEXT, description="Native Earshot JSON object with name and layers, never a path"),
    "seed":{"type":"integer","minimum":0,"maximum":2147483647},
    "duration_ms":{"type":"integer","minimum":20,"maximum":120000},
    "events":{"type":"integer","minimum":1,"maximum":64},
    "pitch":dict(TEXT, description="Note or Hz, e.g. C5 or 523"),
    "theme":TEXT, "voice":TEXT, "material":TEXT,
    "apex_ms":{"type":"integer","minimum":0,"maximum":120000},
    "weight":{"type":"number","minimum":0.001,"maximum":4},
    **{axis:{"type":"number","minimum":-1,"maximum":1} for axis in AXES}
}
LIMIT = 32768
MAX_WAV = 121 * 48000 * 6 + 4096


def normalize(data, db=None):
    if not isinstance(data, dict):
        raise ValueError("Expected an object with Earshot controls.")
    args = dict(data)
    if args.pop("engine", ENGINE) != ENGINE:
        raise ValueError("Wrong saved take format")
    for k,v in args.items():
        field = FIELDS.get(k)
        if not field or type(v) not in {"string":(str,), "integer":(int,), "number":(float,int)}[field["type"]]:
            raise ValueError(f"Bad Earshot control: {k}")
        if isinstance(v, str):
            if not v.strip() or len(v) > (LIMIT if k == "recipe_json" else 512):
                raise ValueError(f"Empty or oversized {k}")
        elif not field["minimum"] <= v <= field["maximum"]:
            raise ValueError(f"Out of range: {k}")
    if len({"id","prompt","recipe_json"}.intersection(args)) != 1:
        raise ValueError("Pass exactly one of id, prompt or recipe_json.")
    if "recipe_json" in args and not isinstance(json.loads(args["recipe_json"]), dict):
        raise ValueError("Expected a JSON recipe object with name and layers.")
    key = args.get("id","")
    if key.startswith("ear-"):
        import library
        row = library.lookup(db if db is not None else library.read(), key)
        if row["source"] != "earshot":
            raise ValueError("Not an Earshot ID")
        args["id"] = row["origins"][0]["original"]
    elif key and not key.startswith(("design/","recipe/","bank/")):
        args["id"] = "design/" + key
    args.setdefault("seed", 0)
    args["engine"] = ENGINE
    if len(json.dumps(args, ensure_ascii=False, indent=2).encode()) >= LIMIT:
        raise ValueError("Earshot take exceeds 32 KiB")
    return args


def render(spec):
    """Parent side. Check recipe and audio before writing, mixing or returning an MCP result."""
    request = normalize(spec)
    result = subprocess.run(command("_take"), input=json.dumps(request).encode(), capture_output=True, timeout=180)
    if result.returncode:
        raise ValueError(result.stderr.decode("utf8", errors="replace").strip()[-1000:] or "Earshot render failed")
    header, _, wav = result.stdout.partition(b"\n")
    job = json.loads(header)
    if len(wav) != job["bytes"] or wav[:4] != b"RIFF" or wav[8:12] != b"WAVE" or len(wav) > MAX_WAV:
        raise ValueError("Invalid Earshot WAV")
    digest = hashlib.sha256(wav).hexdigest()
    job.update(engine=ENGINE, id="gen-"+digest[:16], sha256=digest, recipe=request)
    return job, wav


def worker():
    from earshot import recipe, report, brief
    from earshot.make import make
    from earshot.forge.sfx import sfx_render
    import numpy as np
    import soundfile as sf
    opts = normalize(json.load(sys.stdin))
    opts.pop("engine")
    name = opts.pop("id", "")
    kind, _, key = name.partition("/")
    if "duration_ms" in opts:
        opts["dur"] = opts.pop("duration_ms") / 1000
    if "apex_ms" in opts:
        opts["apex"] = opts.pop("apex_ms") / 1000
    with tempfile.TemporaryDirectory(prefix="curio-earshot-") as tmp:
        path = Path(tmp)/"take.wav"
        if kind == "bank":
            if set(opts) - {"seed","dur","apex","pitch","weight"}:
                raise ValueError("Bank: use seed, duration_ms, apex_ms, pitch or weight.")
            result = sfx_render(key, out=str(path), **opts)
            meta = result["meta"]
            selected = name
        else:
            if "weight" in opts or "apex" in opts:
                raise ValueError("weight and apex_ms require a bank ID.")
            if kind == "recipe":
                if key not in recipe.cookbook():
                    raise ValueError("Unknown cookbook recipe")
                opts["recipe"] = recipe.cookbook()[key]
            elif "recipe_json" in opts:
                opts["recipe"] = json.loads(opts.pop("recipe_json"))
            elif kind == "design":
                opts["sound"] = key
            else:
                opts["want"] = opts.pop("prompt")
                if (brief.read(opts["want"]).get("n") or 1) != 1:
                    raise ValueError("For variants use earshot make --n COUNT.")
            result = make(out=str(path), listen=False, **opts)
            if len(result["takes"]) != 1:
                raise ValueError("Give one sound or set events explicitly. For variants use earshot make.")
            meta = result["takes"][0]
            selected = result["sound"] if result.get("source") == "recipe" else "design/"+result["sound"]
        if path.stat().st_size > MAX_WAV:
            raise ValueError("Use earshot make for sounds longer than 120 s.")
        data, sr = sf.read(path, dtype="float32", always_2d=True)
        wav = path.read_bytes()
    level = np.max(np.abs(data), axis=1)
    peak = float(level.max())
    if not np.isfinite(peak) or peak <= 0 or sr != 48000:
        raise ValueError("Empty signal or unexpected sample rate")
    loop = bool(meta.get("loop"))
    use_peak = "whoosh" in selected or "riser" in selected
    sync = 0 if loop else int(np.argmax(level if use_peak else level >= peak*.01))
    stats = dict(duration_ms=round(len(data)*1000/sr,3), peak_dbfs=round(float(20*np.log10(peak)),3),
                 sync_ms=round(sync*1000/sr,3), sync_method="start" if loop else "peak" if use_peak else "onset_-40dB",
                 loop=loop, sample_rate=sr, channels=data.shape[1])
    job = dict(bytes=len(wav), selected=selected, report=stats, summary=result["summary"].replace(str(path),path.name),
               other_matches=result.get("also",[]), unknown=result.get("unknown",[]),
               not_in_sound=result.get("not_in_sound",[]), checks=meta.get("checks"),
               ignored=meta.get("ignored",[]), events_s=meta.get("events_s",[]))
    sys.stdout.buffer.write(report.to_json(job, indent=None).encode() + b"\n" + wav)


def take(argv):
    import argparse
    import generate
    p = argparse.ArgumentParser(prog="curio.py earshot take", description="One reproducible WAV plus recipe and checks")
    p.add_argument("prompt", nargs="?", help="One short English description")
    p.add_argument("--recipe", type=Path, help="Native Earshot JSON object")
    p.add_argument("--repeat", type=Path, help="Saved Curio Earshot .recipe.json")
    p.add_argument("--out", type=Path, required=True, help="Fresh WAV file")
    for name, field in FIELDS.items():
        if name not in ("prompt","recipe_json"):
            p.add_argument("--"+name.replace("_","-"), type={"number":float,"integer":int,"string":str}[field["type"]],
                           help=field.get("description"))
    args = {k:v for k,v in vars(p.parse_args(argv)).items() if v is not None}
    out = args.pop("out")
    if out.suffix.lower() != ".wav":
        raise ValueError("Choose a new .wav path")
    if "recipe" in args:
        args["recipe_json"] = json.dumps(generate.read_json(args.pop("recipe")), ensure_ascii=False)
    if "repeat" in args:
        saved = generate.read_json(args.pop("repeat"))
        if not isinstance(saved,dict) or saved.get("engine") != ENGINE:
            raise ValueError("Expected a saved Curio Earshot take")
        args = {**saved, **args}
    job, wav = render(args)
    return generate.save({"jobs":[job]}, wav, out, True)


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["_take"]:
            bootstrap()
            worker()
        else:
            sys.exit(native(sys.argv[1:]))
    except (ValueError, KeyError, TypeError, OSError, ImportError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
