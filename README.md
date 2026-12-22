# Peak Verify · 科學計算驗證工具箱

**Recompute a measurement, find a decimal-place error, and check whether the figure still agrees with the CSV.**
[繁體中文使用說明](docs/guide-zh-TW.md) · [Protocol and assumptions](docs/protocol.md) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

Version 0.1.1 · Python 3.10+ · No runtime dependencies · Offline by default

Peak Verify is a small, early-stage toolkit for instructors, students and reviewers. Its first end-to-end protocol checks average axial stress. General-purpose commands cover units, reference discrepancies, uncertainty propagation, exact SI definitions and DOI metadata. The examples are synthetic. This project makes no claim of institutional validation or external adoption.

## Safety / 使用限制

**For education and exploratory research only. Do not rely on these results for safety decisions.** Matching values can share the same wrong inputs. No professional certification, warranty or guaranteed support. [Read the bilingual disclaimer](DISCLAIMER.md) and [MIT terms](LICENSE).

僅供教學與初步研究。數字相符仍可能是共同輸入錯誤。不得據以判定結構、醫療、交通或設備安全。請由合格專業人員獨立覆核。[中英文免責聲明](DISCLAIMER.md)

## Try it in a minute

Download the source and open **PeakVerify.html** locally in a modern browser. Choose **含錯範例**. In case A3, a load of 2,000 N over 100 mm² gives 20 MPa. The reported value is 2 MPa. The tool identifies the row and the 18 MPa discrepancy. Switch to **正確範例** to compare. This Traditional Chinese page runs offline and can export a JSON summary.

For a reproducible set of files, run these from the repository root with Python. On Windows, use `py` if necessary. Each audit needs a fresh output directory.

```sh
python -m peakverify audit examples/load.csv output/good
python -m peakverify verify output/good
python -m peakverify audit examples/typo.csv output/typo
python -m peakverify verify output/typo
```

The last two commands intentionally exit with code 1. The wrong observation can be reproduced faithfully. This is why we report separate outcomes.

| Question | Clean example | Typo example |
|---|---|---|
| Can the CSV recreate the stored report, figure and manifest? | Yes | Yes |
| Do the reported numbers agree with the formula within tolerance? | Yes | No, A3 |
| Does this certify the measurement or establish structural safety? | No | No |

The output contains a copy of the input. Keep private data outside the repository. Retain the printed manifest digest separately and pass it with `verify DIRECTORY --anchor DIGEST` to detect a fully replaced evidence set. A digest alone does not authenticate its author.

## Commands

```sh
python -m peakverify dimension 'kg*m/s^2' N
python -m peakverify convert 72 km/h m/s
python -m peakverify compare 0.30000000000000004 0.3 --rtol 1e-15
python -m peakverify ratio 1000 100 6 0.8 --rho 0
python -m peakverify propagate --gradient 1 -2 --uncertainties 3 2
python -m peakverify constant c --edition SI-2019 --unit km/s
python -m peakverify constant au --edition IAU-2012-B2 --unit km
python -m peakverify doi 10.1038/nature12373
```

The DOI command defaults to conservative syntax checking. Only explicit `--online` sends the supplied DOI to the Crossref REST API. The network service sees normal request metadata. A missing Crossref record is inconclusive for other registration agencies. No file upload, analytics or API keys are needed.

Exit 0 indicates a successful computation or check. Exit 1 indicates a discrepancy or a Crossref miss. Exit 2 indicates invalid input or an I/O failure. Warnings are separate from pass/fail.

## Develop and verify

```sh
python -m unittest discover -s tests -v
node --test tests/web.mjs
```

Node 20+ is only needed for the optional page-logic test harness. It uses a minimal document substitute and does not test rendering. For an installed console command use `python -m pip install .` in a virtual environment. Building requires setuptools. Running directly from source needs no install.

The implementation and documentation were developed with AI assistance. Review the equations, validate input units and inspect the tests before reuse. No software result here is a substitute for independent scientific or engineering review.
