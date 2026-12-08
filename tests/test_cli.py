import contextlib
import csv
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from faro.__main__ import main

SAMPLES = Path(__file__).parents[1] / "faro" / "samples"


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            code = main(list(args))
        except SystemExit as exc:
            code = exc.code
    return code, out.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder)
        for name in ("legitimo.pdf", "verificacion.html", "correo_sospechoso.eml"):
            shutil.copy(SAMPLES / name, self.folder / name)

    def test_single_file_keeps_full_json_report(self):
        code, out = run("analyze", str(self.folder / "legitimo.pdf"))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["score"], 0)

    def test_folder_as_csv(self):
        code, out = run("analyze", str(self.folder), "--format", "csv")
        rows = list(csv.DictReader(io.StringIO(out)))
        self.assertEqual(code, 0)
        self.assertEqual({Path(r["archivo"]).name: int(r["puntaje"]) for r in rows},
                         {"legitimo.pdf": 0, "verificacion.html": 60, "correo_sospechoso.eml": 100})
        self.assertEqual(rows[0]["error"], "")

    def test_fail_on_returns_three_when_a_file_reaches_the_level(self):
        self.assertEqual(run("analyze", str(self.folder), "--format", "jsonl", "--fail-on", "high")[0], 3)
        self.assertEqual(run("analyze", str(self.folder / "legitimo.pdf"), "--fail-on", "medium")[0], 0)

    def test_errors_are_reported_per_file(self):
        code, out = run("analyze", str(self.folder / "legitimo.pdf"), str(self.folder / "no-existe.pdf"), "--format", "json")
        data = json.loads(out)
        self.assertEqual(code, 2)
        self.assertIn("error", data[1])


if __name__ == "__main__":
    unittest.main()
