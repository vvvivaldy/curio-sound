"""Place a cue's authored sync point or an explicitly marked estimate on a timeline."""
from pathlib import Path
import math
import json
import subprocess
import library as lib


def number(value, low, high, label):
    if type(value) not in (int,float) or not math.isfinite(value) or not low<=value<=high:
        raise ValueError(f"{label} must be {low}..{high}")
    return value


def placement(r, at_ms, rate=1.0, sync_ms=None):
    anchor = number(r["sync_ms"] if sync_ms is None else sync_ms,0,r["duration_ms"],"sync_ms")
    number(rate,.5,2,"rate")
    start = number(at_ms,0,86400000,"at_ms")-anchor/rate
    return dict(id=r["id"],at_ms=at_ms,start_ms=round(max(0,start),4),trim_ms=round(max(0,-start)*rate,4),
                sync_ms=anchor,sync_method=r["sync_method"] if sync_ms is None else "user",rate=rate)


def mix(db,spec,out,policy="free",plan_only=False):
    if not isinstance(spec,dict) or set(spec)!={"duration_ms","events"}:
        raise ValueError("Timeline needs duration_ms and events. See examples/timeline.schema.json")
    span=number(spec["duration_ms"],10,3600000,"duration_ms")
    cues=spec["events"]
    if not isinstance(cues,list) or not 1<=len(cues)<=128:
        raise ValueError("Use 1..128 events")
    steps,used,inputs,filters=[],[],[],[]
    for i,ev in enumerate(cues):
        if not isinstance(ev,dict) or not set(ev)<=set("id at_ms sync_ms rate peak_dbfs length_ms fade_in_ms fade_out_ms".split()):
            raise ValueError(f"Unknown cue fields in event {i}. See examples/timeline.schema.json")
        r=lib.require(db,ev["id"],policy)
        if "peak_dbfs" not in r or r["peak_dbfs"] is None:
            raise ValueError("For an extra music track, use the measured offline collection or import it into your editor.")
        used.append(r)
        rate=ev.get("rate",1)
        p=placement(r,ev["at_ms"],rate,ev.get("sync_ms"))
        if p["at_ms"]>=span:
            raise ValueError(f"Cue outside timeline: {p['id']}")
        remain=min(span-p["start_ms"],(r["duration_ms"]-p["trim_ms"])/rate)
        duration=min(number(ev.get("length_ms",remain),0,3600000,"length_ms"),remain)
        if duration<=0:
            raise ValueError("Event has no audible duration")
        target=number(ev.get("peak_dbfs",-24 if r["category"]!="music" else -28),-80,-1,"peak_dbfs")
        gain=round(target-r["peak_dbfs"],3)
        fin=min(number(ev.get("fade_in_ms",0),0,span,"fade_in_ms"),duration/2)
        fout=min(number(ev.get("fade_out_ms",0),0,span,"fade_out_ms"),duration/2)
        p.update(length_ms=round(duration,4),gain_db=gain,path=r["path"])
        steps.append(p)
        inputs += ["-i",str(lib.ROOT/r["path"])]
        chain=[f'atrim=start={p["trim_ms"]/1000}',"asetpts=PTS-STARTPTS","aresample=48000",
               "aformat=sample_fmts=fltp:channel_layouts=stereo"]
        if rate!=1:
            chain.extend([f"asetrate={round(48000*rate)}","aresample=48000"])
        chain.extend([f"atrim=duration={duration/1000:.7f}",f"volume={gain}dB"])
        if fin:
            chain.append(f"afade=t=in:d={fin/1000:.6f}")
        if fout:
            chain.append(f"afade=t=out:st={(duration-fout)/1000:.7f}:d={fout/1000:.7f}")
        chain.append(f'adelay={round(p["start_ms"]*48)}S:all=1')
        filters.append(f"[{i}:a:0]"+",".join(chain)+f"[a{i}]")
    result={"duration_ms":span,"events":steps}
    if plan_only:
        return result
    out=Path(out)
    credit=out.with_suffix(".credits.txt")
    plan=out.with_suffix(".plan.json")
    if out.suffix.lower()!=".wav" or any(p.exists() for p in (out,credit,plan)):
        raise ValueError("Choose a new WAV path and unused sidecar names")
    out.parent.mkdir(parents=True,exist_ok=True)
    filters.append("".join(f"[a{i}]" for i in range(len(steps)))+
                   f"amix=inputs={len(steps)}:normalize=0:duration=longest,"
                   f"alimiter=limit=0.88:level=0:latency=1,apad,atrim=end_sample={round(span*48)}[mix]")
    subprocess.run(["ffmpeg","-v","error","-nostdin","-n",*inputs,"-filter_complex",";".join(filters),
                    "-map","[mix]","-ar","48000","-ac","2","-c:a","pcm_s24le",str(out)],check=True)
    credit.write_text(lib.credits(used,"Edited, levelled and mixed. See the accompanying timing plan."),encoding="utf-8")
    plan.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    return {"wav":str(out.resolve()),"plan":str(plan),"credits":str(credit),"events":len(steps),"duration_ms":span}
