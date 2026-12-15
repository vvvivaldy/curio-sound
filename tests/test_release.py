"""Release discovery without network access, plus bounded and verified transfers."""
import hashlib
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import agent
import library
import packs


class ReleaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = library.read()

    def test_release_coverage(self):
        rows = packs.index()
        self.assertEqual(set(rows),{k for k,r in self.db.items() if r.get("path")})
        self.assertEqual(len(rows),10993)
        offsets = {key:0 for key in packs.PACKS}
        for key,row in rows.items():
            r = self.db[key]
            self.assertEqual(row["sha256"],r["sha256"])
            self.assertIn(row["policy"],("free","credit"))
            self.assertEqual(row["pack"]=="git",r["bundled"])
            if not r["bundled"]:
                pack = row["pack"]
                end = row["offset"]+row["bytes"]
                self.assertGreaterEqual(row["offset"],offsets[pack])
                self.assertLessEqual(end,packs.PACKS[pack]["bytes"])
                offsets[pack]=end

    def test_mcp_find_before_install(self):
        with patch("library.exists",return_value=False):
            args = {"query":"footsteps on gravel","release":True,"limit":1}
            result = agent.call(self.db,"curio_search",args)["sounds"][0]
            self.assertEqual(result["id"],"ear-design-step-gravel")
            self.assertFalse(result["available"])
            self.assertIn("range",result["download"])
            self.assertNotIn("path",result)

    def test_fetch_requires_valid_range_and_digest(self):
        key="ear-design-step-gravel"
        data=b"simulated recording"
        r=dict(packs.index()[key],bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        start=r["offset"]
        size=packs.PACKS["sfx"]["bytes"]
        def response(payload,status=206):
            f=io.BytesIO(payload)
            f.status=status
            f.headers={"Content-Range":f"bytes {start}-{start+len(data)-1}/{size}"}
            return f
        with tempfile.TemporaryDirectory() as tmp, patch.object(packs,"ROOT",Path(tmp).resolve()), \
                patch.object(packs,"index",return_value={key:r}), patch.object(packs,"request") as remote:
            for reply in [response(data,200),response(data[:-1]),response(data[::-1])]:
                remote.return_value=reply
                with self.assertRaises(ValueError):
                    packs.fetch(key)
                self.assertFalse(packs.target(r).exists())
            remote.return_value=response(data)
            self.assertEqual(packs.fetch(key).read_bytes(),data)
            remote.reset_mock()
            self.assertEqual(packs.fetch(key).read_bytes(),data)
            remote.assert_not_called()
