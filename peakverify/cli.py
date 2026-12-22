"""Small JSON command line. Exit 0: success, 1: discrepancy, 2: bad input or I/O."""
import argparse
import csv
import json
import sys
from decimal import DecimalException

from . import __version__
from .notice import NOTICE
from .audit import audit, verify
from .constants import constant, EDITION
from .doi import lookup
from .numeric import compare, ratio, propagate
from .units import convert, compatible


def parser():
    p = argparse.ArgumentParser(prog="peakverify", description=__doc__, epilog=NOTICE)
    p.add_argument("--version", action="version", version=__version__)
    commands = p.add_subparsers(dest="command", required=True)

    def command(name, help_text, *names):
        c = commands.add_parser(name, help=help_text)
        for field in names:
            c.add_argument(field)
        return c

    command("convert", "rescale a quantity", "value", "source", "target")
    command("dimension", "check dimensional compatibility", "left", "right")
    c = command("compare", "check discrepancy against a reference", "observed", "reference")
    c.add_argument("--atol", default="0")
    c.add_argument("--rtol", default="1e-9")
    c = command("ratio", "first-order uncertainty of a/b", "a", "b", "ua", "ub")
    c.add_argument("--rho", default="0")
    c = command("propagate", "independent inputs and user-supplied gradient")
    c.add_argument("--gradient", nargs="+", required=True, type=float)
    c.add_argument("--uncertainties", nargs="+", required=True, type=float)
    c = command("constant", "retrieve a versioned definition", "symbol")
    c.add_argument("--edition", default=EDITION)
    c.add_argument("--unit")
    c = command("doi", "check syntax; optionally query Crossref", "value")
    c.add_argument("--online", action="store_true", help="send only the given DOI to Crossref")
    command("audit", "read load CSV and create a new evidence directory", "csv_path", "directory")
    c = command("verify", "rebuild, compare and optionally check trusted digest", "directory")
    c.add_argument("--anchor", help="SHA-256 of a previously trusted manifest")
    return p


def run(command, **args):
    if command == "convert":
        return {"value": str(convert(**args)), "unit": args["target"]}
    if command == "dimension":
        return {"passed": compatible(**args)}
    if command == "propagate":
        return {"standard_uncertainty": propagate(**args)}
    return dict(doi=lookup, constant=constant, audit=audit, verify=verify,
                compare=compare, ratio=ratio)[command](**args)


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        result = run(**vars(args))
        result["notice"] = NOTICE
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        return int(result.get("passed") is False or result.get("status") == "not-found-in-crossref")
    except (ValueError, OSError, DecimalException, OverflowError, csv.Error) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
