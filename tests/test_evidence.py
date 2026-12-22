from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

from peakverify.audit import analyze, audit, verify, artifacts, digest, dump
from peakverify.cli import main
from peakverify.doi import lookup, normalize

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
GOOD = EXAMPLES / "load.csv"
BAD = EXAMPLES / "typo.csv"


class Evidence(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name) / "results"

    def test_clean(self):
        receipt = audit(GOOD, self.out)
        self.assertTrue(verify(self.out, anchor=receipt["manifest_sha256"])["passed"])
        self.assertEqual(receipt["cases"], 4)

    def test_discrepancy(self):
        self.assertEqual(audit(BAD, self.out)["failed_cases"], ["A3"])
        result = verify(self.out)
        self.assertTrue(result["reproducible"])
        self.assertFalse(result["numeric_pass"])
        self.assertFalse(result["passed"])

    def test_figure(self):
        report, files = artifacts(GOOD.read_bytes())
        svg = ET.fromstring(files["figure.svg"])
        dots = svg.findall(".//{*}circle")
        self.assertEqual(len(dots), len(report["rows"]))
        self.assertEqual(float(dots[-1].attrib["cy"]), 95)

    def test_repeated_output(self):
        self.assertEqual(artifacts(GOOD.read_bytes()), artifacts(GOOD.read_bytes()))

    def test_edited_figure_even_with_rehashed_manifest(self):
        audit(GOOD, self.out)
        figure = self.out / "figure.svg"
        figure.write_bytes(figure.read_bytes().replace(b'cy="95.000"', b'cy="95.100"'))
        path = self.out / "manifest.json"
        m = json.loads(path.read_bytes())
        m["files"]["figure.svg"] = digest(figure.read_bytes())
        path.write_bytes(dump(m))
        self.assertIn("figure.svg", verify(self.out)["differences"])

    def test_edited_source(self):
        audit(GOOD, self.out)
        (self.out / "source.csv").write_bytes(BAD.read_bytes())
        self.assertFalse(verify(self.out)["reproducible"])

    def test_wrong_anchor(self):
        audit(GOOD, self.out)
        self.assertFalse(verify(self.out, anchor="0"*64)["passed"])

    def test_no_overwrite(self):
        audit(GOOD, self.out)
        with self.assertRaises(FileExistsError):
            audit(GOOD, self.out)

    def test_bad_csv(self):
        data = GOOD.read_bytes()
        for bad in (b"", data.replace(b"A2", b"A1"), data.replace(b"A1", b"<script>"),
                    data.replace(b"1000", b"inf"), data.replace(b",100,", b",0,"),
                    data.replace(b",6,", b",-6,"), data.splitlines()[0], data + b"\n"):
            with self.subTest(bad=bad[:15]), self.assertRaises(ValueError):
                analyze(bad)

    def test_csv_threshold(self):
        raw = GOOD.read_bytes()
        ok = raw.replace(b"0.5,20", b"0.5,20.005")
        self.assertTrue(analyze(ok)["passed"])
        self.assertFalse(analyze(ok.replace(b"20.005", b"20.00500000000000000000000001"))["passed"])

    def test_500_rows(self):
        lines = GOOD.read_bytes().splitlines(keepends=True)
        raw = lines[0] + b"".join(lines[1].replace(b"A1", str(i).encode()) for i in range(500))
        self.assertEqual(len(analyze(raw)["rows"]), 500)
        with self.assertRaises(ValueError):
            analyze(raw + lines[1])

    def test_cli_exit(self):
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["dimension", "kg", "m"]), 1)
            self.assertEqual(main(["convert", "1", "s", "kg"]), 2)
            self.assertEqual(main(["audit", str(GOOD), str(self.out)]), 0)
            self.assertEqual(main(["verify", str(self.out)]), 0)
            self.assertEqual(main(["ratio", "1", "0", "1", "0"]), 2)


class Doi(unittest.TestCase):
    def test_offline(self):
        with patch("peakverify.doi.build_opener") as net:
            self.assertEqual(lookup("https://doi.org/10.1234/Ex")["status"], "syntax-only")
            net.assert_not_called()

    def test_bad_id(self):
        for x in ("10.1/x", "https://invalid.org/10.1234/x", "10.2345/ab?email=x", "10.1234/"):
            with self.assertRaises(ValueError):
                normalize(x)

    def test_mock_crossref(self):
        net = Mock()
        net.open.return_value = io.BytesIO(b'{"message":{"DOI":"10.1234/X","title":["Mock"]}}')
        self.assertEqual(lookup("doi:10.1234/x", online=True, opener=net)["title"], "Mock")
        net.open.assert_called_once_with("https://api.crossref.org/works/10.1234%2Fx", timeout=10)

    def test_mismatch(self):
        net = Mock()
        net.open.return_value = io.BytesIO(b'{"message":{"DOI":"10.1234/y"}}')
        with self.assertRaises(ValueError):
            lookup("10.1234/x", online=True, opener=net)

    def test_not_found(self):
        net = Mock()
        net.open.side_effect = HTTPError("x", 404, "", {}, None)
        self.assertEqual(lookup("10.1234/x", online=True, opener=net)["status"],
                         "not-found-in-crossref")
