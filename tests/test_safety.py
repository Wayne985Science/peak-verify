"""Regression checks for scope warnings, joint mistakes and boundary behavior."""
import unittest
import json
import io
from pathlib import Path
from contextlib import redirect_stdout
from peakverify.audit import artifacts
from peakverify.numeric import compare, ratio
from peakverify.cli import main

BASE = Path(__file__).resolve().parents[1]
RAW = (BASE / "examples/load.csv").read_bytes()


class SafetyTests(unittest.TestCase):
    def test_consistency_does_not_prove_truth(self):
        changed = RAW.replace(b"A1,1000,100,6,0.8,10", b"A1,1000,10,6,0.8,100")
        original, _ = artifacts(RAW)
        edited, _ = artifacts(changed)
        self.assertTrue(original["passed"] and edited["passed"])
        self.assertNotEqual(original["source_sha256"], edited["source_sha256"])
        self.assertNotEqual(original["rows"][0]["expected_MPa"],
                            edited["rows"][0]["expected_MPa"])

    def test_cli_notice(self):
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(main(["convert", "72", "km/h", "m/s"]), 0)
        self.assertIn("獨立覆核", json.loads(out.getvalue())["notice"])

    def test_report_and_figure_notice(self):
        _, files = artifacts(RAW)
        self.assertIn("No certification", json.loads(files["report.json"])["notice"])
        self.assertIn("非安全認證", files["figure.svg"].decode())

    def test_web_notice_before_tools(self):
        html = (BASE / "PeakVerify.html").read_text(encoding="utf-8")
        self.assertLess(html.index("僅供教學與初步研究"), html.index("<nav "))
        self.assertIn("No warranty and limitation of liability", html)
        self.assertIn("MIT License", html)

    def test_no_rounding_into_tolerance(self):
        self.assertFalse(compare("1." + "0"*55 + "1", "0", atol="1")["passed"])

    def test_ratio_underflow(self):
        with self.assertRaises(ValueError):
            ratio("1e-300", "1e100", 0, 0)
        with self.assertRaises(ValueError):
            ratio(1, "1e100", "1e-300", 0)
