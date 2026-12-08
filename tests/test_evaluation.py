import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate  # noqa: E402


class EvaluationTests(unittest.TestCase):
    def test_synthetic_corpus_matches_documented_results(self):
        saved = json.loads((ROOT / "docs" / "evaluacion-resultados.json").read_text(encoding="utf-8"))
        rows = evaluate.evaluate()
        self.assertEqual(evaluate.metrics(rows), saved["sintetico"])
        self.assertEqual(evaluate.metrics([r for r in rows if not r["hard"]]), saved["casos_directos"])
        self.assertEqual(evaluate.THRESHOLD, saved["umbral"])
