"""Run from the root with python3 -m unittest discover -s tests."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import library as lib
import mix
import music


class LibraryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=lib.read()
        cls.click="kit-click-button-soft"

    def test_keywords_and_author_sync(self):
        for phrase in ("мягкий щелчок","soft button click"):
            hit=lib.search(self.db,phrase,maximum=.3,limit=1)[0]
            self.assertEqual(hit["id"],self.click)
            self.assertEqual(hit["policy"],"free")
            self.assertTrue(hit["available"])
        whoosh=lib.info(self.db,"kit-whoosh-fast-soft")
        self.assertIn("free",whoosh["sources"])
        self.assertEqual(whoosh["sync_ms"],round(1000*whoosh["guide"]["sync"]["at"]))
        self.assertEqual(mix.placement(whoosh,600)["start_ms"],501)
        self.assertEqual(mix.placement(whoosh,30,1.1)["trim_ms"],66)

    def test_no_phantom_assets(self):
        self.assertFalse(lib.search(self.db,"zzz_unmatched_zzy"))
        self.assertTrue(all(r["policy"] in {"free","credit"} for r in self.db.values() if r.get("path")))
        self.assertEqual(len([r for r in self.db.values() if r["bundled"]]),lib.SUMMARY["bundled"])
        issue=music.record("fma-039179")
        self.assertEqual(issue["policy"],"review")
        with self.assertRaises(ValueError):
            music.fetch(issue)

    def test_cli_export_and_credits(self):
        with tempfile.TemporaryDirectory() as folder:
            out=Path(folder)/"ui"
            data=subprocess.check_output([sys.executable,"curio.py","export",self.click,"--inline","--out",out])
            ts=(out/json.loads(data)["files"][0]).read_text()
            decoded=base64.b64decode(ts.split("base64,")[1].split('"')[0])
            self.assertEqual(hashlib.sha256(decoded).hexdigest(),self.db[self.click]["sha256"])
            with self.assertRaises(ValueError):
                lib.export(self.db,[self.click],out,"free")
            esc="esc-1-17367-a-10"
            with self.assertRaisesRegex(ValueError,"credit"):
                lib.require(self.db,esc,"free")
            if lib.exists(self.db[esc]):
                lib.export(self.db,[esc],Path(folder)/"rain","credit")
                credits=(Path(folder)/"rain"/"credits.txt").read_text()
                self.assertIn("CC-BY-3.0",credits)
                self.assertIn("17367/",credits)

    def test_mcp_pipe(self):
        requests=[("initialize",{"protocolVersion":"2025-11-25"}),("notifications/initialized",{}),
                  ("tools/list",{}),("tools/call",{"name":"curio_search","arguments":{"query":"дождь","limit":1}}),
                  ("tools/call",{"name":"curio_cue","arguments":{"id":self.click,"at_ms":200}}),
                  ("server/discover",{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28"}}),
                  ("tools/call",{"name":"curio_info","arguments":{"id":"unknown-id"}})]
        lines=[dict(jsonrpc="2.0",method=method,params=p,**({} if i==1 else {"id":i})) for i,(method,p) in enumerate(requests)]
        data=subprocess.check_output([sys.executable,"curio.py","mcp"],input="\n".join(map(json.dumps,lines))+"\n",text=True)
        replies={r["id"]:r["result"] for r in map(json.loads,data.splitlines())}
        self.assertNotIn(1,replies)
        self.assertEqual({t["name"] for t in replies[2]["tools"]},{"curio_search","curio_info","curio_cue","curio_make","curio_earshot"})
        self.assertEqual(json.loads(replies[3]["content"][0]["text"])["sounds"][0]["id"],"ear-design-rain-leaves")
        self.assertEqual(json.loads(replies[4]["content"][0]["text"])["start_ms"],191)
        self.assertIn("2026-07-28",replies[5]["supportedVersions"])
        self.assertTrue(replies[6]["isError"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),"FFmpeg is optional")
    def test_render(self):
        spec={"duration_ms":900,"events":[{"id":"kit-whoosh-fast-soft","at_ms":60,"rate":1.1},
                                           {"id":self.click,"at_ms":500}]}
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"clip.wav"
            mix.mix(self.db,spec,path)
            data=subprocess.check_output(["ffprobe","-v","error","-show_entries",
                 "stream=codec_name,channels,sample_rate,duration","-of","json",str(path)])
            stream=json.loads(data)["streams"][0]
            self.assertEqual((stream["channels"],stream["codec_name"],stream["sample_rate"]),(2,"pcm_s24le","48000"))
            self.assertAlmostEqual(float(stream["duration"]),.9,places=4)
            self.assertTrue(path.with_suffix(".credits.txt").exists())
            with self.assertRaises(ValueError):
                mix.mix(self.db,spec,path)
