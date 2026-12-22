"""Recompute a synthetic lab protocol, render its figure and verify the files."""
import csv
import hashlib
import io
import json
import math
import re
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path
from xml.sax.saxutils import escape

from . import __version__
from .notice import NOTICE
from .numeric import compare, ratio

HEADER = "case,force_N,area_mm2,u_force_N,u_area_mm2,reported_MPa".split(",")
FILES = ("source.csv", "report.json", "figure.svg")
MANIFEST = "manifest.json"
MAX_BYTES = 1_000_000
PROTOCOL = "axial-stress-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, allow_nan=False,
                       indent=2) + "\n").encode("utf-8")


def read_small(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError(f"expected regular file up to {MAX_BYTES} bytes: {path.name}")
    data = path.read_bytes()
    if not data or len(data) > MAX_BYTES:
        raise ValueError(f"empty or oversized input: {path.name}")
    return data


def number(text):
    if not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?", text):
        raise ValueError("expected decimal number")
    if len(text) > 32:
        raise ValueError("numeric field exceeds 32 characters")
    x = Decimal(text)
    if x and not -12 <= x.adjusted() <= 12:
        raise ValueError("nonzero input magnitude must be in [1e-12, 1e13)")
    return x


def analyze(data):
    if len(data) > MAX_BYTES:
        raise ValueError("CSV too large")
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if next(reader, []) != HEADER:
        raise ValueError("expected CSV header: " + ",".join(HEADER))
    rows, seen = [], set()
    for line, record in enumerate(reader, 2):
        if len(record) != len(HEADER) or line > 501:
            raise ValueError(f"line {line}: expected six fields and at most 500 cases")
        key, *fields = [v.strip() for v in record]
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,32}", key) or key in seen:
            raise ValueError(f"line {line}: invalid or duplicate case")
        seen.add(key)
        try:
            force, area, uf, ua, observed = map(number, fields)
            if area <= 0:
                raise ValueError("area must be positive")
            stats = ratio(force, area, uf, ua)
            with localcontext() as ctx:
                ctx.prec = 80
                stress = force / area
                error = compare(observed, stress, atol="0.005", rtol="0")
                # Compare before division, including exact decimal boundary cases.
                error["passed"] = abs(observed * area - force) <= Decimal("0.005") * area
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(f"line {line}: {exc}") from exc
        rows.append(dict(case=key, expected_MPa=str(stress), reported_MPa=str(observed),
                         u_MPa=format(stats["standard_uncertainty"], ".12g"),
                         warning=stats["linearization_warning"], **error))
    if not rows:
        raise ValueError("empty dataset")
    return dict(notice=NOTICE, protocol=PROTOCOL, version=__version__, source_sha256=digest(data),
                assumptions="force_N / area_mm2; independent standard uncertainties",
                absolute_tolerance_MPa="0.005", passed=all(r["passed"] for r in rows),
                warnings=sum(r["warning"] for r in rows), rows=rows)


def plot(report):
    """Generate an ordered, zero-inclusive point plot. Each dot has a data label."""
    rows = report["rows"]
    values = [float(r[k]) for r in rows for k in ("expected_MPa", "reported_MPa")]
    low, high = min([0.0] + values), max([0.0] + values)
    if low == high:
        high = 1.0
    def y(v):
        return 300 - 205 * (v-low) / (high-low)

    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 405" role="img">',
           '<title>Calculated and reported axial stress in CSV order</title>',
           '<rect width="760" height="405" fill="#f6f8f6"/>',
           '<g font-family="sans-serif" fill="#133047" font-size="13">',
           '<text x="26" y="34" font-size="20" font-weight="bold">Axial stress (MPa)</text>',
           '<text x="26" y="60" fill="#00766e">● Calculated</text>',
           '<text x="155" y="60" fill="#b14720">□ Reported</text>',
           '<text x="732" y="60" text-anchor="end">Case in input order</text>']
    for i in range(5):
        v = low + i * (high-low) / 4
        svg += [f'<path d="M110 {y(v):.3f}H734" stroke="#d6dfdf"/>',
                f'<text x="100" y="{y(v)+4:.3f}" text-anchor="end">{v:.4g}</text>']
    for i, row in enumerate(rows):
        x = 421 if len(rows) == 1 else 130 + 580 * i / (len(rows)-1)
        key = escape(row["case"])
        a, b = float(row["expected_MPa"]), float(row["reported_MPa"])
        svg += [f'<circle cx="{x:.3f}" cy="{y(a):.3f}" r="4" fill="#00766e">'
                f'<title>{key}: {a:.9g} MPa calculated</title></circle>',
                f'<rect x="{x-6:.3f}" y="{y(b)-6:.3f}" width="12" height="12" '
                f'fill="none" stroke="#b14720" stroke-width="2">'
                f'<title>{key}: {b:.9g} MPa reported</title></rect>']
        if i % math.ceil(len(rows)/6) == 0:
            label = key if len(key) <= 10 else f"#{i+1}"
            svg.append(f'<text x="{x:.3f}" y="326" text-anchor="middle">{label}</text>')
    svg += [f'<text x="26" y="354" font-size="11">Source SHA-256: {report["source_sha256"][:16]}…</text>',
            '<text x="26" y="376" font-size="13">Teaching only · No safety certification · Verify independently</text>',
            '<text x="26" y="394" font-size="13">僅供教學與初步研究，非安全認證。請獨立覆核。</text>',
            '</g></svg>']
    return ("\n".join(svg) + "\n").encode("utf-8")


def artifacts(data):
    report = analyze(data)
    files = dict(zip(FILES, [data, dump(report), plot(report)]))
    files[MANIFEST] = dump(dict(schema=1, toolkit=__version__, protocol=PROTOCOL,
                                files={k: digest(v) for k, v in files.items()}))
    return report, files


def audit(csv_path, directory):
    report, files = artifacts(read_small(Path(csv_path)))
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        with (root / name).open("xb") as out:
            out.write(raw)
    return dict(cases=len(report["rows"]), passed=report["passed"], warnings=report["warnings"],
                failed_cases=[r["case"] for r in report["rows"] if not r["passed"]],
                manifest_sha256=digest(files[MANIFEST]))


def verify(directory, *, anchor=None):
    root = Path(directory)
    actual = {name: read_small(root / name) for name in (*FILES, MANIFEST)}
    report, expected = artifacts(actual["source.csv"])
    changed = [name for name in expected if actual[name] != expected[name]]
    manifest_hash = digest(actual[MANIFEST])
    trusted = None if anchor is None else anchor.lower() == manifest_hash
    return dict(reproducible=not changed, differences=changed,
                numeric_pass=report["passed"], warnings=report["warnings"],
                anchor_matches=trusted, manifest_sha256=manifest_hash,
                passed=not changed and report["passed"] and trusted is not False)
