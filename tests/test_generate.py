"""Black-box checks for procedural synthesis, reproducibility and handoff to the mixer."""
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import wave

import generate
import library
import mix

SAMPLES = Path("examples/generation")


@unittest.skipUnless(shutil.which("node"), "CLI generation uses Node.js")
class GenerationTests(unittest.TestCase):
    def test_keywords_and_safe_failure(self):
        for prompt in ("тёплый пролёт слева направо 0,85 с", "warm whoosh left to right 850 ms"):
            job = generate.make(prompt, plan=True)["jobs"][0]
            r = job["recipe"]
            self.assertEqual((r["duration_ms"], r["theme"]), (850, "warm"))
            self.assertEqual((r["layers"][0]["preset"], r["layers"][0]["pan"]), ("whoosh", [-.9,.9]))
        for req in ({"prompt":"wardrobe latch"}, {"prompt":"coin","options":{"loop":True}},
                    {"prompt":"bell","variants":9}, {"prompt":"rain","options":{"duration_ms":99999}},
                    {"prompt":"pop","options":{"preset":"__proto__"}},
                    {"recipe":{"version":1,"duration_ms":200,"layers":[{"preset":"click","file":"/test"}]}},
                    {"recipe":{"version":1,"duration_ms":100,"layers":[{"preset":"click","count":3,"gap_ms":60}]}}):
            with self.assertRaises(ValueError):
                generate.run(req)

    def test_presets_signal_and_seed(self):
        # Exercise all 27 independent voices with one JS process.
        javascript = """
        const s=require('./web/synth.js'), assert=require('node:assert/strict');
        for(const preset in s.sounds){
          const {recipe}=s.parse('',{preset});
          const a=s.render(recipe), b=s.render({...recipe,seed:2});
          assert.notDeepEqual(a.wav,b.wav);
          assert.equal(a.wav.length,44+recipe.duration_ms*288);
          assert.ok(a.report.rms_dbfs>-55 && a.report.rms_dbfs<a.report.peak_dbfs);
          const data=Buffer.from(a.wav.buffer);
          let high=0;
          for(let i=44;i<data.length;i+=3)high=Math.max(high,Math.abs(data.readIntLE(i,3)));
          assert.ok(Math.abs(20*Math.log10(high/8388607)-recipe.peak_dbfs)<.01);
          assert.ok(data.readUIntLE(44,6)===0 && data.readUIntLE(data.length-6,6)===0);
        }
        console.log(JSON.stringify(Object.keys(s.sounds)))
        """
        keys = json.loads(subprocess.check_output(["node","-e",javascript], text=True))
        schema = json.loads(Path("examples/recipe.schema.json").read_text())
        self.assertEqual(keys, schema["properties"]["layers"]["items"]["properties"]["preset"]["enum"])

    def test_set_and_regeneration(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"ui"
            data=json.loads(subprocess.check_output([sys.executable,"curio.py","make","--set","ui",
                            "--theme","glass","--variants","2","--seed","14","--out",out]))
            jobs=data["generated"]
            self.assertEqual(len({j["id"] for j in jobs}),12)
            self.assertEqual({j["seed"] for j in jobs},{14,15})
            job=jobs[1]
            original=Path(job["wav"]).read_bytes()
            saved=Path(job["recipe"])
            self.assertEqual(json.loads(saved.read_text())["theme"],"glass")
            copy=Path(tmp)/"again.wav"
            generate.make(recipe=saved,out=copy)
            self.assertEqual(copy.read_bytes(),original)
            with self.assertRaises(ValueError):
                generate.make("coin",out=copy)
            self.assertEqual(copy.read_bytes(),original)
            missing={"gen-0000000000000000"}
            self.assertFalse(generate.load_for_mix({},out,missing))
            Path(job["wav"]).write_bytes(b"corrupt")
            with self.assertRaises(ValueError):
                generate.load_for_mix({},out,{job["id"]})

    def test_examples_loop_and_mix(self):
        files=sorted(SAMPLES.glob("*.recipe.json"))
        self.assertEqual(len(files),4)
        for file in files:
            r=json.loads(file.read_text())
            _,data=generate.run({"recipe":r})
            self.assertEqual(data,file.with_name(file.name.replace(".recipe.json",".wav")).read_bytes())
            if r["loop"]:
                with wave.open(io.BytesIO(data),"rb") as wav:
                    raw=wav.readframes(wav.getnframes())
                for off in (0,3):
                    y=[int.from_bytes(raw[i:i+3],"little",signed=True) for i in range(off,len(raw),6)]
                    rms=math.sqrt(sum((a-b)**2 for a,b in zip(y,y[1:]))/(len(y)-1))
                    self.assertLess(abs(y[-1]-y[0]),rms*4)
        spec=json.loads((SAMPLES/"intro.timeline.json").read_text())
        db=generate.load_for_mix(library.read(),SAMPLES,{e["id"] for e in spec["events"]})
        plan=mix.mix(db,spec,None,plan_only=True)
        self.assertEqual([e["start_ms"] for e in plan["events"]],[141,340,1550])
        if shutil.which("ffmpeg"):
            with tempfile.TemporaryDirectory() as tmp:
                result=mix.mix(db,spec,Path(tmp)/"test.wav")
                credits=Path(result["credits"]).read_text()
                self.assertIn("seed 37",credits)
                self.assertIn("kit-click-button-soft",credits)

    def test_mcp_audio_and_recipe(self):
        requests=[{"prompt":"мягкий щелчок","seed":44},
                  {"prompt":"мягкий щелчок","seed":44,"audio":True},
                  {"prompt":"rain 4s","audio":True},
                  {"recipe_json":(SAMPLES/"pay.recipe.json").read_text(),"audio":True}]
        stream="".join(json.dumps(dict(jsonrpc="2.0",id=i,method="tools/call",
                  params={"name":"curio_make","arguments":r}))+"\n" for i,r in enumerate(requests))
        result=subprocess.check_output([sys.executable,"curio.py","mcp"],input=stream,text=True)
        replies=[json.loads(line)["result"] for line in result.splitlines()]
        self.assertEqual([r["isError"] for r in replies],[False,False,True,False])
        self.assertEqual(len(replies[0]["content"]),1)
        meta,audio=replies[1]["content"]
        job=json.loads(meta["text"])
        self.assertEqual(job["recipe"],json.loads(replies[0]["content"][0]["text"])["recipe"])
        self.assertEqual(audio["mimeType"],"audio/wav")
        self.assertEqual(hashlib.sha256(base64.b64decode(audio["data"])).hexdigest(),job["sha256"])
        self.assertEqual(base64.b64decode(replies[3]["content"][1]["data"]),(SAMPLES/"pay.wav").read_bytes())
