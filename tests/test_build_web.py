import json
import re
import shutil
import tempfile
import unittest
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

ROOT = Path(__file__).parents[1]
RUNTIME = ROOT / "node_modules" / "pyodide"


def pypdf_version():
    try:
        return version("pypdf")
    except PackageNotFoundError:
        return None


@unittest.skipUnless(pypdf_version() == "6.10.0", "La compilación web exige pypdf 6.10.0.")
class BuildWebTests(unittest.TestCase):
    def build(self):
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_web
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out)
        runtime = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, runtime)
        for name in build_web.RUNTIME_FILES:
            src = RUNTIME / name
            (runtime / name).write_bytes(src.read_bytes() if src.exists() else b"stub")
        build_web.build(out, runtime)
        return out

    def test_offline_assets_are_listed_and_versioned(self):
        out = self.build()
        worker = (out / "sw.js").read_text(encoding="utf-8")
        assets = json.loads(re.search(r"const ASSETS = (\[.*?\]);", worker).group(1))
        published = {"./" + p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file() and p.name not in ("sw.js", ".nojekyll")}
        self.assertEqual(set(assets) - {"./"}, published)
        self.assertIn("./faro-engine.zip", assets)
        self.assertRegex(worker, r"const VERSION = '[0-9a-f]{16}'")
        self.assertNotIn("__FARO_", worker)

    def test_manifest_and_head_tags(self):
        out = self.build()
        manifest = json.loads((out / "manifest.webmanifest").read_text(encoding="utf-8"))
        for icon in manifest["icons"]:
            self.assertTrue((out / icon["src"]).exists(), icon["src"])
        html = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn('rel="manifest"', html)
        self.assertIn('property="og:image"', html)
        self.assertIn("Content-Security-Policy", html)


if __name__ == "__main__":
    unittest.main()
