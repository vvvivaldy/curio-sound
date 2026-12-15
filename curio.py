#!/usr/bin/env python3
"""Curio Sound CLI. Paths in catalogue responses are relative to the repository."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import library as lib
import music
import mix
import generate


def main():
    if sys.argv[1:2] == ["earshot"]:
        import earshot_bridge
        if sys.argv[2:3] == ["take"]:
            print(json.dumps(earshot_bridge.take(sys.argv[3:]),ensure_ascii=False,indent=2))
            return
        sys.exit(subprocess.call(earshot_bridge.command(*sys.argv[2:])))
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="command", required=True)
    generate.arguments(subs)
    subs.add_parser("earshot", help="Native Earshot synthesizer, bank, recipes, kits and resynthesis")
    install = subs.add_parser("install",help="Recommended first step: download and verify all audio and set up Earshot")
    install.add_argument("--audio-only",action="store_true",help="Skip Earshot setup")
    install.add_argument("--from-dir",type=Path,help="Use pre-downloaded GitHub release ZIPs")
    subs.add_parser("stats")
    check = subs.add_parser("check",help="Verify all present files, require starter or full set")
    check.add_argument("--full",action="store_true")
    find = subs.add_parser("search")
    find.add_argument("query",nargs="?",default="")
    find.add_argument("--category",choices=lib.CATEGORIES)
    find.add_argument("--source",choices=lib.LABELS)
    find.add_argument("--min",dest="minimum",type=float,help="Seconds")
    find.add_argument("--max",dest="maximum",type=float,help="Seconds")
    find.add_argument("-n","--limit",type=int,default=8)
    find.add_argument("--release", action="store_true",help="Search the complete public release including files not yet installed")
    find.add_argument("--catalog",action="store_true",help="Include reference-only and remote results")
    find.add_argument("--policy",choices=lib.ACCESS,default="free")
    info = subs.add_parser("info")
    info.add_argument("id")
    fetch = subs.add_parser("fetch",help="Download one published sound or eligible music track and verify it")
    fetch.add_argument("id")
    export = subs.add_parser("export")
    export.add_argument("keys",nargs="+")
    export.add_argument("--out",required=True)
    layout=export.add_mutually_exclusive_group()
    layout.add_argument("--wav",action="store_true",help="24-bit 48 kHz WAV via FFmpeg")
    layout.add_argument("--inline",action="store_true",help="A TypeScript data URI module per short clip")
    merge = subs.add_parser("mix")
    merge.add_argument("spec",type=Path)
    merge.add_argument("--out")
    merge.add_argument("--generated", type=Path, help="Folder containing Curio make outputs")
    merge.add_argument("--plan",action="store_true")
    for p in (fetch, export, merge):
        p.add_argument("--policy",choices=["free","credit","nc"],default="free")
    subs.add_parser("serve",help="Local player on 127.0.0.1").add_argument("--port",type=int,default=8765)
    subs.add_parser("mcp", help="Local read-only MCP server over stdio")
    args = vars(parser.parse_args())
    command=args.pop("command")
    if command=="make":
        print(json.dumps(generate.make(**args),ensure_ascii=False,indent=2))
        return
    db=lib.read()
    if command=="install":
        import packs
        print(json.dumps(packs.install(db,**args),indent=2))
        return
    if command=="serve":
        from server import serve
        return serve(db,args["port"])
    if command=="mcp":
        from agent import serve
        return serve(db)
    if command=="stats":
        result=lib.stats(db)
    elif command=="check":
        result=lib.check(db,**args)
    elif command=="search":
        result=lib.search(db,**args)
    elif command=="info":
        result=lib.info(db,args["id"])
    elif command=="fetch":
        import packs
        key=args["id"]
        if key in packs.index():
            track=lib.lookup(db,key)
            lib.allow(track,args["policy"])
            path=packs.fetch(key)
        else:
            track=music.record(key)
            lib.allow(track,args["policy"])
            path=music.fetch(track)
        result={"file":str(path),"license":track["license"],"credit":track.get("credit"),"verified":True}
    elif command=="export":
        result=lib.export(db,**args)
    elif command=="mix":
        if not (args["plan"] or args["out"]):
            parser.error("Provide --plan or --out file.wav")
        spec=json.loads(args["spec"].read_text(encoding="utf-8"))
        if args["generated"]:
            if not isinstance(spec,dict) or not isinstance(spec.get("events"),list):
                raise ValueError("Invalid timeline")
            db=generate.load_for_mix(db,args["generated"],{e["id"] for e in spec["events"] if isinstance(e,dict)})
        result=mix.mix(db,spec,args["out"],args["policy"],args["plan"])
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    try:
        main()
    except (ValueError,TypeError,KeyError,OSError,subprocess.SubprocessError) as error:
        print(json.dumps({"error":str(error)},ensure_ascii=False),file=sys.stderr)
        sys.exit(1)
