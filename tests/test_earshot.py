"""Black-box checks for the pinned, isolated Earshot integration and agent handoff."""
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

import agent
import earshot_bridge as ear
import generate
import library


class EarshotContract(unittest.TestCase):
    def test_russian_design_lookup(self):
        db = library.read()
        for query, expected in (("шаги по гравию", "design/step/gravel"),
                                ("дождь по жестяной крыше", "design/rain/tin_roof"),
                                ("раскат грома", "design/thunder/roll"),
                                ("магический портал", "recipe/magic_portal")):
            hit = library.search(db,query,source="earshot",catalog=True,limit=1)[0]
            self.assertEqual(hit["earshot_id"], expected)
            self.assertEqual(ear.normalize({"id":hit["id"]},db)["id"],expected)

    def test_model_free_boundary(self):
        for args in (["make","bell","--listen"], ["make","bell","--lis"], ["fit","a.wav","--report"],
                     ["fit","a.wav","--clap"], ["forge","click"], ["match"], ["doctor","--fetch"]):
            with self.assertRaises(ValueError):
                ear.native(args)
        for args in ({"recipe_json":'"x.json"'},{"prompt":"click","id":"design/step/gravel"},
                     {"id":"bank/click/thock","out":"/tmp/test.wav"}, {"id":"x","hard":2},
                     {"prompt":"test","seed":False},{"id":"x","listen":True}):
            with self.assertRaises(ValueError):
                agent.call({}, "curio_earshot", args)


@unittest.skipUnless((ear.RUNTIME/"numpy").is_dir(), "Install via python3 tools/setup_earshot.py")
class IntegratedTests(unittest.TestCase):
    def test_status(self):
        data = json.loads(subprocess.check_output(ear.command("status")))
        self.assertTrue(data["offline"])
        self.assertFalse(data["listening_packages"])
        self.assertEqual((data["mapped"], data["designs"], data["bank"], data["recipes"]), (1273,922,252,99))
        self.assertEqual(sum(data["sets"].values()),72)

    def test_take_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)/"steps.wav"
            args = ["--id","ear-design-step-gravel","--seed","31","--events","4","--duration-ms","2000","--out",str(out)]
            row = ear.take(args)["generated"][0]
            self.assertEqual(row["duration_ms"], 2000)
            self.assertEqual(len(row["events_s"]), 4)
            self.assertEqual(row["presets"], ["design/step/gravel"])
            mounted = generate.load_for_mix({},out.parent,{row["id"]})
            self.assertEqual(mounted[row["id"]]["sha256"],hashlib.sha256(out.read_bytes()).hexdigest())
            self.assertEqual(mounted[row["id"]]["license"],"LicenseRef-Earshot-Output")
            out.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError,"changed"):
                generate.load_for_mix({},out.parent,{row["id"]})

    def test_mcp_bank_and_recipe(self):
        params = [{"id":"ear-bank-click-thock","seed":41,"audio":True},
                  {"recipe_json":Path("examples/earshot/roof.json").read_text(),"seed":41,"audio":True}]
        requests = "".join(json.dumps(dict(jsonrpc="2.0",id=i,method="tools/call",
                           params={"name":"curio_earshot","arguments":args}))+"\n" for i,args in enumerate(params))
        result = subprocess.run([sys.executable,"curio.py","mcp"], input=requests, text=True,
                                capture_output=True, check=True, timeout=180)
        replies = [json.loads(line)["result"] for line in result.stdout.splitlines()]
        self.assertEqual(len(replies), 2)
        for index,reply in enumerate(replies):
            self.assertFalse(reply["isError"], reply["content"][0])
            desc,audio = reply["content"]
            job = json.loads(desc["text"])
            data = base64.b64decode(audio["data"],validate=True)
            self.assertEqual(job["selected"],("bank/click/thock","recipe/under_the_eaves")[index])
            with wave.open(io.BytesIO(data),"rb") as f:
                self.assertEqual((f.getframerate(),f.getsampwidth()),(48000,3))
                if index:
                    self.assertTrue(job["preview_truncated"])
                    self.assertEqual(f.getnframes(), 144000)
                else:
                    self.assertEqual(hashlib.sha256(data).hexdigest(),job["sha256"])
